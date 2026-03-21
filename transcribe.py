"""
transcribe.py — Transcripción con detección de speakers

Flujo de procesamiento:
  1. Convierte el audio .webm a .wav con ffmpeg (mono, 16kHz)
  2. Ejecuta pyannote speaker-diarization-3.1 sobre el wav para detectar
     qué segmentos de tiempo corresponden a cada persona
  3. Envía el wav a AssemblyAI para obtener la transcripción palabra por palabra
  4. Cruza los timestamps de cada palabra con los segmentos de pyannote
     para asignar el speaker correcto a cada fragmento

La diarización corre localmente (no necesita GPU), mientras que la transcripción
se hace en la nube con AssemblyAI para obtener resultados rápidos.

Salida por stdout: una línea por segmento con formato [tiempo] SPEAKER: texto
Salida por stderr: logs de progreso para monitorear desde el servidor
"""

import sys
import os
import subprocess
import shutil
import glob
import warnings

sys.stdout.reconfigure(encoding='utf-8')
warnings.filterwarnings('ignore')

from dotenv import load_dotenv
load_dotenv()

base_dir = os.path.dirname(os.path.abspath(__file__))
webm_path = os.path.join(base_dir, 'recording.webm')
wav_path = os.path.join(base_dir, 'recording.wav')


def log(msg):
    """Imprime mensajes de progreso por stderr (visible en la consola del servidor)."""
    print(f'[LOG] {msg}', file=sys.stderr, flush=True)


def find_ffmpeg():
    """
    Busca ffmpeg en el PATH del sistema. En Windows, el shim de WinGet
    a veces apunta a un enlace roto, así que buscamos directamente
    en la carpeta de paquetes de WinGet como fallback.
    """
    path = shutil.which('ffmpeg')

    if not path or 'WinGet\\Links' in (path or ''):
        winget_base = os.path.join(
            os.environ.get('LOCALAPPDATA', ''),
            'Microsoft', 'WinGet', 'Packages'
        )
        matches = glob.glob(os.path.join(winget_base, '**', 'ffmpeg.exe'), recursive=True)
        matches = [m for m in matches if 'bin' in m.lower()]
        if matches:
            path = matches[0]

    return path


def convert_audio(ffmpeg_bin, src, dst):
    """Convierte el audio a wav mono 16kHz con codificación PCM sin compresión."""
    subprocess.run(
        f'"{ffmpeg_bin}" -y -i "{src}" -ar 16000 -ac 1 -acodec pcm_s16le "{dst}"',
        shell=True,
        capture_output=True
    )
    if not os.path.exists(dst):
        print('ERROR: La conversión de audio falló.', file=sys.stderr)
        sys.exit(1)


def run_diarization(audio_path, token):
    """
    Ejecuta la diarización con pyannote para identificar quién habla en cada
    momento del audio. Devuelve una lista de segmentos con start, end y speaker_id,
    y un diccionario que mapea cada speaker_id a una letra (A, B, C...).

    El umbral de clustering controla qué tan agresivamente se separan las voces:
    valores bajos (0.45) detectan más speakers, valores altos (0.7) fusionan voces
    similares. 0.55 es un buen balance para grabaciones con micrófono compartido.
    """
    import torch
    import soundfile as sf
    from pyannote.audio import Pipeline

    # Cargar el audio como tensor para evitar dependencia de torchcodec en Windows
    audio_data, sr = sf.read(audio_path)
    waveform = torch.tensor(audio_data, dtype=torch.float32).unsqueeze(0)
    audio_input = {'waveform': waveform, 'sample_rate': sr}

    pipeline = Pipeline.from_pretrained(
        'pyannote/speaker-diarization-3.1',
        token=token
    )

    # Ajustar el umbral de clustering para reducir falsos positivos
    params = pipeline.parameters(instantiated=True)
    if 'clustering' in params and 'threshold' in params['clustering']:
        params['clustering']['threshold'] = 0.55
        pipeline.instantiate(params)

    result = pipeline(audio_input)
    annotation = result.speaker_diarization

    # Construir la lista de segmentos y el mapeo de speakers
    segments = []
    speaker_map = {}

    for turn, _, speaker_id in annotation.itertracks(yield_label=True):
        segments.append({
            'start': turn.start,
            'end': turn.end,
            'speaker': speaker_id
        })
        if speaker_id not in speaker_map:
            speaker_map[speaker_id] = chr(65 + len(speaker_map))  # A, B, C...

    return segments, speaker_map


def run_transcription(audio_path, api_key):
    """
    Envía el audio a AssemblyAI para transcripción. Usa el modelo 'best'
    para máxima precisión y devuelve la lista de palabras con timestamps.
    """
    import assemblyai as aai

    aai.settings.api_key = api_key

    config = aai.TranscriptionConfig(
        language_code='es',
        speech_model=aai.SpeechModel.best,
    )

    transcript = aai.Transcriber().transcribe(audio_path, config=config)

    if transcript.status == aai.TranscriptStatus.error:
        print(f'ERROR AssemblyAI: {transcript.error}', file=sys.stderr)
        sys.exit(1)

    if not transcript.words:
        print('No se detectó habla en el audio.', file=sys.stderr)
        sys.exit(1)

    return transcript.words


def find_speaker(time_ms, segments, speaker_map):
    """
    Dado un timestamp en milisegundos, busca en qué segmento de diarización
    cae y devuelve la letra del speaker. Si no cae dentro de ningún segmento,
    busca el más cercano como fallback.
    """
    time_s = time_ms / 1000.0

    # Búsqueda directa: el timestamp cae dentro de un segmento
    for seg in segments:
        if seg['start'] <= time_s <= seg['end']:
            sid = seg['speaker']
            if sid not in speaker_map:
                speaker_map[sid] = chr(65 + len(speaker_map))
            return speaker_map[sid]

    # Fallback: buscar el segmento más cercano al timestamp
    closest = min(segments, key=lambda s: min(abs(s['start'] - time_s), abs(s['end'] - time_s)))
    sid = closest['speaker']
    if sid not in speaker_map:
        speaker_map[sid] = chr(65 + len(speaker_map))
    return speaker_map[sid]


def merge_words(words, segments, speaker_map):
    """
    Agrupa las palabras consecutivas del mismo speaker en bloques.
    Cada vez que cambia el speaker se crea un nuevo bloque.
    Devuelve una lista de utterances con start, speaker y text.
    """
    utterances = []
    current_speaker = None
    current_text = ''
    current_start = 0

    for word in words:
        mid_time = (word.start + word.end) / 2
        speaker = find_speaker(mid_time, segments, speaker_map)

        if speaker != current_speaker:
            if current_text.strip():
                utterances.append({
                    'start': current_start,
                    'speaker': current_speaker,
                    'text': current_text.strip()
                })
            current_speaker = speaker
            current_text = word.text + ' '
            current_start = word.start
        else:
            current_text += word.text + ' '

    # No olvidar el último bloque
    if current_text.strip():
        utterances.append({
            'start': current_start,
            'speaker': current_speaker,
            'text': current_text.strip()
        })

    return utterances


# --- Ejecución principal ---

ffmpeg = find_ffmpeg()
if not ffmpeg:
    print('ERROR: ffmpeg no encontrado. Instálalo y agrégalo al PATH.', file=sys.stderr)
    sys.exit(1)

hf_token = os.getenv('HUGGINGFACE_TOKEN')
assemblyai_key = os.getenv('ASSEMBLYAI_API_KEY')

if not hf_token:
    print('ERROR: HUGGINGFACE_TOKEN no configurado en .env', file=sys.stderr)
    sys.exit(1)
if not assemblyai_key:
    print('ERROR: ASSEMBLYAI_API_KEY no configurado en .env', file=sys.stderr)
    sys.exit(1)

log('Convirtiendo audio...')
convert_audio(ffmpeg, webm_path, wav_path)

log('Analizando voces (diarización)...')
speaker_segments, speaker_map = run_diarization(wav_path, hf_token)
log(f'Speakers detectados: {len(speaker_map)}')

log('Transcribiendo con AssemblyAI...')
words = run_transcription(wav_path, assemblyai_key)

utterances = merge_words(words, speaker_segments, speaker_map)

for utt in utterances:
    print(f'[{utt["start"]/1000:.1f}s] {utt["speaker"]}: {utt["text"]}')

log(f'Listo! {len(utterances)} segmentos, {len(speaker_map)} speakers')

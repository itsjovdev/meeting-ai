"""
transcribe.py
Convierte el audio grabado a WAV, lo envía a AssemblyAI para transcripción
con identificación automática de speakers y devuelve el resultado con timestamps.

Dependencias: assemblyai, python-dotenv, ffmpeg (en PATH o en WinGet)
Versión: 1.0.0
"""

import sys
import subprocess
import os
import shutil
import glob
import assemblyai as aai
from dotenv import load_dotenv

load_dotenv()
sys.stdout.reconfigure(encoding='utf-8')

base_dir = os.path.dirname(os.path.abspath(__file__))
webm_path = os.path.join(base_dir, 'recording.webm')
wav_path = os.path.join(base_dir, 'recording.wav')

ffmpeg = shutil.which('ffmpeg')

if not ffmpeg or 'WinGet\\Links' in ffmpeg:
    winget_base = os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Microsoft', 'WinGet', 'Packages')
    matches = glob.glob(os.path.join(winget_base, '**', 'ffmpeg.exe'), recursive=True)
    matches = [m for m in matches if 'bin' in m.lower()]
    if matches:
        ffmpeg = matches[0]

if not ffmpeg:
    print('ERROR: ffmpeg no encontrado. Instálalo y agrégalo al PATH.', file=sys.stderr)
    sys.exit(1)

subprocess.run(
    f'"{ffmpeg}" -y -i "{webm_path}" -ar 16000 -ac 1 "{wav_path}"',
    shell=True,
    capture_output=True
)

if not os.path.exists(wav_path):
    print('ERROR: La conversión de audio falló.', file=sys.stderr)
    sys.exit(1)

aai.settings.api_key = os.getenv('ASSEMBLYAI_API_KEY')

config = aai.TranscriptionConfig(
    language_code='es',
    speaker_labels=True
)

transcript = aai.Transcriber().transcribe(wav_path, config=config)

if transcript.status == aai.TranscriptStatus.error:
    print(f'ERROR AssemblyAI: {transcript.error}', file=sys.stderr)
    sys.exit(1)

if not transcript.utterances:
    for word in transcript.words or []:
        print(f'[{word.start/1000:.1f}s] {word.text}')
else:
    for utterance in transcript.utterances:
        print(f'[{utterance.start/1000:.1f}s] {utterance.speaker}: {utterance.text}')
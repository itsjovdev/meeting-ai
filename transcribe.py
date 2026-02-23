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
import assemblyai as aai
from dotenv import load_dotenv

load_dotenv()
sys.stdout.reconfigure(encoding='utf-8')

base_dir = os.path.dirname(os.path.abspath(__file__))
webm_path = os.path.join(base_dir, 'recording.webm')
wav_path = os.path.join(base_dir, 'recording.wav')

ffmpeg = shutil.which('ffmpeg')

if not ffmpeg:
    candidates = [
        r'C:\Users\{}\AppData\Local\Microsoft\WinGet\Packages'.format(os.environ.get('USERNAME', '')),
    ]
    for base in candidates:
        if os.path.exists(base):
            for root, dirs, files in os.walk(base):
                if 'ffmpeg.exe' in files:
                    ffmpeg = os.path.join(root, 'ffmpeg.exe')
                    break

if not ffmpeg:
    print('ERROR: ffmpeg not found. Install it and add to PATH.', file=sys.stderr)
    sys.exit(1)

subprocess.run(
    [ffmpeg, '-y', '-i', webm_path, '-ar', '16000', '-ac', '1', wav_path],
    capture_output=True
)

if not os.path.exists(wav_path):
    print('ERROR: Audio conversion failed.', file=sys.stderr)
    sys.exit(1)

aai.settings.api_key = os.getenv('ASSEMBLYAI_API_KEY')

config = aai.TranscriptionConfig(
    language_code='es',
    speaker_labels=True
)

transcript = aai.Transcriber().transcribe(wav_path, config=config)

for utterance in transcript.utterances:
    print(f'[{utterance.start/1000:.1f}s] {utterance.speaker}: {utterance.text}')
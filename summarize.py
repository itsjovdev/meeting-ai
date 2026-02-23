"""
summarize.py
Recibe una transcripción con speakers identificados desde stdin y genera
un resumen ejecutivo estructurado usando la API de DeepSeek.

Dependencias: openai, python-dotenv
Versión: 1.0.0
"""

import sys
import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()
sys.stdout.reconfigure(encoding='utf-8')

client = OpenAI(
    api_key=os.getenv('DEEPSEEK_API_KEY'),
    base_url='https://api.deepseek.com'
)

transcript = sys.stdin.read()

response = client.chat.completions.create(
    model='deepseek-chat',
    messages=[
        {
            'role': 'system',
            'content': '''Eres un experto en análisis de reuniones.
Recibirás una transcripción con speakers identificados (A, B, C...).
Genera un resumen ejecutivo estructurado.

Formato de respuesta:
=== PARTICIPANTES ===
- Speaker A: [perfil breve según lo que dijo]
- Speaker B: [perfil breve]

=== TEMAS TRATADOS ===
- [tema 1]
- [tema 2]

=== DECISIONES ===
- [decisión] o "Sin decisiones registradas"

=== TAREAS PENDIENTES ===
- [tarea] o "Sin tareas mencionadas"'''
        },
        {
            'role': 'user',
            'content': transcript
        }
    ],
    temperature=0.3
)

print(response.choices[0].message.content)
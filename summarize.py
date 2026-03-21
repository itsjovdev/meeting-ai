"""
summarize.py — Generador de resumen ejecutivo

Recibe la transcripción completa por stdin (con speakers ya identificados)
y la envía a la API de DeepSeek para generar un resumen estructurado.

El resumen incluye:
  - Participantes detectados con un perfil breve de cada uno
  - Temas tratados durante la reunión
  - Decisiones tomadas
  - Tareas pendientes o próximos pasos

Se usa temperature=0.3 para obtener respuestas consistentes y objetivas,
sin mucha variación entre ejecuciones.
"""

import sys
import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()
sys.stdout.reconfigure(encoding='utf-8')

SYSTEM_PROMPT = '''Eres un experto en análisis de reuniones.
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

# DeepSeek expone una API compatible con OpenAI, así que usamos el mismo SDK
client = OpenAI(
    api_key=os.getenv('DEEPSEEK_API_KEY'),
    base_url='https://api.deepseek.com'
)

transcript = sys.stdin.read()

response = client.chat.completions.create(
    model='deepseek-chat',
    messages=[
        {'role': 'system', 'content': SYSTEM_PROMPT},
        {'role': 'user', 'content': transcript}
    ],
    temperature=0.3
)

print(response.choices[0].message.content)

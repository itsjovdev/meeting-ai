# Meeting AI

Transcribe y resume reuniones automáticamente. Graba el audio desde el navegador, identifica cada persona que habla y genera un resumen ejecutivo con IA.

## Cómo funciona

1. Inicia la grabación en el navegador durante tu reunión
2. Detén cuando termines — el audio se envía al servidor local
3. Haz clic en **Transcribir** — AssemblyAI transcribe e identifica los speakers (A, B, C...)
4. Haz clic en **Generar resumen** — DeepSeek produce un resumen ejecutivo estructurado

## Requisitos

- Node.js ≥ 18
- Python 3.11
- FFmpeg instalado en el sistema
- Cuenta en AssemblyAI (tier gratuito: 100h/mes) — [assemblyai.com](https://assemblyai.com)
- API key de DeepSeek — [platform.deepseek.com](https://platform.deepseek.com)

## Instalación

**1. Clonar el repositorio**
```bash
git clone https://github.com/tu-usuario/meeting-ai.git
cd meeting-ai
```

**2. Instalar dependencias de Node**
```bash
npm install
```

**3. Crear el entorno virtual de Python**
```bash
python3.11 -m venv venv311
```

Activarlo:
- Windows: `.\venv311\Scripts\activate`
- macOS/Linux: `source venv311/bin/activate`

**4. Instalar dependencias de Python**
```bash
pip install assemblyai openai python-dotenv
```

**5. Configurar las API keys**

Crea un archivo `.env` en la raíz del proyecto:
```
ASSEMBLYAI_API_KEY=tu_key_de_assemblyai
DEEPSEEK_API_KEY=tu_key_de_deepseek
```

**6. Instalar FFmpeg**

- Windows: `winget install --id Gyan.FFmpeg -e` y reinicia la terminal
- macOS: `brew install ffmpeg`
- Linux: `sudo apt install ffmpeg`

## Uso

```bash
node server.js
```

Abre [http://localhost:3000](http://localhost:3000) en Chrome o Edge.

1. Haz clic en **Iniciar grabación** y permite el acceso al micrófono
2. Realiza tu reunión normalmente
3. Haz clic en **Detener**
4. Haz clic en **Transcribir** (tarda ~30s según la duración)
5. Haz clic en **Generar resumen**

## Estructura del proyecto

```
meeting-ai/
├── index.html        # Interfaz de usuario
├── server.js         # Servidor Express y endpoints de la API
├── transcribe.py     # Transcripción con identificación de speakers
├── summarize.py      # Resumen ejecutivo via DeepSeek
├── package.json      # Dependencias de Node
└── .env              # API keys (no se sube al repositorio)
```

## Notas

- La identificación de speakers funciona mejor con grabaciones de más de 2 minutos y voces claramente distintas
- El idioma de transcripción está configurado en español por defecto — cambia `language_code` en `transcribe.py` para usar otro idioma
- Los archivos de audio (`recording.webm`, `recording.wav`) son temporales y no se suben al repositorio
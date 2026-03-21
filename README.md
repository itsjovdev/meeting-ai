# Meeting AI

Transcribe y resume reuniones automáticamente. Graba el audio desde el navegador, identifica cada persona que habla y genera un resumen ejecutivo.

## Cómo funciona

1. Inicia la grabación en el navegador durante tu reunión
2. Detén cuando termines — el audio se envía al servidor local
3. Haz clic en **Transcribir** — se identifican los speakers y se transcribe el audio
4. Haz clic en **Generar resumen** — se produce un resumen ejecutivo estructurado

La transcripción usa un enfoque híbrido:
- **pyannote** (local) analiza el audio para detectar cuántas personas hablan y en qué momentos
- **AssemblyAI** (nube) transcribe el contenido del audio con precisión
- Se combinan ambos resultados para obtener una transcripción donde cada frase tiene su speaker asignado

## Requisitos

- Node.js >= 18
- Python 3.11
- FFmpeg instalado en el sistema
- Cuenta en [AssemblyAI](https://assemblyai.com) (tier gratuito: 100h/mes)
- Cuenta en [Hugging Face](https://huggingface.co) (gratuito, para el modelo de diarización)
- API key de [DeepSeek](https://platform.deepseek.com) (para el resumen)

## Arquitectura interna

```
┌──────────────────────────────────────────────────────────────────┐
│  NAVEGADOR (index.html)                                          │
│  El usuario graba audio con el micrófono del navegador.          │
│  Al detener, envía el archivo .webm al servidor.                 │
└──────────────┬───────────────────────────────────────────────────┘
               │ POST /save-audio (archivo .webm)
               ▼
┌──────────────────────────────────────────────────────────────────┐
│  SERVIDOR NODE (server.js)                                       │
│  Recibe el audio y lo guarda en disco como recording.webm.       │
│  Cuando el usuario pide transcribir, lanza transcribe.py.        │
│  Cuando pide resumir, lanza summarize.py.                        │
└──────────────┬───────────────────────────┬───────────────────────┘
               │ POST /transcribe          │ POST /summarize
               ▼                           ▼
┌──────────────────────────────┐ ┌─────────────────────────────────┐
│  transcribe.py               │ │  summarize.py                   │
│                              │ │                                 │
│  1. ffmpeg convierte .webm   │ │  Recibe la transcripción y la   │
│     a .wav (mono, 16kHz)     │ │  envía a DeepSeek para generar  │
│                              │ │  un resumen con participantes,  │
│  2. pyannote analiza el wav  │ │  temas, decisiones y tareas.    │
│     y detecta QUÉ persona    │ │                                 │
│     habla en cada momento    │ └─────────────────────────────────┘
│     (diarización local)      │
│                              │
│  3. AssemblyAI transcribe    │
│     el audio a texto con     │
│     timestamps por palabra   │
│                              │
│  4. Cruza los timestamps:    │
│     cada palabra se asigna   │
│     al speaker que pyannote  │
│     detectó en ese momento   │
│                              │
│  Salida: [1.5s] A: Hola...  │
│          [3.2s] B: Buenos... │
└──────────────────────────────┘
```

## Instalación

**1. Clonar el repositorio**

Descarga el código fuente del proyecto en tu máquina.

```bash
git clone https://github.com/itsjovdev/meeting-ai.git
cd meeting-ai
```

**2. Instalar dependencias de Node**

El servidor está hecho con Express (framework web para Node.js). Este comando descarga Express y sus dependencias en la carpeta `node_modules/`.

```bash
npm install
```

**3. Crear el entorno virtual de Python**

Los scripts de transcripción y resumen están escritos en Python. El entorno virtual (`venv`) aísla las dependencias de Python de este proyecto para no afectar otras instalaciones en tu máquina.

```bash
python3.11 -m venv venv311
```

Activarlo (necesario antes de instalar paquetes):
- Windows: `.\venv311\Scripts\activate`
- macOS/Linux: `source venv311/bin/activate`

**4. Instalar dependencias de Python**

Cada paquete cumple una función específica:

| Paquete | Para qué se usa |
|---|---|
| `assemblyai` | SDK para enviar audio a AssemblyAI y obtener la transcripción |
| `openai` | SDK compatible con la API de DeepSeek para generar el resumen |
| `python-dotenv` | Carga las API keys desde el archivo `.env` |
| `pyannote.audio` | Modelo de diarización — detecta cuántas personas hablan y cuándo |
| `soundfile` | Lee archivos de audio `.wav` como datos numéricos para pyannote |
| `torch` | PyTorch — motor de ejecución que pyannote necesita para correr sus modelos |

```bash
pip install assemblyai openai python-dotenv pyannote.audio soundfile torch
```

**5. Configurar las API keys**

El proyecto necesita tres servicios externos. Cada uno requiere una key que se guarda en un archivo `.env` (que no se sube al repositorio por seguridad).

Copia el template y completa los valores:
```bash
cp .env.template .env
```

```
ASSEMBLYAI_API_KEY=tu_key_de_assemblyai
DEEPSEEK_API_KEY=tu_key_de_deepseek
HUGGINGFACE_TOKEN=tu_token_de_huggingface
```

| Variable | Dónde obtenerla | Para qué |
|---|---|---|
| `ASSEMBLYAI_API_KEY` | [assemblyai.com](https://assemblyai.com) → Dashboard → API Keys | Transcribir el audio a texto |
| `DEEPSEEK_API_KEY` | [platform.deepseek.com](https://platform.deepseek.com) → API Keys | Generar el resumen ejecutivo |
| `HUGGINGFACE_TOKEN` | [huggingface.co/settings/tokens](https://huggingface.co/settings/tokens) | Descargar el modelo de diarización de pyannote |

Para el token de Hugging Face, además de generarlo, necesitas aceptar los términos del modelo en [pyannote/speaker-diarization-3.1](https://huggingface.co/pyannote/speaker-diarization-3.1) con la misma cuenta.

**6. Instalar FFmpeg**

FFmpeg es una herramienta de línea de comandos que convierte formatos de audio y video. El navegador graba en formato `.webm`, pero los modelos de transcripción necesitan `.wav`. FFmpeg hace esa conversión.

- Windows: `winget install --id Gyan.FFmpeg -e` y reinicia la terminal
- macOS: `brew install ffmpeg`
- Linux: `sudo apt install ffmpeg`

## Uso

```bash
npm start
```

Abre [http://localhost:3000](http://localhost:3000) en Chrome o Edge.

1. Haz clic en **Iniciar grabación** y permite el acceso al micrófono
2. Realiza tu reunión normalmente
3. Haz clic en **Detener**
4. Haz clic en **Transcribir** — verás los logs de progreso en la terminal
5. Haz clic en **Generar resumen**

## Estructura del proyecto

```
meeting-ai/
├── index.html          # Interfaz de usuario (grabación, visualización)
├── server.js           # Servidor Express — endpoints de audio, transcripción y resumen
├── transcribe.py       # Diarización (pyannote) + transcripción (AssemblyAI)
├── summarize.py        # Resumen ejecutivo vía DeepSeek
├── package.json        # Dependencias de Node
├── .env.template       # Template de variables de entorno
└── .env                # API keys (no se sube al repositorio)
```

## Notas

- La detección de speakers funciona mejor con grabaciones de más de 30 segundos y con pausas claras entre turnos de habla
- El idioma está configurado en español — se puede cambiar `language_code` en `transcribe.py`
- Los archivos de audio (`recording.webm`, `recording.wav`) son temporales y están en el `.gitignore`
- La primera ejecución tarda más porque descarga los modelos de pyannote (~1.5 GB)

![alt text](image.png)

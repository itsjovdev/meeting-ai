/*
 * server.js — Servidor principal de Meeting AI
 *
 * Levanta un servidor Express que expone tres endpoints:
 *   POST /save-audio    → recibe el audio grabado desde el navegador y lo guarda como .webm
 *   POST /transcribe    → lanza transcribe.py para obtener la transcripción con speakers
 *   POST /summarize     → lanza summarize.py para generar el resumen ejecutivo
 *
 * El frontend se sirve como contenido estático desde la raíz del proyecto.
 */

const express = require('express');
const http = require('http');
const fs = require('fs');

const app = express();
const server = http.createServer(app);

// Servir archivos estáticos (index.html, etc.) y parsear JSON en los requests
app.use(express.static('.'));
app.use(express.json());

// Ruta al intérprete de Python dentro del virtualenv
const PYTHON = process.platform === 'win32'
  ? '.\\venv311\\Scripts\\python.exe'
  : './venv311/bin/python';

/*
 * Guardar audio — recibe el ArrayBuffer del navegador y lo escribe a disco.
 * Se lee manualmente con req.on('data') porque Express 5 no aplica
 * express.raw() de forma global sin conflictos con los otros endpoints.
 */
app.post('/save-audio', (req, res) => {
  const chunks = [];
  req.on('data', chunk => chunks.push(chunk));
  req.on('end', () => {
    const buffer = Buffer.concat(chunks);
    fs.writeFileSync('recording.webm', buffer);
    const sizeMB = (buffer.length / 1024 / 1024).toFixed(2);
    console.log(`Audio guardado: ${sizeMB} MB`);
    res.json({ ok: true });
  });
});

/*
 * Transcribir — ejecuta transcribe.py como proceso hijo.
 * stdout contiene la transcripción formateada, stderr se redirige
 * a la consola del servidor para ver los logs de progreso.
 */
app.post('/transcribe', (req, res) => {
  const { spawn } = require('child_process');
  const py = spawn(PYTHON, ['transcribe.py'], {
    env: { ...process.env, PYTHONIOENCODING: 'utf-8' }
  });
  let output = '';
  py.stdout.on('data', d => output += d.toString());
  py.stderr.on('data', d => process.stdout.write(d));
  py.on('close', () => res.json({ text: output }));
});

/*
 * Resumir — ejecuta summarize.py pasándole la transcripción por stdin.
 * El script la envía a DeepSeek y devuelve el resumen estructurado.
 */
app.post('/summarize', (req, res) => {
  const { spawn } = require('child_process');
  const py = spawn(PYTHON, ['summarize.py'], {
    env: { ...process.env, PYTHONIOENCODING: 'utf-8' }
  });
  let output = '';
  let error = '';
  py.stdin.write(req.body.text || '');
  py.stdin.end();
  py.stdout.on('data', d => output += d.toString());
  py.stderr.on('data', d => error += d.toString());
  py.on('close', () => {
    if (error) console.error(error);
    res.json({ summary: output });
  });
});

server.listen(3000, () => console.log('Server running at http://localhost:3000'));

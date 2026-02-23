/**
 * @file server.js
 * @description Servidor Express para Meeting AI.
 * Gestiona el almacenamiento de audio, la transcripción mediante AssemblyAI
 * y el resumen ejecutivo mediante DeepSeek.
 * @version 1.0.0
 */

const express = require('express');
const http = require('http');
const fs = require('fs');

const app = express();
const server = http.createServer(app);

app.use(express.static('.'));
app.use(express.json());
app.use(express.raw({ type: '*/*', limit: '500mb' }));

const PYTHON = process.platform === 'win32'
  ? '.\\venv311\\Scripts\\python.exe'
  : './venv311/bin/python';

app.post('/save-audio', (req, res) => {
  const chunks = [];
  req.on('data', chunk => chunks.push(chunk));
  req.on('end', () => {
    fs.writeFileSync('recording.webm', Buffer.concat(chunks));
    res.json({ ok: true });
  });
});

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
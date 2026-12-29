#!/usr/bin/env node
/**
 * Exporta o arquivo de câmera compartilhado (camera.json) direto do animatic Three.js
 * para que o Blender/Cycles leia exatamente os mesmos números quadro a quadro.
 *
 * Uso:
 *   node scripts/export-camera.mjs --scene src/animatic-criatura-30s.html --out scenes/cena_criatura_30s/camera.json --duration 30 --fps 24
 */
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import puppeteer from 'puppeteer-core';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PROJECT_ROOT = path.resolve(__dirname, '..');
const THREE_DIR = path.join(PROJECT_ROOT, 'node_modules', 'three');

function parseArgs(argv) {
  const opts = {
    scene: 'src/animatic-criatura-30s.html',
    out: 'scenes/cena_criatura_30s/camera.json',
    duration: 30,
    fps: 24,
  };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (!a.startsWith('--')) continue;
    const k = a.slice(2);
    const v = argv[++i];
    if (['duration', 'fps'].includes(k)) opts[k] = Number(v);
    else if (k in opts) opts[k] = v;
  }
  return opts;
}

function findChrome() {
  const list = [
    process.env.CHROME_PATH,
    'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
    '/usr/bin/google-chrome',
    '/usr/bin/chromium',
    '/usr/bin/chromium-browser',
  ].filter(Boolean);
  for (const c of list) if (fs.existsSync(c)) return c;
  throw new Error('Chrome/Chromium não encontrado.');
}

function startServer() {
  return new Promise((resolve) => {
    const server = http.createServer((req, res) => {
      const u = decodeURIComponent((req.url || '/').split('?')[0]);
      if (u === '/favicon.ico') { res.writeHead(204); return res.end(); }
      const file = u.startsWith('/three/')
        ? path.join(THREE_DIR, u.slice('/three/'.length))
        : path.join(PROJECT_ROOT, '.' + u);
      fs.readFile(file, (err, data) => {
        if (err) { res.writeHead(404); return res.end(); }
        const ext = path.extname(file);
        const ct = ext === '.html' ? 'text/html' : ext === '.js' || ext === '.mjs' ? 'text/javascript' : 'application/octet-stream';
        res.writeHead(200, { 'Content-Type': ct });
        res.end(data);
      });
    }).listen(0, '127.0.0.1', () => resolve({ server, port: server.address().port }));
  });
}

async function main() {
  const opts = parseArgs(process.argv.slice(2));
  const totalFrames = Math.round(opts.duration * opts.fps);
  const { server, port } = await startServer();
  const browser = await puppeteer.launch({
    executablePath: findChrome(),
    headless: true,
    args: ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
  });

  try {
    const page = await browser.newPage();
    await page.setViewport({ width: 1280, height: 720 });
    await page.goto(`http://127.0.0.1:${port}/${opts.scene}?render=1&duration=${opts.duration}`, { waitUntil: 'networkidle0' });
    await page.waitForFunction('window.READY === true && typeof window.getCameraState === "function"');

    const frames = await page.evaluate(({ total, fps }) => {
      const out = [];
      for (let f = 0; f < total; f++) {
        out.push({ frame: f + 1, ...window.getCameraState(f / fps) });
      }
      return out;
    }, { total: totalFrames, fps: opts.fps });

    const payload = {
      schema: 'shared-camera-v1',
      source_animatic: opts.scene,
      duration_s: opts.duration,
      fps: opts.fps,
      total_frames: totalFrames,
      sensor_width_mm: 36.0,
      coordinate_conversion: 'blender[x,y,z] = three[x, -z, y]',
      frames,
    };

    const outAbs = path.resolve(PROJECT_ROOT, opts.out);
    fs.mkdirSync(path.dirname(outAbs), { recursive: true });
    fs.writeFileSync(outAbs, JSON.stringify(payload, null, 2), 'utf8');
    console.log(`✓ Exportado camera.json: ${outAbs} (${totalFrames} frames @ ${opts.fps} fps)`);
  } finally {
    await browser.close();
    server.close();
  }
}

main().catch((e) => { console.error(e); process.exit(1); });

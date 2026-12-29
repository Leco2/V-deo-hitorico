import crypto from 'node:crypto';
import fs from 'node:fs';
import http from 'node:http';
import os from 'node:os';
import path from 'node:path';
import { execFileSync, spawn } from 'node:child_process';
import { once } from 'node:events';
import { fileURLToPath } from 'node:url';
import puppeteer from 'puppeteer-core';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PROJECT_ROOT = path.resolve(__dirname, '..');
const THREE_DIR = path.join(PROJECT_ROOT, 'node_modules', 'three');

const MIME_TYPES = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.svg': 'image/svg+xml',
  '.woff2': 'font/woff2',
  '.woff': 'font/woff',
  '.ttf': 'font/ttf',
  '.glb': 'model/gltf-binary',
  '.gltf': 'model/gltf+json',
  '.hdr': 'application/octet-stream',
};

function parseArgs(argv) {
  const opts = {
    scene: 'src/test-5s.html',
    out: 'output/teste-5s.mp4',
    duration: 5,
    fps: 30,
    width: 1280,
    height: 720,
    crf: 18,
    preset: 'medium',
    mode: 'auto', // auto | gpu | cpu
    audio: null,
    startFrame: null,
    endFrame: null,
    start: null,
    end: null,
    frames: null, // optional comma-separated timestamps in seconds to save PNG stills to --out dir
    chunkIndex: null,
    writeMeta: false,
  };

  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i];
    if (!arg.startsWith('--')) continue;
    const key = arg.slice(2);
    if (key === 'gpu') { opts.mode = 'gpu'; continue; }
    if (key === 'cpu') { opts.mode = 'cpu'; continue; }
    if (key === 'write-meta') { opts.writeMeta = true; continue; }
    const val = argv[i + 1];
    if (val === undefined) continue;
    i++;
    if (key === 'start-frame') opts.startFrame = Number(val);
    else if (key === 'end-frame') opts.endFrame = Number(val);
    else if (key === 'chunk-index') opts.chunkIndex = Number(val);
    else if (['duration', 'fps', 'width', 'height', 'crf', 'start', 'end'].includes(key)) {
      opts[key] = Number(val);
    } else if (key in opts) {
      opts[key] = val;
    }
  }
  return opts;
}

function findBrowserExecutable() {
  const candidates = [
    process.env.CHROME_PATH,
    process.env.CHROME,
    process.env.PUPPETEER_EXECUTABLE_PATH,
    // Windows
    'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
    'C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe',
    // Linux (GitHub Actions / Docker / Cloud VMs)
    '/usr/bin/google-chrome',
    '/usr/bin/google-chrome-stable',
    '/usr/bin/chromium',
    '/usr/bin/chromium-browser',
    // macOS
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  ].filter(Boolean);

  for (const candidate of candidates) {
    if (fs.existsSync(candidate)) return candidate;
  }
  throw new Error(
    'Nenhum navegador Chromium encontrado. Instale o Google Chrome/Chromium ou defina CHROME_PATH.'
  );
}

function startStaticServer() {
  return new Promise((resolve, reject) => {
    const server = http.createServer((req, res) => {
      const urlPath = decodeURIComponent((req.url || '/').split('?')[0]);
      if (urlPath === '/favicon.ico') {
        res.writeHead(204);
        return res.end();
      }
      let filePath;
      if (urlPath.startsWith('/three/')) {
        filePath = path.resolve(THREE_DIR, urlPath.slice('/three/'.length));
        if (!filePath.startsWith(THREE_DIR)) {
          res.writeHead(403);
          return res.end('Forbidden');
        }
      } else {
        filePath = path.resolve(PROJECT_ROOT, '.' + urlPath);
        if (!filePath.startsWith(PROJECT_ROOT)) {
          res.writeHead(403);
          return res.end('Forbidden');
        }
      }

      fs.readFile(filePath, (err, data) => {
        if (err) {
          res.writeHead(404);
          return res.end('Not found');
        }
        const ext = path.extname(filePath).toLowerCase();
        res.writeHead(200, {
          'Content-Type': MIME_TYPES[ext] || 'application/octet-stream',
          'Cache-Control': 'no-store',
        });
        res.end(data);
      });
    });

    server.on('error', reject);
    server.listen(0, '127.0.0.1', () => {
      const address = server.address();
      resolve({ server, port: address.port });
    });
  });
}

async function launchBrowser(executablePath, useCpuSwiftShader) {
  const args = [
    '--no-sandbox',
    '--disable-setuid-sandbox',
    '--disable-dev-shm-usage',
    '--ignore-gpu-blocklist',
    '--enable-webgl',
    '--force-color-profile=srgb',
    '--hide-scrollbars',
  ];

  if (useCpuSwiftShader) {
    args.push('--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader');
  } else if (process.platform === 'win32') {
    args.push('--use-gl=angle', '--use-angle=d3d11');
  }

  return puppeteer.launch({
    executablePath,
    headless: true,
    args,
  });
}

async function openAndCheckScene(browser, url, width, height) {
  const page = await browser.newPage();
  const errors = [];

  page.on('pageerror', (err) => {
    errors.push(`PageError: ${err.message}`);
    console.error('[pageerror]', err.message);
  });
  page.on('console', (msg) => {
    if (msg.type() === 'error') {
      errors.push(`ConsoleError: ${msg.text()}`);
      console.error('[console.error]', msg.text());
    }
  });

  await page.setViewport({ width, height, deviceScaleFactor: 1 });
  await page.goto(url, { waitUntil: 'networkidle0', timeout: 60000 });
  await page.waitForFunction('window.READY === true', { timeout: 60000 });

  const info = await page.evaluate(() => {
    const canvas = document.querySelector('canvas');
    if (!canvas) return { ok: false, renderer: 'none' };
    const gl = canvas.getContext('webgl2') || canvas.getContext('webgl');
    if (!gl) return { ok: false, renderer: 'no-webgl' };
    const ext = gl.getExtension('WEBGL_debug_renderer_info');
    const renderer = ext
      ? gl.getParameter(ext.UNMASKED_RENDERER_WEBGL)
      : gl.getParameter(gl.RENDERER);
    return {
      ok: typeof window.renderFrame === 'function',
      renderer: String(renderer || 'unknown'),
    };
  });

  return { page, info, errors };
}

function probeFrameCount(videoPath) {
  const out = execFileSync(
    'ffprobe',
    [
      '-v', 'error',
      '-select_streams', 'v:0',
      '-count_frames',
      '-show_entries', 'stream=nb_read_frames,width,height',
      '-show_entries', 'format=duration',
      '-of', 'json',
      videoPath,
    ],
    { encoding: 'utf8' }
  );
  const parsed = JSON.parse(out);
  const stream = parsed.streams?.[0] || {};
  return {
    frames: Number(stream.nb_read_frames || 0),
    width: Number(stream.width || 0),
    height: Number(stream.height || 0),
    duration: Number(parsed.format?.duration || 0),
  };
}

async function main() {
  const opts = parseArgs(process.argv.slice(2));
  const fullTotalFrames = Math.round(opts.duration * opts.fps);
  const startFrame =
    opts.startFrame !== null
      ? opts.startFrame
      : opts.start !== null
      ? Math.round(opts.start * opts.fps)
      : 0;
  const endFrame =
    opts.endFrame !== null
      ? opts.endFrame
      : opts.end !== null
      ? Math.round(opts.end * opts.fps)
      : fullTotalFrames;

  if (!opts.frames && (endFrame <= startFrame || startFrame < 0 || endFrame > fullTotalFrames)) {
    throw new Error(
      `Intervalo de frames inválido: [${startFrame}, ${endFrame}) para total=${fullTotalFrames}`
    );
  }

  const chunkFrames = endFrame - startFrame;
  const outPath = path.resolve(PROJECT_ROOT, opts.out);
  const sceneRel = opts.scene.replace(/\\/g, '/').replace(/^\/+/, '');

  if (!fs.existsSync(path.resolve(PROJECT_ROOT, sceneRel))) {
    throw new Error(`Cena não encontrada: ${sceneRel}`);
  }

  const browserPath = findBrowserExecutable();
  const { server, port } = await startStaticServer();

  const url = `http://127.0.0.1:${port}/${sceneRel}?render=1&duration=${opts.duration}&fps=${opts.fps}`;
  let browser = null;
  let page = null;
  let glRenderer = 'unknown';

  console.log(`Navegador: ${browserPath}`);
  console.log(`Cena: ${sceneRel} -> ${outPath}`);
  if (opts.frames) {
    console.log(`Modo stills: ${opts.frames} (${opts.width}x${opts.height})`);
  } else {
    console.log(
      `Configuração: ${opts.width}x${opts.height} @ ${opts.fps} fps | frames [${startFrame}..${endFrame - 1}] (${chunkFrames}/${fullTotalFrames})`
    );
  }

  try {
    const tryOrder = opts.mode === 'cpu' ? [true] : opts.mode === 'gpu' ? [false] : [false, true];
    let lastErr = null;

    for (const useCpu of tryOrder) {
      try {
        browser = await launchBrowser(browserPath, useCpu);
        const opened = await openAndCheckScene(browser, url, opts.width, opts.height);
        if (!opened.info.ok) {
          throw new Error(`WebGL ou window.renderFrame indisponível (renderer=${opened.info.renderer})`);
        }
        page = opened.page;
        glRenderer = opened.info.renderer;
        console.log(`WebGL ativo (${useCpu ? 'CPU SwiftShader' : 'GPU ANGLE'}): ${glRenderer}`);
        break;
      } catch (err) {
        lastErr = err;
        if (browser) await browser.close().catch(() => {});
        browser = null;
        if (tryOrder.length > 1 && !useCpu) {
          console.warn(`Aviso: modo GPU falhou (${err.message}). Tentando fallback CPU (SwiftShader)...`);
        }
      }
    }

    if (!browser || !page) {
      throw lastErr || new Error('Falha ao inicializar navegador com WebGL.');
    }

    // Modo stills (--frames 2,7,14,20,25,29)
    if (opts.frames) {
      fs.mkdirSync(outPath, { recursive: true });
      const times = opts.frames.split(',').map((s) => Number(s.trim())).filter((n) => !Number.isNaN(n));
      for (const t of times) {
        const frameIdx = Math.min(fullTotalFrames - 1, Math.max(0, Math.round(t * opts.fps)));
        await page.evaluate(
          ({ time, idx, total }) => window.renderFrame(time, idx, total),
          { time: t, idx: frameIdx, total: fullTotalFrames }
        );
        const stillPath = path.join(outPath, `frame_t${String(t).replace('.', '_')}s.png`);
        await page.screenshot({ path: stillPath, type: 'png' });
        console.log(`Saved still: ${stillPath}`);
      }
      return;
    }

    fs.mkdirSync(path.dirname(outPath), { recursive: true });
    const tmpOutPath = `${outPath}.part.mp4`;

    const ffmpegArgs = [
      '-y',
      '-loglevel', 'error',
      '-f', 'image2pipe',
      '-vcodec', 'png',
      '-framerate', String(opts.fps),
      '-i', '-',
    ];

    if (opts.audio) {
      const audioPath = path.resolve(PROJECT_ROOT, opts.audio);
      const startSec = startFrame / opts.fps;
      ffmpegArgs.push(
        '-ss', startSec.toFixed(6),
        '-i', audioPath,
        '-map', '0:v:0',
        '-map', '1:a:0',
        '-c:a', 'aac',
        '-b:a', '192k',
        '-shortest'
      );
    }

    ffmpegArgs.push(
      '-c:v', 'libx264',
      '-pix_fmt', 'yuv420p',
      '-crf', String(opts.crf),
      '-preset', opts.preset,
      '-g', String(opts.fps),
      '-video_track_timescale', String(opts.fps * 1000),
      '-movflags', '+faststart',
      tmpOutPath
    );

    const ffmpeg = spawn('ffmpeg', ffmpegArgs, { stdio: ['pipe', 'inherit', 'pipe'] });
    let ffmpegStderr = '';
    ffmpeg.stderr.on('data', (chunk) => {
      ffmpegStderr += chunk.toString();
    });

    const ffmpegExit = new Promise((resolve, reject) => {
      ffmpeg.on('error', reject);
      ffmpeg.on('close', (code) => {
        if (code === 0) resolve();
        else reject(new Error(`FFmpeg saiu com código ${code}: ${ffmpegStderr.trim()}`));
      });
    });

    const startTime = Date.now();
    for (let i = 0; i < chunkFrames; i++) {
      const frame = startFrame + i;
      const t = frame / opts.fps;
      await page.evaluate(
        ({ time, idx, total }) => window.renderFrame(time, idx, total),
        { time: t, idx: frame, total: fullTotalFrames }
      );

      const pngBuffer = await page.screenshot({ type: 'png' });
      if (!ffmpeg.stdin.write(pngBuffer)) {
        await once(ffmpeg.stdin, 'drain');
      }

      if ((i + 1) % 15 === 0 || i + 1 === chunkFrames) {
        const elapsed = (Date.now() - startTime) / 1000;
        const speed = (i + 1) / Math.max(elapsed, 0.001);
        process.stdout.write(
          `\rRenderizando: ${i + 1}/${chunkFrames} frames (${speed.toFixed(1)} fps, ${elapsed.toFixed(1)}s)`
        );
      }
    }
    process.stdout.write('\n');

    ffmpeg.stdin.end();
    await ffmpegExit;

    // Validação atômica antes de promover .part.mp4 -> .mp4 final
    const probe = probeFrameCount(tmpOutPath);
    if (probe.frames !== chunkFrames) {
      fs.rmSync(tmpOutPath, { force: true });
      throw new Error(
        `Validação falhou: esperados ${chunkFrames} frames, mas FFprobe contou ${probe.frames}.`
      );
    }
    fs.renameSync(tmpOutPath, outPath);

    const totalSec = Number(((Date.now() - startTime) / 1000).toFixed(2));
    const sizeBytes = fs.statSync(outPath).size;
    const sizeKB = (sizeBytes / 1024).toFixed(1);

    if (opts.writeMeta) {
      const sha256 = crypto.createHash('sha256').update(fs.readFileSync(outPath)).digest('hex');
      const meta = {
        chunkIndex: opts.chunkIndex,
        scene: sceneRel,
        startFrame,
        endFrame,
        expectedFrames: chunkFrames,
        verifiedFrames: probe.frames,
        width: probe.width,
        height: probe.height,
        fps: opts.fps,
        duration: probe.duration,
        sizeBytes,
        sha256,
        renderSeconds: totalSec,
        renderer: glRenderer,
        machine: os.hostname(),
        completedAt: new Date().toISOString(),
      };
      fs.writeFileSync(`${outPath}.meta.json`, JSON.stringify(meta, null, 2), 'utf8');
    }

    console.log(`Concluído em ${totalSec}s! Arquivo: ${outPath} (${sizeKB} KB, ${probe.frames} frames verificados)`);
  } finally {
    if (browser) await browser.close().catch(() => {});
    server.close();
  }
}

main().catch((err) => {
  console.error('\nErro na renderização:', err);
  process.exit(1);
});

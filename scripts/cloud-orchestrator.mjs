#!/usr/bin/env node
/**
 * Orquestrador distribuído de renderização por partes (Local multi-worker ou SSH multi-máquina).
 * - Divide a cena em N partes determinísticas;
 * - Mantém checkpoint em <workDir>/state.json;
 * - Pula partes já concluídas e válidas no ffprobe;
 * - Se uma parte falhar, refaz SOMENTE aquela parte (até --max-retries);
 * - Junta tudo no MP4 final sem perda ao concluir todas as partes.
 *
 * Exemplo local:
 *   node scripts/cloud-orchestrator.mjs --scene src/test-5s.html --out output/teste-cloud.mp4 --duration 5 --fps 30 --chunks 5 --concurrency 2
 * Exemplo multi-máquina via SSH:
 *   node scripts/cloud-orchestrator.mjs --scene src/cena.html --out output/final.mp4 --duration 30 --chunks 6 --hosts user@vm1,user@vm2,user@vm3 --remote-dir /srv/threejs-mp4
 */
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { buildPlan } from './plan-chunks.mjs';
import { mergeChunks, probeFrames } from './merge-chunks.mjs';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PROJECT_ROOT = path.resolve(__dirname, '..');

function parseArgs(argv) {
  const opts = {
    scene: 'src/test-5s.html',
    out: 'output/cloud-final.mp4',
    workDir: null,
    duration: 5,
    fps: 30,
    width: 1280,
    height: 720,
    chunks: 4,
    chunkSeconds: null,
    concurrency: 2,
    maxRetries: 3,
    crf: 18,
    preset: 'medium',
    mode: 'auto',
    audio: null,
    hosts: null, // lista separada por vírgula de máquinas SSH: user@host1,user@host2
    remoteDir: '~/threejs-mp4-studio',
    retryFailedOnly: false,
    simulateFailChunk: null, // para testes: força falha na tentativa 1 deste índice
  };

  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (!a.startsWith('--')) continue;
    const k = a.slice(2);
    if (k === 'retry-failed') { opts.retryFailedOnly = true; continue; }
    if (k === 'gpu') { opts.mode = 'gpu'; continue; }
    if (k === 'cpu') { opts.mode = 'cpu'; continue; }
    const v = argv[++i];
    if (k === 'work-dir') opts.workDir = v;
    else if (k === 'chunk-seconds') opts.chunkSeconds = Number(v);
    else if (k === 'max-retries') opts.maxRetries = Number(v);
    else if (k === 'remote-dir') opts.remoteDir = v;
    else if (k === 'simulate-fail-chunk') opts.simulateFailChunk = Number(v);
    else if (['duration', 'fps', 'width', 'height', 'chunks', 'concurrency', 'crf'].includes(k)) {
      opts[k] = Number(v);
    } else if (k in opts) {
      opts[k] = v;
    }
  }
  return opts;
}

function runProcess(cmd, args, cwd) {
  return new Promise((resolve, reject) => {
    const child = spawn(cmd, args, { cwd, stdio: ['ignore', 'pipe', 'pipe'] });
    let stdout = '';
    let stderr = '';
    child.stdout.on('data', (d) => { stdout += d.toString(); });
    child.stderr.on('data', (d) => { stderr += d.toString(); });
    child.on('error', reject);
    child.on('close', (code) => {
      if (code === 0) resolve({ stdout, stderr });
      else reject(new Error(`${cmd} exited ${code}: ${(stderr || stdout).trim().slice(-400)}`));
    });
  });
}

function isChunkValidOnDisk(chunkFile, expectedFrames) {
  if (!fs.existsSync(chunkFile)) return false;
  try {
    const info = probeFrames(chunkFile);
    return info.frames === expectedFrames;
  } catch {
    return false;
  }
}

async function renderOneChunkOnWorker(chunk, opts, chunksDir, host, attempt) {
  const localChunkPath = path.join(chunksDir, chunk.fileName);

  // Simulação controlada de falha para validação do mecanismo de retry isolado
  if (opts.simulateFailChunk === chunk.index && attempt === 1) {
    throw new Error(`Falha simulada na máquina worker (tentativa 1 do ${chunk.id})`);
  }

  const renderArgs = [
    'scripts/render.mjs',
    '--scene', opts.scene,
    '--duration', String(opts.duration),
    '--fps', String(opts.fps),
    '--width', String(opts.width),
    '--height', String(opts.height),
    '--crf', String(opts.crf),
    '--preset', opts.preset,
    '--start-frame', String(chunk.startFrame),
    '--end-frame', String(chunk.endFrame),
    '--chunk-index', String(chunk.index),
    '--write-meta',
  ];
  if (opts.mode === 'gpu') renderArgs.push('--gpu');
  if (opts.mode === 'cpu') renderArgs.push('--cpu');

  if (!host) {
    // Worker local (processo isolado)
    renderArgs.push('--out', localChunkPath);
    await runProcess(process.execPath, renderArgs, PROJECT_ROOT);
    return os.hostname();
  }

  // Worker remoto via SSH + SCP
  const remoteOut = `${opts.remoteDir}/tmp_chunks/${chunk.fileName}`;
  const remoteCmd = `cd ${opts.remoteDir} && mkdir -p tmp_chunks && node ${renderArgs.join(' ')} --out ${remoteOut}`;
  await runProcess('ssh', ['-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=accept-new', host, remoteCmd], PROJECT_ROOT);
  await runProcess('scp', [`${host}:${remoteOut}`, localChunkPath], PROJECT_ROOT);
  await runProcess('scp', [`${host}:${remoteOut}.meta.json`, `${localChunkPath}.meta.json`], PROJECT_ROOT).catch(() => {});
  return host;
}

async function main() {
  const opts = parseArgs(process.argv.slice(2));
  const outAbs = path.resolve(PROJECT_ROOT, opts.out);
  const jobName = path.basename(outAbs, path.extname(outAbs));
  const workDir = opts.workDir
    ? path.resolve(PROJECT_ROOT, opts.workDir)
    : path.join(path.dirname(outAbs), `.job_${jobName}`);
  const chunksDir = path.join(workDir, 'chunks');
  const statePath = path.join(workDir, 'state.json');

  fs.mkdirSync(chunksDir, { recursive: true });

  let state;
  if (fs.existsSync(statePath)) {
    state = JSON.parse(fs.readFileSync(statePath, 'utf8'));
    console.log(`Retomando job existente: ${statePath}`);
  } else {
    const plan = buildPlan(opts);
    state = {
      jobName,
      createdAt: new Date().toISOString(),
      plan,
      chunks: plan.chunks.map((c) => ({
        ...c,
        status: 'pending',
        attempts: 0,
        machine: null,
        lastError: null,
        completedAt: null,
      })),
    };
  }

  const saveState = () => {
    fs.writeFileSync(statePath, JSON.stringify(state, null, 2), 'utf8');
  };

  // Reconcilia estado com arquivos já válidos em disco (nunca refaz parte já pronta!)
  let skippedCount = 0;
  for (const ch of state.chunks) {
    const file = path.join(chunksDir, ch.fileName);
    if (isChunkValidOnDisk(file, ch.frameCount)) {
      if (ch.status !== 'done') {
        ch.status = 'done';
        ch.lastError = null;
      }
      skippedCount++;
    } else if (ch.status === 'done') {
      ch.status = 'pending';
    }
  }
  saveState();

  const hosts = opts.hosts
    ? opts.hosts.split(',').map((h) => h.trim()).filter(Boolean)
    : [];
  const concurrency = hosts.length > 0 ? hosts.length : Math.max(1, opts.concurrency);

  const pending = state.chunks.filter((c) =>
    opts.retryFailedOnly ? c.status === 'failed' : c.status !== 'done'
  );

  console.log(
    `Job "${jobName}": ${state.chunks.length} partes | já prontas/puladas: ${skippedCount} | a renderizar: ${pending.length} | workers: ${concurrency}${hosts.length ? ` (SSH: ${hosts.join(', ')})` : ' (local)'}`
  );

  const queue = [...pending];
  const runWorkerSlot = async (slotIdx) => {
    const assignedHost = hosts.length > 0 ? hosts[slotIdx % hosts.length] : null;
    const workerTag = assignedHost || `local-worker-${slotIdx + 1}`;

    while (queue.length > 0) {
      const ch = queue.shift();
      let succeeded = false;

      for (let attempt = 1; attempt <= opts.maxRetries; attempt++) {
        ch.status = 'running';
        ch.attempts += 1;
        saveState();
        console.log(
          `[${workerTag}] Iniciando ${ch.id} (frames ${ch.startFrame}..${ch.endFrame - 1}, tentativa ${attempt}/${opts.maxRetries})...`
        );
        try {
          const machine = await renderOneChunkOnWorker(ch, opts, chunksDir, assignedHost, attempt);
          const chunkFile = path.join(chunksDir, ch.fileName);
          if (!isChunkValidOnDisk(chunkFile, ch.frameCount)) {
            throw new Error(`Chunk ${ch.id} não passou na checagem de frames do FFprobe.`);
          }
          ch.status = 'done';
          ch.machine = machine;
          ch.lastError = null;
          ch.completedAt = new Date().toISOString();
          saveState();
          console.log(`[${workerTag}] ✓ ${ch.id} concluído (${ch.frameCount} frames verificados).`);
          succeeded = true;
          break;
        } catch (err) {
          ch.status = 'failed';
          ch.lastError = err.message;
          saveState();
          console.warn(
            `[${workerTag}] ✗ Falha em ${ch.id} (tentativa ${attempt}/${opts.maxRetries}): ${err.message}`
          );
          if (attempt < opts.maxRetries) {
            console.log(`[${workerTag}] ↻ Refazendo SOMENTE ${ch.id} (as demais partes ficam intactas)...`);
            await new Promise((r) => setTimeout(r, 1500 * attempt));
          }
        }
      }

      if (!succeeded) {
        console.error(`[${workerTag}] ✗ ${ch.id} excedeu ${opts.maxRetries} tentativas. As outras partes continuam.`);
      }
    }
  };

  await Promise.all(Array.from({ length: Math.min(concurrency, Math.max(1, pending.length)) }, (_, i) => runWorkerSlot(i)));

  const failed = state.chunks.filter((c) => c.status !== 'done');
  if (failed.length > 0) {
    console.error(
      `\nRender incompleto: ${failed.length} parte(s) falharam (${failed.map((f) => f.id).join(', ')}).`
    );
    console.error(
      `Execute novamente com --retry-failed para refazer SOMENTE as partes com erro (as ${state.chunks.length - failed.length} partes prontas serão reaproveitadas).`
    );
    process.exit(1);
  }

  console.log('\nTodas as partes concluídas! Iniciando junção final (FFmpeg concat sem perda)...');
  mergeChunks({
    chunksDir,
    out: outAbs,
    expectedFrames: state.plan.totalFrames,
    audio: opts.audio,
  });
}

main().catch((err) => {
  console.error('\nErro no orquestrador:', err);
  process.exit(1);
});

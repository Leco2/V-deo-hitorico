#!/usr/bin/env node
/**
 * Divide uma cena em partes exatas (frames sem sobreposição) para render distribuído.
 * Uso:
 *   node scripts/plan-chunks.mjs --scene src/cena.html --duration 30 --fps 30 --chunks 6
 *   node scripts/plan-chunks.mjs --scene src/cena.html --duration 30 --fps 30 --chunk-seconds 5 --github-output
 */
import fs from 'node:fs';

function parseArgs(argv) {
  const opts = {
    scene: 'src/test-5s.html',
    duration: 5,
    fps: 30,
    width: 1280,
    height: 720,
    chunks: null,
    chunkSeconds: null,
    crf: 18,
    preset: 'medium',
    githubOutput: false,
    out: null,
  };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (!a.startsWith('--')) continue;
    const k = a.slice(2);
    if (k === 'github-output') { opts.githubOutput = true; continue; }
    const v = argv[++i];
    if (k === 'chunk-seconds') opts.chunkSeconds = Number(v);
    else if (['duration', 'fps', 'width', 'height', 'chunks', 'crf'].includes(k)) opts[k] = Number(v);
    else if (k in opts) opts[k] = v;
  }
  return opts;
}

export function buildPlan(opts) {
  const totalFrames = Math.round(opts.duration * opts.fps);
  const numChunks = opts.chunks
    ? Math.max(1, Math.min(totalFrames, Math.round(opts.chunks)))
    : opts.chunkSeconds
    ? Math.max(1, Math.ceil(opts.duration / opts.chunkSeconds))
    : Math.max(1, Math.ceil(opts.duration / 5));

  const base = Math.floor(totalFrames / numChunks);
  const rem = totalFrames % numChunks;

  const chunks = [];
  let cursor = 0;
  for (let i = 0; i < numChunks; i++) {
    const count = base + (i < rem ? 1 : 0);
    const startFrame = cursor;
    const endFrame = cursor + count;
    cursor = endFrame;
    const id = `chunk_${String(i).padStart(3, '0')}`;
    chunks.push({
      index: i,
      id,
      fileName: `${id}.mp4`,
      startFrame,
      endFrame,
      frameCount: count,
      startSec: Number((startFrame / opts.fps).toFixed(4)),
      endSec: Number((endFrame / opts.fps).toFixed(4)),
    });
  }

  return {
    scene: opts.scene,
    duration: opts.duration,
    fps: opts.fps,
    width: opts.width,
    height: opts.height,
    crf: opts.crf,
    preset: opts.preset,
    totalFrames,
    chunkCount: chunks.length,
    chunks,
  };
}

if (import.meta.url === `file://${process.argv[1].replace(/\\/g, '/')}` || process.argv[1]?.endsWith('plan-chunks.mjs')) {
  const opts = parseArgs(process.argv.slice(2));
  const plan = buildPlan(opts);
  if (opts.out) {
    fs.writeFileSync(opts.out, JSON.stringify(plan, null, 2), 'utf8');
  }
  if (opts.githubOutput && process.env.GITHUB_OUTPUT) {
    const matrixJson = JSON.stringify(plan.chunks);
    fs.appendFileSync(process.env.GITHUB_OUTPUT, `matrix=${matrixJson}\n`);
    fs.appendFileSync(process.env.GITHUB_OUTPUT, `total_frames=${plan.totalFrames}\n`);
    fs.appendFileSync(process.env.GITHUB_OUTPUT, `chunk_count=${plan.chunkCount}\n`);
  }
  console.log(JSON.stringify(plan, null, 2));
}

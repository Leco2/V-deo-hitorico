#!/usr/bin/env node
/**
 * Valida todos os chunks via ffprobe e junta em um MP4 final sem perda (stream copy).
 * Uso:
 *   node scripts/merge-chunks.mjs --chunks-dir output/job/chunks --out output/final.mp4 --expected-frames 900 [--audio trilha.wav]
 */
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';

function parseArgs(argv) {
  const opts = {
    chunksDir: null,
    out: 'output/final.mp4',
    expectedFrames: null,
    audio: null,
  };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (!a.startsWith('--')) continue;
    const k = a.slice(2);
    const v = argv[++i];
    if (k === 'chunks-dir') opts.chunksDir = v;
    else if (k === 'expected-frames') opts.expectedFrames = Number(v);
    else if (k === 'out') opts.out = v;
    else if (k === 'audio') opts.audio = v;
  }
  return opts;
}

export function probeFrames(filePath) {
  const out = execFileSync(
    'ffprobe',
    [
      '-v', 'error',
      '-select_streams', 'v:0',
      '-count_frames',
      '-show_entries', 'stream=nb_read_frames,width,height,codec_name,r_frame_rate',
      '-show_entries', 'format=duration,size',
      '-of', 'json',
      filePath,
    ],
    { encoding: 'utf8' }
  );
  const parsed = JSON.parse(out);
  const s = parsed.streams?.[0] || {};
  return {
    frames: Number(s.nb_read_frames || 0),
    width: Number(s.width || 0),
    height: Number(s.height || 0),
    codec: s.codec_name || '',
    fps: s.r_frame_rate || '',
    duration: Number(parsed.format?.duration || 0),
    sizeBytes: Number(parsed.format?.size || 0),
  };
}

export function mergeChunks({ chunksDir, out, expectedFrames = null, audio = null }) {
  const absDir = path.resolve(chunksDir);
  const absOut = path.resolve(out);

  const files = fs
    .readdirSync(absDir)
    .filter((f) => /^chunk_\d+\.mp4$/.test(f))
    .sort();

  if (files.length === 0) {
    throw new Error(`Nenhum arquivo chunk_NNN.mp4 encontrado em ${absDir}`);
  }

  // Valida integridade de cada parte antes de juntar
  let sumFrames = 0;
  const manifestLines = [];
  for (const file of files) {
    const full = path.join(absDir, file);
    const info = probeFrames(full);
    if (info.frames <= 0) {
      throw new Error(`Chunk corrompido ou vazio: ${file}`);
    }
    const metaPath = `${full}.meta.json`;
    if (fs.existsSync(metaPath)) {
      const meta = JSON.parse(fs.readFileSync(metaPath, 'utf8'));
      if (meta.expectedFrames && info.frames !== meta.expectedFrames) {
        throw new Error(
          `Divergência em ${file}: esperado ${meta.expectedFrames} frames, encontrado ${info.frames}`
        );
      }
    }
    sumFrames += info.frames;
    const escaped = full.replace(/\\/g, '/').replace(/'/g, "'\\''");
    manifestLines.push(`file '${escaped}'`);
    console.log(`  ✓ ${file}: ${info.frames} frames (${info.duration.toFixed(2)}s)`);
  }

  if (expectedFrames !== null && sumFrames !== expectedFrames) {
    throw new Error(
      `Total de frames dos chunks (${sumFrames}) difere do esperado (${expectedFrames}).`
    );
  }

  fs.mkdirSync(path.dirname(absOut), { recursive: true });
  const listPath = path.join(absDir, 'concat_list.txt');
  fs.writeFileSync(listPath, manifestLines.join('\n') + '\n', 'utf8');

  const ffArgs = ['-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', listPath];
  if (audio) {
    ffArgs.push('-i', path.resolve(audio), '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest');
  } else {
    ffArgs.push('-c', 'copy');
  }
  ffArgs.push('-movflags', '+faststart', absOut);

  execFileSync('ffmpeg', ffArgs, { stdio: 'inherit' });

  const finalInfo = probeFrames(absOut);
  if (expectedFrames !== null && finalInfo.frames !== expectedFrames) {
    throw new Error(
      `MP4 final inválido: esperado ${expectedFrames} frames, FFprobe contou ${finalInfo.frames}.`
    );
  }

  console.log(
    `✓ Merge concluído: ${absOut} | ${finalInfo.width}x${finalInfo.height} | ${finalInfo.frames} frames | ${finalInfo.duration.toFixed(3)}s | ${(finalInfo.sizeBytes / 1024 / 1024).toFixed(2)} MB`
  );
  return finalInfo;
}

if (import.meta.url === `file://${process.argv[1].replace(/\\/g, '/')}` || process.argv[1]?.endsWith('merge-chunks.mjs')) {
  const opts = parseArgs(process.argv.slice(2));
  if (!opts.chunksDir) {
    console.error('Uso: node scripts/merge-chunks.mjs --chunks-dir <dir> --out <final.mp4> [--expected-frames N] [--audio a.wav]');
    process.exit(1);
  }
  mergeChunks(opts);
}

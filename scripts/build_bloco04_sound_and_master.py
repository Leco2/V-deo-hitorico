"""
Sonoplastia Cinematográfica em Stems Separados (48 kHz Estéreo) + Master Limpo do BLOCO 04 (146 s).
Atende rigorosamente à REGRA 4 (AGENTS.md):
- ZERO texto grande queimado na tela!
- ZERO fade-out brusco no fim dos parágrafos de virada (cortes secos limpos para entradas do apresentador)!
- Exporta STEMS DE ÁUDIO SEPARADOS:
  1. `<stem_dir>/bloco04_trilha_musica.wav`
  2. `<stem_dir>/bloco04_sfx_ambiente.wav`
  3. `<stem_dir>/bloco04_mix_sem_narracao.wav`
- E monta o MP4 final limpo (`bloco04_veneno_vitoria_timi_gbonka_master_limpo.mp4`) em 1280x720 HD @ 24 fps!
"""
import argparse
import subprocess
import wave
from pathlib import Path

import numpy as np

SR = 48000


def _pink_noise(n, rng):
    white = rng.standard_normal(n)
    fft = np.fft.rfft(white)
    freqs = np.fft.rfftfreq(n, d=1.0 / SR)
    scale = 1.0 / np.maximum(freqs, 18.0) ** 0.55
    scale[0] = 0.0
    pink = np.fft.irfft(fft * scale, n=n)
    return pink / (np.max(np.abs(pink)) + 1e-9)


def _bandpass(sig, f_lo, f_hi):
    n = len(sig)
    fft = np.fft.rfft(sig)
    freqs = np.fft.rfftfreq(n, d=1.0 / SR)
    lo_r = np.clip((freqs - f_lo * 0.65) / max(1.0, f_lo * 0.7), 0.0, 1.0)
    hi_r = np.clip((f_hi * 1.35 - freqs) / max(1.0, f_hi * 0.7), 0.0, 1.0)
    return np.fft.irfft(fft * (lo_r * hi_r), n=n)


def _env(t, t0, t1, fi=0.8, fo=0.8):
    a = np.clip((t - t0) / max(1e-4, fi), 0.0, 1.0)
    b = np.clip((t1 - t) / max(1e-4, fo), 0.0, 1.0)
    return np.where((t >= t0) & (t <= t1), a * b, 0.0)


def _write_wav_stereo(path: Path, left: np.ndarray, right: np.ndarray):
    path.parent.mkdir(parents=True, exist_ok=True)
    peak = max(float(np.max(np.abs(left))), float(np.max(np.abs(right))), 1e-6)
    if peak > 0.90:
        left, right = left * (0.90 / peak), right * (0.90 / peak)
    inter = np.empty(len(left) * 2, dtype=np.int16)
    inter[0::2] = np.clip(left * 32767.0, -32767, 32767).astype(np.int16)
    inter[1::2] = np.clip(right * 32767.0, -32767, 32767).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(inter.tobytes())


def synthesize_bloco04_stems(dur_s: float, stem_dir: Path):
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(202604)

    # === 1. STEM TRILHA MUSICAL (146 s: intriga sombria -> tensão -> duelo -> prova de fogo -> silêncio tenso) ===
    # Base modal em Dó menor / Ré menor trágico (C2=65.41, G2=98.0, D3=146.83, Eb3=155.56)
    drone = (
        0.24 * np.sin(2 * np.pi * 65.41 * t)
        + 0.14 * np.sin(2 * np.pi * 98.00 * t + 0.5)
        + 0.08 * np.sin(2 * np.pi * 130.81 * t + 1.0)
    ) * (0.65 + 0.35 * np.sin(2 * np.pi * 0.04 * t))

    # Tensão de intriga política na corte (Cena 16: 55..90 s)
    intrigue = (
        0.15 * np.sin(2 * np.pi * 155.56 * t)
        + 0.10 * np.sin(2 * np.pi * 196.00 * t)
    ) * _env(t, 55.0, 90.0, 2.0, 2.0)

    # Percussão grave crescente na marcha, duelo no mercado e clímax da prova de fogo (72..130 s!)
    perc = np.zeros(n, dtype=np.float64)
    for t_beat in np.arange(72.0, 129.8, 0.52):
        idx = int(t_beat * SR)
        if idx + SR // 4 < n:
            tb = np.arange(SR // 4, dtype=np.float64) / SR
            f_drop = 88.0 * np.exp(-tb * 9.0) + 42.0
            hit = np.sin(2 * np.pi * np.cumsum(f_drop) / SR) * np.exp(-tb * 10.5)
            amp = 0.44 if (108.0 <= t_beat <= 130.0) else (0.30 if (98.0 <= t_beat <= 108.0) else 0.20)
            perc[idx:idx + len(tb)] += hit * amp

    # Acorde melancólico / desolado na rejeição silenciosa final (130..146 s — sem fade brusco!)
    ending_pad = (
        0.17 * np.sin(2 * np.pi * 130.81 * t)
        + 0.13 * np.sin(2 * np.pi * 155.56 * t)
        + 0.09 * np.sin(2 * np.pi * 196.00 * t)
    ) * _env(t, 130.0, dur_s + 2.0, 2.2, 0.4)

    mus_l = 0.26 * (drone + intrigue + perc + ending_pad)
    mus_r = 0.26 * (drone * 0.96 + intrigue * 1.04 + perc * 0.95 + ending_pad * 1.03)

    # === 2. STEM SFX AMBIENTE (vento, braseiros, flechas no mercado, pira rugindo na Prova de Fogo!) ===
    p1 = _pink_noise(n, rng)
    p2 = _pink_noise(n, rng)
    wind_l = _bandpass(p1, 85.0, 400.0) * (0.14 + 0.08 * np.sin(2 * np.pi * 0.08 * t))
    wind_r = _bandpass(p2, 85.0, 400.0) * (0.14 + 0.08 * np.cos(2 * np.pi * 0.07 * t))

    # Fogo: Cena 14 braseiros (0..26 s), Cena 16 braseiro corte (55..72 s), Cena 18 Pira de Fogo de Gbonka (108..130 s!)
    fire_mask = (
        0.48 * _env(t, 0.0, 26.0, 0.5, 0.6)
        + 0.55 * _env(t, 55.0, 72.0, 0.6, 0.6)
        + 1.05 * _env(t, 108.0, 130.0, 0.7, 0.9)
    )
    fire_roar = _bandpass(_pink_noise(n, rng), 65.0, 310.0) * 0.38 * fire_mask
    crackle_raw = rng.standard_normal(n)
    crackle = np.where(np.abs(crackle_raw) > 3.52, crackle_raw * 0.22, 0.0) * fire_mask

    # Zumbido sutil de flechas + murmúrio de multidão no mercado (98..130 s)
    crowd = _bandpass(_pink_noise(n, rng), 240.0, 820.0) * 0.14 * _env(t, 98.0, 130.0, 1.0, 1.0)

    sfx_l = wind_l + fire_roar + crackle + crowd
    sfx_r = wind_r + fire_roar * 0.94 + np.roll(crackle, 240) + crowd * 0.96

    mix_l = (mus_l * 0.82 + sfx_l * 0.82) * 0.72
    mix_r = (mus_r * 0.82 + sfx_r * 0.82) * 0.72

    p_mus = stem_dir / "bloco04_trilha_musica.wav"
    p_sfx = stem_dir / "bloco04_sfx_ambiente.wav"
    p_mix = stem_dir / "bloco04_mix_sem_narracao.wav"
    _write_wav_stereo(p_mus, mus_l * 0.75, mus_r * 0.75)
    _write_wav_stereo(p_sfx, sfx_l * 0.75, sfx_r * 0.75)
    _write_wav_stereo(p_mix, mix_l, mix_r)
    return p_mus, p_sfx, p_mix


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cena14", required=True)
    p.add_argument("--cena15", required=True)
    p.add_argument("--cena16", required=True)
    p.add_argument("--cena17", required=True)
    p.add_argument("--cena18", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--stem-dir", required=True)
    args = p.parse_args()

    out_mp4 = Path(args.out).resolve()
    stem_dir = Path(args.stem_dir).resolve()
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    stem_dir.mkdir(parents=True, exist_ok=True)

    _, _, mix_wav = synthesize_bloco04_stems(146.0, stem_dir)

    lst = out_mp4.parent / "concat_bloco04.txt"
    cenas = [Path(x).resolve().as_posix() for x in (args.cena14, args.cena15, args.cena16, args.cena17, args.cena18)]
    lst.write_text("\n".join(f"file '{c}'" for c in cenas) + "\n", encoding="utf-8")

    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "concat", "-safe", "0", "-i", str(lst),
        "-i", str(mix_wav),
        "-map", "0:v", "-map", "1:a",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-shortest", "-movflags", "+faststart", str(out_mp4),
    ], check=True)
    print(f"OK BLOCO 04 MASTER LIMPO: {out_mp4}", flush=True)


if __name__ == "__main__":
    main()

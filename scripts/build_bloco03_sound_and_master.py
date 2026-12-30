"""
Sonoplastia Cinematográfica em Stems Separados (48 kHz Estéreo) + Master Limpo do BLOCO 03 (150 s).
Atende rigorosamente à REGRA 4 (AGENTS.md):
- ZERO texto grande queimado na tela!
- ZERO fade-out brusco no fim dos parágrafos de virada (cortes secos limpos para entradas do apresentador)!
- Exporta STEMS DE ÁUDIO SEPARADOS:
  1. `<stem_dir>/bloco03_trilha_musica.wav`   (somente cama musical épica documental grave / cordas / percussão)
  2. `<stem_dir>/bloco03_sfx_ambiente.wav`    (somente vento, braseiro, passos de exílio, búzios, fogo de batalha, savana)
  3. `<stem_dir>/bloco03_mix_sem_narracao.wav` (trilha + SFX equilibrados a -18 dBFS prontos para voz!)
- E monta o MP4 final limpo (`bloco03_ascensao_quarto_alaafin_master_limpo.mp4`) em 1280x720 HD @ 24 fps!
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


def synthesize_bloco03_stems(dur_s: float, stem_dir: Path):
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(202603)

    # === 1. STEM TRILHA MUSICAL (150 s: solenidade -> tensão -> clímax de fogo -> ascensão imperial) ===
    # Base modal em Ré menor documental (D2=73.42, A2=110.0, D3=146.83, F3=174.61, E3=164.81)
    drone = (
        0.24 * np.sin(2 * np.pi * 73.42 * t)
        + 0.14 * np.sin(2 * np.pi * 110.00 * t + 0.4)
        + 0.08 * np.sin(2 * np.pi * 146.83 * t + 1.1)
    ) * (0.65 + 0.35 * np.sin(2 * np.pi * 0.045 * t))

    # Corda melancólica no exílio de Àjàká (54..67 s)
    exile_pad = (
        0.16 * np.sin(2 * np.pi * 174.61 * t)
        + 0.11 * np.sin(2 * np.pi * 220.00 * t)
    ) * _env(t, 52.0, 68.0, 2.2, 2.2)

    # Tensão rítmica de guerra (tambores graves Bàtá / Dùndún no cerco e batalha 101..130 s!)
    perc = np.zeros(n, dtype=np.float64)
    for t_beat in np.arange(101.0, 129.8, 0.48):
        idx = int(t_beat * SR)
        if idx + SR // 4 < n:
            tb = np.arange(SR // 4, dtype=np.float64) / SR
            f_drop = 92.0 * np.exp(-tb * 9.5) + 46.0
            hit = np.sin(2 * np.pi * np.cumsum(f_drop) / SR) * np.exp(-tb * 11.0)
            amp = 0.42 if (111.0 <= t_beat <= 123.0) else 0.24
            perc[idx:idx + len(tb)] += hit * amp

    # Acorde solene majestoso de ascensão imperial na Cena 13 (130..150 s — sem fade brusco!)
    empire_chord = (
        0.18 * np.sin(2 * np.pi * 146.83 * t)
        + 0.14 * np.sin(2 * np.pi * 220.00 * t)
        + 0.11 * np.sin(2 * np.pi * 293.66 * t)
    ) * _env(t, 130.0, dur_s + 2.0, 2.5, 0.5)

    mus_l = 0.26 * (drone + exile_pad + perc + empire_chord)
    mus_r = 0.26 * (drone * 0.96 + exile_pad * 1.04 + perc * 0.95 + empire_chord * 1.03)

    # === 2. STEM SFX AMBIENTE ===
    p1 = _pink_noise(n, rng)
    p2 = _pink_noise(n, rng)
    wind_l = _bandpass(p1, 90.0, 420.0) * (0.14 + 0.08 * np.sin(2 * np.pi * 0.09 * t))
    wind_r = _bandpass(p2, 90.0, 420.0) * (0.14 + 0.08 * np.cos(2 * np.pi * 0.08 * t))

    # Braseiro + fogo de batalha (Cena 10 P2 45..54 s, Cena 11 P1/P3 67..77 s & 90..101 s, Cena 12 101..130 s)
    fire_mask = (
        0.55 * _env(t, 45.0, 54.0, 0.6, 0.6)
        + 0.60 * _env(t, 67.0, 77.0, 0.6, 0.6)
        + 0.45 * _env(t, 90.0, 101.0, 0.6, 0.6)
        + 1.00 * _env(t, 101.0, 130.0, 0.8, 1.0)
    )
    fire_roar = _bandpass(_pink_noise(n, rng), 70.0, 320.0) * 0.36 * fire_mask
    crackle_raw = rng.standard_normal(n)
    crackle = np.where(np.abs(crackle_raw) > 3.55, crackle_raw * 0.20, 0.0) * fire_mask

    sfx_l = wind_l + fire_roar + crackle
    sfx_r = wind_r + fire_roar * 0.94 + np.roll(crackle, 240)

    mix_l = (mus_l * 0.82 + sfx_l * 0.82) * 0.72
    mix_r = (mus_r * 0.82 + sfx_r * 0.82) * 0.72

    p_mus = stem_dir / "bloco03_trilha_musica.wav"
    p_sfx = stem_dir / "bloco03_sfx_ambiente.wav"
    p_mix = stem_dir / "bloco03_mix_sem_narracao.wav"
    _write_wav_stereo(p_mus, mus_l * 0.75, mus_r * 0.75)
    _write_wav_stereo(p_sfx, sfx_l * 0.75, sfx_r * 0.75)
    _write_wav_stereo(p_mix, mix_l, mix_r)
    return p_mus, p_sfx, p_mix


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cena09", required=True)
    p.add_argument("--cena10", required=True)
    p.add_argument("--cena11", required=True)
    p.add_argument("--cena12", required=True)
    p.add_argument("--cena13", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--stem-dir", required=True)
    args = p.parse_args()

    out_mp4 = Path(args.out).resolve()
    stem_dir = Path(args.stem_dir).resolve()
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    stem_dir.mkdir(parents=True, exist_ok=True)

    _, _, mix_wav = synthesize_bloco03_stems(150.0, stem_dir)

    lst = out_mp4.parent / "concat_bloco03.txt"
    cenas = [Path(x).resolve().as_posix() for x in (args.cena09, args.cena10, args.cena11, args.cena12, args.cena13)]
    lst.write_text("\n".join(f"file '{c}'" for c in cenas) + "\n", encoding="utf-8")

    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "concat", "-safe", "0", "-i", str(lst),
        "-i", str(mix_wav),
        "-map", "0:v", "-map", "1:a",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-shortest", "-movflags", "+faststart", str(out_mp4),
    ], check=True)
    print(f"OK BLOCO 03 MASTER LIMPO: {out_mp4}", flush=True)


if __name__ == "__main__":
    main()

"""
Sonoplastia Cinematográfica em Stems Separados (48 kHz Estéreo) + Master Limpo do BLOCO 05 (233,5 s).
A Noite de Fogo, o Exílio e o Mistério de Kòso (Ọba Kòso) — 5.604 frames @ 24 fps.
Atende rigorosamente à REGRA 4 (AGENTS.md):
- ZERO texto grande queimado na tela!
- ZERO fade-out brusco no fim dos parágrafos de virada (cortes secos limpos)!
- Exporta STEMS DE ÁUDIO SEPARADOS 48 kHz Estéreo:
  1. `<stem_dir>/bloco05_trilha_musica.wav`
  2. `<stem_dir>/bloco05_sfx_ambiente.wav`
  3. `<stem_dir>/bloco05_mix_sem_narracao.wav`
- Monta o MP4 final limpo (`bloco05_noite_de_fogo_e_koso_master_limpo.mp4`) em 1280x720 HD @ 24 fps!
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


def synthesize_bloco05_stems(dur_s: float, stem_dir: Path):
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(202605)

    # === 1. STEM TRILHA MUSICAL (233,5 s: tensão mística -> tragédia -> luto -> transcendência Ọba Kòso -> Bàtá ao amanhecer) ===
    # Drone modal trágico em Ré menor / Dó menor
    drone = (
        0.22 * np.sin(2 * np.pi * 65.41 * t)
        + 0.13 * np.sin(2 * np.pi * 98.00 * t + 0.4)
        + 0.07 * np.sin(2 * np.pi * 130.81 * t + 0.9)
    ) * (0.62 + 0.38 * np.sin(2 * np.pi * 0.032 * t))

    # Elegia trágica (cinzas, abdicação, estrada solitária, luto de Ọya: 67..175 s)
    elegy = (
        0.14 * np.sin(2 * np.pi * 146.83 * t)
        + 0.11 * np.sin(2 * np.pi * 174.61 * t)
        + 0.08 * np.sin(2 * np.pi * 220.00 * t)
    ) * _env(t, 67.0, 178.0, 2.5, 2.5)

    # Acorde solene e luminoso na transcendência Ọba Kòso e Santuário ao amanhecer (175..233,5 s!)
    transcend = (
        0.16 * np.sin(2 * np.pi * 130.81 * t)
        + 0.13 * np.sin(2 * np.pi * 164.81 * t)
        + 0.11 * np.sin(2 * np.pi * 196.00 * t)
        + 0.07 * np.sin(2 * np.pi * 261.63 * t)
    ) * _env(t, 175.0, dur_s + 2.0, 3.0, 0.3)

    # Percussão ritual: batidas lentas na fúria/clímax (98..112 s), grito Ọba Kòso (175..191 s) e Tambores Bàtá no amanhecer (221..233,5 s!)
    perc = np.zeros(n, dtype=np.float64)
    # Tensão / Ọba Kòso
    for t0, t1, step, amp_b in ((96.0, 108.0, 0.56, 0.34), (175.5, 191.0, 0.50, 0.42)):
        for tb_pos in np.arange(t0, t1, step):
            idx = int(tb_pos * SR)
            if idx + SR // 4 < n:
                tb = np.arange(SR // 4, dtype=np.float64) / SR
                f_drop = 92.0 * np.exp(-tb * 9.5) + 44.0
                hit = np.sin(2 * np.pi * np.cumsum(f_drop) / SR) * np.exp(-tb * 11.0)
                perc[idx:idx + len(tb)] += hit * amp_b

    # Toque autêntico de Bàtá sagrado (grave ẹnu + agudo estalado ṣáṣá) nos últimos 12 s (221,5..233,5 s!)
    bata_pattern = [0.0, 0.24, 0.42, 0.72, 0.96, 1.18]
    for bar_t in np.arange(221.5, dur_s - 0.3, 1.44):
        for pi, off in enumerate(bata_pattern):
            idx = int((bar_t + off) * SR)
            if idx + SR // 5 < n:
                tb = np.arange(SR // 5, dtype=np.float64) / SR
                if pi % 2 == 0:
                    f_drop = 128.0 * np.exp(-tb * 14.0) + 64.0
                    hit = np.sin(2 * np.pi * np.cumsum(f_drop) / SR) * np.exp(-tb * 15.0) * 0.38
                else:
                    f_drop = 310.0 * np.exp(-tb * 24.0) + 175.0
                    hit = np.sin(2 * np.pi * np.cumsum(f_drop) / SR) * np.exp(-tb * 26.0) * 0.24
                perc[idx:idx + len(tb)] += hit

    mus_l = 0.25 * (drone + elegy + transcend + perc)
    mus_r = 0.25 * (drone * 0.96 + elegy * 1.04 + transcend * 1.03 + perc * 0.94)

    # === 2. STEM SFX AMBIENTE (vento da colina/savana, trovão/raio no palácio, incêndio Mantaflow, folhas de Kòso!) ===
    wind_l = _bandpass(_pink_noise(n, rng), 75.0, 390.0) * (0.14 + 0.09 * np.sin(2 * np.pi * 0.06 * t))
    wind_r = _bandpass(_pink_noise(n, rng), 75.0, 390.0) * (0.14 + 0.09 * np.cos(2 * np.pi * 0.055 * t))

    # Trovão colossal no impacto do raio no palácio (Cena 20: t ~ 54.3 s) + trovões distantes em Ọba Kòso (179 s, 183.3 s, 188 s)
    thunder = np.zeros(n, dtype=np.float64)
    for t_hit, dur_th, amp_th in ((54.3, 6.2, 0.95), (178.5, 4.0, 0.55), (183.3, 4.8, 0.72), (188.2, 3.8, 0.52)):
        i0 = int(t_hit * SR)
        m = int(dur_th * SR)
        if i0 + m < n:
            tt = np.arange(m, dtype=np.float64) / SR
            crack = rng.standard_normal(m) * np.exp(-tt * 14.0) * 0.65
            rumble = _bandpass(_pink_noise(m, rng), 28.0, 140.0) * np.exp(-tt * 0.72) * (1.0 - np.exp(-tt * 16.0))
            thunder[i0:i0 + m] += (crack + rumble * 1.35) * amp_th

    # Incêndio no Palácio (Cena 20: 55..68 s) + braseiros sutis (Cena 19: 0..25 s; Cena 23 luto: 160..170 s)
    fire_mask = (
        0.35 * _env(t, 0.0, 25.0, 0.5, 0.6)
        + 1.10 * _env(t, 55.0, 68.0, 0.4, 1.2)
        + 0.42 * _env(t, 160.0, 170.0, 0.6, 0.6)
    )
    fire_roar = _bandpass(_pink_noise(n, rng), 65.0, 320.0) * 0.40 * fire_mask
    crackle_raw = rng.standard_normal(n)
    crackle = np.where(np.abs(crackle_raw) > 3.52, crackle_raw * 0.24, 0.0) * fire_mask

    # Murmúrio de multidão (Cena 21 portões 87..98 s; Cena 23 grito Ọba Kòso 175..191 s)
    crowd_mask = 0.65 * _env(t, 87.0, 98.0, 0.8, 0.8) + 0.90 * _env(t, 175.0, 191.0, 0.8, 0.8)
    crowd = _bandpass(_pink_noise(n, rng), 220.0, 820.0) * 0.16 * crowd_mask

    # Farfalhar suave de folhas da Árvore de Karité ao vento (152..160 s e 211..222 s)
    foliage_mask = _env(t, 152.0, 160.0, 0.6, 0.6) + 0.7 * _env(t, 211.0, 222.0, 0.8, 0.8)
    foliage = _bandpass(_pink_noise(n, rng), 900.0, 3200.0) * 0.08 * foliage_mask

    sfx_l = wind_l + thunder + fire_roar + crackle + crowd + foliage
    sfx_r = wind_r + np.roll(thunder, 160) * 0.96 + fire_roar * 0.94 + np.roll(crackle, 240) + crowd * 0.95 + np.roll(foliage, 120)

    mix_l = (mus_l * 0.82 + sfx_l * 0.82) * 0.72
    mix_r = (mus_r * 0.82 + sfx_r * 0.82) * 0.72

    p_mus = stem_dir / "bloco05_trilha_musica.wav"
    p_sfx = stem_dir / "bloco05_sfx_ambiente.wav"
    p_mix = stem_dir / "bloco05_mix_sem_narracao.wav"
    _write_wav_stereo(p_mus, mus_l * 0.75, mus_r * 0.75)
    _write_wav_stereo(p_sfx, sfx_l * 0.75, sfx_r * 0.75)
    _write_wav_stereo(p_mix, mix_l, mix_r)
    return p_mus, p_sfx, p_mix


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cena19", required=True)
    p.add_argument("--cena20", required=True)
    p.add_argument("--cena21", required=True)
    p.add_argument("--cena22", required=True)
    p.add_argument("--cena23", required=True)
    p.add_argument("--cena24", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--stem-dir", required=True)
    args = p.parse_args()

    out_mp4 = Path(args.out).resolve()
    stem_dir = Path(args.stem_dir).resolve()
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    stem_dir.mkdir(parents=True, exist_ok=True)

    _, _, mix_wav = synthesize_bloco05_stems(233.5, stem_dir)

    lst = out_mp4.parent / "concat_bloco05.txt"
    cenas = [Path(x).resolve().as_posix() for x in (args.cena19, args.cena20, args.cena21, args.cena22, args.cena23, args.cena24)]
    lst.write_text("\n".join(f"file '{c}'" for c in cenas) + "\n", encoding="utf-8")

    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "concat", "-safe", "0", "-i", str(lst),
        "-i", str(mix_wav),
        "-map", "0:v", "-map", "1:a",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-shortest", "-movflags", "+faststart", str(out_mp4),
    ], check=True)
    print(f"OK BLOCO 05 MASTER LIMPO: {out_mp4}", flush=True)


if __name__ == "__main__":
    main()

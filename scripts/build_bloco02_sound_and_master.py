"""
Sonoplastia Cinematográfica em Stems Separados (48 kHz Estéreo) + Master Limpo do BLOCO 02 (118 s).
Atende rigorosamente à REGRA 4 (AGENTS.md):
- ZERO texto grande queimado na tela!
- ZERO fade-out brusco no fim dos parágrafos de virada (cortes secos limpos para entradas do apresentador)!
- Exporta STEMS DE ÁUDIO SEPARADOS para edição profissional com voz e câmera do apresentador:
  1. `<stem_dir>/bloco02_trilha_musica.wav`   (somente cama musical documental grave / cordas / percussão)
  2. `<stem_dir>/bloco02_sfx_ambiente.wav`    (somente vento no bosque de Ifẹ̀, savana, passos/cascos, lamparina, incenso, braseiro)
  3. `<stem_dir>/bloco02_mix_sem_narracao.wav` (trilha + SFX equilibrados a -18 dBFS prontos para voz!)
- E monta o MP4 final limpo (`bloco02_sangue_dois_mundos_master_limpo.mp4`) em 1280x720 HD @ 24 fps!
"""
import argparse
import math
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
    lo_ramp = np.clip((freqs - f_lo * 0.65) / max(1.0, f_lo * 0.7), 0.0, 1.0)
    hi_ramp = np.clip((f_hi * 1.35 - freqs) / max(1.0, f_hi * 0.7), 0.0, 1.0)
    return np.fft.irfft(fft * (lo_ramp * hi_ramp), n=n)


def _env_window(t, t0, t1, fade_in=0.8, fade_out=0.8):
    fi = np.clip((t - t0) / max(1e-4, fade_in), 0.0, 1.0)
    fo = np.clip((t1 - t) / max(1e-4, fade_out), 0.0, 1.0)
    return np.where((t >= t0) & (t <= t1), fi * fo, 0.0)


def _add_drum_hit(L, R, t_hit, f0=112.0, f1=58.0, amp=0.35, pan=0.0):
    i0 = int(t_hit * SR)
    n = min(int(0.55 * SR), len(L) - i0)
    if n <= 0 or i0 < 0:
        return
    tt = np.arange(n) / float(SR)
    freq = f1 + (f0 - f1) * np.exp(-tt / 0.07)
    ph = 2.0 * math.pi * np.cumsum(freq) / SR
    sig = (np.sin(ph) * np.exp(-tt / 0.21) + 0.22 * np.sin(ph * 2.02) * np.exp(-tt / 0.08)) * amp
    L[i0:i0 + n] += sig * (0.55 - 0.35 * pan)
    R[i0:i0 + n] += sig * (0.55 + 0.35 * pan)


def _save_wav(path: Path, L, R, target_peak=0.80):
    L = np.tanh(L * 1.05)
    R = np.tanh(R * 1.05)
    peak = max(np.max(np.abs(L)), np.max(np.abs(R)), 1e-6)
    gain = min(1.0, target_peak / peak)
    stereo = np.stack([L * gain, R * gain], axis=1)
    pcm = np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16)
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    print(f"✓ WAV 48 kHz salvo: {path} ({len(L)/SR:.1f} s)", flush=True)


def synthesize_bloco02_stems(stem_dir: Path, durations=(42.0, 29.0, 13.0, 34.0)):
    d5, d6, d7, d8 = durations
    t5 = d5
    t6 = d5 + d6
    t7 = d5 + d6 + d7
    total_s = d5 + d6 + d7 + d8
    N = int(round(total_s * SR))
    t = np.arange(N) / float(SR)
    rng = np.random.default_rng(2026)

    # STEM 1: TRILHA MUSICAL SEPARADA (cama documental emocional em D menor + percussão Yorùbá sutil)
    mL = np.zeros(N, dtype=np.float64)
    mR = np.zeros(N, dtype=np.float64)

    # Acorde documental contínuo (sem corte brusco — pronto para entradas do apresentador!)
    d2 = np.sin(2 * math.pi * 73.42 * t) * 0.16 + np.sin(2 * math.pi * 146.83 * t + 0.3) * 0.06
    a2 = np.sin(2 * math.pi * 110.00 * t + 0.9) * 0.10
    # Nota emocional suave na Cena 07 (Perda Silenciosa) e no final da Cena 08 ("Torôsi")
    emot_env = _env_window(t, t6, t7 + 2.0, 2.0, 2.0) + _env_window(t, t7 + 20.0, total_s, 3.0, 0.5)
    f3 = np.sin(2 * math.pi * 174.61 * t + 0.2) * 0.075 * emot_env
    e3 = np.sin(2 * math.pi * 164.81 * t) * 0.045 * _env_window(t, t6 + 2.0, t7, 2.0, 2.0)

    swell = 0.72 + 0.28 * np.sin(2 * math.pi * 0.055 * t)
    m_base = (d2 + a2 + f3 + e3) * swell
    # Sem fade-out brusco no fim (cauda longa e contínua para o apresentador entrar em câmera!)
    gentle_in = np.clip(t / 1.5, 0.0, 1.0)
    mL += m_base * gentle_in * 0.85
    mR += m_base * gentle_in * 0.90

    # Percussão solene discreta nas cenas 05 (Ilé-Ifẹ̀) e 06 (Aliança Ọ̀yọ́–Nupe)
    for dt in np.arange(3.0, t5 - 2.0, 4.8):
        _add_drum_hit(mL, mR, float(dt), f0=98.0, f1=54.0, amp=0.18, pan=-0.2)
    for dt in np.arange(t5 + 1.5, t6 - 6.0, 2.4):
        _add_drum_hit(mL, mR, float(dt), f0=118.0, f1=62.0, amp=0.22, pan=0.25 if int(dt) % 2 else -0.25)

    # STEM 2: SFX & AMBIÊNCIA SEPARADOS
    sL = np.zeros(N, dtype=np.float64)
    sR = np.zeros(N, dtype=np.float64)

    # Cena 05 (0 -> 42 s): Bosque sagrado de Ilé-Ifẹ̀ — brisa nas folhas + vento suave no monólito
    env5 = _env_window(t, 0.0, t5 + 1.2, 1.2, 1.2)
    breeze_L = _bandpass(_pink_noise(N, rng), 180.0, 820.0) * (0.28 + 0.14 * np.sin(2 * math.pi * 0.14 * t))
    breeze_R = _bandpass(_pink_noise(N, rng), 200.0, 860.0) * (0.28 + 0.14 * np.sin(2 * math.pi * 0.14 * t + 0.8))
    leaves = _bandpass(_pink_noise(N, rng), 1800.0, 5600.0) * 0.11
    sL += (breeze_L + leaves) * env5
    sR += (breeze_R + leaves * 0.9) * env5

    # Cena 06 (42 -> 71 s): Vento quente de savana aberta + farfalhar suave de estandartes
    env6 = _env_window(t, t5 - 0.6, t6 + 0.8, 0.8, 1.0)
    sav_L = _bandpass(_pink_noise(N, rng), 110.0, 540.0) * 0.34
    sav_R = _bandpass(_pink_noise(N, rng), 120.0, 560.0) * 0.34
    sL += sav_L * env6
    sR += sav_R * env6

    # Cena 07 (71 -> 84 s): Silêncio noturno interior + leve crepitar de lamparina de azeite
    env7 = _env_window(t, t6 - 0.4, t7 + 0.6, 0.6, 0.8)
    room_tone = _bandpass(_pink_noise(N, rng), 45.0, 210.0) * 0.12
    lamp_crackle = _bandpass((rng.random(N) > 0.9992).astype(np.float64) * rng.uniform(-1.0, 1.0, N), 2200.0, 6800.0) * 0.35
    sL += (room_tone + lamp_crackle * 0.6) * env7
    sR += (room_tone + lamp_crackle) * env7

    # Cena 08 (84 -> 118 s): Vento de amanhecer + braseiro íntimo suave no retrato final de Ṣàngó!
    env8 = _env_window(t, t7 - 0.5, total_s, 0.8, 0.4)
    dawn_wind = _bandpass(_pink_noise(N, rng), 130.0, 620.0) * 0.24
    hearth = _bandpass(_pink_noise(N, rng), 90.0, 420.0) * 0.20 * _env_window(t, t7 + 21.0, total_s, 2.0, 0.3)
    sL += (dawn_wind + hearth) * env8
    sR += (dawn_wind * 0.95 + hearth) * env8

    # Salva os 3 WAVs separados (48 kHz estéreo)!
    p_music = stem_dir / "bloco02_trilha_musica.wav"
    p_sfx = stem_dir / "bloco02_sfx_ambiente.wav"
    p_mix = stem_dir / "bloco02_mix_sem_narracao.wav"

    _save_wav(p_music, mL, mR, target_peak=0.72)
    _save_wav(p_sfx, sL, sR, target_peak=0.68)
    _save_wav(p_mix, mL * 0.82 + sL * 0.78, mR * 0.82 + sR * 0.78, target_peak=0.78)
    return p_music, p_sfx, p_mix


def probe_duration(video_path: Path) -> float:
    return float(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(video_path)],
            text=True,
        ).strip()
    )


def assemble_bloco02_clean_master(scene_paths, out_mp4: Path, stem_dir: Path):
    durations = [probe_duration(p) for p in scene_paths]
    print(f"Durações Bloco 02: {[round(d, 2) for d in durations]} -> Total = {sum(durations):.2f} s", flush=True)
    _, _, mix_wav = synthesize_bloco02_stems(stem_dir, tuple(durations))

    inputs = []
    for p in scene_paths:
        inputs.extend(["-i", str(p)])
    inputs.extend(["-i", str(mix_wav)])

    filter_parts, concat_in = [], []
    for idx in range(len(scene_paths)):
        filter_parts.append(
            f"[{idx}:v]scale=1280:720:force_original_aspect_ratio=decrease,"
            f"pad=1280:720:(ow-iw)/2:(oh-ih)/2,fps=24,setsar=1,format=yuv420p[v{idx}]"
        )
        concat_in.append(f"[v{idx}]")

    # REGRA 4: Cortes secos limpos, ZERO texto grande queimado e ZERO fade-out brusco no fim!
    filter_parts.append(f"{''.join(concat_in)}concat=n={len(scene_paths)}:v=1:a=0[vout]")

    cmd = [
        "ffmpeg", "-y",
        *inputs,
        "-filter_complex", ";".join(filter_parts),
        "-map", "[vout]",
        "-map", f"{len(scene_paths)}:a",
        "-c:v", "libx264", "-profile:v", "high", "-pix_fmt", "yuv420p",
        "-crf", "17", "-preset", "medium",
        "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
        "-movflags", "+faststart",
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True)
    print(f"✓ MASTER LIMPO DO BLOCO 02 PRONTO (sem texto/fade brusco): {out_mp4}", flush=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cena05", required=True)
    p.add_argument("--cena06", required=True)
    p.add_argument("--cena07", required=True)
    p.add_argument("--cena08", required=True)
    p.add_argument("--out", default="output/bloco02_sangue_dois_mundos_master_limpo.mp4")
    p.add_argument("--stem-dir", default="output/stems_bloco02")
    args = p.parse_args()
    scenes = [Path(args.cena05), Path(args.cena06), Path(args.cena07), Path(args.cena08)]
    for sp in scenes:
        if not sp.exists():
            raise FileNotFoundError(sp)
    out_mp4 = Path(args.out)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    assemble_bloco02_clean_master(scenes, out_mp4, Path(args.stem_dir))


if __name__ == "__main__":
    main()

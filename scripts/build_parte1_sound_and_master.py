"""
Gerador de Sonoplastia Cinematográfica & Montagem Final — Parte 1: Ọ̀yọ́-Ilé & O Rei Ṣàngó (62 s).
Gera trilha sonora + efeitos físicos sincronizados ao frame exato (48 kHz estéreo) e monta o MP4 final
combinando as 4 cenas renderizadas em Blender Cycles:
  - Cena 01 (00,0–18,0 s): As Ruínas de Ọ̀yọ́-Ilé (vento da savana + drone histórico grave)
  - Cena 02 (18,0–28,0 s): A Cavalaria Ẹṣọ́ de Ọ̀yọ́ (galope de cascos na laterita + tambores + trovão ao longe)
  - Cena 03 (28,0–42,0 s): Tempestade de Ṣàngó (chuva + raio/trovão sincronizado no f=72 + chuva de Ẹdun Àrá + fogo + raios no f=294!)
  - Cena 04 (42,0–62,0 s): Aláàfin Ṣàngó no Palácio & O Incêndio (braseiros + incêndio colossal + encerramento épico + título!)

Uso:
  python scripts/build_parte1_sound_and_master.py \
    --cena01 output/cloud_mp4/cena01.mp4 \
    --cena02 output/cloud_mp4/cena02.mp4 \
    --cena03 output/cloud_mp4/cena03.mp4 \
    --cena04 output/cloud_mp4/cena04.mp4 \
    --out output/parte1_oyo_ile_sango_completo.mp4
"""
import argparse
import math
import shutil
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

SR = 48000


def _pink_noise(n, rng):
    """Ruído rosa (1/f) natural para vento, chuva e fogo via filtro espectral FFT."""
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
    mask = np.zeros_like(freqs)
    if f_hi > f_lo:
        lo_ramp = np.clip((freqs - f_lo * 0.65) / max(1.0, f_lo * 0.7), 0.0, 1.0)
        hi_ramp = np.clip((f_hi * 1.35 - freqs) / max(1.0, f_hi * 0.7), 0.0, 1.0)
        mask = lo_ramp * hi_ramp
    return np.fft.irfft(fft * mask, n=n)


def _env_window(t, t0, t1, fade_in=0.6, fade_out=0.6):
    fi = np.clip((t - t0) / max(1e-4, fade_in), 0.0, 1.0)
    fo = np.clip((t1 - t) / max(1e-4, fade_out), 0.0, 1.0)
    return np.where((t >= t0) & (t <= t1), fi * fo, 0.0)


def _add_thunder_strike(L, R, t_hit, rng, strength=1.0, pan=0.0):
    """Estalo elétrico seco + estrondo grave de trovão propagando por 4,2 segundos."""
    i0 = int(t_hit * SR)
    dur = int(4.4 * SR)
    if i0 >= len(L):
        return
    n = min(dur, len(L) - i0)
    tt = np.arange(n) / float(SR)

    # 1. Estalo inicial de relâmpago (0 -> 0.14 s)
    crack = rng.standard_normal(n) * np.exp(-tt / 0.045)
    crack = _bandpass(crack, 450.0, 5200.0) * 1.6

    # 2. Sub-grave sísmico do trovão (35–130 Hz com modulação irregular de eco!)
    rumble_raw = _pink_noise(n, rng)
    rumble = _bandpass(rumble_raw, 28.0, 160.0)
    echo = 0.65 + 0.35 * np.sin(tt * 5.2 + 0.8) * np.cos(tt * 2.1)
    rumble_env = (1.0 - np.exp(-tt / 0.03)) * np.exp(-tt / 1.45) * echo
    sub_boom = np.sin(2.0 * math.pi * (56.0 - 20.0 * np.minimum(tt, 1.0)) * tt) * np.exp(-tt / 0.55) * 0.55

    sig = (crack + rumble * rumble_env * 2.4 + sub_boom) * strength
    gL = math.sqrt(max(0.0, 0.5 * (1.0 - pan)))
    gR = math.sqrt(max(0.0, 0.5 * (1.0 + pan)))
    L[i0:i0 + n] += sig * gL
    R[i0:i0 + n] += sig * gR


def _add_drum_hit(L, R, t_hit, freq_start=118.0, freq_end=64.0, amp=0.45, pan=0.0):
    """Batida de tambor Yorùbá (Dùndún / Bàtá grave) com pitch-drop orgânico."""
    i0 = int(t_hit * SR)
    n = min(int(0.55 * SR), len(L) - i0)
    if n <= 0 or i0 < 0:
        return
    tt = np.arange(n) / float(SR)
    freq = freq_end + (freq_start - freq_end) * np.exp(-tt / 0.065)
    phase = 2.0 * math.pi * np.cumsum(freq) / SR
    body = np.sin(phase) * np.exp(-tt / 0.19) + 0.25 * np.sin(phase * 2.05) * np.exp(-tt / 0.07)
    slap = np.exp(-tt / 0.012) * np.sin(2.0 * math.pi * 420.0 * tt) * 0.22
    sig = (body + slap) * amp
    L[i0:i0 + n] += sig * (0.55 - 0.35 * pan)
    R[i0:i0 + n] += sig * (0.55 + 0.35 * pan)


def _add_hoof_thud(L, R, t_hit, rng, amp=0.22, pan=0.0):
    """Impacto seco de casco de cavalo em solo vermelho laterítico batido."""
    i0 = int(t_hit * SR)
    n = min(int(0.11 * SR), len(L) - i0)
    if n <= 0 or i0 < 0:
        return
    tt = np.arange(n) / float(SR)
    thump = np.sin(2.0 * math.pi * (95.0 - 40.0 * tt * 8.0) * tt) * np.exp(-tt / 0.028)
    grit = rng.standard_normal(n) * np.exp(-tt / 0.018) * 0.45
    sig = (thump + grit) * amp
    L[i0:i0 + n] += sig * (0.55 - 0.40 * pan)
    R[i0:i0 + n] += sig * (0.55 + 0.40 * pan)


def synthesize_parte1_soundtrack(wav_path: Path, durations=(18.0, 10.0, 14.0, 20.0)):
    """Sintetiza a trilha + sonoplastia completa de 62 s sincronizada com as 4 cenas."""
    d1, d2, d3, d4 = durations
    t_c1_end = d1
    t_c2_end = d1 + d2
    t_c3_end = d1 + d2 + d3
    total_s = d1 + d2 + d3 + d4
    N = int(round(total_s * SR))
    t = np.arange(N) / float(SR)
    rng = np.random.default_rng(1921)

    L = np.zeros(N, dtype=np.float64)
    R = np.zeros(N, dtype=np.float64)

    # 1. CAMA MUSICAL DOCUMENTAL GRAVE E ÉPICA (D menor pentatônico / drone de cordas graves)
    drone_d2 = np.sin(2 * math.pi * 73.42 * t) * 0.14 + np.sin(2 * math.pi * 146.83 * t + 0.4) * 0.06
    drone_a2 = np.sin(2 * math.pi * 110.00 * t + 1.1) * 0.09 + np.sin(2 * math.pi * 220.00 * t) * 0.03
    drone_f2 = np.sin(2 * math.pi * 87.31 * t) * 0.07 * np.clip(np.sin(2 * math.pi * 0.04 * t), 0.0, 1.0)
    swell = 0.65 + 0.35 * np.sin(2 * math.pi * 0.075 * t - 0.5)
    # Crescendo final no encerramento (Cena 04 Plano 3)
    cresc = 1.0 + 0.55 * _env_window(t, t_c3_end + 13.0, total_s, fade_in=3.0, fade_out=1.5)
    music = (drone_d2 + drone_a2 + drone_f2) * swell * cresc
    master_fade = np.clip(t / 1.2, 0.0, 1.0) * np.clip((total_s - t) / 1.8, 0.0, 1.0)
    L += music * master_fade * 0.88
    R += music * master_fade * 0.92

    # 2. CENA 01 (0 -> 18 s): VENTO DA SAVANA DE Ọ̀YỌ́-ILÉ + CAPIM SECO + TAMBOR DISTANTE
    nL1 = _pink_noise(N, rng)
    nR1 = _pink_noise(N, rng)
    wind_L = _bandpass(nL1, 140.0, 680.0) * (0.55 + 0.45 * np.sin(2 * math.pi * 0.16 * t))
    wind_R = _bandpass(nR1, 160.0, 720.0) * (0.55 + 0.45 * np.sin(2 * math.pi * 0.16 * t + 0.7))
    grass_shimmer = _bandpass(_pink_noise(N, rng), 1800.0, 5400.0) * 0.12
    env_c1 = _env_window(t, 0.0, t_c1_end + 1.2, fade_in=1.0, fade_out=1.2)
    L += (wind_L * 0.34 + grass_shimmer) * env_c1
    R += (wind_R * 0.34 + grass_shimmer * 0.9) * env_c1
    for dt_hit in (2.5, 6.2, 10.8, 14.5, 17.2):
        _add_drum_hit(L, R, dt_hit, freq_start=102.0, freq_end=58.0, amp=0.22, pan=-0.15)

    # 3. CENA 02 (18 -> 28 s): CAVALARIA ẸṢỌ́ EM GALOPE + TAMBORES DE GUERRA + 1º TROVÃO AO LONGE
    # 5 cavalos galopando em cadência de 4 tempos (18.0 -> 24.0 s, Plano 1!)
    horse_offsets = [(0.00, 0.0), (0.09, -0.55), (0.17, 0.55), (0.26, -0.82), (0.34, 0.80)]
    cur_t = t_c1_end + 0.12
    stride = 0.38
    while cur_t < t_c1_end + 6.05:
        for h_off, h_pan in horse_offsets:
            for beat in (0.0, 0.075, 0.16, 0.25):
                _add_hoof_thud(L, R, cur_t + h_off + beat, rng, amp=0.14 if abs(h_pan) < 0.6 else 0.09, pan=h_pan)
        cur_t += stride

    # Percussão tribal tensa durante a carga da cavalaria
    for k in range(14):
        tk = t_c1_end + 0.3 + k * 0.65
        if tk < t_c2_end - 0.5:
            _add_drum_hit(L, R, tk, freq_start=132.0 if k % 2 == 0 else 96.0, freq_end=64.0, amp=0.34, pan=(0.3 if k % 2 else -0.3))
    # Vento forte + primeiro trovão distante no Plano 2 (frame 216 -> 18 + 9.0 = 27.0 s!)
    _add_thunder_strike(L, R, t_c1_end + 8.8, rng, strength=0.45, pan=0.35)

    # 4. CENA 03 (28 -> 42 s): TEMPESTADE DE ṢÀNGÓ — CHUVA + RAIO NA TERRA + CHUVA DE ẸDUN ÀRÁ + FOGO + RAIOS!
    env_c3 = _env_window(t, t_c2_end - 0.4, t_c3_end + 0.6, fade_in=0.5, fade_out=0.7)
    rain_L = _bandpass(_pink_noise(N, rng), 650.0, 7200.0) * 0.36
    rain_R = _bandpass(_pink_noise(N, rng), 650.0, 7200.0) * 0.36
    storm_wind = _bandpass(_pink_noise(N, rng), 90.0, 420.0) * (0.32 + 0.20 * np.sin(2 * math.pi * 0.35 * t))
    L += (rain_L + storm_wind) * env_c3
    R += (rain_R + storm_wind * 0.95) * env_c3

    # Raio colossal atingindo a terra EXATAMENTE no frame 72 (t = 28 + 3.0 s = 31.0 s)!
    _add_thunder_strike(L, R, t_c2_end + 2.95, rng, strength=1.15, pan=0.0)

    # Chuva de Ẹdun Àrá em fogo (Plano 2: 32.5 -> 36.5 s): impactos flamejantes no solo!
    for idx_m, dt_m in enumerate((4.8, 5.4, 6.1, 6.7, 7.3, 8.0)):
        _add_drum_hit(L, R, t_c2_end + dt_m, freq_start=150.0, freq_end=45.0, amp=0.42, pan=(-0.5 + 0.2 * idx_m))

    # Fogo crepitante da Ẹdun Àrá em chamas (31.0 -> 42.0 s)
    env_edun_fire = _env_window(t, t_c2_end + 3.0, t_c3_end + 0.3, fade_in=0.4, fade_out=0.5)
    fire_roar = _bandpass(_pink_noise(N, rng), 85.0, 520.0) * 0.30
    crackle_imp = (rng.random(N) > 0.9985).astype(np.float64) * rng.uniform(-1.0, 1.0, N)
    crackle = _bandpass(crackle_imp, 1600.0, 6800.0) * 0.85
    L += (fire_roar + crackle) * env_edun_fire
    R += (fire_roar * 0.95 + crackle * 0.8) * env_edun_fire

    # Raios fortes flanqueando a sombra de Ṣàngó no Plano 3 (frame 240 -> +10.0 s e frame 294 -> +12.25 s)!
    _add_thunder_strike(L, R, t_c2_end + 9.95, rng, strength=0.85, pan=-0.65)
    _add_thunder_strike(L, R, t_c2_end + 12.15, rng, strength=1.10, pan=0.62)

    # 5. CENA 04 (42 -> 62 s): PALÁCIO ÀÀFIN + TRAGÉDIA DO INCÊNDIO + ENCERRAMENTO ÉPICO!
    # Plano 1 (42 -> 49.5 s): Braseiros suaves + tambor real majestoso
    env_c4_p1 = _env_window(t, t_c3_end, t_c3_end + 7.6, fade_in=0.5, fade_out=0.4)
    L += (fire_roar * 0.45 + crackle * 0.45) * env_c4_p1
    R += (fire_roar * 0.45 + crackle * 0.45) * env_c4_p1
    for dt_r in (0.6, 2.2, 3.8, 5.4, 6.8):
        _add_drum_hit(L, R, t_c3_end + dt_r, freq_start=112.0, freq_end=55.0, amp=0.38, pan=0.0)

    # Plano 2 (49.5 -> 55.5 s): INCÊNDIO COLOSSAL DO PALÁCIO!
    env_c4_fire = _env_window(t, t_c3_end + 7.4, total_s, fade_in=0.25, fade_out=2.2)
    inferno_roar = _bandpass(_pink_noise(N, rng), 60.0, 480.0) * 0.62
    inferno_crackle = _bandpass((rng.random(N) > 0.9972).astype(np.float64) * rng.uniform(-1.0, 1.0, N), 1400.0, 7200.0) * 1.05
    L += (inferno_roar + inferno_crackle) * env_c4_fire
    R += (inferno_roar * 0.96 + inferno_crackle * 0.92) * env_c4_fire
    # Impacto dramático no corte para o incêndio (49.5 s) e batida final monumental (59.5 s)
    _add_drum_hit(L, R, t_c3_end + 7.5, freq_start=92.0, freq_end=38.0, amp=0.72, pan=0.0)
    _add_drum_hit(L, R, total_s - 2.6, freq_start=86.0, freq_end=36.0, amp=0.68, pan=0.0)

    # Soft-clipping analógico suave (tanh) + normalização segura (-1.5 dBFS)
    L = np.tanh(L * 1.15)
    R = np.tanh(R * 1.15)
    peak = max(np.max(np.abs(L)), np.max(np.abs(R)), 1e-6)
    gain = 0.84 / peak
    stereo = np.stack([L * gain, R * gain], axis=1)
    pcm = np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16)

    wav_path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    print(f"✓ Sonoplastia 48 kHz estéreo gerada ({total_s:.1f} s): {wav_path}", flush=True)


def probe_duration(video_path: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", str(video_path),
        ],
        text=True,
    ).strip()
    return float(out)


def assemble_master_mp4(scene_paths, out_mp4: Path, add_title=True):
    durations = [probe_duration(p) for p in scene_paths]
    total_s = sum(durations)
    print(f"Durações detectadas: {[round(d, 2) for d in durations]} -> Total = {total_s:.2f} s", flush=True)

    wav_path = out_mp4.with_suffix(".wav")
    synthesize_parte1_soundtrack(wav_path, tuple(durations))

    # Monta concatização com resolução/fps normalizados (24 fps, 1280x720) + fade-in/out + título dourado!
    inputs = []
    for p in scene_paths:
        inputs.extend(["-i", str(p)])
    inputs.extend(["-i", str(wav_path)])

    filter_parts = []
    concat_in = []
    for idx in range(len(scene_paths)):
        filter_parts.append(
            f"[{idx}:v]scale=1280:720:force_original_aspect_ratio=decrease,"
            f"pad=1280:720:(ow-iw)/2:(oh-ih)/2,fps=24,setsar=1,format=yuv420p[v{idx}]"
        )
        concat_in.append(f"[v{idx}]")

    v_chain = f"{''.join(concat_in)}concat=n={len(scene_paths)}:v=1:a=0[vcat]"
    filter_parts.append(v_chain)

    # Fade-in 0,5 s no início + fade-out 1,2 s no final
    fade_out_start = max(0.0, total_s - 1.2)
    title_start = max(0.0, total_s - 5.5)
    title_end = max(0.0, total_s - 0.6)

    post = f"[vcat]fade=t=in:st=0:d=0.5,fade=t=out:st={fade_out_start:.2f}:d=1.2"
    if add_title:
        # Tipografia cinematográfica serifada dourada (#DECAB3) sobre o céu do Plano 3 da Cena 04!
        font_opt = ""
        for fc in (
            "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
            "C:/Windows/Fonts/georgiab.ttf",
            "C:/Windows/Fonts/timesbd.ttf",
        ):
            if Path(fc).exists():
                esc = fc.replace(":", "\\:")
                font_opt = f"fontfile='{esc}':"
                break
        alpha_expr = (
            f"if(lt(t,{title_start:.2f}),0,"
            f"if(lt(t,{title_start+0.9:.2f}),(t-{title_start:.2f})/0.9,"
            f"if(lt(t,{title_end-0.8:.2f}),1,"
            f"if(lt(t,{title_end:.2f}),({title_end:.2f}-t)/0.8,0))))"
        )
        post += (
            f",drawtext={font_opt}text='OYO-ILE  |  O REI SANGO':"
            f"fontcolor=0xDECAB3:fontsize=54:x=(w-text_w)/2:y=88:"
            f"shadowcolor=0x000000@0.78:shadowx=3:shadowy=3:alpha='{alpha_expr}'"
            f",drawtext={font_opt}text='PARTE 1  -  A ASCENSAO DO QUARTO ALAAFIN':"
            f"fontcolor=0xF2CFA8:fontsize=24:x=(w-text_w)/2:y=158:"
            f"shadowcolor=0x000000@0.78:shadowx=2:shadowy=2:alpha='{alpha_expr}'"
        )
    post += "[vout]"
    filter_parts.append(post)

    audio_idx = len(scene_paths)
    cmd = [
        "ffmpeg", "-y",
        *inputs,
        "-filter_complex", ";".join(filter_parts),
        "-map", "[vout]",
        "-map", f"{audio_idx}:a",
        "-c:v", "libx264", "-profile:v", "high", "-pix_fmt", "yuv420p",
        "-crf", "17", "-preset", "medium",
        "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
        "-movflags", "+faststart",
        str(out_mp4),
    ]
    print("Executando FFmpeg Master Assembly...", flush=True)
    subprocess.run(cmd, check=True)
    print(f"✓ MP4 FINAL COMPLETO DA PARTE 1 PRONTO: {out_mp4}", flush=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cena01", required=True)
    p.add_argument("--cena02", required=True)
    p.add_argument("--cena03", required=True)
    p.add_argument("--cena04", required=True)
    p.add_argument("--out", default="output/parte1_oyo_ile_sango_completo.mp4")
    p.add_argument("--no-title", action="store_true")
    args = p.parse_args()

    scenes = [Path(args.cena01), Path(args.cena02), Path(args.cena03), Path(args.cena04)]
    for sp in scenes:
        if not sp.exists():
            raise FileNotFoundError(f"Cena não encontrada: {sp}")
    out_mp4 = Path(args.out)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    assemble_master_mp4(scenes, out_mp4, add_title=not args.no_title)


if __name__ == "__main__":
    main()

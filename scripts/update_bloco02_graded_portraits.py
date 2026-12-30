"""
Gera instantaneamente em alta qualidade (1280x720 @ 24 fps, CRF 16, yuv420p, timescale 24000)
os planos 2.5D com o NOVO COLOR GRADING ENVELHECIDO (`estilo.md`) de:
  1. Princesa Torôsi (Cena 06 Plano 3: 10,0 s = 240 frames, push-in suave estilo.md 3,2%/s)
  2. Aláàfin Ṣàngó (Cena 08 Plano 4: 11,0 s = 264 frames, push-in suave estilo.md 3,2%/s)
E atualiza `output/bloco02_final/cena06.mp4` imediatamente!
"""
import subprocess
from pathlib import Path

ROOT = Path(r"e:\teste 2 d")
OUT = ROOT / "output" / "bloco02_final"
P_TOROSI = ROOT / "assets_3d" / "portraits_25d" / "portrait_torosi_nupe.jpg"
P_SANGO = ROOT / "assets_3d" / "portraits_25d" / "portrait_sango_torosi_moment.jpg"


def render_25d_pushin(img_path: Path, out_mp4: Path, n_frames: int, pan_dir: int = 1):
    # Push-in cinematográfico lento (escala 1.00 -> 1.11 em 10-11 s, ~1%/s zoom linear suave + micro pan!)
    # Upscale interno para 3840x2160 antes do zoompan para eliminar qualquer jitter subpixel!
    vf = (
        f"scale=3840:2160:flags=lanczos,"
        f"zoompan=z='1.0+0.105*on/{n_frames}':"
        f"x='iw/2-(iw/zoom/2)+({pan_dir})*(on/{n_frames}-0.5)*48':"
        f"y='ih/2-(ih/zoom/2)-12*(on/{n_frames})':"
        f"d={n_frames}:s=1280x720:fps=24"
    )
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-loop", "1", "-i", str(img_path),
        "-vf", vf,
        "-frames:v", str(n_frames),
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", "-preset", "medium",
        "-g", "24", "-video_track_timescale", "24000", "-movflags", "+faststart",
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True)
    print(f"OK 2.5D graded clip: {out_mp4} ({n_frames} frames)", flush=True)


def main():
    tmp = OUT / "_tmp_graded"
    tmp.mkdir(parents=True, exist_ok=True)

    torosi_clip = tmp / "cena06_p3_torosi_graded.mp4"
    sango_clip = tmp / "cena08_p4_sango_graded.mp4"

    render_25d_pushin(P_TOROSI, torosi_clip, n_frames=240, pan_dir=1)   # 10,0 s
    render_25d_pushin(P_SANGO, sango_clip, n_frames=264, pan_dir=-1)    # 11,0 s

    # Atualiza Cena 06 imediatamente: mantém Planos 1 e 2 originais (0..19 s = 456 frames) + Torôsi graded (10 s)!
    c06_orig = OUT / "cena06.mp4"
    c06_p12 = tmp / "cena06_p12_orig.mp4"
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error",
        "-i", str(c06_orig), "-t", "19.0",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", "-preset", "medium",
        "-g", "24", "-video_track_timescale", "24000", "-an", str(c06_p12),
    ], check=True)

    lst = tmp / "list_c06.txt"
    lst.write_text(
        f"file '{c06_p12.as_posix()}'\nfile '{torosi_clip.as_posix()}'\n",
        encoding="utf-8",
    )
    c06_new = tmp / "cena06_graded.mp4"
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
        "-i", str(lst), "-c", "copy", "-movflags", "+faststart", str(c06_new),
    ], check=True)
    c06_new.replace(c06_orig)
    print(f"UPDATED cena06.mp4 with aged Torosi portrait -> {c06_orig}", flush=True)


if __name__ == "__main__":
    main()

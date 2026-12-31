"""
Aplica os 5 trechos cirúrgicos renderizados em Cycles HD (`cena09_p1_fix.mp4`, `cena09_p3_fix.mp4`,
`cena10_p2_fix.mp4`, `cena12_p1_fix.mp4`, `cena12_p3_fix.mp4`) sobre as cenas já validadas do Bloco 03,
mantendo 100% intacto todo o restante (Àjàká, Ọlọ́wù, Exílio, Cena 11 inteira, Ṣàngó no Fogo, Cena 13 inteira)
e remonta `output/bloco03_final/bloco03_ascensao_quarto_alaafin_master_limpo.mp4` (150,00 s exatos) + 3 stems WAV 48 kHz!
"""
import argparse
import shutil
import subprocess
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def run(cmd):
    subprocess.run(cmd, check=True)


def extract_frames_clip(src: Path, dst: Path, start_frame: int, num_frames: int, fps: int = 24):
    """Extrai trecho exato em quadros (0-indexed: start_frame até start_frame+num_frames-1) em H.264 compatível."""
    end_frame_excl = start_frame + num_frames
    vf = f"select='between(n,{start_frame},{end_frame_excl - 1})',setpts=PTS-STARTPTS"
    run([
        "ffmpeg", "-y", "-loglevel", "error",
        "-i", str(src),
        "-vf", vf,
        "-vsync", "vfr",
        "-r", str(fps),
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17", "-preset", "medium",
        "-g", str(fps),
        "-video_track_timescale", str(fps * 1000),
        "-movflags", "+faststart",
        str(dst),
    ])


def concat_clips(clips, out_mp4: Path):
    lst = out_mp4.with_suffix(".concat.txt")
    lst.write_text("\n".join(f"file '{c.resolve().as_posix()}'" for c in clips) + "\n", encoding="utf-8")
    run([
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "concat", "-safe", "0", "-i", str(lst),
        "-c", "copy", "-movflags", "+faststart",
        str(out_mp4),
    ])
    lst.unlink(missing_ok=True)


def probe_info(mp4: Path):
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-count_frames", "-show_entries", "stream=width,height,nb_read_frames:format=duration",
        "-of", "default=noprint_wrappers=1", str(mp4),
    ], text=True)
    return " | ".join(line.strip() for line in out.strip().splitlines())


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--fix-dir", default="output/bloco03_fix_dl")
    p.add_argument("--final-dir", default="output/bloco03_final")
    args = p.parse_args()

    fix_dir = (PROJECT_ROOT / args.fix_dir).resolve()
    final_dir = (PROJECT_ROOT / args.final_dir).resolve()
    tmp_dir = final_dir / "_splice_tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    # Backup v1 antes de sobrescrever
    bak_dir = final_dir / "_backup_v1"
    bak_dir.mkdir(parents=True, exist_ok=True)
    for sc in ("cena09.mp4", "cena10.mp4", "cena12.mp4"):
        src = final_dir / sc
        bak = bak_dir / sc
        if src.exists() and not bak.exists():
            shutil.copy2(src, bak)

    # 1. CENA 09 (792 f = 33 s): P1 fix (f1..216) + P2 v1 Àjàká (f217..456 = 0-idx 216, 240 f) + P3 fix (f457..792)
    c09_p2 = tmp_dir / "cena09_p2_ajaka_v1.mp4"
    extract_frames_clip(bak_dir / "cena09.mp4", c09_p2, start_frame=216, num_frames=240)
    concat_clips([fix_dir / "cena09_p1_fix.mp4", c09_p2, fix_dir / "cena09_p3_fix.mp4"], final_dir / "cena09.mp4")
    print("[OK] cena09.mp4:", probe_info(final_dir / "cena09.mp4"))

    # 2. CENA 10 (816 f = 34 s): P1 v1 Ọlọ́wù (0-idx 0, 288 f) + P2 fix Mantaflow (216 f) + P3 v1 Exílio (0-idx 504, 312 f)
    c10_p1 = tmp_dir / "cena10_p1_olowu_v1.mp4"
    c10_p3 = tmp_dir / "cena10_p3_exilio_v1.mp4"
    extract_frames_clip(bak_dir / "cena10.mp4", c10_p1, start_frame=0, num_frames=288)
    extract_frames_clip(bak_dir / "cena10.mp4", c10_p3, start_frame=504, num_frames=312)
    concat_clips([c10_p1, fix_dir / "cena10_p2_fix.mp4", c10_p3], final_dir / "cena10.mp4")
    print("[OK] cena10.mp4:", probe_info(final_dir / "cena10.mp4"))

    # 3. CENA 12 (696 f = 29 s): P1 fix Batalha Mantaflow (240 f) + P2 v1 Ṣàngó Fogo (0-idx 240, 264 f) + P3 fix Fuga Mantaflow (192 f)
    c12_p2 = tmp_dir / "cena12_p2_sango_v1.mp4"
    extract_frames_clip(bak_dir / "cena12.mp4", c12_p2, start_frame=240, num_frames=264)
    concat_clips([fix_dir / "cena12_p1_fix.mp4", c12_p2, fix_dir / "cena12_p3_fix.mp4"], final_dir / "cena12.mp4")
    print("[OK] cena12.mp4:", probe_info(final_dir / "cena12.mp4"))

    # 4. Remonta Master Limpo (150,00 s) + 3 Stems WAV 48 kHz
    run([
        "python", str(PROJECT_ROOT / "scripts" / "build_bloco03_sound_and_master.py"),
        "--cena09", str(final_dir / "cena09.mp4"),
        "--cena10", str(final_dir / "cena10.mp4"),
        "--cena11", str(final_dir / "cena11.mp4"),
        "--cena12", str(final_dir / "cena12.mp4"),
        "--cena13", str(final_dir / "cena13.mp4"),
        "--out", str(final_dir / "bloco03_ascensao_quarto_alaafin_master_limpo.mp4"),
        "--stem-dir", str(final_dir),
    ])
    shutil.rmtree(tmp_dir, ignore_errors=True)
    print("[DONE] Master Limpo Bloco 03 v2:", probe_info(final_dir / "bloco03_ascensao_quarto_alaafin_master_limpo.mp4"))


if __name__ == "__main__":
    main()

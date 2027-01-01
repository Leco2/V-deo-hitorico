"""
Aplica o Color Grading Cinematográfico Envelhecido (`estilo.md`) aos 2 novos Retratos 2.5D do BLOCO 05:
- Ọya em Irá (`portrait_oya_ira.jpg`)
- Ṣàngó em Remorso e Transcendência / Ọba Kòso (`portrait_sango_oba_koso.jpg`)
Mantém a paleta bipolar do estilo.md (pele/pano quente ~4.076 K × céu tempestuoso azul-ardósia #0F1B29/#4B627A),
contém vermelhos digitais, adiciona pátina documental, vinheta óptica 20% e grão fino 35 mm.
"""
import shutil
from pathlib import Path
import numpy as np
from PIL import Image

PROJECT_ROOT = Path(r"e:\teste 2 d")
PORTRAIT_DIR = PROJECT_ROOT / "assets_3d" / "portraits_25d"
ART_DIR = Path(r"C:\Users\Administrador\.gemini\antigravity\brain\f5866001-f7fc-4556-b845-16886671e2e2")


def grade_storm_documentary(img_rgb: np.ndarray, mode: str = "oya", seed: int = 501) -> np.ndarray:
    x = img_rgb.astype(np.float32) / 255.0
    h, w, _ = x.shape
    lin = np.power(np.clip(x, 0.0, 1.0), 2.2)
    luma = (0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2])[..., None]

    # Contenção seletiva de vermelhos/corais vibrantes (remove aspecto moderno)
    red_ex = np.clip(lin[..., 0] - np.maximum(lin[..., 1], lin[..., 2]), 0.0, 1.0)[..., None]
    lin[..., 0:1] = lin[..., 0:1] - red_ex * 0.25
    lin[..., 1:2] = lin[..., 1:2] + red_ex * 0.05

    # Dessaturação documental controlada preservando o eixo quente × azul-ardósia
    sat = 0.70 if mode == "oya" else 0.74
    lin = luma + (lin - luma) * sat

    if mode == "oya":
        # Ọya ao crepúsculo tempestuoso: pele/pano ocre-vinho aquecido ~4.076 K × céu ardósia sóbrio
        gain = np.array([1.09, 0.99, 0.80], dtype=np.float32)
        shadow_tint = np.array([0.014, 0.013, 0.014], dtype=np.float32)
        veil_color = np.array([0.22, 0.18, 0.15], dtype=np.float32)
        veil_amt = 0.045
        exp_mul = 0.92
    else:
        # Ṣàngó (Ọba Kòso) sob tempestade noturna: mantém reflexo frio azul-prata no céu/rosto + calor sutil nas sombras!
        gain = np.array([1.06, 0.99, 0.88], dtype=np.float32)
        shadow_tint = np.array([0.010, 0.012, 0.016], dtype=np.float32)
        veil_color = np.array([0.14, 0.14, 0.15], dtype=np.float32)
        veil_amt = 0.032
        exp_mul = 0.95

    lin = lin * gain * exp_mul
    lin = lin / (1.0 + 0.16 * lin) * 1.10
    sh_mask = np.power(np.clip(1.0 - luma * 1.7, 0.0, 1.0), 1.6)
    lin = lin + shadow_tint * sh_mask
    lin = lin * (1.0 - veil_amt) + veil_color * veil_amt

    out = np.power(np.clip(lin, 0.0, 1.0), 1.0 / 2.2)
    out = np.clip(0.024 + 0.955 * (out + 0.040 * np.sin((out - 0.5) * np.pi)), 0.0, 1.0)

    # Vinheta óptica documental ~20%
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xx / max(1, w - 1) - 0.5) * 2.0
    ny = (yy / max(1, h - 1) - 0.5) * 2.0
    r2 = nx * nx + ny * ny
    vig = np.clip(1.0 - 0.21 * np.power(np.clip(r2 - 0.22, 0.0, 2.0), 1.35), 0.62, 1.0)[..., None]
    out = out * vig

    # Grão fino orgânico de película 35 mm
    rng = np.random.default_rng(seed)
    grain = rng.normal(0.0, 0.014, size=(h, w, 1)).astype(np.float32)
    out = np.clip(out + grain, 0.0, 1.0)
    return (out * 255.0 + 0.5).astype(np.uint8)


def main():
    jobs = [
        (
            ART_DIR / "portrait_oya_ira_raw_1798766217145.jpg",
            "portrait_oya_ira.jpg",
            "b05_graded_oya_estilo_md.png",
            "oya",
            501,
        ),
        (
            ART_DIR / "portrait_sango_oba_koso_raw_v2_1798766249314.jpg",
            "portrait_sango_oba_koso.jpg",
            "b05_graded_sango_oba_koso_estilo_md.png",
            "sango_koso",
            502,
        ),
    ]
    PORTRAIT_DIR.mkdir(parents=True, exist_ok=True)
    for raw_src, dst_name, art_name, mode, seed in jobs:
        bak = PORTRAIT_DIR / dst_name.replace(".jpg", "_raw_backup.jpg")
        shutil.copy2(raw_src, bak)
        raw_im = Image.open(raw_src).convert("RGB")
        graded = Image.fromarray(grade_storm_documentary(np.array(raw_im), mode=mode, seed=seed))
        dst = PORTRAIT_DIR / dst_name
        graded.save(dst, quality=95)
        graded.save(ART_DIR / art_name)
        print(f"GRADED OK: {dst} ({graded.size})", flush=True)


if __name__ == "__main__":
    main()

"""
Color Grading Cinematográfico Envelhecido (Estilo Documentário / estilo.md) para os retratos 2.5D
de Princesa Torôsi e Aláàfin Ṣàngó — casa 100% com a paleta quente-ocre envelhecida das cenas Blender!

Transformação aplicada (padrão estilo.md):
- Dessaturação controlada (-34% global + contenção seletiva de vermelhos/corais vibrantes)
- Patina quente amarelada/terracota (~4.076 K, meios-tons #856B56, altas luzes #DECAB3)
- Pretos cinematográficos levantados em sépia/âmbar escuro (#261B16) com véu atmosférico sutil
  (elimina pretos digitais duros e céus azulados modernos!)
- Grão orgânico fino de película 35 mm + vinheta óptica suave de 20%
"""
from pathlib import Path
import shutil
import numpy as np
from PIL import Image

PROJECT_ROOT = Path(r"e:\teste 2 d")
PORTRAIT_DIR = PROJECT_ROOT / "assets_3d" / "portraits_25d"
ART_DIR = Path(r"C:\Users\Administrador\.gemini\antigravity\brain\f5866001-f7fc-4556-b845-16886671e2e2")


def grade_aged_documentary(img_rgb: np.ndarray, mode: str = "torosi", seed: int = 42) -> np.ndarray:
    """Aplica color grading envelhecido coerente com as cenas Cycles do Bloco 02."""
    x = img_rgb.astype(np.float32) / 255.0
    h, w, _ = x.shape

    # 1. Lineariza aproximadamente (gamma 2.2) para grading fotográfico limpo
    lin = np.power(np.clip(x, 0.0, 1.0), 2.2)

    # 2. Luminância perceptual Rec.709
    luma = (0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2])[..., None]

    # 3. Contenção seletiva de vermelhos/corais super-saturados (tira cara de foto colorida moderna!)
    red_excess = np.clip(lin[..., 0] - np.maximum(lin[..., 1], lin[..., 2]), 0.0, 1.0)[..., None]
    lin[..., 0:1] = lin[..., 0:1] - red_excess * 0.24
    lin[..., 1:2] = lin[..., 1:2] + red_excess * 0.06

    # 4. Dessaturação documental histórica (mantém cor nobre, sem vibrância digital)
    sat = 0.62 if mode == "torosi" else 0.66
    lin = luma + (lin - luma) * sat

    # 5. Balanço de cor quente/envelhecido (~4.076 K, casando com o ocre-dourado do Blender!)
    if mode == "torosi":
        # Torôsi está na savana ao entardecer (Cena 06): aquece o céu frio para poeira ocre-âmbar mantendo nitidez nos olhos!
        gain = np.array([1.15, 0.99, 0.68], dtype=np.float32)
        shadow_tint = np.array([0.026, 0.017, 0.009], dtype=np.float32)
        veil_color = np.array([0.34, 0.23, 0.12], dtype=np.float32)
        veil_amt = 0.072
        exp_mul = 0.93
    else:
        # Ṣàngó está à noite sob luz de tocha/lamparina (Cena 08): âmbar antigo + contraste fílmico profundo sem lavar os pretos!
        gain = np.array([1.14, 1.00, 0.72], dtype=np.float32)
        shadow_tint = np.array([0.015, 0.011, 0.007], dtype=np.float32)
        veil_color = np.array([0.28, 0.19, 0.10], dtype=np.float32)
        veil_amt = 0.042
        exp_mul = 0.95

    lin = lin * gain * exp_mul

    # 6. Roll-off fílmico nas altas luzes (evita pele estourada) + levantamento de sombras envelhecidas
    lin = lin / (1.0 + 0.18 * lin) * 1.12
    # Máscara de sombras (1 nas sombras, 0 nas altas luzes)
    sh_mask = np.power(np.clip(1.0 - luma * 1.6, 0.0, 1.0), 1.6)
    lin = lin + shadow_tint * sh_mask

    # 7. Véu atmosférico suave em tom ocre envelhecido (une retrato e ambiente 3D!)
    lin = lin * (1.0 - veil_amt) + veil_color * veil_amt

    # 8. Retorno para sRGB + curva S suave de película antiga
    out = np.power(np.clip(lin, 0.0, 1.0), 1.0 / 2.2)
    # Suave contraste fílmico sem esmagar sombras
    out = np.clip(0.03 + 0.95 * (out + 0.045 * np.sin((out - 0.5) * np.pi)), 0.0, 1.0)

    # 9. Vinheta óptica documental (estilo.md: queda ~20% nas bordas)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xx / max(1, w - 1) - 0.5) * 2.0
    ny = (yy / max(1, h - 1) - 0.5) * 2.0
    r2 = nx * nx + ny * ny
    vig = np.clip(1.0 - 0.22 * np.power(np.clip(r2 - 0.22, 0.0, 2.0), 1.35), 0.62, 1.0)[..., None]
    out = out * vig

    # 10. Grão fino orgânico de película 35 mm (envelhecimento natural sem cara de IA!)
    rng = np.random.default_rng(seed)
    grain = rng.normal(0.0, 0.015, size=(h, w, 1)).astype(np.float32)
    out = np.clip(out + grain, 0.0, 1.0)

    return (out * 255.0 + 0.5).astype(np.uint8)


def main():
    pairs = [
        ("portrait_torosi_nupe.jpg", "torosi", 101),
        ("portrait_sango_torosi_moment.jpg", "sango", 202),
    ]
    panels = []
    for fname, mode, seed in pairs:
        src = PORTRAIT_DIR / fname
        bak = PORTRAIT_DIR / fname.replace(".jpg", "_raw_backup.jpg")
        if not bak.exists():
            shutil.copy2(src, bak)
        raw_im = Image.open(bak).convert("RGB")
        raw_arr = np.array(raw_im)
        graded_arr = grade_aged_documentary(raw_arr, mode=mode, seed=seed)
        graded_im = Image.fromarray(graded_arr)
        graded_im.save(src, quality=95)
        graded_im.save(ART_DIR / f"graded_{mode}_estilo_md.png")
        print(f"GRADED OK: {src}", flush=True)

        # Monta par lado a lado (Antes | Depois) em 640x360 cada -> 1280x360
        row = Image.new("RGB", (1280, 360))
        row.paste(raw_im.resize((640, 360), Image.Resampling.LANCZOS), (0, 0))
        row.paste(graded_im.resize((640, 360), Image.Resampling.LANCZOS), (640, 0))
        panels.append(row)

    sheet = Image.new("RGB", (1280, 720))
    sheet.paste(panels[0], (0, 0))
    sheet.paste(panels[1], (0, 360))
    out_sheet = ART_DIR / "comparativo_color_grading_torosi_sango.png"
    sheet.save(out_sheet)
    print(f"SAVED_SHEET: {out_sheet}", flush=True)


if __name__ == "__main__":
    main()

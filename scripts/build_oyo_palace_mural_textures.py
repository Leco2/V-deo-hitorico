"""
Gera texturas 2K (2048x1024) historicamente fiéis dos muros sagrados do Palácio de Ọ̀yọ́ (Ààfin):
- Reboco laterítico marrom-terracota desgastado pela chuva e rachaduras naturais;
- Pintura tradicional em caulim branco (*efun*) e ocre/marrom escuro (*osùn*/barro queimado):
  faixas geométricas Yorùbá (chevrons, losangos, escamas), silhuetas estilizadas de guerreiros
  com escudos e lanças, cavaleiros *Ẹṣọ́* de Ọ̀yọ́ e emblemas do machado duplo (*Oṣé Ṣàngó*) em
  baixo-relevo desgastado pelo tempo!
Salva em `assets_3d/textures_oyo/oyo_palace_mural_diff.png` e `oyo_palace_mural_bump.png`.
"""
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = PROJECT_ROOT / "assets_3d" / "textures_oyo"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def _draw_warrior_figure(draw_w, draw_b, cx, cy, scale=1.0, has_horse=False):
    """Desenha silhueta tradicional africana (estilo mural de barro/efun de Ọ̀yọ́/Abomey/Ifẹ̀) de guerreiro ou cavaleiro."""
    s = scale
    if has_horse:
        # Corpo estilizado do cavalo de guerra de Ọ̀yọ́ (marrom escuro + contorno branco efun)
        body = [
            (cx - 58*s, cy + 12*s), (cx + 46*s, cy + 8*s), (cx + 68*s, cy - 34*s),
            (cx + 88*s, cy - 28*s), (cx + 68*s, cy - 6*s), (cx + 52*s, cy + 36*s),
            (cx - 52*s, cy + 38*s), (cx - 72*s, cy + 56*s),
        ]
        draw_w.polygon(body, fill=235)
        draw_b.polygon(body, fill=195)
        # Pernas do cavalo em marcha
        for lx, dx in ((-44, -14), (-26, 8), (28, -8), (44, 18)):
            pts = [(cx + lx*s, cy + 32*s), (cx + (lx + dx)*s, cy + 94*s)]
            draw_w.line(pts, fill=235, width=max(3, int(9*s)))
            draw_b.line(pts, fill=190, width=max(3, int(9*s)))
        # Cavaleiro montado com coroa/elmo, escudo redondo e lança longa
        rcx, rcy = cx - 4*s, cy - 30*s
        draw_w.ellipse((rcx - 14*s, rcy - 54*s, rcx + 14*s, rcy - 24*s), fill=240)
        draw_b.ellipse((rcx - 14*s, rcy - 54*s, rcx + 14*s, rcy - 24*s), fill=205)
        torso = [(rcx - 20*s, rcy - 24*s), (rcx + 20*s, rcy - 24*s), (rcx + 14*s, rcy + 34*s), (rcx - 14*s, rcy + 34*s)]
        draw_w.polygon(torso, fill=240)
        draw_b.polygon(torso, fill=205)
        # Escudo redondo com marca tribal marrom no centro
        draw_w.ellipse((rcx - 48*s, rcy - 24*s, rcx - 8*s, rcy + 20*s), fill=242)
        draw_w.ellipse((rcx - 38*s, rcy - 14*s, rcx - 18*s, rcy + 10*s), fill=40)
        draw_b.ellipse((rcx - 48*s, rcy - 24*s, rcx - 8*s, rcy + 20*s), fill=215)
        # Lança inclinada erguida
        draw_w.line([(rcx + 16*s, rcy + 40*s), (rcx + 56*s, rcy - 108*s)], fill=245, width=max(2, int(6*s)))
        draw_b.line([(rcx + 16*s, rcy + 40*s), (rcx + 56*s, rcy - 108*s)], fill=205, width=max(2, int(6*s)))
        tip = [(rcx + 56*s, rcy - 108*s), (rcx + 48*s, rcy - 86*s), (rcx + 62*s, rcy - 88*s)]
        draw_w.polygon(tip, fill=250)
    else:
        # Guerreiro Ẹṣọ́ em pé (túnica trapezoidal, pernas firmes, escudo redondo, lança longa)
        draw_w.ellipse((cx - 15*s, cy - 92*s, cx + 15*s, cy - 60*s), fill=242)
        draw_b.ellipse((cx - 15*s, cy - 92*s, cx + 15*s, cy - 60*s), fill=205)
        # Cocar / tranças / crista guerreira
        draw_w.polygon([(cx - 12*s, cy - 88*s), (cx, cy - 114*s), (cx + 12*s, cy - 88*s)], fill=235)
        torso = [(cx - 28*s, cy - 58*s), (cx + 28*s, cy - 58*s), (cx + 34*s, cy + 32*s), (cx - 34*s, cy + 32*s)]
        draw_w.polygon(torso, fill=240)
        draw_b.polygon(torso, fill=205)
        # Padrão geométrico marrom dentro da túnica
        draw_w.line([(cx - 22*s, cy - 28*s), (cx + 22*s, cy - 28*s)], fill=35, width=max(2, int(6*s)))
        draw_w.line([(cx - 26*s, cy + 4*s), (cx + 26*s, cy + 4*s)], fill=35, width=max(2, int(6*s)))
        # Pernas
        draw_w.line([(cx - 14*s, cy + 30*s), (cx - 20*s, cy + 94*s)], fill=235, width=max(3, int(11*s)))
        draw_w.line([(cx + 14*s, cy + 30*s), (cx + 20*s, cy + 94*s)], fill=235, width=max(3, int(11*s)))
        draw_b.line([(cx - 14*s, cy + 30*s), (cx - 20*s, cy + 94*s)], fill=190, width=max(3, int(11*s)))
        draw_b.line([(cx + 14*s, cy + 30*s), (cx + 20*s, cy + 94*s)], fill=190, width=max(3, int(11*s)))
        # Braço + Escudo grande circular (branco com aro e cruz marrom)
        draw_w.ellipse((cx - 72*s, cy - 48*s, cx - 22*s, cy + 14*s), fill=245)
        draw_w.ellipse((cx - 60*s, cy - 34*s, cx - 34*s, cy + 0*s), fill=38)
        draw_w.ellipse((cx - 52*s, cy - 24*s, cx - 42*s, cy - 10*s), fill=240)
        draw_b.ellipse((cx - 72*s, cy - 48*s, cx - 22*s, cy + 14*s), fill=215)
        # Braço direito erguendo lança longa
        draw_w.line([(cx + 24*s, cy - 48*s), (cx + 52*s, cy - 22*s)], fill=238, width=max(2, int(9*s)))
        draw_w.line([(cx + 52*s, cy + 92*s), (cx + 52*s, cy - 118*s)], fill=245, width=max(2, int(6*s)))
        draw_b.line([(cx + 52*s, cy + 92*s), (cx + 52*s, cy - 118*s)], fill=205, width=max(2, int(6*s)))
        draw_w.polygon([(cx + 52*s, cy - 134*s), (cx + 42*s, cy - 104*s), (cx + 62*s, cy - 104*s)], fill=250)


def _draw_ose_sango_emblem(draw_w, draw_b, cx, cy, scale=1.0):
    """Emblema sagrado do machado duplo (Oṣé Ṣàngó) pintado em caulim branco entre os guerreiros."""
    s = scale
    draw_w.rectangle((cx - 6*s, cy - 48*s, cx + 6*s, cy + 62*s), fill=235)
    draw_b.rectangle((cx - 6*s, cy - 48*s, cx + 6*s, cy + 62*s), fill=200)
    left_wing = [(cx - 4*s, cy - 16*s), (cx - 46*s, cy - 54*s), (cx - 52*s, cy - 18*s), (cx - 38*s, cy + 16*s), (cx - 4*s, cy + 4*s)]
    right_wing = [(cx + 4*s, cy - 16*s), (cx + 46*s, cy - 54*s), (cx + 52*s, cy - 18*s), (cx + 38*s, cy + 16*s), (cx + 4*s, cy + 4*s)]
    for poly in (left_wing, right_wing):
        draw_w.polygon(poly, fill=242)
        draw_b.polygon(poly, fill=210)


def main():
    W, H = 2048, 1024
    rng = np.random.default_rng(771)

    # 1. Máscara de pigmento branco (efun) + baixo-relevo (bump)
    white_mask = Image.new("L", (W, H), 0)
    bump_mask = Image.new("L", (W, H), 128)
    dw = ImageDraw.Draw(white_mask)
    db = ImageDraw.Draw(bump_mask)

    # Faixas arquitetônicas horizontais tradicionais (topo + rodapé) em branco efun e zigue-zague!
    for y_band in (128, 162, 790, 826):
        dw.rectangle((0, y_band, W, y_band + 16), fill=225)
        db.rectangle((0, y_band, W, y_band + 16), fill=178)

    # Zigue-zague (chevrons sagrados Yorùbá) no topo e base
    step = 64
    for x in range(0, W, step):
        pts_top = [(x, 120), (x + step // 2, 54), (x + step, 120)]
        dw.line(pts_top, fill=232, width=11)
        db.line(pts_top, fill=186, width=11)
        pts_bot = [(x, 852), (x + step // 2, 922), (x + step, 852)]
        dw.line(pts_bot, fill=225, width=11)
        db.line(pts_bot, fill=182, width=11)
        # Losangos brancos intercalados
        cx_d = x + step // 2
        dw.polygon([(cx_d, 192), (cx_d + 16, 212), (cx_d, 232), (cx_d - 16, 212)], fill=215)

    # Friso central épico alternando Guerreiros Ẹṣọ́, Cavaleiros de Ọ̀yọ́ e Emblemas Oṣé Ṣàngó!
    cy_main = 515
    slots = [
        (170, "warrior"),
        (420, "ose"),
        (690, "horse"),
        (980, "warrior"),
        (1230, "ose"),
        (1500, "horse"),
        (1790, "warrior"),
        (1975, "ose"),
    ]
    for sx, kind in slots:
        if kind == "warrior":
            _draw_warrior_figure(dw, db, sx, cy_main, scale=1.52, has_horse=False)
        elif kind == "horse":
            _draw_warrior_figure(dw, db, sx, cy_main + 10, scale=1.45, has_horse=True)
        else:
            _draw_ose_sango_emblem(dw, db, sx, cy_main - 10, scale=1.25)

    # Suaviza levemente as bordas (tinta mineral aplicada à mão em parede de barro áspera!)
    white_mask = white_mask.filter(ImageFilter.GaussianBlur(radius=1.8))
    bump_mask = bump_mask.filter(ImageFilter.GaussianBlur(radius=2.6))

    wm = np.array(white_mask, dtype=np.float32) / 255.0
    bm = np.array(bump_mask, dtype=np.float32) / 255.0

    # 2. Desgaste real do tempo (erosão de chuva, descascamento da tinta branca e textura de barro marrom-laterita!)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    # Ruído multi-escala (manchas de umidade, escorridos verticais de chuva e grãos de barro)
    coarse = np.array(
        Image.fromarray((rng.uniform(0, 255, (H // 16, W // 16))).astype(np.uint8))
        .resize((W, H), Image.Resampling.BICUBIC),
        dtype=np.float32,
    ) / 255.0
    med = np.array(
        Image.fromarray((rng.uniform(0, 255, (H // 4, W // 4))).astype(np.uint8))
        .resize((W, H), Image.Resampling.BICUBIC),
        dtype=np.float32,
    ) / 255.0
    streaks = np.array(
        Image.fromarray((rng.uniform(0, 255, (H // 32, W // 3))).astype(np.uint8))
        .resize((W, H), Image.Resampling.BICUBIC),
        dtype=np.float32,
    ) / 255.0
    fine = rng.normal(0.0, 0.045, (H, W)).astype(np.float32)

    # Desgaste orgânico quebra ~28% do pigmento branco para parecer mural antigo autêntico (NUNCA estampa nova!)
    wear = np.clip((coarse * 0.55 + med * 0.30 + streaks * 0.15 - 0.18) * 1.45, 0.0, 1.0)
    # Rodapé mais escuro/sujo de terra batida e respingo de chuva
    bottom_dirt = np.clip((yy / H - 0.72) / 0.28, 0.0, 1.0)
    paint_alpha = np.clip(wm * (0.48 + 0.52 * wear) * (1.0 - 0.55 * bottom_dirt), 0.0, 0.88)

    # Cor base: barro laterítico marrom-escuro rico (#4F2B19 .. #6E3E23)
    mud_r = np.clip(0.32 + 0.12 * coarse + 0.05 * med + fine - 0.08 * bottom_dirt, 0.05, 0.65)
    mud_g = np.clip(0.17 + 0.07 * coarse + 0.03 * med + fine * 0.7 - 0.05 * bottom_dirt, 0.03, 0.42)
    mud_b = np.clip(0.10 + 0.04 * coarse + 0.02 * med + fine * 0.5 - 0.03 * bottom_dirt, 0.02, 0.28)

    # Pigmento branco mineral *efun* (creme-marfim antigo #CBBBA0, nunca branco digital puro!)
    efun_r = np.clip(0.76 + 0.06 * coarse + fine * 0.6, 0.50, 0.88)
    efun_g = np.clip(0.69 + 0.05 * coarse + fine * 0.6, 0.44, 0.82)
    efun_b = np.clip(0.57 + 0.04 * coarse + fine * 0.5, 0.36, 0.70)

    out_r = mud_r * (1.0 - paint_alpha) + efun_r * paint_alpha
    out_g = mud_g * (1.0 - paint_alpha) + efun_g * paint_alpha
    out_b = mud_b * (1.0 - paint_alpha) + efun_b * paint_alpha

    rgb = np.stack([out_r, out_g, out_b], axis=-1)
    rgb_u8 = np.clip(rgb * 255.0, 0, 255).astype(np.uint8)
    diff_path = OUT_DIR / "oyo_palace_mural_diff.png"
    Image.fromarray(rgb_u8, mode="RGB").save(diff_path)

    # Mapa de relevo (barro áspero + sulcos do baixo-relevo dos guerreiros)
    bump = np.clip(bm * 0.55 + coarse * 0.25 + med * 0.14 + fine + 0.08, 0.0, 1.0)
    bump_path = OUT_DIR / "oyo_palace_mural_bump.png"
    Image.fromarray((bump * 255.0).astype(np.uint8), mode="L").save(bump_path)
    print(f"[OK] Mural Palácio de Ọ̀yọ́ 2K salvo: {diff_path} & {bump_path}")


if __name__ == "__main__":
    main()

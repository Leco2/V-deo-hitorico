"""
Gera texturas 2K reais (2048x2048) alinhadas milimetricamente à UV de `base.obj` (MPFB2):
1. Pele fotográfica de Aláàfin Ṣàngó (`sango_oyo_diff.png` + `sango_oyo_bump.png`):
   - Base 100% fotográfica (`skin_male_african_middleage.png`), zero aspecto lavado/plástico
   - Escarificações faciais reais da terra de Ọ̀yọ́ (Àbàjà Ọ̀yọ́: 3 traços horizontais + 3 verticais curtos em CADA bochecha!)
   - Barba curta/cavanhaque guerreiro + micro-poros e rugosidade seca orgânica
2. Pele fotográfica do Guerreiro Ẹṣọ́ (`eso_oyo_diff.png` + `eso_oyo_bump.png`):
   - Escarificações Àbàjà de Ọ̀yọ́ (3 traços horizontais nas duas bochechas)
   - Cicatriz de batalha na sobrancelha/testa + barba rala + poeira laterítica vermelha nos ombros/rosto
3. Padrões reais de pelugem animal para o sistema de pelos 3D do Cycles:
   - `leopard_pelt_oyo.png`: Pele de leopardo real (Awọ Ẹkùn — símbolo do Aláàfin!) com rosetas orgânicas
   - `savannah_hide_fur.png`: Pele felpuda de cabra/antílope da savana (manto e escudo dos guerreiros Ẹṣọ́!)
"""
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
BASE_OBJ = ROOT / "assets_3d" / "mpfb2" / "mpfb2-2.0.18" / "src" / "mpfb" / "data" / "3dobjs" / "base.obj"
SRC_SKIN = ROOT / "assets_3d" / "mpfb2_skins" / "skins02" / "skins" / "mindfront_skin_male_african_middleage" / "skin_male_african_middleage.png"
OUT_DIR = ROOT / "assets_3d" / "textures_custom"


def find_face_uv_landmarks(W, H):
    """Lê base.obj diretamente e projeta pontos 3D exatos do rosto (bochechas, queixo, sobrancelha) em pixels (px, py) na UV!"""
    verts, uvs = [], []
    vert_to_uv = {}
    in_body = False
    with open(BASE_OBJ, "r", encoding="utf-8") as f:
        for line in f:
            if line.startswith("v "):
                p = line.split()
                verts.append((float(p[1]), float(p[2]), float(p[3])))  # MH: +X esq, +Y cima, +Z frente
            elif line.startswith("vt "):
                p = line.split()
                uvs.append((float(p[1]), float(p[2])))
            elif line.startswith("g "):
                in_body = line.strip() == "g body"
            elif line.startswith("f ") and in_body:
                for tok in line.split()[1:]:
                    parts = tok.split("/")
                    vi = int(parts[0]) - 1
                    ti = int(parts[1]) - 1 if len(parts) > 1 and parts[1] else 0
                    if vi <= 13379 and vi not in vert_to_uv:
                        vert_to_uv[vi] = uvs[ti]

    # Altura do topo da cabeça em decímetros MakeHuman
    max_y = max(verts[i][1] for i in range(13380))
    # Em MakeHuman (decímetros): rosto está em y = [max_y - 2.2 .. max_y - 0.5], z > 0.3 (frente)
    face_pts = []
    for vi, (u, v) in vert_to_uv.items():
        x, y, z = verts[vi]
        if y > max_y - 2.4 and z > 0.25 and u > 0.72 and 0.22 < v < 0.78:
            # Converte UV (0..1, v=0 embaixo) para pixel PIL (py=0 em cima)
            px = u * W
            py = (1.0 - v) * H
            face_pts.append((x, y - max_y, z, px, py))

    def nearest_uv(tx, ty_rel, tz_min=0.45):
        best = None
        best_d = 1e9
        for x, yr, z, px, py in face_pts:
            if z < tz_min:
                continue
            d = (x - tx) ** 2 + (yr - ty_rel) ** 2
            if d < best_d:
                best_d = d
                best = (px, py, x, yr, z)
        return best

    # Encontra ponta do nariz (maior Z na linha central x~0)
    nose = max((p for p in face_pts if abs(p[0]) < 0.12 and -1.6 < p[1] < -0.9), key=lambda p: p[2])
    ny = nose[1]  # referência vertical relativa da ponta do nariz (~ -1.35 dm)
    print(f"  [UV] Ponta do nariz: rel_y={ny:.3f} dm -> px=({nose[3]:.0f}, {nose[4]:.0f})", flush=True)

    # Coleta landmarks reais das duas bochechas, queixo e sobrancelha direita!
    lm = {
        "nose": (nose[3], nose[4]),
        # Bochecha esquerda (+X) e direita (-X): do canto externo perto do nariz até perto da orelha!
        "cheek_l_in": nearest_uv(0.32, ny - 0.08, 0.70)[:2],
        "cheek_l_out": nearest_uv(0.64, ny - 0.02, 0.35)[:2],
        "cheek_l_top_in": nearest_uv(0.36, ny + 0.10, 0.72)[:2],
        "cheek_l_top_out": nearest_uv(0.58, ny + 0.12, 0.45)[:2],
        "cheek_r_in": nearest_uv(-0.32, ny - 0.08, 0.70)[:2],
        "cheek_r_out": nearest_uv(-0.64, ny - 0.02, 0.35)[:2],
        "cheek_r_top_in": nearest_uv(-0.36, ny + 0.10, 0.72)[:2],
        "cheek_r_top_out": nearest_uv(-0.58, ny + 0.12, 0.45)[:2],
        # Queixo / mandíbula para barba curta guerreira
        "chin": nearest_uv(0.0, ny - 0.60, 0.65)[:2],
        "mouth": nearest_uv(0.0, ny - 0.34, 0.80)[:2],
        "jaw_l": nearest_uv(0.48, ny - 0.45, 0.35)[:2],
        "jaw_r": nearest_uv(-0.48, ny - 0.45, 0.35)[:2],
        # Sobrancelha direita (cicatriz de batalha do soldado Ẹṣọ́!)
        "brow_r_top": nearest_uv(-0.28, ny + 0.56, 0.75)[:2],
        "brow_r_bot": nearest_uv(-0.42, ny + 0.22, 0.68)[:2],
        "forehead": nearest_uv(0.0, ny + 0.72, 0.70)[:2],
    }
    for k, v in lm.items():
        print(f"    {k:16s} -> ({v[0]:.0f}, {v[1]:.0f})", flush=True)
    return lm


def draw_scar_stroke(diff_draw, bump_draw, p0, p1, width=9):
    """Desenha um corte real de escarificação cicatrizada (sulco escuro fundo + borda quelóide levemente elevada)."""
    # Halo sutil mais claro na borda cicatrizada (quelóide/relevo de pele!)
    bump_draw.line([p0, p1], fill=195, width=width + 8)
    # Sulco central fundo e escuro (cicatriz talhada real)
    bump_draw.line([p0, p1], fill=28, width=width)
    # Cor de cicatriz africana (interior ligeiramente mais escuro e pigmentado + borda sutil!)
    diff_draw.line([p0, p1], fill=(22, 11, 7, 210), width=width)
    # Pontas afiladas orgânicas
    for pt in (p0, p1):
        r = width // 2
        bump_draw.ellipse((pt[0] - r, pt[1] - r, pt[0] + r, pt[1] + r), fill=40)


def lerp_pt(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def build_character_skin(mode, src_img, lm):
    W, H = src_img.size
    rng = np.random.default_rng(42 if mode == "sango" else 99)

    # Começa 100% da pele fotográfica real (sem mistura lavada!) + enriquece micro-granulação orgânica da derme
    arr = np.asarray(src_img.convert("RGB"), dtype=np.float32)

    # Micro-variação orgânica real de melanina e poros secos (acaba com aspecto sintético/liso!)
    fine_grain = rng.normal(0.0, 5.5, (H, W, 1)).astype(np.float32)
    arr = np.clip(arr * 0.84 + fine_grain, 0, 255)

    # Poeira laterítica vermelha sutil (mais forte no soldado de campo!)
    if mode == "eso":
        dust_mask = rng.uniform(0.0, 1.0, (H // 8, W // 8)).astype(np.float32)
        dust_img = Image.fromarray((dust_mask * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
        dm = (np.asarray(dust_img, dtype=np.float32) / 255.0)[..., None] * 0.14
        laterite = np.array([115.0, 52.0, 28.0], dtype=np.float32)
        arr = arr * (1.0 - dm) + laterite * dm

    diff_img = Image.fromarray(arr.astype(np.uint8), mode="RGB").convert("RGBA")
    scar_overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    diff_draw = ImageDraw.Draw(scar_overlay)

    # Mapa de relevo (128 = pele neutra; <128 = sulco da cicatriz; >128 = borda quelóide elevada)
    bump_img = Image.new("L", (W, H), 128)
    bump_draw = ImageDraw.Draw(bump_img)

    # =========================================================================
    # 1. ESCARIFICAÇÕES TRIBAIS AUTÊNTICAS DE Ọ̀YỌ́ (ÀBÀJÀ Ọ̀YỌ́ / ÌLÀ) NAS DUAS BOCHECHAS!
    # =========================================================================
    # Lembre: na UV do MakeHuman, o rosto está deitado 90° (testa à esquerda = X menor, queixo à direita = X maior!)
    # Logo:
    # - Um traço HORIZONTAL na bochecha (do nariz para a orelha) corre na direção (cheek_in -> cheek_out)!
    # - O espaçamento VERTICAL entre as 3 linhas paralelas corre na direção +X (da pálpebra em direção ao queixo)!
    for side in ("l", "r"):
        p_in = lm[f"cheek_{side}_in"]
        p_out = lm[f"cheek_{side}_out"]
        # Direção perpendicular para baixo no rosto (do olho para a mandíbula = +X na UV!)
        # Calcula o vetor real (mouth_x - nose_x, mouth_y - nose_y) normalizado!
        dx_down = lm["chin"][0] - lm["nose"][0]
        dy_down = lm["chin"][1] - lm["nose"][1]
        dn = max(1.0, math.hypot(dx_down, dy_down))
        ux_d, uy_d = dx_down / dn, dy_down / dn

        # 3 traços horizontais paralelos clássicos de Ọ̀yọ́ (Àbàjà) parando naturalmente no meio da bochecha (antes da orelha!)
        p_mid_out = lerp_pt(p_in, p_out, 0.56)
        p_mid_in = lerp_pt(p_in, p_out, 0.06)
        for k, shift_px in enumerate((-15.0, 2.0, 19.0)):
            a = (p_mid_in[0] + ux_d * shift_px, p_mid_in[1] + uy_d * shift_px)
            b = (p_mid_out[0] + ux_d * shift_px, p_mid_out[1] + uy_d * shift_px)
            draw_scar_stroke(diff_draw, bump_draw, a, b, width=5 if mode == "sango" else 6)

        # Em Aláàfin Ṣàngó: acrescenta os 3 traços curtos VERTICAIS reais acima do centro das 3 horizontais (Àbàjà Real de Ọ̀yọ́!)
        if mode == "sango":
            t_in = lerp_pt(p_in, p_out, 0.14)
            t_out = lerp_pt(p_in, p_out, 0.44)
            for frac in (0.15, 0.50, 0.85):
                base_p = lerp_pt(t_in, t_out, frac)
                v_top = (base_p[0] - ux_d * 48.0, base_p[1] - uy_d * 48.0)
                v_bot = (base_p[0] - ux_d * 24.0, base_p[1] - uy_d * 24.0)
                draw_scar_stroke(diff_draw, bump_draw, v_top, v_bot, width=5)

    # Cicatriz de combate diagonal na sobrancelha direita do Guerreiro Ẹṣọ́!
    if mode == "eso":
        draw_scar_stroke(diff_draw, bump_draw, lm["brow_r_top"], lm["brow_r_bot"], width=8)

    # =========================================================================
    # 2. BARBA CURTA / PELOS FACIAIS NATURAIS (tira 100% a cara de manequim liso!)
    # =========================================================================
    beard_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bdraw = ImageDraw.Draw(beard_layer)
    # Pontilhado orgânico denso ao longo da mandíbula, queixo e bigode
    chin = lm["chin"]
    mouth = lm["mouth"]
    jaw_l, jaw_r = lm["jaw_l"], lm["jaw_r"]
    n_hairs = 3200 if mode == "sango" else 4200
    for _ in range(n_hairs):
        t = random.random()
        if t < 0.45:
            # Queixo + cavanhaque
            cx = chin[0] + random.gauss(0, 26)
            cy = chin[1] + random.gauss(0, 52)
        elif t < 0.72:
            # Bigode acima do lábio superior
            cx = (mouth[0] * 0.65 + lm["nose"][0] * 0.35) + random.gauss(0, 10)
            cy = mouth[1] + random.gauss(0, 36)
        else:
            # Barba rala seguindo a linha da mandíbula esquerda e direita
            target = jaw_l if random.random() < 0.5 else jaw_r
            f = random.random()
            base = lerp_pt(chin, target, f)
            cx = base[0] + random.gauss(0, 18)
            cy = base[1] + random.gauss(0, 22)
        r = random.randint(1, 2)
        alpha = random.randint(55, 130)
        bdraw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(10, 7, 5, alpha))
        bump_draw.point((int(cx), int(cy)), fill=165)

    scar_overlay = scar_overlay.filter(ImageFilter.GaussianBlur(radius=1.2))
    beard_layer = beard_layer.filter(ImageFilter.GaussianBlur(radius=0.8))
    bump_img = bump_img.filter(ImageFilter.GaussianBlur(radius=1.4))

    out_diff = Image.alpha_composite(diff_img, scar_overlay)
    out_diff = Image.alpha_composite(out_diff, beard_layer).convert("RGB")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    p_diff = OUT_DIR / f"{mode}_skin_oyo_diff.png"
    p_bump = OUT_DIR / f"{mode}_skin_oyo_bump.png"
    out_diff.save(p_diff)
    bump_img.save(p_bump)
    print(f"  [SAVED SKIN] {p_diff.name} + {p_bump.name}", flush=True)


def build_animal_pelt_textures():
    """Gera texturas 2K realistas de pele de leopardo (Awọ Ẹkùn) e pele felpuda de savana para os pelos 3D do Cycles!"""
    W, H = 1024, 1024

    # 1. PELE DE LEOPARDO REAL (AWỌ ẸKÙN — SÍMBOLO DO ALÁÀFIN DE Ọ̀YỌ́!)
    rng = np.random.default_rng(7)
    # Fundo pelo curto dourado-âmbar rico africano (estilo.md quente, sem lavar para creme pálido!)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    u = xx / W
    edge_light = np.abs(u - 0.5) * 2.0
    base_r = 148 + edge_light * 38 + rng.normal(0, 11, (H, W))
    base_g = 90 + edge_light * 36 + rng.normal(0, 9, (H, W))
    base_b = 34 + edge_light * 26 + rng.normal(0, 7, (H, W))
    leo = np.stack([np.clip(base_r, 0, 255), np.clip(base_g, 0, 255), np.clip(base_b, 0, 255)], axis=-1).astype(np.uint8)
    leo_img = Image.fromarray(leo, mode="RGB")
    ld = ImageDraw.Draw(leo_img)

    # Rosetas orgânicas densas e nítidas de leopardo africano (anéis pretos quebrados com miolo marrom-âmbar!)
    random.seed(12)
    for _ in range(250):
        cx = random.randint(22, W - 22)
        cy = random.randint(22, H - 22)
        rad = random.randint(15, 29)
        ld.ellipse((cx - rad * 0.65, cy - rad * 0.65, cx + rad * 0.65, cy + rad * 0.65), fill=(86, 48, 18))
        n_pet = random.randint(4, 6)
        for k in range(n_pet):
            ang = (k / n_pet) * math.pi * 2.0 + random.uniform(-0.32, 0.32)
            px = cx + math.cos(ang) * rad * random.uniform(0.66, 0.94)
            py = cy + math.sin(ang) * rad * random.uniform(0.66, 0.94)
            pr = random.uniform(rad * 0.30, rad * 0.45)
            ld.ellipse((px - pr, py - pr, px + pr, py + pr), fill=(16, 10, 6))
    for _ in range(190):
        cx = random.randint(10, W - 10)
        cy = random.randint(10, H - 10)
        pr = random.randint(5, 11)
        ld.ellipse((cx - pr, cy - pr, cx + pr, cy + pr), fill=(18, 11, 7))

    leo_img = leo_img.filter(ImageFilter.GaussianBlur(radius=1.8))
    larr = np.asarray(leo_img, dtype=np.float32)
    fur_streak = rng.normal(0, 12, (H // 8, W)).astype(np.float32)
    fs_img = Image.fromarray(np.clip(128 + fur_streak, 0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
    fs = (np.asarray(fs_img, dtype=np.float32) - 128.0)[..., None] * 0.65
    larr = np.clip(larr + fs, 0, 255).astype(np.uint8)
    p_leo = OUT_DIR / "leopard_pelt_oyo.png"
    Image.fromarray(larr, mode="RGB").save(p_leo)
    print(f"  [SAVED PELT] {p_leo.name}", flush=True)

    # 2. PELE FELPUDA DE CABRA / ANTÍLOPE / BOI AFRICANO (MARROM-ESPRESSO + CASTANHO-RUIVO + MANCHAS OCRE!)
    streak = rng.normal(0, 16, (H // 6, W)).astype(np.float32)
    streak_img = Image.fromarray(np.clip(128 + streak, 0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
    st = (np.asarray(streak_img, dtype=np.float32) - 128.0) * 0.78
    mottle = (
        np.sin(xx * 0.011 + 0.4) * np.cos(yy * 0.009) * 34.0
        + np.sin((xx * 0.7 - yy * 1.1) * 0.018) * 20.0
    )
    # Paleta quente africana autêntica (castanho escuro/ruivo/couro natural — ZERO cinza de tapete!)
    hr = np.clip(74 + mottle * 1.15 + st * 0.90, 16, 155)
    hg = np.clip(42 + mottle * 0.72 + st * 0.58, 9, 102)
    hb = np.clip(22 + mottle * 0.42 + st * 0.34, 5, 62)
    hide = np.stack([hr, hg, hb], axis=-1).astype(np.uint8)
    hide_img = Image.fromarray(hide, mode="RGB")
    hd = ImageDraw.Draw(hide_img)
    random.seed(99)
    # Manchas orgânicas naturais de couro bovino/cabra malhada africana (marrom muito escuro + castanho-canela)
    for _ in range(42):
        cx = random.randint(0, W)
        cy = random.randint(0, H)
        rx = random.randint(40, 130)
        ry = random.randint(35, 110)
        col = (24, 14, 8) if random.random() < 0.62 else (112, 66, 32)
        hd.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=col)
    hide_img = hide_img.filter(ImageFilter.GaussianBlur(radius=14.0))
    harr = np.clip(np.asarray(hide_img, dtype=np.float32) + st[..., None] * 0.85, 0, 255).astype(np.uint8)
    p_hide = OUT_DIR / "savannah_hide_fur.png"
    Image.fromarray(harr, mode="RGB").save(p_hide)
    print(f"  [SAVED PELT] {p_hide.name}", flush=True)


def main():
    src = Image.open(SRC_SKIN)
    W, H = src.size
    lm = find_face_uv_landmarks(W, H)
    build_character_skin("sango", src, lm)
    build_character_skin("eso", src, lm)
    build_animal_pelt_textures()
    # Salva também um recorte ampliado do rosto da UV de Ṣàngó para inspeção imediata das cicatrizes Àbàjà!
    s_img = Image.open(OUT_DIR / "sango_skin_oyo_diff.png")
    crop = s_img.crop((int(W * 0.72), int(H * 0.30), W, int(H * 0.74)))
    crop.save(OUT_DIR / "preview_face_uv_sango_abaja.png")
    print("✓ Todos os mapas de pele Ọ̀yọ́ e peles animais gerados!", flush=True)


if __name__ == "__main__":
    main()

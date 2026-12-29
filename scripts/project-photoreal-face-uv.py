"""
Projeção VFX 4K (4096x4096) de retratos fotográficos reais cross-polarized
(`sango_face_albedo_ref.jpg` e `eso_face_albedo_ref.jpg`) diretamente na malha UV
do MakeHuman/MPFB2 (`base.obj`) usando Thin-Plate Spline (32 marcos anatômicos 3D -> Foto)
+ harmonização CIE LAB com o corpo + extração automática de mapas 4K de:
  1) Albedo fotográfico real (poros, manchas naturais, cicatrizes Àbàjà curadas na cor da pele, lábios)
  2) Micro-relevo / Bump 4K (alta frequência real de poros, rugas, sulcos Àbàjà e vincos labiais)
  3) Roughness fisiológico Zona-T 4K (leve oleosidade natural na testa/nariz/maçãs/lábios vs. bochechas foscas)
"""
import gzip
import json
from pathlib import Path

import cv2
import numpy as np
from scipy.interpolate import RBFInterpolator

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MPFB_DATA = PROJECT_ROOT / "assets_3d" / "mpfb2" / "mpfb2-2.0.18" / "src" / "mpfb" / "data"
SRC_SKIN = (
    PROJECT_ROOT
    / "assets_3d"
    / "mpfb2_skins"
    / "skins02"
    / "skins"
    / "mindfront_skin_male_african_middleage"
    / "skin_male_african_middleage.png"
)
OUT_DIR = PROJECT_ROOT / "assets_3d" / "textures_custom"
TEX_SIZE = 4096

# Alvos anatômicos compartilhados — proporções faciais Oeste-Africanas / Yorùbá BEM DEFINIDAS (devem coincidir com character_oyo.py!)
SANGO_FACE_TARGETS = [
    ("macrodetails/african-male-young.target.gz", 1.0),
    ("macrodetails/universal-male-young-maxmuscle-averageweight.target.gz", 0.72),
    ("macrodetails/height/male-young-maxmuscle-averageweight-maxheight.target.gz", 0.45),
    ("macrodetails/proportions/male-young-maxmuscle-averageweight-idealproportions.target.gz", 0.55),
    ("head/head-scale-horiz-incr.target.gz", 0.28),
    ("head/head-scale-vert-decr.target.gz", 0.16),
    ("head/head-square.target.gz", 0.34),
    ("head/head-age-incr.target.gz", 0.18),
    ("cheek/l-cheek-bones-incr.target.gz", 0.56),
    ("cheek/r-cheek-bones-incr.target.gz", 0.56),
    ("cheek/l-cheek-inner-decr.target.gz", 0.32),
    ("cheek/r-cheek-inner-decr.target.gz", 0.32),
    ("chin/chin-width-incr.target.gz", 0.38),
    ("chin/chin-bones-incr.target.gz", 0.36),
    ("nose/nose-scale-horiz-incr.target.gz", 0.38),
    ("nose/nose-nostrils-width-incr.target.gz", 0.62),
    ("nose/nose-width2-incr.target.gz", 0.48),
    ("nose/nose-point-width-incr.target.gz", 0.36),
    ("mouth/mouth-lowerlip-volume-incr.target.gz", 0.24),
    ("mouth/mouth-upperlip-volume-incr.target.gz", 0.20),
    ("mouth/mouth-lowerlip-middle-up.target.gz", 0.20),
    ("mouth/mouth-upperlip-middle-down.target.gz", 0.14),
    ("mouth/mouth-laugh-lines-out.target.gz", 0.22),
    ("eyes/l-eye-bag-incr.target.gz", 0.18),
    ("eyes/r-eye-bag-incr.target.gz", 0.18),
    ("eyebrows/eyebrows-trans-forward.target.gz", 0.35),
    ("eyebrows/eyebrows-trans-down.target.gz", 0.16),
    ("expression/units/african/mouth-compression.target.gz", 0.16),
    ("expression/units/african/eyebrows-left-down.target.gz", 0.12),
    ("expression/units/african/eyebrows-right-down.target.gz", 0.12),
    ("asym/asym-jaw-1-l.target.gz", 0.18),
    ("asym/asym-eye-2-r.target.gz", 0.12),
    ("asym/asym-mouth-1-l.target.gz", 0.12),
    ("asym/asym-nose-1-r.target.gz", 0.12),
    ("asym/asym-cheek-1-l.target.gz", 0.14),
]

ESO_FACE_TARGETS = [
    ("macrodetails/african-male-young.target.gz", 1.0),
    ("macrodetails/universal-male-young-maxmuscle-averageweight.target.gz", 0.68),
    ("macrodetails/height/male-young-maxmuscle-averageweight-maxheight.target.gz", 0.30),
    ("head/head-scale-horiz-incr.target.gz", 0.38),
    ("head/head-scale-vert-decr.target.gz", 0.20),
    ("head/head-rectangular.target.gz", 0.44),
    ("head/head-age-incr.target.gz", 0.54),
    ("cheek/l-cheek-bones-incr.target.gz", 0.62),
    ("cheek/r-cheek-bones-incr.target.gz", 0.62),
    ("cheek/l-cheek-inner-decr.target.gz", 0.42),
    ("cheek/r-cheek-inner-decr.target.gz", 0.42),
    ("chin/chin-width-incr.target.gz", 0.48),
    ("chin/chin-jaw-drop-incr.target.gz", 0.34),
    ("nose/nose-scale-horiz-incr.target.gz", 0.44),
    ("nose/nose-nostrils-width-incr.target.gz", 0.68),
    ("nose/nose-width2-incr.target.gz", 0.52),
    ("nose/nose-hump-incr.target.gz", 0.32),
    ("mouth/mouth-lowerlip-middle-up.target.gz", 0.22),
    ("mouth/mouth-upperlip-middle-down.target.gz", 0.16),
    ("mouth/mouth-laugh-lines-out.target.gz", 0.38),
    ("eyes/l-eye-bag-incr.target.gz", 0.36),
    ("eyes/r-eye-bag-incr.target.gz", 0.36),
    ("eyebrows/eyebrows-trans-forward.target.gz", 0.45),
    ("eyebrows/eyebrows-trans-down.target.gz", 0.26),
    ("expression/units/african/mouth-compression.target.gz", 0.20),
    ("expression/units/african/eye-left-slit.target.gz", 0.04),
    ("expression/units/african/eye-right-slit.target.gz", 0.04),
    ("expression/units/african/eyebrows-left-down.target.gz", 0.22),
    ("expression/units/african/eyebrows-right-down.target.gz", 0.22),
    ("asym/asym-jaw-1-l.target.gz", -0.22),
    ("asym/asym-eye-2-r.target.gz", -0.15),
    ("asym/asym-mouth-1-l.target.gz", -0.14),
    ("asym/asym-nose-1-r.target.gz", -0.18),
    ("asym/asym-brown-1-r.target.gz", 0.22),
]

# Marcos exatos (u_photo, v_photo em 0..1) medidos sobre _grid_sango.jpg e _grid_eso.jpg!
PHOTO_LANDMARKS = {
    "sango": {
        "eye_r": (0.388, 0.420), "eye_l": (0.612, 0.420),
        "eye_r_in": (0.436, 0.426), "eye_r_out": (0.340, 0.418),
        "eye_l_in": (0.564, 0.426), "eye_l_out": (0.660, 0.418),
        "nose_bridge": (0.500, 0.422), "nose_tip": (0.500, 0.525),
        "nostril_r": (0.428, 0.542), "nostril_l": (0.572, 0.542),
        "nose_base": (0.500, 0.560),
        "lip_top": (0.500, 0.618), "mouth_c": (0.500, 0.652), "lip_bot": (0.500, 0.695),
        "mouth_r": (0.402, 0.652), "mouth_l": (0.598, 0.652),
        "chin": (0.500, 0.805),
        "brow_r_in": (0.440, 0.358), "brow_r_mid": (0.380, 0.348), "brow_r_out": (0.312, 0.365),
        "brow_l_in": (0.560, 0.358), "brow_l_mid": (0.620, 0.348), "brow_l_out": (0.688, 0.365),
        "forehead_top": (0.500, 0.195), "forehead_mid": (0.500, 0.275),
        "temple_r": (0.285, 0.315), "temple_l": (0.715, 0.315),
        "cheek_r": (0.278, 0.505), "cheek_l": (0.722, 0.505),
        "jaw_r": (0.305, 0.655), "jaw_l": (0.695, 0.655),
        "lowjaw_r": (0.365, 0.745), "lowjaw_l": (0.635, 0.745),
        "neck_c": (0.500, 0.880), "neck_r": (0.360, 0.880), "neck_l": (0.640, 0.880),
    },
    "eso": {
        "eye_r": (0.370, 0.452), "eye_l": (0.630, 0.452),
        "eye_r_in": (0.428, 0.458), "eye_r_out": (0.310, 0.452),
        "eye_l_in": (0.572, 0.458), "eye_l_out": (0.690, 0.452),
        "nose_bridge": (0.500, 0.454), "nose_tip": (0.500, 0.566),
        "nostril_r": (0.412, 0.594), "nostril_l": (0.588, 0.594),
        "nose_base": (0.500, 0.618),
        "lip_top": (0.500, 0.694), "mouth_c": (0.500, 0.734), "lip_bot": (0.500, 0.782),
        "mouth_r": (0.388, 0.734), "mouth_l": (0.612, 0.734),
        "chin": (0.500, 0.916),
        "brow_r_in": (0.432, 0.376), "brow_r_mid": (0.362, 0.368), "brow_r_out": (0.285, 0.388),
        "brow_l_in": (0.568, 0.376), "brow_l_mid": (0.638, 0.368), "brow_l_out": (0.715, 0.388),
        "forehead_top": (0.500, 0.165), "forehead_mid": (0.500, 0.265),
        "temple_r": (0.242, 0.325), "temple_l": (0.758, 0.325),
        "cheek_r": (0.238, 0.535), "cheek_l": (0.762, 0.535),
        "jaw_r": (0.265, 0.720), "jaw_l": (0.735, 0.720),
        "lowjaw_r": (0.340, 0.840), "lowjaw_l": (0.660, 0.840),
        "neck_c": (0.500, 0.965), "neck_r": (0.330, 0.965), "neck_l": (0.670, 0.965),
    },
}


def load_morphed_mesh(targets, target_height_m=1.84):
    verts, uvs, faces, face_uvs = [], [], [], []
    in_body = False
    with open(MPFB_DATA / "3dobjs" / "base.obj", "r", encoding="utf-8") as f:
        for line in f:
            if line.startswith("v "):
                p = line.split()
                verts.append([float(p[1]), float(p[2]), float(p[3])])
            elif line.startswith("vt "):
                p = line.split()
                uvs.append((float(p[1]), float(p[2])))
            elif line.startswith("g "):
                in_body = line.strip() == "g body"
            elif line.startswith("f ") and in_body:
                toks = line.split()[1:]
                fv, fvt = [], []
                for tok in toks:
                    parts = tok.split("/")
                    fv.append(int(parts[0]) - 1)
                    fvt.append(int(parts[1]) - 1 if len(parts) > 1 and parts[1] else 0)
                if all(vi <= 13379 for vi in fv):
                    faces.append(fv)
                    face_uvs.append(fvt)

    for rel, w in targets:
        tp = MPFB_DATA / "targets" / rel
        if not tp.exists():
            continue
        with gzip.open(tp, "rt", encoding="utf-8", errors="ignore") as gz:
            for line in gz:
                s = line.strip()
                if not s or s.startswith("#"):
                    continue
                p = s.split()
                if len(p) >= 4:
                    idx = int(p[0])
                    if 0 <= idx < len(verts):
                        verts[idx][0] += float(p[1]) * w
                        verts[idx][1] += float(p[2]) * w
                        verts[idx][2] += float(p[3]) * w

    v_all = np.array(verts, dtype=np.float64)
    min_y = v_all[:13380, 1].min()
    max_y = v_all[:13380, 1].max()
    sc = target_height_m / max((max_y - min_y) * 0.1, 0.1)
    bl = np.zeros_like(v_all)
    bl[:, 0] = v_all[:, 0] * 0.1 * sc
    bl[:, 1] = -v_all[:, 2] * 0.1 * sc
    bl[:, 2] = (v_all[:, 1] - min_y) * 0.1 * sc

    # Calcula normais de vértice
    v_nrm = np.zeros((13380, 3), dtype=np.float64)
    for fv in faces:
        p0, p1, p2 = bl[fv[0]], bl[fv[1]], bl[fv[2]]
        n = np.cross(p1 - p0, p2 - p0)
        for vi in fv:
            v_nrm[vi] += n
    nl = np.linalg.norm(v_nrm, axis=1, keepdims=True)
    v_nrm /= np.maximum(nl, 1e-8)

    vg = json.loads((MPFB_DATA / "mesh_metadata" / "basemesh_vertex_groups.json").read_text(encoding="utf-8"))
    return bl, v_nrm, np.array(uvs, dtype=np.float64), faces, face_uvs, vg


def measure_3d_face_landmarks(bl, vg):
    """Mede automaticamente os 35 marcos 3D exatos (x, z) diretamente na cabeça esculpida!"""
    def jc(name):
        pts = [bl[i] for a, b in vg[name] for i in range(a, min(b + 1, len(bl)))]
        return np.mean(pts, axis=0)

    b = bl[:13380]
    head_top = b[:, 2].max()
    eye_l = jc("joint-l-eye")
    eye_r = jc("joint-r-eye")
    eye_z = 0.5 * (eye_l[2] + eye_r[2])
    eye_dx = abs(eye_l[0])  # ~0.029 m

    # Ponta do nariz = vértice mais avançado (-Y) na região do rosto
    hm = (b[:, 2] > head_top - 0.22) & (np.abs(b[:, 0]) < 0.025)
    nt = b[hm][np.argmin(b[hm, 1])]
    nose_z = nt[2]

    # Encontra exatamente a fenda da boca (vértices internos recuados da cavidade oral no centro)
    # e a altura exata dos lábios superior e inferior para alinhamento sub-milimétrico!
    lip_m = (b[:, 2] < nose_z - 0.014) & (b[:, 2] > nose_z - 0.072) & (np.abs(b[:, 0]) < 0.012) & (b[:, 1] < -0.11)
    lip_pts = b[lip_m]
    # O ponto mais avançado (-Y) logo abaixo do nariz é a crista do lábio superior;
    # a fenda da boca fica ~0.009 m abaixo dela!
    if len(lip_pts):
        up_peak_z = lip_pts[np.argmin(lip_pts[:, 1]), 2]
        # Procura vértices abaixo da crista superior que recuam em +Y (a fenda entre os lábios!)
        seam_cand = lip_pts[(lip_pts[:, 2] < up_peak_z - 0.002) & (lip_pts[:, 2] > up_peak_z - 0.020)]
        mouth_z = seam_cand[np.argmax(seam_cand[:, 1]), 2] if len(seam_cand) else (up_peak_z - 0.008)
        lip_top_z = mouth_z + 0.010
        lip_bot_z = mouth_z - 0.013
    else:
        mouth_z = nose_z - 0.036
        lip_top_z = mouth_z + 0.010
        lip_bot_z = mouth_z - 0.013

    # Fundo do queixo
    cm = (b[:, 2] < mouth_z - 0.025) & (b[:, 2] > head_top - 0.28) & (np.abs(b[:, 0]) < 0.020) & (b[:, 1] < -0.07)
    chin_z = b[cm, 2].min() if cm.any() else (mouth_z - 0.052)

    # Largura real do rosto em fatias (temples, cheeks, jaw)
    def slice_w(z0, y_max=-0.03):
        m = (np.abs(b[:, 2] - z0) < 0.008) & (b[:, 1] < y_max)
        return float(np.percentile(np.abs(b[m, 0]), 96)) if m.any() else 0.068

    w_temple = slice_w(eye_z + 0.030, -0.04)
    w_cheek = slice_w(nose_z + 0.005, -0.04)
    w_jaw = slice_w(mouth_z, -0.05)
    w_lowjaw = slice_w(0.5 * (mouth_z + chin_z), -0.06)
    w_neck = slice_w(chin_z - 0.035, 0.02)

    return {
        "eye_r": (-eye_dx, eye_z), "eye_l": (eye_dx, eye_z),
        "eye_r_in": (-eye_dx * 0.52, eye_z - 0.002), "eye_r_out": (-eye_dx * 1.46, eye_z + 0.001),
        "eye_l_in": (eye_dx * 0.52, eye_z - 0.002), "eye_l_out": (eye_dx * 1.46, eye_z + 0.001),
        "nose_bridge": (0.0, eye_z), "nose_tip": (0.0, nose_z),
        "nostril_r": (-0.021, nose_z - 0.006), "nostril_l": (0.021, nose_z - 0.006),
        "nose_base": (0.0, nose_z - 0.013),
        "lip_top": (0.0, lip_top_z), "mouth_c": (0.0, mouth_z), "lip_bot": (0.0, lip_bot_z),
        "mouth_r": (-0.027, mouth_z), "mouth_l": (0.027, mouth_z),
        "chin": (0.0, chin_z),
        "brow_r_in": (-0.016, eye_z + 0.019), "brow_r_mid": (-0.032, eye_z + 0.022), "brow_r_out": (-0.050, eye_z + 0.017),
        "brow_l_in": (0.016, eye_z + 0.019), "brow_l_mid": (0.032, eye_z + 0.022), "brow_l_out": (0.050, eye_z + 0.017),
        "forehead_top": (0.0, head_top - 0.044), "forehead_mid": (0.0, eye_z + 0.046),
        "temple_r": (-w_temple, eye_z + 0.030), "temple_l": (w_temple, eye_z + 0.030),
        "cheek_r": (-w_cheek, nose_z + 0.005), "cheek_l": (w_cheek, nose_z + 0.005),
        "jaw_r": (-w_jaw, mouth_z), "jaw_l": (w_jaw, mouth_z),
        "lowjaw_r": (-w_lowjaw, 0.5 * (mouth_z + chin_z)), "lowjaw_l": (w_lowjaw, 0.5 * (mouth_z + chin_z)),
        "neck_c": (0.0, chin_z - 0.035), "neck_r": (-w_neck * 0.80, chin_z - 0.035), "neck_l": (w_neck * 0.80, chin_z - 0.035),
    }


def rasterize_uv_gbuffer(bl, v_nrm, uvs, faces, face_uvs, z_min, size=TEX_SIZE):
    """Rasteriza coordenadas 3D (x, y, z) e normal frontal (-ny) no espaço UV 4096x4096!"""
    # Trabalha em janela recortada apenas na ilha UV da cabeça (u > 0.65) para ser 5x mais rápido!
    u0_px = int(size * 0.64)
    w_crop = size - u0_px
    h_crop = size

    gx = np.zeros((h_crop, w_crop), dtype=np.float32)
    gz = np.zeros((h_crop, w_crop), dtype=np.float32)
    gny = np.ones((h_crop, w_crop), dtype=np.float32)  # +1 = virado para trás; -1 = frente!
    gmask = np.zeros((h_crop, w_crop), dtype=np.uint8)

    tris = []
    for fv, fvt in zip(faces, face_uvs):
        # Apenas faces da cabeça/pescoço (z_max > z_min) na ilha UV da cabeça
        if max(bl[i, 2] for i in fv) < z_min:
            continue
        if min(uvs[ui, 0] for ui in fvt) < 0.65:
            continue
        if len(fv) == 3:
            tris.append((fv, fvt))
        elif len(fv) == 4:
            tris.append(([fv[0], fv[1], fv[2]], [fvt[0], fvt[1], fvt[2]]))
            tris.append(([fv[0], fv[2], fv[3]], [fvt[0], fvt[2], fvt[3]]))

    for fv, fvt in tris:
        uv_pts = np.array([[uvs[ui, 0] * size - u0_px, (1.0 - uvs[ui, 1]) * size] for ui in fvt], dtype=np.float32)
        min_x = max(0, int(np.floor(uv_pts[:, 0].min())))
        max_x = min(w_crop - 1, int(np.ceil(uv_pts[:, 0].max())))
        min_y = max(0, int(np.floor(uv_pts[:, 1].min())))
        max_y = min(h_crop - 1, int(np.ceil(uv_pts[:, 1].max())))
        if max_x < min_x or max_y < min_y:
            continue

        # Barycentric coordinates na bounding box do triângulo
        p0, p1, p2 = uv_pts[0], uv_pts[1], uv_pts[2]
        denom = (p1[1] - p2[1]) * (p0[0] - p2[0]) + (p2[0] - p1[0]) * (p0[1] - p2[1])
        if abs(denom) < 1e-6:
            continue
        ys, xs = np.mgrid[min_y:max_y + 1, min_x:max_x + 1]
        w0 = ((p1[1] - p2[1]) * (xs - p2[0]) + (p2[0] - p1[0]) * (ys - p2[1])) / denom
        w1 = ((p2[1] - p0[1]) * (xs - p2[0]) + (p0[0] - p2[0]) * (ys - p2[1])) / denom
        w2 = 1.0 - w0 - w1
        inside = (w0 >= -0.02) & (w1 >= -0.02) & (w2 >= -0.02)
        if not inside.any():
            continue

        iy, ix = np.where(inside)
        ry, rx = iy + min_y, ix + min_x
        b0, b1, b2 = w0[iy, ix], w1[iy, ix], w2[iy, ix]
        gx[ry, rx] = b0 * bl[fv[0], 0] + b1 * bl[fv[1], 0] + b2 * bl[fv[2], 0]
        gz[ry, rx] = b0 * bl[fv[0], 2] + b1 * bl[fv[1], 2] + b2 * bl[fv[2], 2]
        gny[ry, rx] = b0 * v_nrm[fv[0], 1] + b1 * v_nrm[fv[1], 1] + b2 * v_nrm[fv[2], 1]
        gmask[ry, rx] = 255

    return u0_px, gx, gz, gny, gmask


def match_lab_skin_color(base_bgr, ref_bgr, ref_mask):
    """Harmoniza a cor da pele do corpo inteiro (CIE LAB) à melanina exata do retrato fotográfico!"""
    base_lab = cv2.cvtColor(base_bgr, cv2.COLOR_BGR2LAB).astype(np.float32)
    ref_lab = cv2.cvtColor(ref_bgr, cv2.COLOR_BGR2LAB).astype(np.float32)

    # Amostra pele pura das bochechas/testa no retrato e na pele base
    ref_pix = ref_lab[ref_mask]
    # Pele base na região do tórax (metade esquerda da UV: x < 45%, valores médios não-pretos)
    h, w = base_bgr.shape[:2]
    chest = base_lab[int(h * 0.25):int(h * 0.70), int(w * 0.08):int(w * 0.42)]
    valid_c = chest[:, :, 0] > 28
    base_pix = chest[valid_c]

    rm, rs = ref_pix.mean(axis=0), ref_pix.std(axis=0) + 1e-5
    bm, bs = base_pix.mean(axis=0), base_pix.std(axis=0) + 1e-5

    out_lab = base_lab.copy()
    # Transfere cor apenas para pixels reais de pele (preserva cavidades escuras da boca/narinas/orelha!)
    non_bg = (base_lab[:, :, 0] > 32)
    for ch in range(3):
        ratio = np.clip(rs[ch] / bs[ch], 0.65, 1.35)
        out_lab[non_bg, ch] = (base_lab[non_bg, ch] - bm[ch]) * ratio + rm[ch]
    # Garante que cavidades internas (olhos/narinas/boca) fiquem em sombra quente natural, nunca cinza!
    cav = (base_lab[:, :, 0] > 4) & (base_lab[:, :, 0] <= 32)
    out_lab[cav, 0] = np.clip(base_lab[cav, 0] * 0.55, 6, 22)
    out_lab[cav, 1] = 136
    out_lab[cav, 2] = 136
    out_lab = np.clip(out_lab, 0, 255).astype(np.uint8)
    return cv2.cvtColor(out_lab, cv2.COLOR_LAB2BGR)


def build_photoreal_character_maps(char_name, targets, target_h):
    print(f"\n=== PROJETANDO ROSTO FOTOGRÁFICO 4K: {char_name.upper()} ===", flush=True)
    bl, v_nrm, uvs, faces, face_uvs, vg = load_morphed_mesh(targets, target_h)
    lm3d = measure_3d_face_landmarks(bl, vg)
    lmph = PHOTO_LANDMARKS[char_name]

    ref_path = OUT_DIR / f"{char_name}_face_albedo_ref.jpg"
    ref_bgr = cv2.imread(str(ref_path), cv2.IMREAD_COLOR)
    rh, rw = ref_bgr.shape[:2]

    # Limpa a íris/esclera pintada dentro da abertura dos olhos na foto com inpainting de pele de pálpebra,
    # evitando qualquer vazamento de "olho pintado" nas pálpebras 3D (os globos oculares 3D reais ficam atrás!)
    eye_clean_mask = np.zeros((rh, rw), dtype=np.uint8)
    for ek in ("eye_r", "eye_l"):
        ecx, ecy = int(lmph[ek][0] * rw), int(lmph[ek][1] * rh)
        cv2.ellipse(eye_clean_mask, (ecx, ecy), (int(rw * 0.048), int(rh * 0.017)), 0, 0, 360, 255, -1)
    ref_clean = cv2.inpaint(ref_bgr, eye_clean_mask, inpaintRadius=12, flags=cv2.INPAINT_TELEA)
    # Escurece sutilmente a linha dos cílios na margem palpebral
    ref_bgr = ref_clean

    # Monta Thin-Plate Spline 3D (x, z) -> Foto (px, py)
    keys = list(lmph.keys())
    src_xz = np.array([lm3d[k] for k in keys], dtype=np.float64)
    dst_px = np.array([[lmph[k][0] * rw, lmph[k][1] * rh] for k in keys], dtype=np.float64)
    rbf = RBFInterpolator(src_xz, dst_px, kernel="thin_plate_spline", smoothing=1e-5)

    chin_z = lm3d["chin"][1]
    eye_z = lm3d["eye_l"][1]
    forehead_top_z = lm3d["forehead_top"][1]
    z_min = chin_z - 0.065

    u0_px, gx, gz, gny, gmask = rasterize_uv_gbuffer(bl, v_nrm, uvs, faces, face_uvs, z_min=z_min, size=TEX_SIZE)
    valid = (gmask > 0) & (gny < -0.05) & (gz > z_min) & (gz < forehead_top_z + 0.018)

    pts_eval = np.column_stack([gx[valid], gz[valid]])
    mapped = rbf(pts_eval)

    map_x = np.full(gx.shape, -10.0, dtype=np.float32)
    map_y = np.full(gx.shape, -10.0, dtype=np.float32)
    map_x[valid] = mapped[:, 0].astype(np.float32)
    map_y[valid] = mapped[:, 1].astype(np.float32)

    proj_bgr = cv2.remap(ref_bgr, map_x, map_y, interpolation=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)

    # Máscara suave sem costura: combina normal frontal (-ny), altura (testa/pescoço) e limite lateral (antes das orelhas!)
    front_w = np.clip((-gny - 0.14) / 0.40, 0.0, 1.0)
    top_w = np.clip((forehead_top_z + 0.010 - gz) / 0.024, 0.0, 1.0)
    bot_w = np.clip((gz - (chin_z - 0.052)) / 0.042, 0.0, 1.0)
    # Limita lateralmente para nunca pegar o fundo cinza atrás das orelhas!
    in_photo = (map_x > rw * 0.24) & (map_x < rw * 0.76) & (map_y > rh * 0.14) & (map_y < rh * 0.96)
    # Remove fundo cinza neutro (#404040) caso escape perto das têmporas
    hsv_p = cv2.cvtColor(proj_bgr, cv2.COLOR_BGR2HSV)
    not_grey_bg = (hsv_p[:, :, 1] > 18) | (hsv_p[:, :, 2] < 72)

    alpha = front_w * top_w * bot_w * valid.astype(np.float32) * in_photo.astype(np.float32) * not_grey_bg.astype(np.float32)
    alpha = cv2.GaussianBlur(alpha, (0, 0), sigmaX=18.0, sigmaY=18.0)
    alpha = np.clip(alpha * 1.12, 0.0, 1.0)

    # Carrega pele corporal base, upscale para 4096x4096 e harmoniza cor LAB com a pele real da foto!
    base_orig = cv2.imread(str(SRC_SKIN), cv2.IMREAD_COLOR)
    base_4k = cv2.resize(base_orig, (TEX_SIZE, TEX_SIZE), interpolation=cv2.INTER_CUBIC)
    skin_sample_mask = np.zeros((rh, rw), dtype=bool)
    skin_sample_mask[int(rh * 0.22):int(rh * 0.34), int(rw * 0.38):int(rw * 0.62)] = True
    skin_sample_mask[int(rh * 0.48):int(rh * 0.56), int(rw * 0.32):int(rw * 0.42)] = True
    base_matched = match_lab_skin_color(base_4k, ref_bgr, skin_sample_mask)

    # Composição final 4K sem emenda
    crop_base = base_matched[:, u0_px:].astype(np.float32)
    a3 = alpha[..., None]
    blended = crop_base * (1.0 - a3) + proj_bgr.astype(np.float32) * a3
    final_diff = base_matched.copy()
    final_diff[:, u0_px:] = np.clip(blended, 0, 255).astype(np.uint8)

    # =========================================================================
    # 2. EXTRAÇÃO LIMPA DE MAPA 4K DE MICRO-POROS & SULCOS ÀBÀJÀ (sem caroços de barba!)
    # =========================================================================
    gray_proj = cv2.cvtColor(proj_bgr, cv2.COLOR_BGR2GRAY).astype(np.float32)
    low_f = cv2.GaussianBlur(gray_proj, (0, 0), sigmaX=12.0)
    mid_f = cv2.GaussianBlur(gray_proj, (0, 0), sigmaX=2.8)
    # Mascara regiões muito escuras (barba/sobrancelha) para que pelos pintados não virem caroços na pele!
    skin_not_hair = np.clip((gray_proj - 46.0) / 30.0, 0.0, 1.0)
    hp_pores = (gray_proj - mid_f) * 1.45 * skin_not_hair
    hp_scars = (mid_f - low_f) * 1.15 * skin_not_hair
    detail = np.clip((hp_pores + hp_scars), -36.0, 36.0) * alpha

    bump_4k = np.full((TEX_SIZE, TEX_SIZE), 128.0, dtype=np.float32)
    bump_4k[:, u0_px:] = np.clip(128.0 + detail, 0, 255)
    bump_u8 = bump_4k.astype(np.uint8)

    # =========================================================================
    # 3. MAPA 4K DE ROUGHNESS FISIOLÓGICO (ZONA-T VIVA SUTIL vs PELE FOSCA)
    # =========================================================================
    rough_4k = np.full((TEX_SIZE, TEX_SIZE), 184.0, dtype=np.float32)  # ~0.72 corpo/pele natural
    t_nose = np.exp(-((gx / 0.020) ** 2 + ((gz - lm3d["nose_tip"][1]) / 0.030) ** 2)) * 0.72
    t_forehead = np.exp(-((gx / 0.042) ** 2 + ((gz - lm3d["forehead_mid"][1]) / 0.024) ** 2)) * 0.60
    t_cheek_l = np.exp(-(((gx - 0.042) / 0.022) ** 2 + ((gz - (eye_z - 0.024)) / 0.016) ** 2)) * 0.55
    t_cheek_r = np.exp(-(((gx + 0.042) / 0.022) ** 2 + ((gz - (eye_z - 0.024)) / 0.016) ** 2)) * 0.55
    t_lips = np.exp(-((gx / 0.026) ** 2 + ((gz - lm3d["mouth_c"][1]) / 0.014) ** 2)) * 0.85
    t_zone = np.clip(t_nose + t_forehead + t_cheek_l + t_cheek_r + t_lips, 0.0, 1.0) * alpha

    pore_var = np.clip(-hp_pores * 0.6, -12, 18) * alpha
    r_crop = 182.0 - t_zone * 48.0 + pore_var
    rough_4k[:, u0_px:] = np.clip(r_crop, 124, 224)
    rough_u8 = rough_4k.astype(np.uint8)

    # Salva os 3 mapas 4K oficiais + recorte de verificação imediata!
    p_diff = OUT_DIR / f"{char_name}_skin_oyo_diff.png"
    p_bump = OUT_DIR / f"{char_name}_skin_oyo_bump.png"
    p_rough = OUT_DIR / f"{char_name}_skin_oyo_rough.png"
    cv2.imwrite(str(p_diff), final_diff)
    cv2.imwrite(str(p_bump), bump_u8)
    cv2.imwrite(str(p_rough), rough_u8)

    # Recorte rotacionado em pé do rosto UV para inspeção visual imediata
    crop_v = final_diff[int(TEX_SIZE * 0.28):int(TEX_SIZE * 0.74), int(TEX_SIZE * 0.70):]
    crop_rot = cv2.rotate(crop_v, cv2.ROTATE_90_CLOCKWISE)
    cv2.imwrite(str(OUT_DIR / f"_verify_uv_{char_name}.jpg"), crop_rot, [cv2.IMWRITE_JPEG_QUALITY, 92])
    print(f"  [SAVED 4K] {p_diff.name}, {p_bump.name}, {p_rough.name}", flush=True)


def main():
    build_photoreal_character_maps("sango", SANGO_FACE_TARGETS, 1.84)
    build_photoreal_character_maps("eso", ESO_FACE_TARGETS, 1.80)
    print("\n✓ Projeção 4K VFX concluída para Aláàfin Ṣàngó e Soldado Ẹṣọ́!", flush=True)


if __name__ == "__main__":
    main()

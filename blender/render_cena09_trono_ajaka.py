"""
Cena 09 Oficial (V4 — 100% 3D BLENDER CYCLES NÍVEL HISTORY CHANNEL!) — BLOCO 03 (33 s = 792 frames @ 24 fps).
Consulta o estilo.md + AGENTS.md:
- ZERO imagens geradas para objetos ou mapas! ZERO búzios gigantes! ZERO cavalos quadrados!
- Plano 1 (0–9 s • f1–216): ÓRBITA 3D CINEMATOGRÁFICA 160° enquadrando a Coroa Real Yorùbá (*Adé*)
  INTEIRA (do pássaro *Òkín* em bronze no topo até as 108 longas franjas *ìbòjú* repousando na mesa
  de madeira Iroko), com os muros sagrados pintados em branco *efun* e marrom de guerreiros em pé ao fundo!
- Plano 2 (9–19 s • f217–456): Retrato 2.5D envelhecido de Rei Àjàká (mantido intacto do Bloco 03 v1).
- Plano 3 (19–33 s • f457–792): VOO AÉREO 3D IMERSIVO sobre a África Ocidental real (460×460 m, sem borda!):
  sobrevoa a cidadela fortificada de Òkò/Ọ̀yọ́ (com palácio central pintado de guerreiros em branco/marrom
  e telhados volumosos de sapê em camadas), acompanha a ESTRADA DE TERRA orgânica fundida no solo cruzando
  um RIO CINTILANTE por um vau de pedra/madeira com CAVALEIROS 3D REAIS (`Horse_animated.glb` + guerreiros
  montados) marchando rumo à cidadela rival fortificada de Òwu na colina oposta!
"""
import argparse
import json
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bmesh
import bpy
from mathutils import Euler, Vector

from assets_bloco03 import build_kingdom_war_banner, build_royal_ade_crown_altar
from assets_oyo import build_ruined_odi_wall
from cycles_utils import aim_camera, configure_cycles, find_node, reset_scene, set_input
from load_character_blend import load_soldado_eso
from polyhaven_oyo import (
    PH_ROOT,
    _load_image,
    apply_estilo_md_compositor,
    load_ph_model_prototypes,
    make_multilayer_oyo_stone_mud_material,
    make_oyo_palace_mural_wall_material,
    make_ph_pbr_material,
    polyhaven_ready,
    spawn_instance,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--camera", default="scenes/cena09_trono_ajaka/camera.json")
    p.add_argument("--out-dir", default="output/cena09_ajaka")
    p.add_argument("--quality", choices=["still-low", "video-low", "final", "final-1080p"], default="final")
    p.add_argument("--samples", type=int, default=24)
    p.add_argument("--frames", default=None)
    p.add_argument("--start-frame", type=int, default=None)
    p.add_argument("--end-frame", type=int, default=None)
    return p.parse_args(argv)


def ensure_cena09_camera_json(cam_path: Path, force_rebuild: bool = False):
    if cam_path.exists() and not force_rebuild:
        data = json.loads(cam_path.read_text(encoding="utf-8"))
        if data.get("version") == "v6_clear_savannah_horizon":
            return data
    cam_path.parent.mkdir(parents=True, exist_ok=True)
    fps = 24
    total_frames = 792  # 33,0 s
    frames = []
    for f in range(1, total_frames + 1):
        t = (f - 1) / float(fps)
        if f <= 216:
            # PLANO 1 (0–9 s): ÓRBITA 3D CINEMATOGRÁFICA 160° enquadrando a Coroa Adé INTEIRA (do pássaro Òkín até a mesa)!
            shot = "shot_01_orbita_3d_coroa_ade"
            u = (f - 1) / 215.0
            ease = u * u * (3.0 - 2.0 * u)
            ang = math.radians(-78.0 + 156.0 * ease)
            rad = 1.44 - 0.24 * ease
            px = math.sin(ang) * rad
            py = -math.cos(ang) * rad
            pz = 1.24 + 0.16 * ease
            pos = [px, py, pz]
            tgt = [0.0, 0.0, 1.25]
            focal = 44.0
        elif f <= 456:
            # PLANO 2 (9–19 s): Retrato 2.5D envelhecido de Rei Àjàká (mantido intacto)
            shot = "shot_02_retrato_25d_ajaka"
            u = (f - 217) / 239.0
            ease = u * u * (3.0 - 2.0 * u)
            pos = [-0.04 + 0.08 * ease, -104.25 + 0.52 * ease, 2.00 + 0.02 * ease]
            tgt = [0.0, -100.0, 2.00]
            focal = 52.0
        elif f <= 624:
            # PLANO 3A (19–26 s): VOO AÉREO 3D PANORÂMICO COM HORIZONTE ABERTO (céu no terço superior!)
            # Acompanha a longa estrada de terra ocre serpenteando ao lado do rio sinuoso na savana com
            # os 6 cavaleiros 3D reais nas sombras (contraluz) marchando rumo às montanhas distantes!
            shot = "shot_03a_voo_aereo_estrada_savana_infinita"
            u = (f - 457) / 167.0
            ease = u * u * (3.0 - 2.0 * u)
            px = -14.0 + 18.0 * ease
            py = 166.0 + 28.0 * ease
            pz = 10.5 - 2.2 * ease
            tx = 6.0 + 22.0 * ease
            ty = 228.0 + 34.0 * ease
            tz = 5.4 - 0.6 * ease
            pos = [px, py, pz]
            tgt = [tx, ty, tz]
            focal = 35.0
        else:
            # CORTE SECO (estilo.md) -> PLANO 3B (26–33 s): REINO DISTANTE DE ÒWU em outro território rochoso (X = 320)!
            shot = "shot_03b_voo_aereo_reino_distante_owu"
            u = (f - 625) / 167.0
            ease = u * u * (3.0 - 2.0 * u)
            ang = math.radians(-38.0 + 76.0 * ease)
            rad = 48.0 - 8.0 * ease
            px = 320.0 + math.sin(ang) * rad
            py = 180.0 - math.cos(ang) * rad
            pz = 18.5 + 4.5 * ease
            pos = [px, py, pz]
            tgt = [320.0, 180.0, 5.0]
            focal = 36.0

        frames.append({
            "frame": f, "t": round(t, 4), "shot": shot,
            "cut": f in (217, 457, 625),
            "pos_blender": [round(x, 4) for x in pos],
            "target_blender": [round(x, 4) for x in tgt],
            "focal_mm": focal,
        })
    data = {
        "scene": "cena09_trono_ajaka",
        "version": "v6_clear_savannah_horizon",
        "fps": fps,
        "total_frames": total_frames,
        "duration_s": 33.0,
        "frames": frames,
    }
    cam_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return data


def _build_portrait_card(scene, name, img_path: Path, stage_y=-100.0):
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, stage_y, 2.0))
    card = bpy.context.active_object
    card.name = name
    card.scale = (5.20, 2.925, 1.0)
    card.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0), "XYZ")
    mat = bpy.data.materials.new(f"{name}_Mat")
    if hasattr(mat, "use_nodes"):
        mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 1.02
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ti = nt.nodes.new("ShaderNodeTexImage")
    ti.image = _load_image(img_path, "sRGB")
    ti.extension = "EXTEND"
    nt.links.new(tc.outputs["UV"], ti.inputs["Vector"])
    nt.links.new(ti.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    card.data.materials.append(mat)
    card.visible_shadow = False
    return card


def _road_xy_from_u(u):
    """Estrada larga e natural de terra ocre serpenteando pelo centro da savana (u=0..1 -> y_local=-25..+120)."""
    rx = -10.0 + 46.0 * u + 8.5 * math.sin(u * math.pi * 2.1)
    ry_l = -25.0 + 145.0 * u
    return rx, ry_l


def _road_dist(x, y_local):
    """Distância mínima aproximada do ponto (x, y_local) até a estrada comercial (para fundir no solo!)."""
    best = 999.0
    for i in range(42):
        rx, ry = _road_xy_from_u(i / 41.0)
        d = math.hypot(x - rx, y_local - ry)
        if d < best:
            best = d
    return best


def _river_x_from_y(y_local):
    """Rio natural da savana serpenteando em curvas suaves à esquerda da estrada (nunca faixa reta!)."""
    return -18.0 + 0.14 * y_local + 9.5 * math.sin(y_local * 0.055 + 0.6)


def _terrain_height(x, y_local):
    """Relevo amplo e legível da savana africana: rio sinuoso à esquerda, estrada firme no vale central, colinas laterais e serras no horizonte."""
    x_riv = _river_x_from_y(y_local)
    d_riv = abs(x - x_riv)
    # Leito natural largo e suave do rio (sem degrau reto artificial)
    river_cut = -3.1 * math.exp(-((d_riv / 7.8) ** 2))

    # Colinas suaves emoldurando a direita e a esquerda distante
    hill_right = 6.5 * math.exp(-(((x - 42.0) / 26.0) ** 2)) * (0.65 + 0.35 * math.sin(y_local * 0.045))
    hill_left = 5.5 * math.exp(-(((x + 56.0) / 28.0) ** 2)) * (0.65 + 0.35 * math.cos(y_local * 0.04))
    # Cadeia montanhosa distante no horizonte (dá profundidade imediata de documentário!)
    ridge_far = 20.0 * math.exp(-(((y_local - 138.0) / 36.0) ** 2)) * (0.60 + 0.40 * math.sin(x * 0.032 + 0.7))
    undul = 0.75 * math.sin(x * 0.045) * math.cos(y_local * 0.042) + 0.28 * math.sin(x * 0.13 + y_local * 0.11)
    return river_cut + hill_right + hill_left + ridge_far + undul


def _terrain_height_owu(x_rel, y_rel):
    """Relevo separado do Reino Distante de Òwu (Palco 3B em X = 320): platô rochoso elevado cercado por escarpas!"""
    plateau = 6.2 * math.exp(-((x_rel ** 2 + y_rel ** 2) / 920.0))
    cliffs_bg = 18.0 * math.exp(-(((y_rel - 95.0) / 34.0) ** 2)) * (0.6 + 0.4 * math.cos(x_rel * 0.04))
    undul = 1.1 * math.sin(x_rel * 0.06) * math.cos(y_rel * 0.055) + 0.4 * math.sin(x_rel * 0.18)
    return plateau + cliffs_bg + undul


def _make_crisp_3scale_rock_cliff_mat(name="CrispAfricanCliffRock3Scale2K"):
    """
    Shader fotográfico triplanar (BOX) 3-escalas para rochas e penhascos africanos:
    - Textura real 2K `rock_face_03` projetada em BOX (sem esticar nunca, mesmo em penhascos 6x!)
    - Variação mineral macro (ocre-laterita + granito escuro + poeira nas frestas via AO)
    - Duplo relevo: NormalGL 2K (força 2.0) + micro-fissuras/grãos em Bump (Scale=48, Strength=0.55)
    """
    mat = bpy.data.materials.new(name)
    if hasattr(mat, "use_nodes"):
        mat.use_nodes = True
    nt = mat.node_tree
    bsdf = find_node(nt.nodes, "BSDF_PRINCIPLED")
    set_input(bsdf, "Roughness", 0.86)
    set_input(bsdf, "Specular IOR Level", 0.22)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.18, 0.18, 0.18)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    # Macro variação de estratos rochosos (marrom-avermelhado vs pedra cinza-ocre)
    macro_n = nt.nodes.new("ShaderNodeTexNoise")
    macro_n.inputs["Scale"].default_value = 0.22
    macro_n.inputs["Detail"].default_value = 8.0
    macro_n.inputs["Roughness"].default_value = 0.68
    nt.links.new(tc.outputs["Object"], macro_n.inputs["Vector"])

    # Micro-fissuras e grão mineral de alta nitidez
    micro_n = nt.nodes.new("ShaderNodeTexNoise")
    micro_n.inputs["Scale"].default_value = 12.0
    micro_n.inputs["Detail"].default_value = 12.0
    micro_n.inputs["Roughness"].default_value = 0.78
    nt.links.new(tc.outputs["Object"], micro_n.inputs["Vector"])

    base_col = None
    prev_norm = None
    for asset_id in ("rock_face_03", "rock_boulder_cracked", "cliff_side"):
        mp_f = PH_ROOT / "textures" / asset_id / "manifest.json"
        if not mp_f.exists():
            continue
        maps = json.loads(mp_f.read_text(encoding="utf-8"))
        if maps.get("Diffuse"):
            td = nt.nodes.new("ShaderNodeTexImage")
            td.image = _load_image(PH_ROOT / maps["Diffuse"], "sRGB")
            td.projection = "BOX"
            td.projection_blend = 0.25
            nt.links.new(mp.outputs["Vector"], td.inputs["Vector"])
            base_col = td.outputs["Color"]
        if maps.get("nor_gl"):
            tn = nt.nodes.new("ShaderNodeTexImage")
            tn.image = _load_image(PH_ROOT / maps["nor_gl"], "Non-Color")
            tn.projection = "BOX"
            tn.projection_blend = 0.25
            nt.links.new(mp.outputs["Vector"], tn.inputs["Vector"])
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nm.inputs["Strength"].default_value = 2.0
            nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
            prev_norm = nm.outputs["Normal"]
        break

    if base_col is not None:
        mx_t = nt.nodes.new("ShaderNodeMix"); mx_t.data_type = "RGBA"; mx_t.blend_type = "MULTIPLY"
        mx_t.inputs["Factor"].default_value = 0.55
        nt.links.new(base_col, mx_t.inputs[6])
        mx_t.inputs[7].default_value = (0.78, 0.54, 0.36, 1.0)
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples = 4; ao.inputs["Distance"].default_value = 1.8
        mx_a = nt.nodes.new("ShaderNodeMix"); mx_a.data_type = "RGBA"; mx_a.blend_type = "MULTIPLY"
        mx_a.inputs["Factor"].default_value = 0.72
        nt.links.new(mx_t.outputs[2], mx_a.inputs[6])
        nt.links.new(ao.outputs["AO"], mx_a.inputs[7])
        nt.links.new(mx_a.outputs[2], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (0.28, 0.20, 0.14, 1.0)

    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.58
    bmp.inputs["Distance"].default_value = 0.08
    nt.links.new(micro_n.outputs["Fac"], bmp.inputs["Height"])
    if prev_norm is not None:
        nt.links.new(prev_norm, bmp.inputs["Normal"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _make_blended_savannah_road_terrain_mat(name="SavannahRoadBlended2K", use_road_mask=True):
    """
    Terreno 2K de alta nitidez (3 escalas: manchas macro de solo/vegetação seca + 2K laterita/estrada
    + micro-cascalho em Bump) com ESTRADA DE TERRA BATIDA fundida organicamente via Vertex Color!
    """
    mat = bpy.data.materials.new(name)
    if hasattr(mat, "use_nodes"):
        mat.use_nodes = True
    nt = mat.node_tree
    bsdf = find_node(nt.nodes, "BSDF_PRINCIPLED")
    set_input(bsdf, "Specular IOR Level", 0.09)

    tc = nt.nodes.new("ShaderNodeTexCoord")

    # Ruído macro de manchas naturais de terra seca / mato queimado / cascalho (quebra 100% o aspecto liso!)
    macro_s = nt.nodes.new("ShaderNodeTexNoise")
    macro_s.inputs["Scale"].default_value = 0.055
    macro_s.inputs["Detail"].default_value = 7.0
    macro_s.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], macro_s.inputs["Vector"])

    # Micro-grão e pedregulhos finos de alta nitidez
    grit_n = nt.nodes.new("ShaderNodeTexNoise")
    grit_n.inputs["Scale"].default_value = 2.8
    grit_n.inputs["Detail"].default_value = 12.0
    grit_n.inputs["Roughness"].default_value = 0.78
    nt.links.new(tc.outputs["Object"], grit_n.inputs["Vector"])

    comb_m = None
    if use_road_mask:
        vc = nt.nodes.new("ShaderNodeVertexColor")
        vc.layer_name = "RoadMask"
        rn = nt.nodes.new("ShaderNodeTexNoise")
        rn.inputs["Scale"].default_value = 0.42
        rn.inputs["Detail"].default_value = 6.0
        nt.links.new(tc.outputs["Object"], rn.inputs["Vector"])
        add_m = nt.nodes.new("ShaderNodeMath")
        add_m.operation = "MULTIPLY_ADD"
        add_m.inputs[1].default_value = 0.34
        add_m.inputs[2].default_value = -0.17
        nt.links.new(rn.outputs["Fac"], add_m.inputs[0])
        comb_m = nt.nodes.new("ShaderNodeMath")
        comb_m.operation = "ADD"
        comb_m.use_clamp = True
        nt.links.new(vc.outputs["Color"], comb_m.inputs[0])
        nt.links.new(add_m.outputs["Value"], comb_m.inputs[1])

    def _load_tex_set(asset_id, sc):
        mp_f = PH_ROOT / "textures" / asset_id / "manifest.json"
        maps = json.loads(mp_f.read_text(encoding="utf-8"))
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (sc, sc, 1.0)
        nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
        out = {}
        for k, cs in (("Diffuse", "sRGB"), ("Rough", "Non-Color"), ("nor_gl", "Non-Color")):
            if maps.get(k):
                ti = nt.nodes.new("ShaderNodeTexImage")
                ti.image = _load_image(PH_ROOT / maps[k], colorspace=cs)
                nt.links.new(mp.outputs["Vector"], ti.inputs["Vector"])
                out[k] = ti.outputs["Color"]
        return out

    if polyhaven_ready():
        soil = _load_tex_set("red_laterite_soil_stones", 88.0)
        cracked = _load_tex_set("cracked_red_ground", 72.0)
        road = _load_tex_set("dry_ground_01", 96.0)

        # Mistura natural entre solo laterítico pedregoso e terra rachada/capim seco da savana!
        mx_sav = nt.nodes.new("ShaderNodeMix"); mx_sav.data_type = "RGBA"
        nt.links.new(macro_s.outputs["Fac"], mx_sav.inputs["Factor"])
        nt.links.new(soil["Diffuse"], mx_sav.inputs[6])
        nt.links.new(cracked["Diffuse"], mx_sav.inputs[7])

        ts = nt.nodes.new("ShaderNodeMix"); ts.data_type = "RGBA"; ts.blend_type = "MULTIPLY"
        ts.inputs["Factor"].default_value = 0.44
        nt.links.new(mx_sav.outputs[2], ts.inputs[6])
        ts.inputs[7].default_value = (0.78, 0.48, 0.28, 1.0)

        if comb_m is not None:
            tr = nt.nodes.new("ShaderNodeMix"); tr.data_type = "RGBA"; tr.blend_type = "MULTIPLY"
            tr.inputs["Factor"].default_value = 0.18
            nt.links.new(road["Diffuse"], tr.inputs[6])
            tr.inputs[7].default_value = (1.00, 0.88, 0.68, 1.0)

            mx_c = nt.nodes.new("ShaderNodeMix"); mx_c.data_type = "RGBA"
            nt.links.new(comb_m.outputs["Value"], mx_c.inputs["Factor"])
            nt.links.new(ts.outputs[2], mx_c.inputs[6])
            nt.links.new(tr.outputs[2], mx_c.inputs[7])
            nt.links.new(mx_c.outputs[2], bsdf.inputs["Base Color"])
        else:
            nt.links.new(ts.outputs[2], bsdf.inputs["Base Color"])

        set_input(bsdf, "Roughness", 0.89)
        prev_n = None
        if soil.get("nor_gl"):
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nm.inputs["Strength"].default_value = 1.95
            nt.links.new(soil["nor_gl"], nm.inputs["Color"])
            prev_n = nm.outputs["Normal"]
        bmp = nt.nodes.new("ShaderNodeBump")
        bmp.inputs["Strength"].default_value = 0.52
        bmp.inputs["Distance"].default_value = 0.06
        nt.links.new(grit_n.outputs["Fac"], bmp.inputs["Height"])
        if prev_n is not None:
            nt.links.new(prev_n, bmp.inputs["Normal"])
        nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    else:
        bsdf.inputs["Base Color"].default_value = (0.36, 0.18, 0.10, 1.0)
        set_input(bsdf, "Roughness", 0.92)
    return mat


def _add_shaggy_thatch_roof(bm_roofs, hx, hy, hz_base, radius, height, rng):
    """Esculpe telhado africano de sapê/palha em 3 camadas escalonadas com franjas irregulares (ZERO cone de papel!)."""
    tiers = [
        (0.00, radius * 1.24, radius * 0.80, height * 0.42),
        (0.32, radius * 0.92, radius * 0.46, height * 0.40),
        (0.64, radius * 0.56, 0.10,          height * 0.38),
    ]
    for fz, r1, r2, th in tiers:
        ret = bmesh.ops.create_cone(bm_roofs, cap_ends=True, segments=22, radius1=r1, radius2=r2, depth=th)
        for v in ret["verts"]:
            if v.co.z < 0.0:
                # Borda inferior do sapê desfiada e irregular
                ang = math.atan2(v.co.y, v.co.x)
                fray = 1.0 + 0.07 * math.sin(ang * 11.0 + hx) + rng.uniform(-0.04, 0.05)
                v.co.x *= fray
                v.co.y *= fray
                v.co.z += rng.uniform(-0.10, 0.06)
            else:
                v.co.x += rng.uniform(-0.03, 0.03)
                v.co.y += rng.uniform(-0.03, 0.03)
        bmesh.ops.translate(bm_roofs, vec=(hx, hy, hz_base + fz * height + th * 0.5), verts=ret["verts"])


def _build_west_african_citadel(scene, name, cx, cy_world, y_center, radius, outer_mud_mat, palace_mural_mat, thatch_mat, is_oyo=True, seed=950, height_fn=None):
    """Cidadela africana realista em 3D: muralhas externas de pedra/barro, palácio central com murais branco/marrom e casas de sapê volumoso!"""
    rng = random.Random(seed)
    hfn = height_fn or (lambda wx, wy: _terrain_height(wx, wy - y_center))

    # 1. Muralhas externas de pedra/barro desgastado (sem listras esticadas!)
    n_walls = 8
    for wi in range(n_walls):
        if wi == (1 if is_oyo else 5):
            continue
        ang = (wi / float(n_walls)) * math.pi * 2.0
        wx = cx + math.cos(ang) * radius
        wy = cy_world + math.sin(ang) * radius
        wz = hfn(wx, wy) - 0.35
        w = build_ruined_odi_wall(location=(wx, wy, wz), with_roots=False, seed=seed + wi, mud_mat=outer_mud_mat, root_mat=None, include_procedural_grass=False)
        w.scale = Vector((radius * 0.088, 0.72, 1.05 if is_oyo else 1.22))
        w.rotation_euler = Euler((0.0, 0.0, ang + math.pi * 0.5), "XYZ")

    # 2. Casas circulares de barro + telhados de sapê em 3 camadas desfiadas!
    bm_walls = bmesh.new()
    bm_roofs = bmesh.new()
    n_huts = 18 if is_oyo else 24
    for hi in range(n_huts):
        r_h = rng.uniform(3.4, radius * 0.74)
        a_h = rng.uniform(0.0, math.pi * 2.0)
        hx = cx + math.cos(a_h) * r_h
        hy = cy_world + math.sin(a_h) * r_h
        hz = hfn(hx, hy) - 0.15
        hr = rng.uniform(1.4, 2.2)
        hh = rng.uniform(1.8, 2.5)
        rw = bmesh.ops.create_cone(bm_walls, cap_ends=True, segments=14, radius1=hr, radius2=hr * 0.94, depth=hh)
        bmesh.ops.translate(bm_walls, vec=(hx, hy, hz + hh * 0.5), verts=rw["verts"])
        _add_shaggy_thatch_roof(bm_roofs, hx, hy, hz + hh - 0.18, hr, hh * 1.05, rng)

    for suf, bm_cur, mat_cur in (("MudHuts", bm_walls, outer_mud_mat), ("ThatchRoofs", bm_roofs, thatch_mat)):
        bmesh.ops.recalc_face_normals(bm_cur, faces=bm_cur.faces)
        mesh = bpy.data.meshes.new(f"{name}_{suf}Mesh")
        bm_cur.to_mesh(mesh)
        bm_cur.free()
        uv_l = mesh.uv_layers.new(name="UVMap")
        for poly in mesh.polygons:
            for li in poly.loop_indices:
                co = mesh.vertices[mesh.loops[li].vertex_index].co
                uv_l.data[li].uv = (co.x * 0.55 + co.y * 0.55, co.z * 0.55)
        for p in mesh.polygons:
            p.use_smooth = True
        obj = bpy.data.objects.new(f"{name}_{suf}", mesh)
        scene.collection.objects.link(obj)
        obj.data.materials.append(mat_cur)

    # 3. Palácio Real central (*Ààfin*) com paredes lisas de barro PINTADAS EM BRANCO E MARROM (guerreiros em pé!)
    cz_c = hfn(cx, cy_world) - 0.15
    bm_pal = bmesh.new()
    rc = bmesh.ops.create_cube(bm_pal, size=1.0)
    for v in rc["verts"]:
        v.co = Vector((v.co.x * 7.2, v.co.y * 5.6, (v.co.z + 0.5) * 3.4))
    bmesh.ops.recalc_face_normals(bm_pal, faces=bm_pal.faces)
    m_pal = bpy.data.meshes.new(f"{name}_RoyalPalaceMesh")
    bm_pal.to_mesh(m_pal)
    bm_pal.free()
    uv_p = m_pal.uv_layers.new(name="UVMap")
    for poly in m_pal.polygons:
        nx, ny = abs(poly.normal.x), abs(poly.normal.y)
        for li in poly.loop_indices:
            co = m_pal.vertices[m_pal.loops[li].vertex_index].co
            u_coord = (co.y if nx > ny else co.x) / 6.5 + 0.5
            uv_p.data[li].uv = (u_coord, co.z / 3.4)
    pal_obj = bpy.data.objects.new(f"{name}_RoyalPalace", m_pal)
    scene.collection.objects.link(pal_obj)
    pal_obj.location = Vector((cx, cy_world, cz_c))
    pal_obj.data.materials.append(palace_mural_mat if is_oyo else outer_mud_mat)

    # Telhado volumoso de sapê escalonado do Palácio Real
    bm_pr = bmesh.new()
    _add_shaggy_thatch_roof(bm_pr, cx, cy_world, cz_c + 3.15, 4.6, 3.2, rng)
    bmesh.ops.recalc_face_normals(bm_pr, faces=bm_pr.faces)
    m_pr = bpy.data.meshes.new(f"{name}_PalaceRoofMesh")
    bm_pr.to_mesh(m_pr)
    bm_pr.free()
    uv_pr = m_pr.uv_layers.new(name="UVMap")
    for poly in m_pr.polygons:
        for li in poly.loop_indices:
            co = m_pr.vertices[m_pr.loops[li].vertex_index].co
            uv_pr.data[li].uv = (co.x * 0.55 + co.y * 0.55, co.z * 0.55)
    pr_obj = bpy.data.objects.new(f"{name}_PalaceRoof", m_pr)
    scene.collection.objects.link(pr_obj)
    pr_obj.data.materials.append(thatch_mat)

    # 4. Estandartes de guerra (Carmesim = Ọ̀yọ́ | Índigo/Ocre = Òwu)
    flags = []
    for bi in range(4):
        ba = (bi / 4.0) * math.pi * 2.0 + 0.4
        bx = cx + math.cos(ba) * (radius * 0.88)
        by = cy_world + math.sin(ba) * (radius * 0.88)
        bz = hfn(bx, by)
        br, fl = build_kingdom_war_banner(f"{name}_Banner_{bi}", location=(bx, by, bz), rot_z_deg=rng.uniform(-25, 25), is_oyo=is_oyo)
        br.scale = Vector((1.55, 1.55, 1.55))
        flags.append(fl)
    return flags


def _build_real_3d_horse_caravan(scene, y_center):
    """Carrega CAVALOS 3D REAIS (`Horse_animated.glb` com pelagem 2K) + cavaleiros 3D marchando pela estrada (ZERO cubos!)."""
    glb = PROJECT_ROOT / "assets_3d" / "horse" / "Horse_animated.glb"
    existing = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(glb))
    imported = [o for o in bpy.data.objects if o not in existing]
    proto = next(o for o in imported if o.type == "MESH")
    for o in imported:
        if o is not proto:
            bpy.data.objects.remove(o, do_unlink=True)
    if proto.data.shape_keys and proto.data.shape_keys.animation_data:
        proto.data.shape_keys.animation_data_clear()

    # Gera UV cúbico métrico no protótipo do cavalo + pelagem fosca realista 2K
    mesh_h = proto.data
    uv_l = mesh_h.uv_layers.active or mesh_h.uv_layers.new(name="UVMap")
    for poly in mesh_h.polygons:
        nx, ny, nz = abs(poly.normal.x), abs(poly.normal.y), abs(poly.normal.z)
        for li in poly.loop_indices:
            co = mesh_h.vertices[mesh_h.loops[li].vertex_index].co
            uv_l.data[li].uv = (co.y / 55.0, co.z / 55.0) if (nx >= ny and nx >= nz) else ((co.x / 55.0, co.z / 55.0) if (ny >= nx and ny >= nz) else (co.x / 55.0, co.y / 55.0))

    hmat = bpy.data.materials.new("CaravanHorseHide2K")
    if hasattr(hmat, "use_nodes"):
        hmat.use_nodes = True
    nt = hmat.node_tree
    bsdf = find_node(nt.nodes, "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.065, 0.026, 0.012, 1.0)
    set_input(bsdf, "Roughness", 0.78)
    set_input(bsdf, "Specular IOR Level", 0.12)
    # Pelagem castanha-escura natural (sem manchas de leopardo) mantendo os cavaleiros ricos nas sombras!
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ns_h = nt.nodes.new("ShaderNodeTexNoise")
    ns_h.inputs["Scale"].default_value = 18.0
    ns_h.inputs["Detail"].default_value = 8.0
    nt.links.new(tc.outputs["Object"], ns_h.inputs["Vector"])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
    mx.inputs[6].default_value = (0.042, 0.018, 0.008, 1.0)
    mx.inputs[7].default_value = (0.115, 0.048, 0.020, 1.0)
    nt.links.new(ns_h.outputs["Fac"], mx.inputs["Factor"])
    nt.links.new(mx.outputs[2], bsdf.inputs["Base Color"])
    bmp_h = nt.nodes.new("ShaderNodeBump")
    bmp_h.inputs["Strength"].default_value = 0.25
    bmp_h.inputs["Distance"].default_value = 0.01
    nt.links.new(ns_h.outputs["Fac"], bmp_h.inputs["Height"])
    nt.links.new(bmp_h.outputs["Normal"], bsdf.inputs["Normal"])
    for p in mesh_h.polygons:
        p.use_smooth = True
    mesh_h.materials.clear()
    mesh_h.materials.append(hmat)
    # Remove o protótipo da cena após clonar para os 6 cavaleiros reais!
    units = []
    for ui in range(6):
        root_u = bpy.data.objects.new(f"CaravanRealRiderRoot_{ui}", None)
        scene.collection.objects.link(root_u)
        root_u.location = Vector((0.0, y_center, 0.0))

        h_o = bpy.data.objects.new(f"CaravanRealHorse_{ui}", mesh_h)
        scene.collection.objects.link(h_o)
        h_o.parent = root_u
        h_o.scale = Vector((0.0112, 0.0112, 0.0112))
        h_o.rotation_mode = "XYZ"
        h_o.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
        w_m = h_o.modifiers.new("WeldHorse", "WELD")
        w_m.merge_threshold = 0.002
        s_m = h_o.modifiers.new("SubsurfHorse", "SUBSURF")
        s_m.levels = 1
        s_m.render_levels = 2

        # Cavaleiro 3D real montado (`load_soldado_eso`)
        ra, _ = load_soldado_eso(location=(0.0, 0.0, 0.72), rot_z_deg=0.0, tag=f"AerialRider_{ui}", hide_fur_for_distant=True, variant=ui % 2)
        ra.parent = root_u
        ra.scale = Vector((0.88, 0.88, 0.88))
        units.append((root_u, ui))

    bpy.data.objects.remove(proto, do_unlink=True)
    return units


def build_cena09_world(scene):
    world = scene.world
    if hasattr(world, "use_nodes"):
        world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")

    sky_src = None
    if polyhaven_ready():
        mp_h = PH_ROOT / "hdris" / "goegap_road" / "manifest.json"
        if mp_h.exists():
            hpath = (PH_ROOT / json.loads(mp_h.read_text(encoding="utf-8"))["hdri"]).resolve()
            tc = nt.nodes.new("ShaderNodeTexCoord")
            mp = nt.nodes.new("ShaderNodeMapping")
            mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(142.0))
            nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
            env = nt.nodes.new("ShaderNodeTexEnvironment")
            env.image = _load_image(hpath, colorspace="Linear Rec.709")
            nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
            sky_src = env.outputs["Color"]

    sky_mix = nt.nodes.new("ShaderNodeMix")
    sky_mix.data_type = "RGBA"
    sky_mix.inputs[7].default_value = (0.015, 0.012, 0.010, 1.0)
    if sky_src is not None:
        nt.links.new(sky_src, sky_mix.inputs[6])
    else:
        sky_mix.inputs[6].default_value = (0.42, 0.30, 0.20, 1.0)
    nt.links.new(sky_mix.outputs[2], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.25
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # =========================================================================
    # PALCO 1 (Y = 0): CÂMARA REAL 360° COM MUROS PINTADOS DE GUERREIROS + COROA ADÉ 100% 3D!
    # =========================================================================
    mural_chamber_mat = make_oyo_palace_mural_wall_material(
        "ChamberWarriorMural2K", uv_scale=(1.0, 1.0, 1.0), darken=0.82
    )
    soil_mat = (
        make_ph_pbr_material(
            "red_laterite_soil_stones", name="ChamberFloor2K",
            uv_scale=(12.0, 12.0, 1.0), tint_rgb=(0.54, 0.30, 0.18),
            tint_fac=0.52, rough_add=0.18, normal_strength=1.40, disp_scale=0.0,
        )
        if polyhaven_ready() else bpy.data.materials.new("SoilFB")
    )
    # Câmara circular 360° (raio 2,25 m) com UV cilíndrico limpo -> guerreiros pintados 100% EM PÉ ao fundo!
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=2.25, depth=3.0, location=(0.0, 0.0, 1.50))
    chamber = bpy.context.active_object
    chamber.name = "RoyalCrownChamber360"
    bm_ch = bmesh.new()
    bm_ch.from_mesh(chamber.data)
    bmesh.ops.reverse_faces(bm_ch, faces=bm_ch.faces)
    bm_ch.to_mesh(chamber.data)
    bm_ch.free()
    uv_ch = chamber.data.uv_layers.active or chamber.data.uv_layers.new(name="UVMap")
    for poly in chamber.data.polygons:
        for li in poly.loop_indices:
            co = chamber.data.vertices[chamber.data.loops[li].vertex_index].co
            ang_u = (math.atan2(co.y, co.x) / (2.0 * math.pi) + 0.5) * 4.0
            v_z = (co.z + 1.5) / 3.0
            uv_ch.data[li].uv = (ang_u, v_z)
    chamber.data.materials.append(mural_chamber_mat)

    bpy.ops.mesh.primitive_plane_add(size=10.0, location=(0.0, 0.0, 0.0))
    fl = bpy.context.active_object
    fl.data.materials.append(soil_mat)

    key_ld = bpy.data.lights.new("CrownRakingKey", type="AREA")
    key_ld.energy = 88.0
    key_ld.color = (1.0, 0.76, 0.46)
    key_ld.size = 0.50
    key_o = bpy.data.objects.new("CrownRakingKey", key_ld)
    scene.collection.objects.link(key_o)
    key_o.location = Vector((-1.15, -0.85, 1.85))
    key_o.rotation_euler = (Vector((0.0, 0.0, 1.15)) - key_o.location).to_track_quat("-Z", "Y").to_euler()

    rim_ld = bpy.data.lights.new("CrownRimBack", type="AREA")
    rim_ld.energy = 48.0
    rim_ld.color = (1.0, 0.72, 0.40)
    rim_ld.size = 0.85
    rim_o = bpy.data.objects.new("CrownRimBack", rim_ld)
    scene.collection.objects.link(rim_o)
    rim_o.location = Vector((0.85, 0.95, 1.98))
    rim_o.rotation_euler = (Vector((0.0, 0.0, 1.22)) - rim_o.location).to_track_quat("-Z", "Y").to_euler()

    wall_ld = bpy.data.lights.new("ChamberMuralWash", type="POINT")
    wall_ld.energy = 48.0
    wall_ld.color = (1.0, 0.58, 0.26)
    wall_ld.shadow_soft_size = 0.40
    wall_o = bpy.data.objects.new("ChamberMuralWash", wall_ld)
    scene.collection.objects.link(wall_o)
    wall_o.location = Vector((0.0, 1.25, 1.65))

    build_royal_ade_crown_altar(location=(0.0, 0.0, 0.0))

    # =========================================================================
    # PALCO 2 (Y = -100): RETRATO 2.5D ENVELHECIDO DE REI ÀJÀKÁ (INALTERADO)
    # =========================================================================
    _build_portrait_card(scene, "Portrait25D_AjakaCard", PROJECT_ROOT / "assets_3d" / "portraits_25d" / "portrait_ajaka.jpg", stage_y=-100.0)

    # =========================================================================
    # PALCO 3 (Y = +180): VOO AÉREO 3D REAL (460×460 m) — ÒKÒ × RIO × ESTRADA ORGÂNICA + CAVALEIROS REAIS × ÒWU!
    # =========================================================================
    # Sol rasante dourado em CONTRALUZ DRAMÁTICO (17° elevação, azimute 152°):
    # mantém os cavaleiros 3D na estrada SEMPRE NAS SOMBRAS projetando sombras longas de cinema sobre a estrada e o rio!
    y_c = 180.0
    sun_ld = bpy.data.lights.new("AerialSavannahSun", type="SUN")
    sun_ld.energy = 6.2
    sun_ld.color = (1.0, 0.74, 0.42)
    sun_ld.angle = math.radians(1.5)
    sun_o = bpy.data.objects.new("AerialSavannahSun", sun_ld)
    scene.collection.objects.link(sun_o)
    sun_o.rotation_euler = Euler((math.radians(73.0), 0.0, math.radians(152.0)), "XYZ")

    # Terreno amplo de 460×460 m (ZERO borda de mapa visível no horizonte!) com Vertex Color `RoadMask`!
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=140, y_subdivisions=140, size=460.0, location=(0.0, y_c, 0.0))
    terr = bpy.context.active_object
    terr.name = "WestAfricaAerialTerrain460m"
    m_t = terr.data
    road_col = m_t.color_attributes.new(name="RoadMask", type="BYTE_COLOR", domain="CORNER")
    # Primeiro calcula relevo + guarda distância da estrada larga e legível (4,5 m) por vértice!
    v_road = []
    for v in m_t.vertices:
        z_t = _terrain_height(v.co.x, v.co.y)
        d_rd = _road_dist(v.co.x, v.co.y)
        if d_rd < 4.2:
            z_t -= 0.16 * math.exp(-((d_rd / 2.4) ** 2))
        v.co.z = z_t
        mask = max(0.0, min(1.0, 1.0 - max(0.0, d_rd - 2.2) / 2.4))
        v_road.append(mask)
    for poly in m_t.polygons:
        poly.use_smooth = True
        for li in poly.loop_indices:
            mk = v_road[m_t.loops[li].vertex_index]
            road_col.data[li].color = (mk, mk, mk, 1.0)

    terr.data.materials.append(_make_blended_savannah_road_terrain_mat("SavannahRoadBlended2K"))

    # Rio natural africano com água barrenta-ardósia e ondulação real (ZERO faixa azul espelhada artificial!)
    bpy.ops.mesh.primitive_plane_add(size=420.0, location=(0.0, y_c, -1.35))
    river = bpy.context.active_object
    river.name = "SavannahRiverWater"
    w_mat = bpy.data.materials.new("SavannahRiverMat")
    if hasattr(w_mat, "use_nodes"):
        w_mat.use_nodes = True
    wnt = w_mat.node_tree
    wbsdf = find_node(wnt.nodes, "BSDF_PRINCIPLED")
    wbsdf.inputs["Base Color"].default_value = (0.048, 0.056, 0.052, 1.0)  # Água natural barrenta-ardósia de rio africano
    set_input(wbsdf, "Roughness", 0.22)
    set_input(wbsdf, "IOR", 1.333)
    set_input(wbsdf, "Specular IOR Level", 0.45)
    wtc = wnt.nodes.new("ShaderNodeTexCoord")
    wns = wnt.nodes.new("ShaderNodeTexNoise")
    wns.inputs["Scale"].default_value = 95.0
    wns.inputs["Detail"].default_value = 8.0
    wns.inputs["Roughness"].default_value = 0.62
    wnt.links.new(wtc.outputs["Object"], wns.inputs["Vector"])
    wb = wnt.nodes.new("ShaderNodeBump")
    wb.inputs["Strength"].default_value = 0.34
    wb.inputs["Distance"].default_value = 0.08
    wnt.links.new(wns.outputs["Fac"], wb.inputs["Height"])
    wnt.links.new(wb.outputs["Normal"], wbsdf.inputs["Normal"])
    river.data.materials.append(w_mat)

    citadel_mud = make_multilayer_oyo_stone_mud_material("AerialCitadelMud2K") if polyhaven_ready() else bpy.data.materials.new("CMFB")
    oyo_mural_mat = make_oyo_palace_mural_wall_material("AerialOyoPalaceMural2K", uv_scale=(1.0, 1.0, 1.0), darken=0.90)
    thatch_mat = (
        make_ph_pbr_material(
            "bark_brown_02", name="SavannahShaggyThatch2K",
            uv_scale=(3.5, 3.5, 1.0), tint_rgb=(0.56, 0.42, 0.22),
            tint_fac=0.60, rough_add=0.26, normal_strength=1.85, disp_scale=0.0,
        )
        if polyhaven_ready() else bpy.data.materials.new("ThFB")
    )

    # Sem cidade colada no Palco 3A — 100% foco na estrada da savana, rio sinuoso e cavaleiros em marcha!
    flags_oko = []

    # PALCO 3B (X = 320, Y = 180): REINO DISTANTE DE ÒWU EM OUTRO TERRITÓRIO ROCHOSO (NUNCA COLADO A ÒKÒ!)
    owu_x = 320.0
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=90, y_subdivisions=90, size=320.0, location=(owu_x, y_c, 0.0))
    terr_owu = bpy.context.active_object
    terr_owu.name = "OwuDistantHighlandTerrain"
    for v in terr_owu.data.vertices:
        v.co.z = _terrain_height_owu(v.co.x, v.co.y)
    for p in terr_owu.data.polygons:
        p.use_smooth = True
    owu_soil = _make_blended_savannah_road_terrain_mat("OwuHighlandSoil3Scale2K", use_road_mask=False)
    terr_owu.data.materials.append(owu_soil)

    flags_owu = _build_west_african_citadel(
        scene, "Citadel_Rival_Owu_Distant", cx=owu_x, cy_world=y_c, y_center=y_c, radius=17.5,
        outer_mud_mat=citadel_mud, palace_mural_mat=oyo_mural_mat, thatch_mat=thatch_mat, is_oyo=False, seed=962,
        height_fn=lambda wx, wy: _terrain_height_owu(wx - owu_x, wy - y_c),
    )

    # CAVALOS 3D REAIS + GUERREIROS MONTADOS NAS SOMBRAS marchando pela longa estrada da savana!
    caravan = _build_real_3d_horse_caravan(scene, y_c)

    # Vegetação densa real + ROCHAS COM TEXTURA 3-ESCALAS 2K NÍTIDA nos DOIS territórios separados (Òkò + Òwu)!
    crisp_rock_mat = _make_crisp_3scale_rock_cliff_mat("CrispAfricanCliffRock3Scale2K")
    if polyhaven_ready():
        cliffs = load_ph_model_prototypes("namaqualand_cliff_01", name_filter=lambda n: n.endswith("_LOD1"))
        if not cliffs:
            cliffs = load_ph_model_prototypes("namaqualand_cliff_01", name_filter=lambda n: n.endswith("_LOD2"))
        # Aplica o shader triplanar 3-escalas 2K nítido em TODAS as rochas/penhascos (ZERO rocha lisa!)
        for cl_proto in cliffs:
            m_cl = cl_proto[0] if isinstance(cl_proto, tuple) else getattr(cl_proto, "data", cl_proto)
            if m_cl and hasattr(m_cl, "materials"):
                m_cl.materials.clear()
                m_cl.materials.append(crisp_rock_mat)
        trees = load_ph_model_prototypes("searsia_burchellii", name_filter=lambda n: n.endswith("_LOD2") and ("medium" in n or "small" in n), dry_savannah_tint=(0.68, 0.52, 0.32))
        grass = load_ph_model_prototypes("grass_medium_01", name_filter=lambda n: ("tall_" in n or "med_" in n) and n.endswith("_LOD1") and "geonodes" not in n, dry_savannah_tint=(0.76, 0.58, 0.34))
        if cliffs:
            # Escarpas rochosas PROFUNDAMENTE cravadas nas colinas (sink_z=9.5 -> ZERO rocha flutuando no ar!)
            for ci, (cx, cy_l, sc, rz) in enumerate(((-78, 108, 5.2, 22), (82, 105, 5.8, -34), (44, 48, 2.8, -55), (-46, 56, 2.6, 38))):
                cz = _terrain_height(cx, cy_l)
                spawn_instance(f"AerialCliff_{ci}", cliffs[0], (cx, y_c + cy_l, cz), (0, 0, rz), sc, sink_z=8.5 if sc > 4.0 else 3.2)
            # Pedras ribeirinhas orgânicas quebrando as duas margens do rio natural!
            rng_rb = random.Random(982)
            for rbi in range(36):
                ry_r = rng_rb.uniform(-16.0, 96.0)
                side = -1.0 if (rbi % 2 == 0) else 1.0
                rx_r = _river_x_from_y(ry_r) + side * rng_rb.uniform(5.2, 7.6)
                if _road_dist(rx_r, ry_r) < 5.0:
                    continue
                rz_r = _terrain_height(rx_r, ry_r)
                spawn_instance(f"RiverBankRock_{rbi}", cliffs[0], (rx_r, y_c + ry_r, rz_r), (0, 0, rng_rb.uniform(0, 360)), rng_rb.uniform(0.32, 0.72), sink_z=0.35)
            for ci, (cx, cy_l, sc, rz) in enumerate(((-42, 48, 5.2, 18), (44, 52, 5.8, -28), (0, 68, 6.5, 8), (-24, -18, 1.6, 75), (26, -14, 1.9, -40))):
                cz = _terrain_height_owu(cx, cy_l)
                spawn_instance(f"OwuCliff_{ci}", cliffs[0], (owu_x + cx, y_c + cy_l, cz), (0, 0, rz), sc, sink_z=2.4)
        rng_t = random.Random(977)
        if trees:
            for ti in range(95):
                tx = rng_t.uniform(-75.0, 88.0)
                ty_l = rng_t.uniform(-22.0, 118.0)
                if _road_dist(tx, ty_l) < 5.2:
                    continue
                tz = _terrain_height(tx, ty_l)
                if tz < -1.05:
                    continue
                spawn_instance(f"AerialTree_{ti}", trees[ti % len(trees)], (tx, y_c + ty_l, tz), (0, 0, rng_t.uniform(0, 360)), rng_t.uniform(1.9, 3.3), sink_z=0.18)
            for ti in range(42):
                tx = rng_t.uniform(-65.0, 65.0)
                ty_l = rng_t.uniform(-55.0, 60.0)
                if math.hypot(tx, ty_l) < 21.0:
                    continue
                tz = _terrain_height_owu(tx, ty_l)
                spawn_instance(f"OwuTree_{ti}", trees[ti % len(trees)], (owu_x + tx, y_c + ty_l, tz), (0, 0, rng_t.uniform(0, 360)), rng_t.uniform(1.8, 3.0), sink_z=0.18)
        if grass:
            # 620 moitas densas de capim dourado cobrindo a savana e margeando a estrada e as margens do rio!
            for gi in range(620):
                gx = rng_t.uniform(-52.0, 68.0)
                gy_l = rng_t.uniform(-20.0, 108.0)
                if _road_dist(gx, gy_l) < 2.8:
                    continue
                gz = _terrain_height(gx, gy_l)
                if gz < -1.20:
                    continue
                spawn_instance(f"AerialGrass_{gi}", grass[gi % len(grass)], (gx, y_c + gy_l, gz), (0, 0, rng_t.uniform(0, 360)), rng_t.uniform(2.6, 4.2), sink_z=0.06)
            for gi in range(220):
                gx = rng_t.uniform(-45.0, 45.0)
                gy_l = rng_t.uniform(-42.0, 42.0)
                if math.hypot(gx, gy_l) < 19.5:
                    continue
                gz = _terrain_height_owu(gx, gy_l)
                spawn_instance(f"OwuGrass_{gi}", grass[gi % len(grass)], (owu_x + gx, y_c + gy_l, gz), (0, 0, rng_t.uniform(0, 360)), rng_t.uniform(2.4, 3.8), sink_z=0.06)

    # Névoa atmosférica sutil SOMENTE no fundo distante (y > y_c + 48 -> primeiro e médio planos 100% NÍTIDOS!)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(150.0, y_c + 125.0, 18.0))
    fog = bpy.context.active_object
    fog.name = "AerialSavannahHaze"
    fog.scale = (680.0, 150.0, 44.0)
    fmat = bpy.data.materials.new("AerialSavannahHazeMat")
    if hasattr(fmat, "use_nodes"):
        fmat.use_nodes = True
    fnt = fmat.node_tree
    fnt.nodes.clear()
    fout = fnt.nodes.new("ShaderNodeOutputMaterial")
    vol = fnt.nodes.new("ShaderNodeVolumeScatter")
    vol.inputs["Color"].default_value = (0.86, 0.68, 0.48, 1.0)
    vol.inputs["Density"].default_value = 0.0014
    vol.inputs["Anisotropy"].default_value = 0.72
    fnt.links.new(vol.outputs["Volume"], fout.inputs["Volume"])
    fog.data.materials.append(fmat)
    fog.visible_shadow = False

    return {
        "sky_mix": sky_mix, "bg": bg,
        "crown_lights": [key_o, rim_o, wall_o], "aerial_sun": sun_o,
        "fog": fog, "flags": flags_oko + flags_owu,
        "caravan": caravan, "y_c": y_c,
    }


def main():
    args = parse_args()
    cam_path = (PROJECT_ROOT / args.camera).resolve()
    cam_data = ensure_cena09_camera_json(cam_path)

    scene = reset_scene()
    configure_cycles(scene, quality=args.quality, samples=args.samples, exposure=-0.12)
    scene.cycles.volume_bounces = 0
    scene.cycles.volume_step_rate = 4.5
    scene.cycles.volume_max_steps = 18
    scene.cycles.max_bounces = 5
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.use_auto_tile = True
    scene.cycles.tile_size = 512

    h = build_cena09_world(scene)
    apply_estilo_md_compositor(scene, vignette_strength=0.19)

    cam_d = bpy.data.cameras.new("Cena09Cam")
    cam_d.sensor_width = 36.0
    cam_d.clip_start = 0.05
    cam_d.clip_end = 500.0
    cam_obj = bpy.data.objects.new("Cena09Cam", cam_d)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    frames_list = cam_data["frames"]
    if args.frames and args.start_frame is None:
        wanted = {int(x.strip()) for x in args.frames.split(",") if x.strip()}
        selected = [fr for fr in frames_list if fr["frame"] in wanted]
    else:
        s = args.start_frame or 1
        e = args.end_frame or len(frames_list)
        selected = [fr for fr in frames_list if s <= fr["frame"] <= e]

    out_dir = (PROJECT_ROOT / args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"[Cena 09 V4 — 100% 3D History Channel] Renderizando {len(selected)} frame(s) ({args.quality}, {scene.cycles.samples} smp)...", flush=True)

    for fr in selected:
        fnum = fr["frame"]
        t_sec = fr["t"]
        scene.frame_set(fnum)
        pos = Vector(fr["pos_blender"])
        tgt = Vector(fr["target_blender"])

        if fnum <= 216:
            scene.view_settings.exposure = -0.14
            h["sky_mix"].inputs["Factor"].default_value = 0.96
            h["bg"].inputs["Strength"].default_value = 0.16
            h["aerial_sun"].data.energy = 0.0
            h["crown_lights"][0].data.energy = 88.0
            h["crown_lights"][1].data.energy = 48.0
            h["crown_lights"][2].data.energy = 48.0
            h["fog"].hide_render = True
            cam_d.dof.use_dof = True
            cam_d.dof.focus_distance = (tgt - pos).length
            cam_d.dof.aperture_fstop = 4.5
        elif fnum <= 456:
            scene.view_settings.exposure = 0.0
            h["fog"].hide_render = True
            cam_d.dof.use_dof = False
        else:
            t_p3 = (fnum - 457) / 24.0
            scene.view_settings.exposure = -0.14
            h["sky_mix"].inputs["Factor"].default_value = 0.0
            h["bg"].inputs["Strength"].default_value = 0.52
            h["aerial_sun"].data.energy = 5.4
            h["crown_lights"][0].data.energy = 0.0
            h["crown_lights"][1].data.energy = 0.0
            h["crown_lights"][2].data.energy = 0.0
            h["fog"].hide_render = False
            cam_d.dof.use_dof = False

            for fi, fl in enumerate(h["flags"]):
                fl.rotation_euler = Euler((math.radians(7.0 * math.sin(t_sec * 3.2 + fi)), 0.0, 0.0), "XYZ")
            y_c = h["y_c"]
            for root_u, ui in h["caravan"]:
                # 6 cavaleiros 3D em coluna firme SOBRE a estrada de terra seca (nunca dentro do rio!)
                u_c = 0.25 + (ui * 0.042) + t_p3 * 0.014
                rx, ry_l = _road_xy_from_u(u_c)
                rx2, ry_l2 = _road_xy_from_u(min(0.99, u_c + 0.02))
                rz = _terrain_height(rx, ry_l)
                root_u.location = Vector((rx + (0.75 if ui % 2 else -0.75), y_c + ry_l, rz))
                # Alinha o cavalo marchando EM 3/4 DE COSTAS rumo à passagem das montanhas (+Y)!
                heading = math.atan2(ry_l2 - ry_l, rx2 - rx)
                root_u.rotation_euler = Euler((0.0, 0.0, heading), "XYZ")

        bpy.context.view_layer.update()
        cam_d.lens = float(fr["focal_mm"])
        aim_camera(cam_obj, location=pos, target=tgt, focal_mm=float(fr["focal_mm"]))
        scene.render.filepath = str(out_dir / f"frame_{fnum:06d}.png")
        bpy.ops.render.render(write_still=True)
        print(f"  [OK] Frame {fnum:04d} ({fr['shot']})", flush=True)


if __name__ == "__main__":
    main()

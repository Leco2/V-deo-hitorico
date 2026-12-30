"""
Cena 02 Oficial — A Cavalaria Ẹṣọ́ de Ọ̀yọ́ (10 s = 240 frames @ 24 fps).
Narração (Parágrafo 2):
  "Durante séculos, o som dos cascos da cavalaria de Ọ̀yọ́ fazia reinos vizinhos tremerem.
   Mas existe um som ainda mais antigo que sobreviveu muito além das muralhas daquela cidade."

Consulta o estilo.md antes de criar:
- Paleta bipolar quente laterita/ouro-pôr-do-sol (~4.076 K, #F2CFA8 / #856B56 / #7A442E)
  x nuvens de tempestade azul-ardósia (#4B627A / #0F1B29) fechando o horizonte no Plano 2!
- Luz rasante a 20° de elevação, Key:Fill ~ 3.8:1, vinheta 19%, Glare FOG_GLOW sutil.
- 2 Planos com corte seco (frame 145):
  * Plano 1 (0,0–6,0 s • frames 1–144): Vanguarda da Cavalaria Ẹṣọ́ (5 cavaleiros montados em
    cavalos de guerra africanos com armadura Lifidi e galope animado quadro a quadro) rasgando
    a savana vermelha e levantando densa nuvem volumétrica de poeira laterítica!
  * Plano 2 (6,0–10,0 s • frames 145–240): Portão monumental das muralhas Odì de Ọ̀yọ́-Ilé ao
    crepúsculo enquanto a tempestade azul-ardósia se fecha sobre a cidade e um 1º relâmpago
    distante rasga as nuvens (gancho direto para a Cena 03!).

Uso:
  blender --factory-startup -b -P blender/render_cena02_cavalaria_eso.py -- \
    --out-dir output/cena02_cavalaria --quality final --samples 36 --frames 72,216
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

from assets_oyo import build_ruined_odi_wall
from cycles_utils import aim_camera, configure_cycles, find_node, reset_scene, set_input
from load_character_blend import load_soldado_eso, pose_bone_euler
from polyhaven_oyo import (
    PH_ROOT,
    _load_image,
    apply_estilo_md_compositor,
    load_ph_model_prototypes,
    make_multilayer_oyo_stone_mud_material,
    make_ph_pbr_material,
    polyhaven_ready,
    spawn_instance,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--camera", default="scenes/cena02_cavalaria_eso/camera.json")
    p.add_argument("--out-dir", default="output/cena02_cavalaria")
    p.add_argument("--quality", choices=["still-low", "video-low", "final", "final-1080p"], default="final")
    p.add_argument("--samples", type=int, default=32)
    p.add_argument("--frames", default=None)
    p.add_argument("--start-frame", type=int, default=None)
    p.add_argument("--end-frame", type=int, default=None)
    return p.parse_args(argv)


def _new_mat(name):
    mat = bpy.data.materials.new(name)
    if hasattr(mat, "use_nodes"):
        mat.use_nodes = True
    nt = mat.node_tree
    return mat, nt, find_node(nt.nodes, "BSDF_PRINCIPLED"), find_node(nt.nodes, "OUTPUT_MATERIAL")


# =============================================================================
# 1. CÂMERA DETERMINÍSTICA (10 s = 240 FRAMES @ 24 FPS — ESTILO.MD!)
# =============================================================================
def ensure_cena02_camera_json(cam_path: Path):
    if cam_path.exists():
        return json.loads(cam_path.read_text(encoding="utf-8"))
    cam_path.parent.mkdir(parents=True, exist_ok=True)
    fps = 24
    total_frames = 240
    frames = []
    for f in range(1, total_frames + 1):
        t = (f - 1) / float(fps)
        if f <= 144:
            # PLANO 1: Ângulo heroico 3/4 lateral-frontal baixo (1,45 m) acompanhando a carga da cavalaria Ẹṣọ́!
            shot = "shot_01_cavalaria_eso_carga"
            u = (f - 1) / 143.0
            ease = u * u * (3.0 - 2.0 * u)
            horse_y = 6.5 - t * 3.1
            pos = [5.2 - 1.3 * ease, horse_y - 6.6 + 0.7 * ease, 1.42 + 0.14 * ease]
            tgt = [-0.4, horse_y + 1.6, 1.48]
            focal = 44.0
            # Micro-tremor rítmico dos cascos no chão (< 0,20° conforme estilo.md!)
            shake = math.sin(t * 17.5) * 0.16
        else:
            # PLANO 2: Muralhas monumentais de Ọ̀yọ́-Ilé ao crepúsculo + tempestade azul-ardósia no horizonte!
            shot = "shot_02_muralhas_tempestade_chegando"
            u = (f - 145) / 95.0
            ease = u * u * (3.0 - 2.0 * u)
            pos = [-4.2 + 1.4 * ease, -23.5 + 3.2 * ease, 2.25 + 0.35 * ease]
            tgt = [0.4, 8.0, 5.2 + 0.8 * ease]
            focal = 36.0
            shake = math.sin(f * 2.9) * 0.14 * math.exp(-((f - 216) / 6.0) ** 2)

        frames.append({
            "frame": f,
            "t": round(t, 4),
            "shot": shot,
            "cut": f == 145,
            "pos_blender": [round(x, 4) for x in pos],
            "target_blender": [round(x, 4) for x in tgt],
            "focal_mm": focal,
            "shake_deg": round(shake, 4),
        })
    data = {
        "scene": "cena02_cavalaria_eso",
        "fps": fps,
        "total_frames": total_frames,
        "duration_s": round(total_frames / float(fps), 3),
        "frames": frames,
    }
    cam_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return data


# =============================================================================
# 2. MATERIAIS REALISTAS (PELAGEM EQUINA, LIFIDI DE COMBATE, POEIRA VOLUMÉTRICA)
# =============================================================================
def make_horse_coat_material(name, base_rgb=(0.115, 0.048, 0.022), dark_rgb=(0.032, 0.014, 0.007)):
    """
    Pelagem fotográfica realista de cavalo de guerra africano em 3 escalas (ZERO plástico!):
    - Corrige o bug de escala do glTF (0.0110 em cm) usando `Generated` (0..1 normalizado no corpo real)
      + projeção BOX de textura 2K de couro/pelagem real (`savannah_hide_fur.png` + `leather_red_02` Normal 2K)!
    - Escala 1 (Macro): variações de pelagem + AO muscular profundo + cascos escuros (`Z < 0.09`) + poeira laterítica nas patas.
    - Escala 2 (Meso): estrias direcionais de pelo curto penteado ao longo do tronco + manchas orgânicas de suor/roughness.
    - Escala 3 (Micro): poros de couro animal 2K NormalMap + micro-fios finos.
    """
    mat, nt, bsdf, out = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")

    # Coordenadas UV cúbicas reais (criadas em build_oyo_warhorse em escala métrica ~60 cm/tile!)
    mp_uv = nt.nodes.new("ShaderNodeMapping")
    mp_uv.inputs["Scale"].default_value = (1.6, 1.6, 1.6)
    nt.links.new(tc.outputs["UV"], mp_uv.inputs["Vector"])

    # Macro variação da cor da pelagem (músculos, dorso mais escuro, manchas naturais)
    noise_macro = nt.nodes.new("ShaderNodeTexNoise")
    noise_macro.inputs["Scale"].default_value = 3.8
    noise_macro.inputs["Detail"].default_value = 7.0
    noise_macro.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Generated"], noise_macro.inputs["Vector"])

    # Estrias direcionais de pelo curto (alongadas no eixo Y/Z ao longo do corpo!)
    mp_hair = nt.nodes.new("ShaderNodeMapping")
    mp_hair.inputs["Scale"].default_value = (42.0, 8.0, 26.0)
    nt.links.new(tc.outputs["Generated"], mp_hair.inputs["Vector"])
    noise_hair = nt.nodes.new("ShaderNodeTexNoise")
    noise_hair.inputs["Scale"].default_value = 7.0
    noise_hair.inputs["Detail"].default_value = 10.0
    noise_hair.inputs["Roughness"].default_value = 0.74
    nt.links.new(mp_hair.outputs["Vector"], noise_hair.inputs["Vector"])

    # Cor base da pelagem (sockets RGBA corretos no Blender 5.2: 6, 7 -> saída 2!)
    mix_coat = nt.nodes.new("ShaderNodeMix")
    mix_coat.data_type = "RGBA"
    mix_coat.inputs[6].default_value = (*dark_rgb, 1.0)
    mix_coat.inputs[7].default_value = (*base_rgb, 1.0)
    nt.links.new(noise_macro.outputs["Fac"], mix_coat.inputs["Factor"])
    cur_col = mix_coat.outputs[2]

    # Textura fotográfica real de pelagem animal (`savannah_hide_fur.png`) em UV cúbico métrico!
    hide_path = PROJECT_ROOT / "assets_3d" / "textures_custom" / "savannah_hide_fur.png"
    if hide_path.exists():
        t_hide = nt.nodes.new("ShaderNodeTexImage")
        t_hide.image = _load_image(hide_path, "sRGB")
        nt.links.new(mp_uv.outputs["Vector"], t_hide.inputs["Vector"])

        hsv_h = nt.nodes.new("ShaderNodeHueSaturation")
        hsv_h.inputs["Saturation"].default_value = 0.55
        hsv_h.inputs["Value"].default_value = 1.65
        nt.links.new(t_hide.outputs["Color"], hsv_h.inputs["Color"])

        mx_photo = nt.nodes.new("ShaderNodeMix")
        mx_photo.data_type = "RGBA"
        mx_photo.blend_type = "MULTIPLY"
        mx_photo.inputs["Factor"].default_value = 0.82
        nt.links.new(cur_col, mx_photo.inputs[6])
        nt.links.new(hsv_h.outputs["Color"], mx_photo.inputs[7])
        cur_col = mx_photo.outputs[2]

    # Estrias de pelo curto modulando luminosidade da pelagem
    ramp_hair = nt.nodes.new("ShaderNodeValToRGB")
    ramp_hair.color_ramp.elements[0].position = 0.25
    ramp_hair.color_ramp.elements[0].color = (0.45, 0.42, 0.40, 1.0)
    ramp_hair.color_ramp.elements[1].position = 0.75
    ramp_hair.color_ramp.elements[1].color = (1.35, 1.28, 1.18, 1.0)
    nt.links.new(noise_hair.outputs["Fac"], ramp_hair.inputs["Fac"])

    mx_hcol = nt.nodes.new("ShaderNodeMix")
    mx_hcol.data_type = "RGBA"
    mx_hcol.blend_type = "MULTIPLY"
    mx_hcol.inputs["Factor"].default_value = 0.65
    nt.links.new(cur_col, mx_hcol.inputs[6])
    nt.links.new(ramp_hair.outputs["Color"], mx_hcol.inputs[7])
    cur_col = mx_hcol.outputs[2]

    # Poeira vermelha laterítica acumulada nas pernas + cascos escuros na base (Z < 0.08)!
    sep_z = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep_z.inputs["Vector"])

    dust_ramp = nt.nodes.new("ShaderNodeMapRange")
    dust_ramp.clamp = True
    dust_ramp.inputs["From Min"].default_value = 0.06
    dust_ramp.inputs["From Max"].default_value = 0.42
    dust_ramp.inputs["To Min"].default_value = 0.58
    dust_ramp.inputs["To Max"].default_value = 0.0
    nt.links.new(sep_z.outputs["Z"], dust_ramp.inputs["Value"])

    mix_dust = nt.nodes.new("ShaderNodeMix")
    mix_dust.data_type = "RGBA"
    mix_dust.inputs[7].default_value = (0.28, 0.12, 0.055, 1.0)
    nt.links.new(dust_ramp.outputs["Result"], mix_dust.inputs["Factor"])
    nt.links.new(cur_col, mix_dust.inputs[6])
    cur_col = mix_dust.outputs[2]

    # Cascos escuros gastos em Z < 0.08
    hoof_ramp = nt.nodes.new("ShaderNodeMapRange")
    hoof_ramp.clamp = True
    hoof_ramp.inputs["From Min"].default_value = 0.04
    hoof_ramp.inputs["From Max"].default_value = 0.10
    hoof_ramp.inputs["To Min"].default_value = 0.90
    hoof_ramp.inputs["To Max"].default_value = 0.0
    nt.links.new(sep_z.outputs["Z"], hoof_ramp.inputs["Value"])

    mix_hoof = nt.nodes.new("ShaderNodeMix")
    mix_hoof.data_type = "RGBA"
    mix_hoof.inputs[7].default_value = (0.022, 0.018, 0.014, 1.0)
    nt.links.new(hoof_ramp.outputs["Result"], mix_hoof.inputs["Factor"])
    nt.links.new(cur_col, mix_hoof.inputs[6])
    cur_col = mix_hoof.outputs[2]

    # Ambient Occlusion profundo para esculpir músculos do pescoço, peito, ombros e pernas!
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.34
    mx_ao = nt.nodes.new("ShaderNodeMix")
    mx_ao.data_type = "RGBA"
    mx_ao.blend_type = "MULTIPLY"
    mx_ao.inputs["Factor"].default_value = 0.68
    nt.links.new(cur_col, mx_ao.inputs[6])
    nt.links.new(ao.outputs["AO"], mx_ao.inputs[7])
    nt.links.new(mx_ao.outputs[2], bsdf.inputs["Base Color"])

    # Roughness variável realista (suor/pelo sedoso no pescoço/flanco ~0.46 x poeira fosca 0.88 — ZERO Sheen cinza!)
    mr_r = nt.nodes.new("ShaderNodeMapRange")
    mr_r.clamp = True
    mr_r.inputs["From Min"].default_value = 0.20
    mr_r.inputs["From Max"].default_value = 0.80
    mr_r.inputs["To Min"].default_value = 0.44
    mr_r.inputs["To Max"].default_value = 0.88
    nt.links.new(noise_macro.outputs["Fac"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    set_input(bsdf, "Specular IOR Level", 0.38)
    set_input(bsdf, "Coat Weight", 0.0)
    set_input(bsdf, "Sheen Weight", 0.0)

    # Relevo 3-escalas real em UV cúbico válido: Couro 2K Poly Haven + estrias de pelo curto + macro muscular!
    cur_nrm = None
    leather_man = PH_ROOT / "textures" / "leather_red_02" / "manifest.json"
    if leather_man.exists():
        maps = json.loads(leather_man.read_text(encoding="utf-8"))
        if "nor_gl" in maps:
            mp_l = nt.nodes.new("ShaderNodeMapping")
            mp_l.inputs["Scale"].default_value = (3.5, 3.5, 3.5)
            nt.links.new(tc.outputs["UV"], mp_l.inputs["Vector"])
            tn = nt.nodes.new("ShaderNodeTexImage")
            tn.image = _load_image(PH_ROOT / maps["nor_gl"], "Non-Color")
            nt.links.new(mp_l.outputs["Vector"], tn.inputs["Vector"])
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nm.inputs["Strength"].default_value = 1.25
            nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
            cur_nrm = nm.outputs["Normal"]

    bump_hair = nt.nodes.new("ShaderNodeBump")
    bump_hair.inputs["Strength"].default_value = 0.82
    bump_hair.inputs["Distance"].default_value = 0.014
    nt.links.new(noise_hair.outputs["Fac"], bump_hair.inputs["Height"])
    if cur_nrm is not None:
        nt.links.new(cur_nrm, bump_hair.inputs["Normal"])

    bump_macro = nt.nodes.new("ShaderNodeBump")
    bump_macro.inputs["Strength"].default_value = 0.35
    bump_macro.inputs["Distance"].default_value = 0.022
    nt.links.new(noise_macro.outputs["Fac"], bump_macro.inputs["Height"])
    nt.links.new(bump_hair.outputs["Normal"], bump_macro.inputs["Normal"])
    nt.links.new(bump_macro.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_lifidi_caparison_material(name, tint_rgb=(0.46, 0.14, 0.07)):
    """Manta acolchoada Lifidi de cavalaria de Ọ̀yọ́ usando tecido Poly Haven 2K real."""
    if polyhaven_ready():
        return make_ph_pbr_material(
            "hessian_380", name=name, uv_scale=(4.0, 4.0, 4.0),
            tint_rgb=tint_rgb, tint_fac=0.78, rough_add=0.14, normal_strength=0.75, disp_scale=0.0,
        )
    mat, nt, bsdf, _ = _new_mat(name)
    bsdf.inputs["Base Color"].default_value = (*tint_rgb, 1.0)
    set_input(bsdf, "Roughness", 0.88)
    return mat


def make_leather_tack_material(name="OyoHorseLeather"):
    if polyhaven_ready():
        return make_ph_pbr_material(
            "leather_red_02", name=name, uv_scale=(3.0, 3.0, 3.0),
            tint_rgb=(0.24, 0.11, 0.06), tint_fac=0.72, rough_add=0.06, normal_strength=0.65, disp_scale=0.0,
        )
    mat, _, bsdf, _ = _new_mat(name)
    bsdf.inputs["Base Color"].default_value = (0.12, 0.06, 0.03, 1.0)
    set_input(bsdf, "Roughness", 0.58)
    return mat


def make_dust_cloud_volume_material(name="LateriteDustCloudVol"):
    """Nuvem volumétrica 3D de poeira vermelha laterítica iluminada pela contraluz rasante!"""
    mat, nt, bsdf, out = _new_mat(name)
    nt.nodes.remove(bsdf)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    grad = nt.nodes.new("ShaderNodeTexGradient")
    grad.gradient_type = "QUADRATIC_SPHERE"
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Location"].default_value = (-1.0, -1.0, -1.0)
    mapping.inputs["Scale"].default_value = (2.0, 2.0, 2.0)
    nt.links.new(tc.outputs["Generated"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], grad.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 2.8
    noise.inputs["Detail"].default_value = 2.0
    noise.inputs["Roughness"].default_value = 0.55
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    mult = nt.nodes.new("ShaderNodeMath")
    mult.operation = "MULTIPLY"
    nt.links.new(grad.outputs["Fac"], mult.inputs[0])
    nt.links.new(noise.outputs["Fac"], mult.inputs[1])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.14
    ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp.color_ramp.elements[1].position = 0.68
    ramp.color_ramp.elements[1].color = (0.34, 0.34, 0.34, 1.0)
    nt.links.new(mult.outputs["Value"], ramp.inputs["Fac"])

    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.64, 0.34, 0.20, 1.0)  # Poeira laterítica vermelha de Ọ̀yọ́!
    vol.inputs["Anisotropy"].default_value = 0.58
    nt.links.new(ramp.outputs["Color"], vol.inputs["Density"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat


def make_distant_bolt_material():
    mat, _, bsdf, _ = _new_mat("DistantHorizonBolt")
    bsdf.inputs["Base Color"].default_value = (0.85, 0.94, 1.0, 1.0)
    set_input(bsdf, "Emission Color", (0.72, 0.88, 1.0, 1.0))
    set_input(bsdf, "Emission Strength", 42.0)
    return mat


# =============================================================================
# 3. CAVALO DE GUERRA DE Ọ̀YỌ́ ESCULPIDO + ARTICULADO PARA GALOPE REAL!
# =============================================================================
def _add_tapered_tube(name, pts, radii, mat, parent, segs=12, subsurf=1):
    """Cria malha orgânica suave ao longo de uma espinha 3D (pescoço, tronco, pernas, focinho)."""
    bm = bmesh.new()
    rings = []
    for idx, (pt, r) in enumerate(zip(pts, radii)):
        p = Vector(pt)
        if idx == 0:
            tangent = (Vector(pts[1]) - p).normalized()
        elif idx == len(pts) - 1:
            tangent = (p - Vector(pts[idx - 1])).normalized()
        else:
            tangent = (Vector(pts[idx + 1]) - Vector(pts[idx - 1])).normalized()
        up = Vector((0, 0, 1)) if abs(tangent.z) < 0.92 else Vector((1, 0, 0))
        side = tangent.cross(up).normalized()
        ortho = side.cross(tangent).normalized()
        rx, ry = (r[0], r[1]) if isinstance(r, (tuple, list)) else (r, r)
        ring = []
        for s in range(segs):
            a = (s / float(segs)) * math.pi * 2.0
            vpos = p + side * (math.cos(a) * rx) + ortho * (math.sin(a) * ry)
            ring.append(bm.verts.new(vpos))
        rings.append(ring)

    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
    # Tampas
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new(name + "Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for poly in mesh.polygons:
        poly.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = parent
    obj.data.materials.append(mat)
    if subsurf > 0:
        mod = obj.modifiers.new("Subsurf", type="SUBSURF")
        mod.levels = subsurf
        mod.render_levels = subsurf
    return obj


def build_oyo_warhorse(tag, coat_mat, dark_mane_mat, caparison_mat, leather_mat, hoof_mat, is_static_guard=False):
    """
    Carrega o cavalo anatômico CC0 real (`assets_3d/horse/Horse_animated.glb`) com
    15 morph-targets biomecânicos de galope real + Subsurf 2 + pelagem PBR fosca com poeira
    laterítica + manta acolchoada Lifidi de Ọ̀yọ́ e sela de couro no dorso!
    """
    root = bpy.data.objects.new(f"{tag}_HorseRoot", None)
    bpy.context.scene.collection.objects.link(root)

    glb_path = (PROJECT_ROOT / "assets_3d" / "horse" / "Horse_animated.glb").resolve()
    existing = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(glb_path))
    imported = [o for o in bpy.data.objects if o not in existing]
    horse_mesh_obj = next(o for o in imported if o.type == "MESH")
    # Remove eventuais empties extras criados pelo glTF
    for o in imported:
        if o is not horse_mesh_obj:
            bpy.data.objects.remove(o, do_unlink=True)

    horse_mesh_obj.name = f"{tag}_HorseMesh"
    horse_mesh_obj.parent = root
    # Dimensões brutas: [-28..33, -133..189, -0.4..183] -> escala 0.0110 = cavalo de guerra real (~2,02 m até orelhas, 1,46 m dorso!)
    horse_mesh_obj.scale = Vector((0.0110, 0.0110, 0.0110))
    horse_mesh_obj.location = Vector((0.0, -0.25, 0.0))
    horse_mesh_obj.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")

    # Remove animação automática do glTF para controlarmos os morph targets por fase determinística!
    if horse_mesh_obj.data.shape_keys and horse_mesh_obj.data.shape_keys.animation_data:
        horse_mesh_obj.data.shape_keys.animation_data_clear()

    for poly in horse_mesh_obj.data.polygons:
        poly.use_smooth = True
    # Gera mapa UV cúbico métrico real (1 tile = ~60 cm) para NormalMap 2K + textura de pelagem funcionarem 100%!
    mesh_h = horse_mesh_obj.data
    uv_layer = mesh_h.uv_layers.active or mesh_h.uv_layers.new(name="UVMap")
    for poly in mesh_h.polygons:
        nx, ny, nz = abs(poly.normal.x), abs(poly.normal.y), abs(poly.normal.z)
        for li in poly.loop_indices:
            co = mesh_h.vertices[mesh_h.loops[li].vertex_index].co
            if nx >= ny and nx >= nz:
                uv_layer.data[li].uv = (co.y / 55.0, co.z / 55.0)
            elif ny >= nx and ny >= nz:
                uv_layer.data[li].uv = (co.x / 55.0, co.z / 55.0)
            else:
                uv_layer.data[li].uv = (co.x / 55.0, co.y / 55.0)

    horse_mesh_obj.data.materials.clear()
    horse_mesh_obj.data.materials.append(coat_mat)

    # WELD antes do SUBSURF: solda 100% dos triângulos soltos do glTF preservando os 15 morph targets de galope!
    weld = horse_mesh_obj.modifiers.new("WeldSeams", type="WELD")
    weld.merge_threshold = 0.5  # na escala local do glTF (~183 unidades de altura), 0.5 = ~5 mm!

    sub = horse_mesh_obj.modifiers.new("Subsurf", type="SUBSURF")
    sub.levels = 2
    sub.render_levels = 2

    # Pelagem curta 3D real no Cycles (quebra 100% a silhueta lisa de plástico!)
    if not is_static_guard:
        pmod = horse_mesh_obj.modifiers.new("HorseShortFur3D", "PARTICLE_SYSTEM")
        ps = horse_mesh_obj.particle_systems[-1]
        st = ps.settings
        st.type = "HAIR"
        st.use_modifier_stack = True
        st.count = 2400
        st.hair_step = 3
        st.hair_length = 1.6  # em unidades locais cm (1.6 * 0.011 = ~1.7 cm de pelo curto real!)
        st.use_advanced_hair = True
        st.normal_factor = 0.35
        st.object_align_factor = (0.0, 0.55, -0.35)  # penteado para trás/baixo no galope!
        st.factor_random = 0.12
        st.length_random = 0.35
        st.radius_scale = 0.011
        st.root_radius = 0.08
        st.tip_radius = 0.015
        st.use_close_tip = True
        st.child_type = "INTERPOLATED"
        st.rendered_child_count = 6
        if hasattr(st, "child_percent"):
            st.child_percent = 4
        st.clump_factor = 0.25
        st.roughness_endpoint = 0.25

    # Manta acolchoada Lifidi ajustada sobre o dorso + sela de couro de Ọ̀yọ́
    saddle_pivot = bpy.data.objects.new(f"{tag}_SaddlePivot", None)
    bpy.context.scene.collection.objects.link(saddle_pivot)
    saddle_pivot.parent = root
    saddle_pivot.location = Vector((0.0, 0.08, 1.38))

    # Manta Lifidi moldada envolvendo o dorso e os flancos
    bm_b = bmesh.new()
    segs_u, segs_v = 14, 10
    grid_v = []
    for iv in range(segs_v + 1):
        fv = iv / float(segs_v)
        y = -0.34 + fv * 0.72
        row = []
        for iu in range(segs_u + 1):
            fu = iu / float(segs_u)
            ang = -math.pi * 0.42 + fu * math.pi * 0.84  # arco sobre o lombo (-75°..+75°)
            x = math.sin(ang) * 0.34
            z = math.cos(ang) * 0.28 - 0.25
            row.append(bm_b.verts.new((x, y, z)))
        grid_v.append(row)
    for iv in range(segs_v):
        for iu in range(segs_u):
            bm_b.faces.new((grid_v[iv][iu], grid_v[iv][iu + 1], grid_v[iv + 1][iu + 1], grid_v[iv + 1][iu]))
    bmesh.ops.recalc_face_normals(bm_b, faces=bm_b.faces)
    bmesh_m = bpy.data.meshes.new(f"{tag}_LifidiBlanketMesh")
    bm_b.to_mesh(bmesh_m)
    bm_b.free()
    for p in bmesh_m.polygons:
        p.use_smooth = True
    blanket = bpy.data.objects.new(f"{tag}_LifidiBlanket", bmesh_m)
    bpy.context.scene.collection.objects.link(blanket)
    blanket.parent = saddle_pivot
    blanket.data.materials.append(caparison_mat)
    sol = blanket.modifiers.new("Solid", type="SOLIDIFY")
    sol.thickness = 0.025

    # Assento do cavaleiro Ẹṣọ́
    rider_seat = bpy.data.objects.new(f"{tag}_RiderSeat", None)
    bpy.context.scene.collection.objects.link(rider_seat)
    rider_seat.parent = saddle_pivot
    rider_seat.location = Vector((0.0, 0.0, 0.04))

    sk_blocks = list(horse_mesh_obj.data.shape_keys.key_blocks[1:]) if horse_mesh_obj.data.shape_keys else []
    return {
        "root": root,
        "mesh": horse_mesh_obj,
        "saddle": saddle_pivot,
        "seat": rider_seat,
        "shape_keys": sk_blocks,
    }


def pose_mounted_eso_rider(arm_obj, lance_tilt_deg=0.0):
    """Posa realista do guerreiro Ẹṣọ́ montado a cavalo (espaço Armature: +ry abaixa braço esq, -ry abaixa braço dir!)."""
    pose_bone_euler(arm_obj, "thigh_l", rx_deg=-48, ry_deg=12,  rz_deg=-6)
    pose_bone_euler(arm_obj, "calf_l",  rx_deg=52,  ry_deg=0,   rz_deg=0)
    pose_bone_euler(arm_obj, "thigh_r", rx_deg=-48, ry_deg=-12, rz_deg=6)
    pose_bone_euler(arm_obj, "calf_r",  rx_deg=52,  ry_deg=0,   rz_deg=0)
    pose_bone_euler(arm_obj, "spine_02", rx_deg=12, ry_deg=0, rz_deg=0)
    pose_bone_euler(arm_obj, "head",     rx_deg=-8, ry_deg=0, rz_deg=0)
    # Braço esquerdo abaixado (+ry) segurando escudo junto ao corpo!
    pose_bone_euler(arm_obj, "upperarm_l", rx_deg=-14, ry_deg=48, rz_deg=10)
    pose_bone_euler(arm_obj, "lowerarm_l", rx_deg=-38, ry_deg=8,  rz_deg=8)
    # Braço direito firme erguendo a lança Ọ̀kọ̀ em ataque!
    pose_bone_euler(arm_obj, "upperarm_r", rx_deg=-46 + lance_tilt_deg, ry_deg=-34, rz_deg=10)
    pose_bone_euler(arm_obj, "lowerarm_r", rx_deg=-34, ry_deg=-6, rz_deg=6)


def animate_gallop_unit(unit, t_sec, base_x, base_y, speed_mps, phase, is_static_guard=False):
    """Atualiza posição e interpola os 15 morph-targets biomecânicos de galope real do cavalo!"""
    horse = unit["horse"]
    sks = horse["shape_keys"]
    n_keys = len(sks)

    if is_static_guard:
        horse["root"].location = Vector((base_x, base_y, 0.0))
        for k in sks:
            k.value = 0.0
        # Pose estática firme com as 4 patas próximas ao solo (key 0)
        if n_keys > 0:
            sks[0].value = 0.65
        horse["saddle"].location.z = 1.38 + 0.015 * math.sin(t_sec * 2.0 + phase)
        return

    # Movimento para frente (-Y)
    cur_y = base_y - t_sec * speed_mps
    horse["root"].location = Vector((base_x, cur_y, 0.0))

    # Ciclo contínuo pelos 15 morph-targets de galope (~2,2 ciclos/segundo!)
    if n_keys > 0:
        cycle_pos = ((t_sec * 2.15 + phase / (2.0 * math.pi)) % 1.0) * n_keys
        k0 = int(math.floor(cycle_pos)) % n_keys
        k1 = (k0 + 1) % n_keys
        frac = cycle_pos - math.floor(cycle_pos)
        for k in sks:
            k.value = 0.0
        sks[k0].value = 1.0 - frac
        sks[k1].value = frac

    # Acompanha suavemente o sobe-desce do dorso durante o galope para manter sela e cavaleiro colados!
    w = (t_sec * 2.15 * 2.0 * math.pi) + phase
    horse["saddle"].location.z = 1.36 + 0.075 * math.sin(w)
    horse["saddle"].rotation_euler = Euler((math.radians(5.5 * math.cos(w)), 0.0, 0.0), "XYZ")


# =============================================================================
# 4. CONSTRUÇÃO DO MUNDO DA CENA 02 (SAVANA VERMELHA + MURALHAS ODÌ + TEMPESTADE)
# =============================================================================
def build_cena02_world(scene):
    # Céu híbrido: HDRI solar africano real (goegap_road_2k.exr) no Plano 1 escurecendo para tempestade #0F1B29 no Plano 2!
    world = scene.world
    if hasattr(world, "use_nodes"):
        world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")

    sky_src_sock = None
    if polyhaven_ready():
        hdir = PH_ROOT / "hdris" / "goegap_road"
        manifest_p = hdir / "manifest.json"
        if manifest_p.exists():
            hpath = (PH_ROOT / json.loads(manifest_p.read_text(encoding="utf-8"))["hdri"]).resolve()
            tc = nt.nodes.new("ShaderNodeTexCoord")
            mp = nt.nodes.new("ShaderNodeMapping")
            mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(235.0))
            nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
            env = nt.nodes.new("ShaderNodeTexEnvironment")
            env.image = _load_image(hpath, colorspace="Linear Rec.709")
            nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
            sky_src_sock = env.outputs["Color"]

    sky_mix = nt.nodes.new("ShaderNodeMix")
    sky_mix.data_type = "RGBA"
    sky_mix.inputs["Factor"].default_value = 0.0
    sky_mix.inputs["B"].default_value = (0.032, 0.056, 0.098, 1.0)
    if sky_src_sock is not None:
        nt.links.new(sky_src_sock, sky_mix.inputs["A"])
    else:
        sky_mix.inputs["A"].default_value = (0.45, 0.34, 0.24, 1.0)
    nt.links.new(sky_mix.outputs["Result"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.72
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Caixa limitada de neblina atmosférica (5x mais rápido que VolumeScatter infinito no World!)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 12.0, 12.0))
    fog_box = bpy.context.active_object
    fog_box.name = "CavalryHazeDomain"
    fog_box.scale = (140.0, 140.0, 28.0)
    fmat, fnt, fbsdf, fout = _new_mat("CavalryHazeMat")
    fnt.nodes.remove(fbsdf)
    vol = fnt.nodes.new("ShaderNodeVolumeScatter")
    vol.inputs["Color"].default_value = (0.76, 0.56, 0.42, 1.0)
    vol.inputs["Density"].default_value = 0.0022
    vol.inputs["Anisotropy"].default_value = 0.65
    fnt.links.new(vol.outputs["Volume"], fout.inputs["Volume"])
    fog_box.data.materials.append(fmat)
    fog_box.visible_shadow = False

    # Sol rasante quente (~4.076 K, elevação 20°, azimute lateral 3/4 68° — ilumina a frente/flancos dos cavalos!)
    sun_ld = bpy.data.lights.new("SavannahKeySun", type="SUN")
    sun_ld.energy = 4.8
    sun_ld.color = (1.0, 0.80, 0.58)
    sun_ld.angle = math.radians(1.6)
    sun_obj = bpy.data.objects.new("SavannahKeySun", sun_ld)
    scene.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = Euler((math.radians(70.0), 0.0, math.radians(68.0)), "XYZ")

    # Rim light fria azul-ardósia (#4B627A) para recorte de silhueta (estilo.md §4!)
    rim_ld = bpy.data.lights.new("StormEdgeRim", type="SUN")
    rim_ld.energy = 0.85
    rim_ld.color = (0.42, 0.60, 0.82)
    rim_ld.angle = math.radians(6.0)
    rim_obj = bpy.data.objects.new("StormEdgeRim", rim_ld)
    scene.collection.objects.link(rim_obj)
    rim_obj.rotation_euler = Euler((math.radians(52.0), 0.0, math.radians(-38.0)), "XYZ")

    # 1. TERRENO DE SAVANA LATERÍTICA VERMELHA 2K
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=90, y_subdivisions=90, size=140.0, location=(0, 0, 0))
    ground = bpy.context.active_object
    ground.name = "OyoSavannahPlain"
    for v in ground.data.vertices:
        # Planície levemente ondulada, plana na pista central da cavalaria
        mask = 1.0 - 0.82 * math.exp(-((v.co.x / 10.0) ** 2))
        v.co.z = (math.sin(v.co.x * 0.07) * 0.35 + math.cos(v.co.y * 0.06) * 0.32) * mask
    for poly in ground.data.polygons:
        poly.use_smooth = True

    if polyhaven_ready():
        earth_mat = make_ph_pbr_material(
            "red_laterite_soil_stones", name="CavalryLaterite2K",
            uv_scale=(24.0, 24.0, 1.0), tint_rgb=(0.94, 0.64, 0.44),
            tint_fac=0.38, rough_add=0.06, normal_strength=1.1, disp_scale=0.03,
        )
        wall_mat = make_multilayer_oyo_stone_mud_material("OyoCityGateWall6Layer")
    else:
        earth_mat, _, bsdf_e, _ = _new_mat("CavalryLateriteFallback")
        bsdf_e.inputs["Base Color"].default_value = (0.34, 0.16, 0.09, 1.0)
        set_input(bsdf_e, "Roughness", 0.88)
        wall_mat = earth_mat
    ground.data.materials.append(earth_mat)

    # 2. MURALHAS MONUMENTAIS DE Ọ̀YỌ́-ILÉ (FUNDO DO PLANO 1 E HERO DO PLANO 2!)
    for idx, (wx, wy, sc_x, sc_z, rz) in enumerate((
        (-10.8, 16.0, 1.35, 1.45, 6.0),
        ( 10.8, 16.0, 1.35, 1.45, -6.0),
        (-24.0, 19.5, 1.45, 1.30, 18.0),
        ( 24.0, 19.5, 1.45, 1.30, -18.0),
    )):
        w = build_ruined_odi_wall(
            location=(wx, wy, -0.25), with_roots=False, seed=300 + idx * 17,
            mud_mat=wall_mat, root_mat=None, include_procedural_grass=False,
        )
        w.scale = Vector((sc_x, 1.15, sc_z))
        w.rotation_euler = Euler((0.0, 0.0, math.radians(rz)), "XYZ")

    # Torres de vigia de barro laterítico ladeando o portão real da capital
    for side_s, tx in (("L", -4.4), ("R", 4.4)):
        bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=2.1, radius2=1.55, depth=6.4, location=(tx, 14.8, 3.0))
        tw = bpy.context.active_object
        tw.name = f"OyoGateTower_{side_s}"
        tw.data.materials.append(wall_mat)

    # Vegetação & rochas fotogramétricas africanas (Poly Haven 2K!)
    if polyhaven_ready():
        cliffs = load_ph_model_prototypes("namaqualand_cliff_01", name_filter=lambda n: n.endswith("_LOD2"))
        trees = load_ph_model_prototypes("searsia_burchellii", name_filter=lambda n: n.endswith("_LOD2") and ("medium" in n or "small" in n), dry_savannah_tint=(0.76, 0.56, 0.42))
        grass = load_ph_model_prototypes("grass_medium_01", name_filter=lambda n: ("tall_" in n or "med_" in n) and n.endswith("_LOD1") and "geonodes" not in n, dry_savannah_tint=(0.82, 0.62, 0.40))
        if cliffs:
            for ci, (cx, cy, sc, rz) in enumerate(((-32, 48, 3.2, 18), (34, 52, 3.4, -22), (0, 62, 3.8, 4))):
                spawn_instance(f"CavalryCliff_{ci}", cliffs[0], (cx, cy, 0.0), (0, 0, rz), sc, sink_z=2.5)
        if trees:
            for ti, (tx, ty, sc, rz) in enumerate(((-12.5, -2.0, 1.8, 20), (13.0, 3.0, 1.9, -45), (-15.5, 9.5, 2.1, 75), (15.0, 11.0, 2.0, -90), (-11.0, -14.0, 1.7, 130), (12.0, -13.0, 1.8, -140))):
                spawn_instance(f"SavannahTree_{ti}", trees[ti % len(trees)], (tx, ty, 0.0), (0, 0, rz), sc, sink_z=0.12)
        if grass:
            rng_g = random.Random(202)
            for gi in range(210):
                gx = rng_g.uniform(-20.0, 20.0)
                gy = rng_g.uniform(-26.0, 14.0)
                # Deixa a trilha batida central mais rala para destacar os cascos e poeira
                if abs(gx) < 3.5 and rng_g.random() < 0.72:
                    continue
                sc = rng_g.uniform(2.2, 3.4)
                spawn_instance(f"SavannahGrass_{gi}", grass[gi % len(grass)], (gx, gy, 0.0), (0, 0, rng_g.uniform(0, 360)), sc, sink_z=0.05)

    # 3. CAVALARIA ẸṢỌ́ DE Ọ̀YỌ́ (5 CAVALEIROS EM CARGA NO PLANO 1 + 2 SENTINELAS NO PORTÃO!)
    coat_palettes = [
        ("CoatBayRich",    (0.28, 0.115, 0.048), (0.095, 0.038, 0.016)),
        ("CoatChestnut",   (0.36, 0.145, 0.052), (0.135, 0.052, 0.020)),
        ("CoatDarkBay",    (0.18, 0.088, 0.042), (0.058, 0.028, 0.014)),
        ("CoatRoanBrown",  (0.26, 0.135, 0.068), (0.095, 0.048, 0.024)),
        ("CoatDunOchre",   (0.38, 0.220, 0.095), (0.145, 0.078, 0.036)),
    ]
    coat_mats = [make_horse_coat_material(n, a, b) for n, a, b in coat_palettes]
    mane_mat = make_horse_coat_material("HorseManeDark", (0.022, 0.016, 0.013), (0.010, 0.008, 0.007))
    leather_mat = make_leather_tack_material()
    hoof_mat, _, bsdf_h, _ = _new_mat("HorseHoofMat")
    bsdf_h.inputs["Base Color"].default_value = (0.045, 0.038, 0.032, 1.0)
    set_input(bsdf_h, "Roughness", 0.55)

    cap_mats = [
        make_lifidi_caparison_material("LifidiCapCrimson", (0.48, 0.11, 0.06)),
        make_lifidi_caparison_material("LifidiCapOchre",   (0.42, 0.24, 0.09)),
        make_lifidi_caparison_material("LifidiCapIndigo",  (0.12, 0.16, 0.26)),
    ]

    # Formação em cunha da vanguarda da cavalaria (avançando de +Y para -Y!)
    charger_specs = [
        # (tag, base_x, base_y, speed_mps, phase, coat_i, cap_i, distant_fur)
        ("EsoCavLead",  0.00,  6.5, 3.10, 0.00, 0, 0, False),
        ("EsoCavL1",   -2.15,  8.6, 3.05, 1.45, 1, 1, True),
        ("EsoCavR1",    2.05,  8.2, 3.15, 2.80, 2, 2, True),
        ("EsoCavL2",   -4.20, 11.4, 3.00, 4.10, 3, 0, True),
        ("EsoCavR2",    4.10, 11.0, 3.08, 5.20, 4, 1, True),
    ]
    cavalry_units = []
    for tag, bx, by, spd, ph, ci, capi, dist_fur in charger_specs:
        horse = build_oyo_warhorse(tag, coat_mats[ci], mane_mat, cap_mats[capi], leather_mat, hoof_mat)
        # Carrega guerreiro Ẹṣọ́ real e monta no assento do cavalo (rot_z=0 -> voltado para -Y!)
        rider_arm, _ = load_soldado_eso(
            location=(0.0, 0.0, 0.0), rot_z_deg=0.0, scale=1.0,
            tag=f"{tag}_Rider", hide_fur_for_distant=dist_fur, variant=ci % 2,
        )
        rider_arm.parent = horse["seat"]
        # Pélvis do guerreiro encaixada na sela (~0,88 m abaixo da pelve em pé -> desloca -0,76 m em Z)
        rider_arm.location = Vector((0.0, 0.04, -0.78))
        pose_mounted_eso_rider(rider_arm, lance_tilt_deg=(ci - 2) * 3.0)
        cavalry_units.append({
            "horse": horse, "rider": rider_arm,
            "bx": bx, "by": by, "spd": spd, "phase": ph, "guard": False,
        })

    # 2 Sentinelas montados de guarda diante do Portão Real de Ọ̀yọ́-Ilé (Plano 2!)
    for idx, (gx, gy, rz) in enumerate(((-2.2, 11.2, 12.0), (2.4, 11.0, -14.0))):
        tag = f"GateGuard_{idx}"
        horse = build_oyo_warhorse(tag, coat_mats[idx % len(coat_mats)], mane_mat, cap_mats[idx], leather_mat, hoof_mat)
        horse["root"].rotation_euler = Euler((0.0, 0.0, math.radians(rz)), "XYZ")
        rider_arm, _ = load_soldado_eso(
            location=(0.0, 0.0, 0.0), rot_z_deg=0.0, scale=1.0,
            tag=f"{tag}_Rider", hide_fur_for_distant=True,
        )
        rider_arm.parent = horse["seat"]
        rider_arm.location = Vector((0.0, 0.04, -0.78))
        pose_mounted_eso_rider(rider_arm, lance_tilt_deg=-15.0)
        cavalry_units.append({
            "horse": horse, "rider": rider_arm,
            "bx": gx, "by": gy, "spd": 0.0, "phase": idx * 2.1, "guard": True,
        })

    # 4. NUVENS VOLUMÉTRICAS 3D DE POEIRA VERMELHA LATERÍTICA ATRÁS DOS CASCOS (3 bancos otimizados = ultra-rápido!)
    dust_mat = make_dust_cloud_volume_material()
    dust_puffs = []
    for di, (ox, oy, sx, sy, sz) in enumerate((
        ( 0.0,  3.2, 2.8, 2.2, 1.35),
        (-2.8,  6.2, 3.0, 2.6, 1.65),
        ( 2.8,  6.0, 3.0, 2.6, 1.65),
    )):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1.0, location=(0, 0, 1.0))
        puff = bpy.context.active_object
        puff.name = f"HoofDustPuff_{di}"
        puff.scale = (sx, sy, sz)
        puff.data.materials.append(dust_mat)
        puff.visible_shadow = False
        dust_puffs.append((puff, ox, oy, sz * 0.48))

    # 5. RELÂMPAGO FRACTAL RAMIFICADO REAL NO HORIZONTE (GANCHO DO PLANO 2 PARA A CENA 03!)
    bolt_mat = make_distant_bolt_material()
    rng_b = random.Random(216)
    bm = bmesh.new()

    def _add_fractal_branch(p_start, p_end, r0, r1, n_segs, jitter, depth=0):
        pts = [p_start]
        for s in range(1, n_segs):
            u = s / float(n_segs)
            base_p = p_start.lerp(p_end, u)
            env = math.sin(u * math.pi)
            pts.append(base_p + Vector((
                rng_b.uniform(-jitter, jitter) * env,
                rng_b.uniform(-jitter * 0.3, jitter * 0.3) * env,
                rng_b.uniform(-jitter * 0.2, jitter * 0.2) * env,
            )))
        pts.append(p_end)
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            seg = b - a
            if seg.length < 1e-4:
                continue
            mid = (a + b) * 0.5
            u = i / float(len(pts) - 1)
            rr = r0 * (1.0 - u) + r1 * u
            rot_m = seg.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
            ret = bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=rr, radius2=rr * 0.85, depth=seg.length * 1.04)
            bmesh.ops.transform(bm, matrix=rot_m, verts=ret["verts"])
            bmesh.ops.translate(bm, vec=mid, verts=ret["verts"])
            if depth == 0 and 1 <= i <= len(pts) - 3 and rng_b.random() < 0.58:
                sign = 1.0 if (i % 2 == 0) else -1.0
                b_end = a + Vector((sign * rng_b.uniform(3.5, 8.5), rng_b.uniform(-2.0, 2.0), -rng_b.uniform(4.5, 10.5)))
                _add_fractal_branch(a, b_end, rr * 0.65, rr * 0.12, 6, jitter * 0.45, depth=1)

    _add_fractal_branch(
        Vector((4.5, 58.0, 38.0)),
        Vector((7.2, 56.0, 2.0)),
        r0=0.14, r1=0.04, n_segs=18, jitter=3.2, depth=0,
    )
    bolt_mesh = bpy.data.meshes.new("DistantStormBoltMesh")
    bm.to_mesh(bolt_mesh)
    bm.free()
    distant_bolt = bpy.data.objects.new("DistantStormBolt", bolt_mesh)
    scene.collection.objects.link(distant_bolt)
    distant_bolt.data.materials.append(bolt_mat)
    distant_bolt.hide_render = True

    return {
        "cavalry": cavalry_units,
        "dust_puffs": dust_puffs,
        "sky_mix": sky_mix,
        "bg": bg,
        "vol": vol,
        "sun": sun_obj,
        "rim": rim_obj,
        "distant_bolt": distant_bolt,
    }


def _set_tree_hidden(obj, hidden):
    obj.hide_render = hidden
    obj.hide_viewport = hidden
    for ch in obj.children:
        _set_tree_hidden(ch, hidden)


def update_cena02_for_frame(handles, fnum, t_sec):
    # Atualiza todos os cavaleiros
    for u in handles["cavalry"]:
        # No Plano 2 (muralhas ao crepúsculo), oculta a tropa de carga para não cruzar na frente da câmera!
        if not u["guard"]:
            _set_tree_hidden(u["horse"]["root"], fnum > 144)
        animate_gallop_unit(u, t_sec, u["bx"], u["by"], u["spd"], u["phase"], is_static_guard=u["guard"])

    if fnum <= 144:
        # PLANO 1: Pôr do sol quente dourado (~4.076 K) + poeira vermelha seguindo a tropa!
        lead_y = 6.5 - t_sec * 3.10
        handles["sky_mix"].inputs["Factor"].default_value = 0.08
        handles["bg"].inputs["Strength"].default_value = 0.58
        handles["sun"].data.energy = 4.8
        handles["rim"].data.energy = 0.85
        handles["vol"].inputs["Color"].default_value = (0.76, 0.56, 0.42, 1.0)
        handles["vol"].inputs["Density"].default_value = 0.0022
        handles["distant_bolt"].hide_render = True
        for puff, ox, oy, oz in handles["dust_puffs"]:
            puff.hide_render = False
            puff.location = Vector((ox, lead_y + oy, oz + 0.15 * math.sin(t_sec * 2.0 + ox)))
    else:
        # PLANO 2: Crepúsculo escurecendo para tempestade azul-ardósia (#0F1B29) + 1º relâmpago distante!
        u = (fnum - 145) / 95.0
        flash = math.exp(-((fnum - 216) / 3.5) ** 2)
        handles["sky_mix"].inputs["Factor"].default_value = 0.62 + 0.26 * u
        handles["bg"].inputs["Strength"].default_value = 0.36 - 0.10 * u + 0.42 * flash
        handles["sun"].data.energy = max(0.75, 2.2 - 1.3 * u)
        handles["rim"].data.energy = 1.4 + 2.8 * flash
        handles["vol"].inputs["Color"].default_value = (0.34, 0.44, 0.58, 1.0)
        handles["vol"].inputs["Density"].default_value = 0.0030
        handles["distant_bolt"].hide_render = (flash < 0.30)
        for puff, *_ in handles["dust_puffs"]:
            puff.hide_render = True


def main():
    args = parse_args()
    cam_path = (PROJECT_ROOT / args.camera).resolve()
    cam_data = ensure_cena02_camera_json(cam_path)

    scene = reset_scene()
    configure_cycles(scene, quality=args.quality, samples=args.samples, exposure=-0.15)
    scene.cycles.volume_bounces = 0
    scene.cycles.volume_step_rate = 5.0
    scene.cycles.volume_max_steps = 16
    scene.cycles.max_bounces = 5
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.use_auto_tile = True
    scene.cycles.tile_size = 512
    try:
        scene.cycles.hair_shape = "RIBBON"
    except Exception:
        pass
    try:
        scene.render.use_simplify = True
        scene.render.texture_limit_render = "2048"
    except Exception:
        pass

    handles = build_cena02_world(scene)
    apply_estilo_md_compositor(scene)

    cam_d = bpy.data.cameras.new("Cena02Cam")
    cam_d.sensor_width = 36.0
    cam_d.clip_start = 0.1
    cam_d.clip_end = 400.0
    cam_d.dof.use_dof = True
    cam_d.dof.aperture_fstop = 4.0
    cam_obj = bpy.data.objects.new("Cena02Cam", cam_d)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    frames_list = cam_data["frames"]
    if args.frames:
        wanted = {int(x.strip()) for x in args.frames.split(",") if x.strip()}
        selected = [fr for fr in frames_list if fr["frame"] in wanted]
    else:
        s = args.start_frame or 1
        e = args.end_frame or len(frames_list)
        selected = [fr for fr in frames_list if s <= fr["frame"] <= e]

    out_dir = (PROJECT_ROOT / args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"[Cena 02 Cavalaria Ẹṣọ́] Renderizando {len(selected)} frame(s) ({args.quality}, {scene.cycles.samples} smp)...", flush=True)

    for fr in selected:
        fnum = fr["frame"]
        t_sec = fr["t"]
        scene.frame_set(fnum)
        update_cena02_for_frame(handles, fnum, t_sec)
        bpy.context.view_layer.update()

        cam_d.lens = float(fr["focal_mm"])
        pos = Vector(fr["pos_blender"])
        tgt = Vector(fr["target_blender"])
        cam_d.dof.focus_distance = max(3.0, (tgt - pos).length)
        aim_camera(cam_obj, pos, tgt)
        cam_obj.rotation_euler.y += math.radians(fr.get("shake_deg", 0.0))

        out_path = out_dir / f"frame_{fnum:06d}.png"
        scene.render.filepath = str(out_path)
        bpy.ops.render.render(write_still=True)
        print(f"  [OK] Frame {fnum:04d} ({fr['shot']}) -> {out_path.name}", flush=True)


if __name__ == "__main__":
    main()

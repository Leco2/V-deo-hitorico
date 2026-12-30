"""
Cena 03 Épica — Tempestade de Ṣàngó: Relâmpago na Terra -> Chuva de Ẹdun Àrá -> Pedra em Fogo + Sombra de Ṣàngó + Raios Fortes!
Consulta o estilo.md antes de criar:
- Paleta Bipolar Cinematográfica (estilo.md §3.3):
  * Tempestade / Noite / Chuva / Nuvens: Azul-Ardósia profundo (#0F1B29, #4B627A) + Raios (#C8E2FF)
  * Fogo / Brasas / Ẹdun Àrá incandescente: Âmbar-fogo quente (#FF6A14, #DECAB3, ~2.400–3.800 K)
- Exposição Low-Key dramática (estilo.md §4), VolumeScatter denso (dark channel ~25), vinheta 19%, Glare FOG_GLOW
- 3 Planos com cortes secos (14 s = 336 frames @ 24 fps, câmera exportada em camera.json para nuvem):
  * Plano 1 (0,0–4,5 s • frames 1–108): Tempestade noturna + Relâmpago colossal atingindo a terra molhada (frame 72)
  * Plano 2 (4,5–8,5 s • frames 109–204): Chuva de Ẹdun Àrá em chamas rasgando a tempestade e se cravando no solo (frame 162)
  * Plano 3 (8,5–14,0 s • frames 205–336): Pedra Ẹdun Àrá em fogo no 1º plano + Sombra/Silhueta monumental de Ṣàngó atrás + Raios fortes caindo! (frame 294)

Uso:
  blender --factory-startup -b -P blender/render_cena03_tempestade_sango.py -- \
    --out-dir output/cena03_tempestade --quality final --samples 36 --frames 72,162,294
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
from mathutils import Euler, Matrix, Vector

from assets_oyo import build_ruined_odi_wall
from cycles_utils import aim_camera, configure_cycles, find_node, reset_scene, set_input
from load_character_blend import load_alaafin_sango, pose_bone_euler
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
    p.add_argument("--camera", default="scenes/cena03_tempestade_sango/camera.json")
    p.add_argument("--out-dir", default="output/cena03_tempestade")
    p.add_argument("--quality", choices=["still-low", "video-low", "final", "final-1080p"], default="final")
    p.add_argument("--samples", type=int, default=32)
    p.add_argument("--frames", default="72,162,294")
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
# 1. CÂMERA DETERMINÍSTICA (14 s = 336 FRAMES @ 24 FPS — ESTILO.MD!)
# =============================================================================
def ensure_cena03_camera_json(cam_path: Path):
    """Gera (se não existir) o camera.json determinístico de 336 frames para nuvem e render local."""
    if cam_path.exists():
        return json.loads(cam_path.read_text(encoding="utf-8"))
    cam_path.parent.mkdir(parents=True, exist_ok=True)
    fps = 24
    total_frames = 336
    frames = []
    for f in range(1, total_frames + 1):
        t = (f - 1) / float(fps)
        # Micro-tremor orgânico de impacto de trovão (< 0,3° conforme estilo.md!)
        if f <= 108:
            shot = "shot_01_lightning_earth_strike"
            u = (f - 1) / 107.0
            ease = u * u * (3.0 - 2.0 * u)
            # Plano amplo baixo contemplando o céu tempestuoso e o impacto do raio na terra!
            pos = [-0.8 + 0.35 * ease, -14.5 + 2.2 * ease, 1.35 + 0.15 * ease]
            tgt = [0.0, 2.0, 3.6 - 0.6 * ease]
            focal = 35.0
            # Tremor sutil no impacto do raio (frames 68..84)
            shake = math.sin(f * 3.1) * 0.24 * math.exp(-((f - 72) / 5.0) ** 2)
        elif f <= 204:
            shot = "shot_02_edun_ara_meteor_rain"
            u = (f - 109) / 95.0
            ease = u * u * (3.0 - 2.0 * u)
            # Ângulo contra-plongée épico pegando a chuva de pedras Ẹdun Àrá em fogo rasgando o céu e batendo no chão!
            pos = [1.4 - 0.6 * ease, -10.8 + 1.8 * ease, 1.05 + 0.10 * ease]
            tgt = [-0.2, 0.5, 2.3 - 0.4 * ease]
            focal = 38.0
            shake = math.sin(f * 2.7) * 0.20 * math.exp(-((f - 162) / 7.0) ** 2)
        else:
            shot = "shot_03_flaming_edun_sango_shadow"
            u = (f - 205) / 131.0
            ease = u * u * (3.0 - 2.0 * u)
            # PLANO HEROICO DE PÔSTER: câmera baixa 38 mm enquadrando TODA a pedra Ẹdun Àrá pegando fogo
            # no 1º plano inferior (-2,55 m), a sombra/silhueta inteira de Ṣàngó erguendo o Oṣé atrás (+1,85 m)
            # e os dois raios fortes rasgando o céu à esquerda e à direita sem cruzar na frente dele!
            pos = [0.24 - 0.16 * ease, -4.95 + 0.38 * ease, 0.58 + 0.08 * ease]
            tgt = [0.02, 1.4, 0.88 + 0.14 * ease]
            focal = 38.0
            shake = math.sin(f * 3.5) * 0.20 * math.exp(-((f - 294) / 6.0) ** 2)

        frames.append({
            "frame": f,
            "t": round(t, 4),
            "shot": shot,
            "cut": f in (109, 205),
            "pos_blender": [round(x, 4) for x in pos],
            "target_blender": [round(x, 4) for x in tgt],
            "focal_mm": focal,
            "roll_deg": round(shake, 3),
        })

    data = {
        "schema": "shared-camera-v1",
        "source_animatic": "cena03_tempestade_sango",
        "duration_s": 14,
        "fps": fps,
        "total_frames": total_frames,
        "sensor_width_mm": 36,
        "frames": frames,
    }
    cam_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return data


# =============================================================================
# 2. MATERIAIS DE TEMPESTADE (TERRA MOLHADA + PEDRA EM BRASA + FOGO 3D + RAIO)
# =============================================================================
def make_wet_laterite_crater_material(crater_xy=(0.0, -2.6)):
    """Solo vermelho laterítico 2K ENCHARCADO pela chuva (poças refletindo fogo e raios!) + fissuras em brasa na cratera!"""
    if polyhaven_ready():
        mat = make_ph_pbr_material(
            "red_laterite_soil_stones",
            name="WetStormLateritePH2K",
            uv_scale=(1.0, 1.0, 1.0),
            tint_rgb=(0.55, 0.36, 0.26),  # solo molhado fica bem mais escuro e saturado!
            tint_fac=0.52,
            normal_strength=1.45,
            disp_scale=0.06,
            rough_add=-0.42,  # superfície molhada brilhante refletindo os raios e o fogo!
            use_uv=True,
            anti_tile=True,
        )
    else:
        mat, _, _, _ = _new_mat("WetStormLateriteFallback")

    nt = mat.node_tree
    bsdf = find_node(nt.nodes, "BSDF_PRINCIPLED")
    set_input(bsdf, "Coat Weight", 0.72)  # película fina de água da chuva sobre a lama!
    set_input(bsdf, "Coat Roughness", 0.08)
    set_input(bsdf, "Coat IOR", 1.333)  # água real!

    # Veios incandescentes / brasa radial na cratera de impacto da Ẹdun Àrá (em crater_xy)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sub = nt.nodes.new("ShaderNodeVectorMath")
    sub.operation = "DISTANCE"
    sub.inputs[1].default_value = (crater_xy[0], crater_xy[1], 0.0)
    nt.links.new(tc.outputs["Object"], sub.inputs[0])

    rad_mask = nt.nodes.new("ShaderNodeMapRange")
    rad_mask.clamp = True
    rad_mask.inputs["From Min"].default_value = 0.08
    rad_mask.inputs["From Max"].default_value = 0.88
    rad_mask.inputs["To Min"].default_value = 1.0
    rad_mask.inputs["To Max"].default_value = 0.0
    nt.links.new(sub.outputs["Value"], rad_mask.inputs["Value"])

    cracks = nt.nodes.new("ShaderNodeTexVoronoi")
    cracks.feature = "DISTANCE_TO_EDGE"
    cracks.inputs["Scale"].default_value = 8.5
    nt.links.new(tc.outputs["Object"], cracks.inputs["Vector"])

    crack_thin = nt.nodes.new("ShaderNodeMapRange")
    crack_thin.clamp = True
    crack_thin.inputs["From Min"].default_value = 0.0
    crack_thin.inputs["From Max"].default_value = 0.14
    crack_thin.inputs["To Min"].default_value = 1.0
    crack_thin.inputs["To Max"].default_value = 0.0
    nt.links.new(cracks.outputs["Distance"], crack_thin.inputs["Value"])

    em_fac = nt.nodes.new("ShaderNodeMath")
    em_fac.operation = "MULTIPLY"
    nt.links.new(rad_mask.outputs["Result"], em_fac.inputs[0])
    nt.links.new(crack_thin.outputs["Result"], em_fac.inputs[1])

    em_str = nt.nodes.new("ShaderNodeMath")
    em_str.operation = "MULTIPLY"
    em_str.inputs[1].default_value = 16.0
    nt.links.new(em_fac.outputs["Value"], em_str.inputs[0])

    set_input(bsdf, "Emission Color", (1.0, 0.24, 0.03, 1.0))
    if "Emission Strength" in bsdf.inputs:
        nt.links.new(em_str.outputs["Value"], bsdf.inputs["Emission Strength"])
    return mat


def make_molten_edun_ara_material(name="MoltenEdunAraStone", glow_strength=28.0):
    """Pedra talhada Ẹdun Àrá 2K (`rock_boulder_cracked`) molhada + fissuras internas incandescentes em fogo!"""
    if polyhaven_ready() and (PH_ROOT / "textures" / "rock_boulder_cracked" / "manifest.json").exists():
        mat = make_ph_pbr_material(
            "rock_boulder_cracked",
            name=name,
            uv_scale=(2.4, 2.4, 2.4),
            tint_rgb=(0.24, 0.21, 0.19),  # basalto escuro chamuscado pelo raio!
            tint_fac=0.68,
            normal_strength=1.75,
            disp_scale=0.018,
            rough_add=-0.22,
            use_uv=False,
            anti_tile=False,
        )
    else:
        mat, _, _, _ = _new_mat(name)

    nt = mat.node_tree
    bsdf = find_node(nt.nodes, "BSDF_PRINCIPLED")
    set_input(bsdf, "Coat Weight", 0.55)
    set_input(bsdf, "Coat Roughness", 0.12)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    warp = nt.nodes.new("ShaderNodeTexNoise")
    warp.inputs["Scale"].default_value = 6.0
    warp.inputs["Detail"].default_value = 8.0
    nt.links.new(tc.outputs["Object"], warp.inputs["Vector"])

    wmix = nt.nodes.new("ShaderNodeMix")
    wmix.data_type = "VECTOR"
    wmix.inputs["Factor"].default_value = 0.22
    nt.links.new(tc.outputs["Object"], wmix.inputs[4])
    nt.links.new(warp.outputs["Color"], wmix.inputs[5])

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = 9.5
    nt.links.new(wmix.outputs[1], vor.inputs["Vector"])

    # Fissuras flamejantes atravessando a pedra talhada (branco-dourado no núcleo -> laranja-brasa nas bordas!)
    ramp_c = nt.nodes.new("ShaderNodeValToRGB")
    ramp_c.color_ramp.elements[0].position = 0.0
    ramp_c.color_ramp.elements[0].color = (1.0, 0.85, 0.42, 1.0)
    e1 = ramp_c.color_ramp.elements.new(0.06)
    e1.color = (1.0, 0.26, 0.02, 1.0)
    ramp_c.color_ramp.elements[2].position = 0.16
    ramp_c.color_ramp.elements[2].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(vor.outputs["Distance"], ramp_c.inputs["Fac"])

    ramp_s = nt.nodes.new("ShaderNodeMapRange")
    ramp_s.clamp = True
    ramp_s.inputs["From Min"].default_value = 0.0
    ramp_s.inputs["From Max"].default_value = 0.15
    ramp_s.inputs["To Min"].default_value = glow_strength
    ramp_s.inputs["To Max"].default_value = 0.0
    nt.links.new(vor.outputs["Distance"], ramp_s.inputs["Value"])

    if "Emission Color" in bsdf.inputs:
        nt.links.new(ramp_c.outputs["Color"], bsdf.inputs["Emission Color"])
    if "Emission Strength" in bsdf.inputs:
        nt.links.new(ramp_s.outputs["Result"], bsdf.inputs["Emission Strength"])
    return mat


def make_volumetric_fire_material(name="EdunAraVolumetricFire", intensity=26.0, seed_off=0.0):
    """Fogo físico volumétrico 3D real no Cycles (línguas de chama turbulentas + fumaça escura no topo!)."""
    mat = bpy.data.materials.new(name)
    if hasattr(mat, "use_nodes"):
        mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    # Coordenadas geradas [0..1] no domínio da chama
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    # Distância radial do eixo central (0.5, 0.5) afinando no topo como chama real!
    dx = nt.nodes.new("ShaderNodeMath")
    dx.operation = "SUBTRACT"
    dx.inputs[1].default_value = 0.5
    nt.links.new(sep.outputs["X"], dx.inputs[0])

    dy = nt.nodes.new("ShaderNodeMath")
    dy.operation = "SUBTRACT"
    dy.inputs[1].default_value = 0.5
    nt.links.new(sep.outputs["Y"], dy.inputs[0])

    comb_r = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(dx.outputs["Value"], comb_r.inputs["X"])
    nt.links.new(dy.outputs["Value"], comb_r.inputs["Y"])

    rad = nt.nodes.new("ShaderNodeVectorMath")
    rad.operation = "LENGTH"
    nt.links.new(comb_r.outputs["Vector"], rad.inputs[0])

    # Turbulência ascendente esticada em Z (línguas de fogo reais!)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Location"].default_value = (seed_off, seed_off * 1.7, -seed_off * 2.5)
    mp.inputs["Scale"].default_value = (3.4, 3.4, 1.35)
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])

    turb = nt.nodes.new("ShaderNodeTexNoise")
    turb.inputs["Scale"].default_value = 2.6
    turb.inputs["Detail"].default_value = 8.0
    turb.inputs["Roughness"].default_value = 0.65
    turb.inputs["Distortion"].default_value = 1.4
    nt.links.new(mp.outputs["Vector"], turb.inputs["Vector"])

    # Cone de chama: mais largo na base (z=0.12), afinando e fragmentando em chamas até z=0.95
    cone_r = nt.nodes.new("ShaderNodeMapRange")
    cone_r.clamp = True
    cone_r.inputs["From Min"].default_value = 0.0
    cone_r.inputs["From Max"].default_value = 1.0
    cone_r.inputs["To Min"].default_value = 0.44
    cone_r.inputs["To Max"].default_value = 0.04
    nt.links.new(sep.outputs["Z"], cone_r.inputs["Value"])

    # Perturba o raio pelo ruído turbulento -> línguas orgânicas!
    n_shift = nt.nodes.new("ShaderNodeMapRange")
    n_shift.inputs["From Min"].default_value = 0.0
    n_shift.inputs["From Max"].default_value = 1.0
    n_shift.inputs["To Min"].default_value = -0.22
    n_shift.inputs["To Max"].default_value = 0.24
    nt.links.new(turb.outputs["Fac"], n_shift.inputs["Value"])

    eff_r = nt.nodes.new("ShaderNodeMath")
    eff_r.operation = "ADD"
    nt.links.new(rad.outputs["Value"], eff_r.inputs[0])
    nt.links.new(n_shift.outputs["Result"], eff_r.inputs[1])

    inside = nt.nodes.new("ShaderNodeMath")
    inside.operation = "SUBTRACT"
    nt.links.new(cone_r.outputs["Result"], inside.inputs[0])
    nt.links.new(eff_r.outputs["Value"], inside.inputs[1])

    flame_mask = nt.nodes.new("ShaderNodeMapRange")
    flame_mask.clamp = True
    flame_mask.inputs["From Min"].default_value = 0.0
    flame_mask.inputs["From Max"].default_value = 0.24
    nt.links.new(inside.outputs["Value"], flame_mask.inputs["Value"])

    # Fade suave na base (z=0..0.08) e no topo (z=0.72..1.0)
    z_fade = nt.nodes.new("ShaderNodeValToRGB")
    z_fade.color_ramp.elements[0].position = 0.0
    z_fade.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    e_b = z_fade.color_ramp.elements.new(0.14)
    e_b.color = (1.0, 1.0, 1.0, 1.0)
    e_m = z_fade.color_ramp.elements.new(0.58)
    e_m.color = (0.85, 0.85, 0.85, 1.0)
    z_fade.color_ramp.elements[-1].position = 0.96
    z_fade.color_ramp.elements[-1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(sep.outputs["Z"], z_fade.inputs["Fac"])

    final_f = nt.nodes.new("ShaderNodeMath")
    final_f.operation = "MULTIPLY"
    nt.links.new(flame_mask.outputs["Result"], final_f.inputs[0])
    nt.links.new(z_fade.outputs["Color"], final_f.inputs[1])

    # Cor física do fogo (amarelo-branco no núcleo quente -> laranja vivo -> vermelho brasa nas bordas!)
    f_col = nt.nodes.new("ShaderNodeValToRGB")
    f_col.color_ramp.elements[0].position = 0.08
    f_col.color_ramp.elements[0].color = (0.55, 0.04, 0.005, 1.0)
    e_o = f_col.color_ramp.elements.new(0.38)
    e_o.color = (1.0, 0.24, 0.015, 1.0)
    e_y = f_col.color_ramp.elements.new(0.72)
    e_y.color = (1.0, 0.68, 0.14, 1.0)
    f_col.color_ramp.elements[-1].position = 0.95
    f_col.color_ramp.elements[-1].color = (1.0, 0.95, 0.72, 1.0)
    nt.links.new(final_f.outputs["Value"], f_col.inputs["Fac"])

    em_s = nt.nodes.new("ShaderNodeMath")
    em_s.operation = "MULTIPLY"
    em_s.inputs[1].default_value = intensity
    nt.links.new(final_f.outputs["Value"], em_s.inputs[0])

    # Densidade sutil de fumaça/vapor quente acompanhando as chamas!
    smoke_d = nt.nodes.new("ShaderNodeMath")
    smoke_d.operation = "MULTIPLY"
    smoke_d.inputs[1].default_value = 1.6
    nt.links.new(final_f.outputs["Value"], smoke_d.inputs[0])

    vol.inputs["Color"].default_value = (0.14, 0.12, 0.11, 1.0)
    nt.links.new(smoke_d.outputs["Value"], vol.inputs["Density"])
    nt.links.new(f_col.outputs["Color"], vol.inputs["Emission Color"])
    nt.links.new(em_s.outputs["Value"], vol.inputs["Emission Strength"])
    return mat


def make_lightning_material(name="SangoLightningCore", strength=58.0):
    mat = bpy.data.materials.new(name)
    if hasattr(mat, "use_nodes"):
        mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.62, 0.84, 1.0, 1.0)  # azul-elétrico cortante contra o céu noturno!
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def make_rain_streak_material(name="StormRainStreakMat"):
    mat = bpy.data.materials.new(name)
    if hasattr(mat, "use_nodes"):
        mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    gl = nt.nodes.new("ShaderNodeBsdfGlossy")
    gl.inputs["Color"].default_value = (0.68, 0.80, 0.94, 1.0)
    gl.inputs["Roughness"].default_value = 0.06
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = 0.20  # filetes finos realistas de chuva (sem parecer giz!)
    nt.links.new(tr.outputs["BSDF"], mix.inputs[1])
    nt.links.new(gl.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


# =============================================================================
# 3. CONSTRUTORES DE GEOMETRIA (ẸDUN ÀRÁ, RAIO FRACTAL 3D, CHUVA, BRASAS)
# =============================================================================
def _build_edun_ara_stone_mesh(name, scale=1.0, seed=1):
    """Esculpe uma autêntica pedra neolítica talhada Ẹdun Àrá (formato de cunha/machado de pedra do raio!)."""
    rng = random.Random(seed)
    bm = bmesh.new()
    # Cunha alongada assimétrica com gume afiado na base e talho lascado nas laterais
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
    for v in bm.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        # Afila de cima (topo arredondado z=+1) para o gume largo/afiado embaixo (z=-1)
        t = (z + 1.0) * 0.5  # 0 = gume, 1 = topo
        wx = (0.48 - 0.18 * t) * scale
        wy = (0.14 + 0.16 * math.sin(t * math.pi * 0.85)) * scale
        wz = 0.82 * scale
        # Facetas naturais de pedra talhada / lascada (knapped flint/basalt!)
        chip = (
            math.sin(x * 7.5 + z * 5.0 + seed) * 0.045
            + math.cos(y * 9.0 - z * 6.5 + seed * 1.7) * 0.035
            + (rng.random() - 0.5) * 0.025
        ) * scale
        v.co = Vector((x * wx + chip, y * wy + chip * 0.6, z * wz))
    bm.normal_update()
    m = bpy.data.meshes.new(name)
    bm.to_mesh(m)
    bm.free()
    for p in m.polygons:
        p.use_smooth = True
    return m


def _fractal_bolt_points(p_start, p_end, rng, depth=5, jitter=1.6):
    pts = [Vector(p_start), Vector(p_end)]
    cur_j = jitter
    for _ in range(depth):
        nxt = [pts[0]]
        for i in range(len(pts) - 1):
            mid = (pts[i] + pts[i + 1]) * 0.5
            mid.x += rng.uniform(-cur_j, cur_j)
            mid.y += rng.uniform(-cur_j * 0.55, cur_j * 0.55)
            mid.z += rng.uniform(-cur_j * 0.25, cur_j * 0.25)
            nxt.append(mid)
            nxt.append(pts[i + 1])
        pts = nxt
        cur_j *= 0.54
    return pts


def _add_tube_from_pts(bm, pts, r_top, r_bot, segs=6):
    rings = []
    n = len(pts)
    for i, p in enumerate(pts):
        f = i / max(1, n - 1)
        tang = (pts[min(n - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
        up = Vector((1, 0, 0)) if abs(tang.x) < 0.8 else Vector((0, 1, 0))
        u = tang.cross(up).normalized()
        v = tang.cross(u).normalized()
        r = r_top * (1.0 - f) + r_bot * f
        ring = []
        for s in range(segs):
            a = (s / segs) * math.pi * 2.0
            ring.append(bm.verts.new(p + (u * math.cos(a) + v * math.sin(a)) * r))
        rings.append(ring)
    for i in range(len(rings) - 1):
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((rings[i][s], rings[i][sn], rings[i + 1][sn], rings[i + 1][s]))


def build_lightning_bolt_3d(name, top_pt, hit_pt, mat, seed=7, core_r=0.052, n_branches=12):
    """Cria um relâmpago 3D fractal fino e cortante (depth=6) rasgando o céu escuro até o solo!"""
    rng = random.Random(seed)
    bm = bmesh.new()
    main_pts = _fractal_bolt_points(top_pt, hit_pt, rng, depth=6, jitter=1.8)
    _add_tube_from_pts(bm, main_pts, r_top=core_r * 1.15, r_bot=core_r * 0.65, segs=6)

    for bi in range(n_branches):
        idx = rng.randint(6, len(main_pts) - 8)
        b_start = main_pts[idx]
        drop_z = rng.uniform(2.8, 8.5)
        b_end = Vector((
            b_start.x + rng.uniform(-5.2, 5.2),
            b_start.y + rng.uniform(-2.2, 2.2),
            max(0.3, b_start.z - drop_z),
        ))
        b_pts = _fractal_bolt_points(b_start, b_end, rng, depth=4, jitter=0.85)
        _add_tube_from_pts(bm, b_pts, r_top=core_r * 0.36, r_bot=core_r * 0.07, segs=5)

    m = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(m)
    bm.free()
    obj = bpy.data.objects.new(name, m)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    obj.visible_shadow = False
    return obj


def build_storm_rain_field(mat, n_drops=2400):
    """Cria 2.400 filetes finos de chuva 3D inclinados pelo vendaval com profundidade real."""
    rng = random.Random(404)
    bm = bmesh.new()
    wind_dx, wind_dy = -0.22, -0.06
    for i in range(n_drops):
        if i < 950:
            x = rng.uniform(-5.2, 5.2)
            y = rng.uniform(-4.8, 5.8)
            z = rng.uniform(0.15, 5.5)
            length = rng.uniform(0.18, 0.32)
            rad = rng.uniform(0.0012, 0.0022)
        else:
            x = rng.uniform(-16.0, 16.0)
            y = rng.uniform(-13.0, 18.0)
            z = rng.uniform(0.3, 14.0)
            length = rng.uniform(0.28, 0.52)
            rad = rng.uniform(0.0018, 0.0032)
        p0 = Vector((x, y, z))
        p1 = p0 + Vector((wind_dx * length, wind_dy * length, -length))
        _add_tube_from_pts(bm, [p0, p1], r_top=rad * 0.35, r_bot=rad, segs=3)
    m = bpy.data.meshes.new("StormRain3DMesh")
    bm.to_mesh(m)
    bm.free()
    obj = bpy.data.objects.new("StormRain3D", m)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    obj.visible_shadow = False
    return obj


def build_embers_and_sparks(center, count=220, radius_xy=2.2, max_z=2.4, seed=99):
    """Brasas e faíscas incandescentes voando ao vento ao redor da Ẹdun Àrá em chamas!"""
    rng = random.Random(seed)
    bm = bmesh.new()
    for _ in range(count):
        a = rng.uniform(0, math.pi * 2.0)
        r = (rng.random() ** 0.65) * radius_xy
        z = rng.uniform(0.06, max_z)
        p0 = Vector((center[0] + math.cos(a) * r, center[1] + math.sin(a) * r, center[2] + z))
        # Faíscas alongadas no sentido do vento forte!
        p1 = p0 + Vector((-0.035 * rng.uniform(0.5, 1.8), rng.uniform(-0.015, 0.015), 0.028 * rng.uniform(0.4, 1.6)))
        sr = rng.uniform(0.0035, 0.0085)
        _add_tube_from_pts(bm, [p0, p1], r_top=sr * 0.5, r_bot=sr, segs=4)
    m = bpy.data.meshes.new("EmbersSparksMesh")
    bm.to_mesh(m)
    bm.free()
    obj = bpy.data.objects.new("EmbersSparks", m)
    bpy.context.scene.collection.objects.link(obj)
    em_mat = bpy.data.materials.new("EmbersGlowMat")
    if hasattr(em_mat, "use_nodes"):
        em_mat.use_nodes = True
    nt = em_mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.0, 0.42, 0.06, 1.0)
    em.inputs["Strength"].default_value = 38.0
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    obj.data.materials.append(em_mat)
    obj.visible_shadow = False
    return obj


# =============================================================================
# 4. CONSTRUÇÃO COMPLETA DA CENA 03 (TEMPESTADE + CHUVA DE ẸDUN ÀRÁ + ṢÀNGÓ!)
# =============================================================================
def setup_storm_world(scene):
    """Céu noturno de tempestade azul-ardósia (#0F1B29 / #4B627A — estilo.md) + VolumeScatter de névoa/chuva!"""
    world = bpy.data.worlds.new("SangoStormWorld")
    scene.world = world
    if hasattr(world, "use_nodes"):
        world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    # Nuvens de tempestade ameaçadoras no céu (azul-ardósia profundo + clareiras elétricas de nuvem!)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.8, 1.8, 4.5)
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])

    cn = nt.nodes.new("ShaderNodeTexNoise")
    cn.inputs["Scale"].default_value = 3.2
    cn.inputs["Detail"].default_value = 10.0
    cn.inputs["Roughness"].default_value = 0.68
    nt.links.new(mp.outputs["Vector"], cn.inputs["Vector"])

    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.28
    cr.color_ramp.elements[0].color = (0.004, 0.008, 0.016, 1.0)  # #0F1B29 noite tempestuosa profunda!
    e1 = cr.color_ramp.elements.new(0.64)
    e1.color = (0.018, 0.034, 0.062, 1.0)  # nuvem carregada azul-ardósia
    cr.color_ramp.elements[2].position = 0.90
    cr.color_ramp.elements[2].color = (0.075, 0.125, 0.20, 1.0)  # clarão sutil interno nas nuvens
    nt.links.new(cn.outputs["Fac"], cr.inputs["Fac"])

    nt.links.new(cr.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.24
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Névoa/chuva atmosférica CALIBRADA (Density 0.0022 -> preserva céu escuro e recorta a silhueta sem virar leite!)
    vs = nt.nodes.new("ShaderNodeVolumeScatter")
    vs.inputs["Color"].default_value = (0.28, 0.40, 0.56, 1.0)
    vs.inputs["Density"].default_value = 0.0022
    vs.inputs["Anisotropy"].default_value = 0.72
    nt.links.new(vs.outputs["Volume"], out.inputs["Volume"])
    return bg, vs


def build_cena03_world(scene):
    crater_xy = (0.0, -2.65)
    bg_node, vol_node = setup_storm_world(scene)

    wet_earth_mat = make_wet_laterite_crater_material(crater_xy=crater_xy)
    molten_stone_mat = make_molten_edun_ara_material("HeroMoltenEdunAra", glow_strength=22.0)
    falling_stone_mat = make_molten_edun_ara_material("FallingEdunAra", glow_strength=20.0)
    fire_vol_mat = make_volumetric_fire_material("HeroFireVolume", intensity=68.0, seed_off=0.0)
    meteor_fire_mat = make_volumetric_fire_material("MeteorTailVolume", intensity=52.0, seed_off=3.2)
    bolt_mat = make_lightning_material("StormLightningCore", strength=58.0)
    rain_mat = make_rain_streak_material("StormRainMat")

    # 1. TERRENO LATERÍTICO MOLHADO COM CRATERA FÍSICA DE IMPACTO EM crater_xy!
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=96, y_segments=96, size=48.0)
    for v in bm.verts:
        wx, wy = v.co.x, v.co.y + 8.0
        d = math.hypot(wx - crater_xy[0], wy - crater_xy[1])
        # Cratera funda de impacto + borda elevada de lama estilhaçada ao redor da Ẹdun Àrá!
        crater_z = -0.18 * math.exp(-((d / 0.36) ** 2)) + 0.095 * math.exp(-(((d - 0.52) / 0.24) ** 2))
        undul = (math.sin(wx * 0.14) * 0.18 + math.cos(wy * 0.12) * 0.16) * min(1.0, d / 3.5)
        v.co = Vector((wx, wy, crater_z + undul))
    tm = bpy.data.meshes.new("StormTerrainMesh")
    bm.to_mesh(tm)
    bm.free()
    uv_t = tm.uv_layers.new(name="UVMap")
    for poly in tm.polygons:
        for li in poly.loop_indices:
            co = tm.vertices[tm.loops[li].vertex_index].co
            uv_t.data[li].uv = (co.x / 3.8, co.y / 3.8)
    terr = bpy.data.objects.new("StormTerrain", tm)
    bpy.context.scene.collection.objects.link(terr)
    terr.data.materials.append(wet_earth_mat)
    for p in terr.data.polygons:
        p.use_smooth = True

    # 2. MURALHAS EM RUÍNAS DE Ọ̀YỌ́-ILÉ + ÁRVORES AFRICANAS NO FUNDO (moldura dramática na tempestade!)
    mud_ruin = make_multilayer_oyo_stone_mud_material("StormRuinedWall6Layer") if polyhaven_ready() else None
    root_bark = (
        make_ph_pbr_material("bark_brown_02", name="StormBarkPH2K", uv_scale=(1.6, 1.6, 1.6), tint_rgb=(0.45, 0.34, 0.28), tint_fac=0.45, normal_strength=1.5, disp_scale=0.03, rough_add=-0.25, use_uv=True, anti_tile=False)
        if polyhaven_ready() else None
    )
    # Muralhas laterais abrindo um corredor dramático para Ṣàngó e os raios no centro!
    for w_idx, (loc, rz_deg) in enumerate((((-10.5, 9.5, -0.15), 22.0), ((10.8, 9.2, -0.15), -24.0))):
        w = build_ruined_odi_wall(location=loc, with_roots=(w_idx == 0), seed=w_idx + 1, mud_mat=mud_ruin, root_mat=root_bark, include_procedural_grass=False)
        w.rotation_euler = Euler((0, 0, math.radians(rz_deg)), "XYZ")

    if polyhaven_ready():
        cliffs = load_ph_model_prototypes("namaqualand_cliff_02", name_filter=lambda n: n.endswith("_LOD2"))
        trees = load_ph_model_prototypes("searsia_burchellii", name_filter=lambda n: n.endswith("_LOD2") and ("medium" in n or "small" in n), dry_savannah_tint=(0.44, 0.35, 0.55))
        grass = load_ph_model_prototypes("grass_medium_01", name_filter=lambda n: ("tall_" in n or "med_" in n) and n.endswith("_LOD1") and "geonodes" not in n, dry_savannah_tint=(0.38, 0.35, 0.65))
        rocks = load_ph_model_prototypes("rock_moss_set_01", dry_savannah_tint=(0.44, 0.30, 0.45))

        if cliffs:
            for ci, (cx, cy, sc, rz) in enumerate(((-22, 42, 2.5, 14), (24, 44, 2.6, -20), (0, 50, 2.8, 5))):
                spawn_instance(f"StormCliff_{ci}", cliffs[0], (cx, cy, 0.0), (0, 0, rz), sc, sink_z=2.0)
        if trees:
            for ti, (tx, ty, sc, rz) in enumerate(((-8.5, 6.0, 1.55, 25), (9.0, 6.8, 1.65, -45), (-13.5, 14.0, 1.9, 80), (14.0, 15.5, 1.8, -110))):
                # Árvores inclinadas pelo vendaval da tempestade!
                spawn_instance(f"StormTree_{ti}", trees[ti % len(trees)], (tx, ty, 0.0), (4.0, -7.5, rz), sc, sink_z=0.12)
        if rocks:
            # Pedras quebradas ao redor da cratera da Ẹdun Àrá
            for ri in range(18):
                a = (ri / 18.0) * math.pi * 2.0 + 0.3
                rad = 0.55 + (ri % 5) * 0.28
                rx = crater_xy[0] + math.cos(a) * rad
                ry = crater_xy[1] + math.sin(a) * rad
                sc = 0.08 + (ri % 4) * 0.045
                spawn_instance(f"CraterRock_{ri}", rocks[ri % len(rocks)], (rx, ry, 0.0), (ri * 19, ri * 27, ri * 53), sc, sink_z=0.03 * sc)
        if grass:
            # Capim vergado forte pelo vendaval (16° inclinado!) fora da zona direta da cratera e da câmera
            for gi in range(140):
                r1 = ((gi * 67 + 13) % 1000) / 1000.0
                r2 = ((gi * 181 + 37) % 1000) / 1000.0
                gx = (r1 - 0.5) * 18.0
                gy = -6.0 + r2 * 18.0
                if abs(gx) < 1.35 and -5.2 < gy < 3.6:
                    gx += 1.8 if gx >= 0 else -1.8
                sc = 2.4 + (gi % 6) * 0.28
                spawn_instance(f"StormGrass_{gi}", grass[gi % len(grass)], (gx, gy, 0.0), (6.0, -16.0, (gi * 43) % 360), sc, sink_z=0.04)

    # 3. PEDRA HEROICA ẸDUN ÀRÁ EM CHAMAS NO 1º PLANO (cravada na cratera em crater_xy!)
    hero_mesh = _build_edun_ara_stone_mesh("HeroEdunAraMesh", scale=0.44, seed=11)
    hero_stone = bpy.data.objects.new("HeroEdunAraStone", hero_mesh)
    bpy.context.scene.collection.objects.link(hero_stone)
    hero_stone.location = Vector((crater_xy[0], crater_xy[1], 0.22))
    hero_stone.rotation_euler = Euler((math.radians(14), math.radians(-12), math.radians(24)), "XYZ")
    hero_stone.data.materials.append(molten_stone_mat)

    # 3A. FOGO VOLUMÉTRICO 3D REAL ENVOLVENDO A PEDRA ẸDUN ÀRÁ (3 plumas compactas e vivas!)
    fire_objs = []
    for fi, (ox, oy, oz, sx, sy, sz, rot_y) in enumerate((
        (0.00, 0.00, 0.48, 0.42, 0.36, 0.68, -10.0),
        (-0.10, 0.03, 0.40, 0.30, 0.28, 0.52, -16.0),
        (0.09, -0.03, 0.38, 0.28, 0.26, 0.48, -6.0),
    )):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(crater_xy[0] + ox, crater_xy[1] + oy, oz))
        fo = bpy.context.active_object
        fo.name = f"HeroEdunFireVol_{fi}"
        fo.scale = (sx, sy, sz)
        fo.rotation_euler = Euler((0.0, math.radians(rot_y), math.radians(fi * 42)), "XYZ")
        fo.data.materials.append(fire_vol_mat)
        fo.visible_shadow = False
        fire_objs.append(fo)

    # Luz física quente do fogo (invisível à câmera para nunca virar bola brilhante!)
    fire_ld = bpy.data.lights.new("HeroEdunFireLight", type="POINT")
    fire_ld.energy = 110.0
    fire_ld.color = (1.0, 0.30, 0.04)
    fire_ld.shadow_soft_size = 0.14
    fire_light = bpy.data.objects.new("HeroEdunFireLight", fire_ld)
    scene.collection.objects.link(fire_light)
    fire_light.location = Vector((crater_xy[0] - 0.04, crater_xy[1] - 0.12, 0.44))
    fire_light.visible_camera = False

    # Faíscas/brasas estritamente confinadas ao redor da pedra em fogo (radius_xy=0.78 -> NUNCA encostam na lente!)
    embers_obj = build_embers_and_sparks((crater_xy[0], crater_xy[1], 0.06), count=140, radius_xy=0.78, max_z=1.35, seed=99)

    # 4. CHUVA DE ẸDUN ÀRÁ EM CHAMAS CAINDO DO CÉU (visíveis principalmente no Plano 2, + 5 já cravadas fumegando!)
    falling_group = []
    rng_f = random.Random(303)
    for mi in range(20):
        # 20 pedras Ẹdun Àrá caindo em ângulo de tempestade (-16° X) com caudas de fogo volumétrico!
        mx = rng_f.uniform(-6.2, 6.2)
        my = rng_f.uniform(-3.5, 9.5)
        mz = rng_f.uniform(1.6, 8.8)
        sc = rng_f.uniform(0.18, 0.30)
        root = bpy.data.objects.new(f"FallingEdunRoot_{mi}", None)
        bpy.context.scene.collection.objects.link(root)
        root.location = Vector((mx, my, mz))
        root.rotation_euler = Euler((math.radians(8), math.radians(-18), math.radians(rng_f.uniform(0, 360))), "XYZ")

        sm = _build_edun_ara_stone_mesh(f"FallingEdunMesh_{mi}", scale=sc, seed=50 + mi)
        so = bpy.data.objects.new(f"FallingEdunStone_{mi}", sm)
        bpy.context.scene.collection.objects.link(so)
        so.parent = root
        so.data.materials.append(falling_stone_mat)

        # Cauda de fogo meteórica subindo atrás da pedra em queda!
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, sc * 3.8))
        tail = bpy.context.active_object
        tail.name = f"FallingEdunTail_{mi}"
        tail.scale = (sc * 1.5, sc * 1.5, sc * 7.2)
        tail.parent = root
        tail.data.materials.append(meteor_fire_mat)
        tail.visible_shadow = False
        falling_group.append((root, mx, my, mz, rng_f.uniform(4.5, 7.5)))

    # 5. A SOMBRA / SILHUETA MONUMENTAL DE ALÁÀFIN ṢÀNGÓ ATRÁS DA PEDRA EM FOGO (Plano 3!)
    # Carregado direto de alaafin_sango.blend (0,2 s, 100% compatível com Linux/GitHub Actions!)
    sango_arm, _ = load_alaafin_sango(location=(0.04, 1.85, 0.0), rot_z_deg=6.0, tag="Cena03Sango")
    # Pose de poder absoluto de Ṣàngó na tempestade: erguendo o Oṣé Ṣàngó ao céu enquanto os raios caem atrás!
    pose_bone_euler(sango_arm, "upperarm_r", rx_deg=-42, ry_deg=-38, rz_deg=12)
    pose_bone_euler(sango_arm, "lowerarm_r", rx_deg=-48, ry_deg=-8, rz_deg=10)
    pose_bone_euler(sango_arm, "upperarm_l", rx_deg=10, ry_deg=26, rz_deg=-6)
    pose_bone_euler(sango_arm, "lowerarm_l", rx_deg=-18, ry_deg=10, rz_deg=-8)
    pose_bone_euler(sango_arm, "head", rx_deg=-6, ry_deg=0, rz_deg=-4)
    bpy.context.view_layer.update()

    # 6. RELÂMPAGOS FORTES 3D FRACTAIS FINOS E REALISTAS + LUZES CALIBRADAS LOW-KEY
    bolt_p1 = build_lightning_bolt_3d(
        "LightningStrike_P1", top_pt=(-0.6, -2.1, 18.0), hit_pt=(crater_xy[0], crater_xy[1], 0.05),
        mat=bolt_mat, seed=17, core_r=0.068, n_branches=14
    )
    # No Plano 3: dois raios colossais FLANQUEANDO a silhueta de Ṣàngó à ESQUERDA e à DIREITA (sem cruzar na frente dele!)
    bolt_p3_left = build_lightning_bolt_3d(
        "LightningStorm_P3_L", top_pt=(-5.2, 13.5, 19.0), hit_pt=(-4.2, 11.5, 0.0),
        mat=bolt_mat, seed=42, core_r=0.044, n_branches=11
    )
    bolt_p3_right = build_lightning_bolt_3d(
        "LightningStorm_P3_R", top_pt=(5.0, 13.0, 19.0), hit_pt=(4.0, 11.0, 0.0),
        mat=bolt_mat, seed=73, core_r=0.046, n_branches=12
    )
    bolt_p3_center = build_lightning_bolt_3d(
        "LightningStorm_P3_C", top_pt=(-1.8, 22.0, 21.0), hit_pt=(-2.6, 19.5, 0.0),
        mat=bolt_mat, seed=108, core_r=0.036, n_branches=8
    )

    # Luz de clarão elétrico controlada ATRÁS de Ṣàngó (invisível no reflexo especular do chão -> ZERO quadrado branco!)
    rim_ld = bpy.data.lights.new("LightningBackRimLight", type="AREA")
    rim_ld.energy = 1150.0
    rim_ld.color = (0.58, 0.80, 1.0)
    rim_ld.shape = "RECTANGLE"
    rim_ld.size = 4.2
    rim_ld.size_y = 6.0
    rim_light = bpy.data.objects.new("LightningBackRimLight", rim_ld)
    scene.collection.objects.link(rim_light)
    rim_light.location = Vector((0.0, 7.2, 4.8))
    rim_light.rotation_euler = (Vector((0.0, 1.85, 1.25)) - rim_light.location).to_track_quat("-Z", "Y").to_euler()
    rim_light.visible_camera = False
    rim_light.visible_glossy = False

    # Luz de impacto do raio na cratera (Plano 1!) — calibrada para iluminar lama/ruínas preservando noite escura!
    strike_ld = bpy.data.lights.new("LightningStrikeFlash", type="POINT")
    strike_ld.energy = 680.0
    strike_ld.color = (0.66, 0.85, 1.0)
    strike_ld.shadow_soft_size = 0.55
    strike_light = bpy.data.objects.new("LightningStrikeFlash", strike_ld)
    scene.collection.objects.link(strike_light)
    strike_light.location = Vector((crater_xy[0], crater_xy[1], 1.6))

    # 7. CAMPO 3D DE CHUVA DE TEMPESTADE (2.400 filetes inclinados pelo vento!)
    rain_obj = build_storm_rain_field(rain_mat, n_drops=2400)

    return {
        "bg": bg_node,
        "hero_stone": hero_stone,
        "fire_objs": fire_objs,
        "fire_light": fire_light,
        "embers": embers_obj,
        "falling_group": falling_group,
        "sango_arm": sango_arm,
        "bolt_p1": bolt_p1,
        "bolts_p3": [bolt_p3_left, bolt_p3_right, bolt_p3_center],
        "rim_light": rim_light,
        "strike_light": strike_light,
        "rain_obj": rain_obj,
    }


def _set_hierarchy_hidden(obj, hidden):
    obj.hide_render = hidden
    obj.hide_viewport = hidden
    for ch in obj.children:
        _set_hierarchy_hidden(ch, hidden)


def update_cena03_for_frame(handles, fnum, t_sec):
    """Coreografa cada segundo da tempestade: Plano 1 (Raio na terra) -> Plano 2 (Chuva de Ẹdun Àrá) -> Plano 3 (Pedra em fogo + Sombra de Ṣàngó + Raios!)."""
    # Anima a chuva caindo continuamente
    handles["rain_obj"].location.z = -((t_sec * 4.5) % 1.4)
    handles["rain_obj"].location.x = -((t_sec * 1.1) % 0.4)

    if fnum <= 108:
        # PLANO 1: Tempestade + Relâmpago colossal atingindo a terra (pico nos frames 68..78)!
        flash = math.exp(-((fnum - 72) / 3.8) ** 2)
        _set_hierarchy_hidden(handles["sango_arm"], True)
        handles["hero_stone"].hide_render = (fnum < 72)
        for fo in handles["fire_objs"]:
            fo.hide_render = (fnum < 72)
        handles["embers"].hide_render = (fnum < 70)
        for root, *_ in handles["falling_group"]:
            _set_hierarchy_hidden(root, True)

        handles["bolt_p1"].hide_render = (flash < 0.25)
        for b in handles["bolts_p3"]:
            b.hide_render = True
        handles["strike_light"].data.energy = 720.0 * flash
        handles["rim_light"].data.energy = 180.0 + 480.0 * flash
        handles["fire_light"].data.energy = 75.0 if fnum >= 72 else 0.0
        handles["bg"].inputs["Strength"].default_value = 0.20 + 0.38 * flash

    elif fnum <= 204:
        # PLANO 2: Chuva de Ẹdun Àrá em chamas rasgando o céu escuro junto com a chuva forte!
        _set_hierarchy_hidden(handles["sango_arm"], True)
        handles["hero_stone"].hide_render = False
        for fo in handles["fire_objs"]:
            fo.hide_render = False
        handles["embers"].hide_render = False

        dt = t_sec - 4.5
        for root, mx, my, mz, spd in handles["falling_group"]:
            _set_hierarchy_hidden(root, False)
            cur_z = ((mz - dt * spd) % 8.5) + 0.65
            cur_x = mx - (mz - cur_z) * 0.28
            root.location = Vector((cur_x, my, cur_z))

        flash2 = 0.35 + 0.65 * math.exp(-((fnum - 162) / 6.0) ** 2)
        handles["bolt_p1"].hide_render = True
        handles["bolts_p3"][0].hide_render = False
        handles["bolts_p3"][1].hide_render = True
        handles["bolts_p3"][2].hide_render = False
        handles["strike_light"].data.energy = 140.0 * flash2
        handles["rim_light"].data.energy = 420.0 * flash2
        handles["fire_light"].data.energy = 135.0 + 25.0 * math.sin(t_sec * 18.0)
        handles["bg"].inputs["Strength"].default_value = 0.18 + 0.22 * flash2

    else:
        # PLANO 3 (CLÍMAX): Pedra Ẹdun Àrá em fogo intenso na frente + Sombra de Ṣàngó atrás + Raios fortes caindo!
        _set_hierarchy_hidden(handles["sango_arm"], False)
        handles["hero_stone"].hide_render = False
        for fo in handles["fire_objs"]:
            fo.hide_render = False
        handles["embers"].hide_render = False
        for root, *_ in handles["falling_group"]:
            _set_hierarchy_hidden(root, True)

        pulse = 0.70 + 0.25 * math.sin(t_sec * 9.0) + 0.65 * math.exp(-((fnum - 294) / 7.0) ** 2)
        handles["bolt_p1"].hide_render = True
        for b in handles["bolts_p3"]:
            b.hide_render = False
        handles["strike_light"].data.energy = 0.0
        handles["rim_light"].data.energy = 950.0 * min(1.35, pulse)
        handles["fire_light"].data.energy = 155.0 + 28.0 * math.sin(t_sec * 21.0)
        handles["bg"].inputs["Strength"].default_value = 0.20 + 0.26 * min(1.2, pulse)


def main():
    args = parse_args()
    cam_path = (PROJECT_ROOT / args.camera).resolve()
    cam_json = ensure_cena03_camera_json(cam_path)
    frames_by_num = {f["frame"]: f for f in cam_json["frames"]}

    out_dir = (PROJECT_ROOT / args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.frames and args.start_frame is None:
        target_frames = [int(x.strip()) for x in args.frames.split(",") if x.strip()]
    elif args.start_frame is not None and args.end_frame is not None:
        target_frames = list(range(args.start_frame, args.end_frame + 1))
    else:
        target_frames = [72, 162, 294]

    scene = reset_scene()
    configure_cycles(scene, quality=args.quality, samples=args.samples, exposure=-0.35)
    scene.cycles.volume_bounces = 0
    scene.cycles.volume_step_rate = 2.5
    scene.cycles.volume_max_steps = 48
    scene.cycles.use_auto_tile = True
    try:
        scene.cycles.hair_shape = "RIBBON"
    except Exception:
        pass
    scene.cycles.tile_size = 512
    if hasattr(scene.cycles, "texture_limit_render"):
        scene.cycles.texture_limit_render = "2048"
    scene.cycles.volume_bounces = 0
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.transparent_max_bounces = 8

    handles = build_cena03_world(scene)
    apply_estilo_md_compositor(scene, vignette_strength=0.19)

    cam_data = bpy.data.cameras.new("Cena03StormCam")
    cam_obj = bpy.data.objects.new("Cena03StormCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    cam_data.dof.use_dof = True

    for fnum in target_frames:
        fd = frames_by_num[fnum]
        update_cena03_for_frame(handles, fnum, float(fd["t"]))
        aim_camera(
            cam_obj,
            location=fd["pos_blender"],
            target=fd["target_blender"],
            focal_mm=fd["focal_mm"],
            sensor_width=36.0,
            roll_deg=fd.get("roll_deg", 0.0),
        )
        # DOF cinematográfico: f/4.8 mantém a pedra em fogo nítida no 1º plano E a silhueta de Ṣàngó + raios definidos atrás!
        if "shot_03" in fd["shot"]:
            cam_data.dof.focus_distance = 2.45
            cam_data.dof.aperture_fstop = 4.8
        else:
            cam_data.dof.focus_distance = max(5.0, (Vector(fd["target_blender"]) - Vector(fd["pos_blender"])).length)
            cam_data.dof.aperture_fstop = 4.0

        bpy.context.view_layer.update()
        out_file = out_dir / f"frame_{fnum:06d}.png"
        print(f"[Cena03:Tempestade] frame {fnum} ({fd['shot']}) -> {out_file}", flush=True)
        scene.render.filepath = str(out_file)
        bpy.ops.render.render(write_still=True)
        print(f"[Cena03:Tempestade] OK frame {fnum}", flush=True)


if __name__ == "__main__":
    main()

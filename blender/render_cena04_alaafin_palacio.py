"""
Cena 04 Oficial — Aláàfin Ṣàngó no Palácio Ààfin & A Tragédia do Incêndio (20 s = 480 frames @ 24 fps).
Narração (Parágrafos 4, 5 e 6 da Parte 1):
  - Plano 1 (0,0–7,5 s • frames 1–180): Ṣàngó de carne e osso (quarto Aláàfin) no pátio real
    do Ààfin cercado pela guarda Ẹṣọ́, pilares entalhados de Iroko e braseiros reais acesos.
  - Plano 2 (7,5–13,5 s • frames 181–324): A tragédia devastadora — o palácio de Ọ̀yọ́-Ilé
    em chamas noturnas, colunas de fogo volumétrico 3D, fumaça e chuva de brasas no vento!
  - Plano 3 (13,5–20,0 s • frames 325–480): Encerramento monumental ao crepúsculo — Ṣàngó no
    alto da escadaria imperial diante do horizonte épico de Ọ̀yọ́-Ilé (espaço superior aberto
    para o título de abertura).

Consulta o estilo.md antes de criar:
- Paleta Bipolar Quente Terracota/Fogo (~4.076 K / #F2CFA8 / #FF5A10) x Azul-Ardósia (#0F1B29 / #4B627A).
- Exposição Low/Mid-Key controlada, Key:Fill ~ 3.8:1, luz rasante ~22°, vinheta 19%, Glare FOG_GLOW.
- Cortes secos (93%) em f=181 e f=325, movimentos lentos de push-in (3–4%/s) e crane-up.

Uso:
  blender --factory-startup -b -P blender/render_cena04_alaafin_palacio.py -- \
    --out-dir output/cena04_palacio --quality final --samples 36 --frames 72,252,420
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

from assets_oyo import build_carved_opon_pillar, build_ruined_odi_wall
from cycles_utils import aim_camera, configure_cycles, find_node, reset_scene, set_input
from load_character_blend import load_alaafin_sango, load_soldado_eso, pose_bone_euler
from polyhaven_oyo import (
    PH_ROOT,
    _load_image,
    apply_estilo_md_compositor,
    load_ph_model_prototypes,
    make_multilayer_oyo_stone_mud_material,
    make_ph_pbr_material,
    make_weathered_wood_ph_material,
    polyhaven_ready,
    spawn_instance,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--camera", default="scenes/cena04_alaafin_palacio/camera.json")
    p.add_argument("--out-dir", default="output/cena04_palacio")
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
# 1. CÂMERA DETERMINÍSTICA (20 s = 480 FRAMES @ 24 FPS — ESTILO.MD!)
# =============================================================================
def ensure_cena04_camera_json(cam_path: Path):
    if cam_path.exists():
        return json.loads(cam_path.read_text(encoding="utf-8"))
    cam_path.parent.mkdir(parents=True, exist_ok=True)
    fps = 24
    total_frames = 480
    frames = []
    for f in range(1, total_frames + 1):
        t = (f - 1) / float(fps)
        if f <= 180:
            # PLANO 1: Plano médio-americano heroico de Aláàfin Ṣàngó no pátio real com a guarda Ẹṣọ́!
            shot = "shot_01_alaafin_sango_corte_real"
            u = (f - 1) / 179.0
            ease = u * u * (3.0 - 2.0 * u)
            # Push-in lento estilo.md (50 mm, altura baixa enaltecendo a estatura real!)
            pos = [-0.65 + 0.55 * ease, -4.35 + 0.85 * ease, 1.38 + 0.14 * ease]
            tgt = [0.02, 0.25, 1.62 + 0.04 * ease]
            focal = 50.0
            shake = 0.0
        elif f <= 324:
            # PLANO 2: A tragédia — o palácio Ààfin tomado por chamas, colunas de fogo e chuva de brasas!
            shot = "shot_02_incendio_palacio_aafin"
            u = (f - 181) / 143.0
            ease = u * u * (3.0 - 2.0 * u)
            pos = [1.8 - 1.2 * ease, -14.2 + 2.8 * ease, 1.65 + 0.35 * ease]
            tgt = [0.0, 2.5, 3.2 + 0.4 * ease]
            focal = 34.0
            shake = math.sin(f * 1.9) * 0.12
        else:
            # PLANO 3: Encerramento monumental — plano amplo do palácio & Ṣàngó ao crepúsculo (crane-up suave)
            shot = "shot_03_legado_imperio_oyo"
            u = (f - 325) / 155.0
            ease = u * u * (3.0 - 2.0 * u)
            pos = [-0.4 + 0.4 * ease, -11.5 - 2.4 * ease, 1.75 + 2.35 * ease]
            tgt = [0.0, 1.8, 2.45 + 1.25 * ease]
            focal = 38.0
            shake = 0.0

        frames.append({
            "frame": f,
            "t": round(t, 4),
            "shot": shot,
            "cut": f in (181, 325),
            "pos_blender": [round(x, 4) for x in pos],
            "target_blender": [round(x, 4) for x in tgt],
            "focal_mm": focal,
            "shake_deg": round(shake, 4),
        })
    data = {
        "scene": "cena04_alaafin_palacio",
        "fps": fps,
        "total_frames": total_frames,
        "duration_s": round(total_frames / float(fps), 3),
        "frames": frames,
    }
    cam_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return data


# =============================================================================
# 2. SHADERS VOLUMÉTRICOS DE FOGO REAL, BRASAS E PALÁCIO ÀÀFIN
# =============================================================================
def make_palace_fire_volume_material(name="PalaceFireVolume", intensity=22.0, smoke_density=1.4):
    """Fogo volumétrico 3D real com núcleo branco-amarelo, línguas laranja-vermelhas e fumaça escura no topo."""
    mat, nt, bsdf, out = _new_mat(name)
    nt.nodes.remove(bsdf)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    # Máscara cônica: base quente e larga, ponta afunilada subindo
    cx = nt.nodes.new("ShaderNodeMath"); cx.operation = "SUBTRACT"; cx.inputs[1].default_value = 0.5
    cy = nt.nodes.new("ShaderNodeMath"); cy.operation = "SUBTRACT"; cy.inputs[1].default_value = 0.5
    nt.links.new(sep.outputs["X"], cx.inputs[0])
    nt.links.new(sep.outputs["Y"], cy.inputs[0])
    sx = nt.nodes.new("ShaderNodeMath"); sx.operation = "MULTIPLY"
    sy = nt.nodes.new("ShaderNodeMath"); sy.operation = "MULTIPLY"
    nt.links.new(cx.outputs["Value"], sx.inputs[0]); nt.links.new(cx.outputs["Value"], sx.inputs[1])
    nt.links.new(cy.outputs["Value"], sy.inputs[0]); nt.links.new(cy.outputs["Value"], sy.inputs[1])
    r2 = nt.nodes.new("ShaderNodeMath"); r2.operation = "ADD"
    nt.links.new(sx.outputs["Value"], r2.inputs[0]); nt.links.new(sy.outputs["Value"], r2.inputs[1])
    rad = nt.nodes.new("ShaderNodeMath"); rad.operation = "SQRT"
    nt.links.new(r2.outputs["Value"], rad.inputs[0])

    # Turbulência orgânica alongada verticalmente
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (3.4, 3.4, 1.5)
    nt.links.new(tc.outputs["Generated"], mapping.inputs["Vector"])
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.0
    noise.inputs["Detail"].default_value = 2.2
    noise.inputs["Roughness"].default_value = 0.56
    nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

    # Raio efetivo da chama = 0.42 * (1 - 0.72 * Z)
    z_tap = nt.nodes.new("ShaderNodeMapRange")
    z_tap.inputs["From Min"].default_value = 0.0
    z_tap.inputs["From Max"].default_value = 1.0
    z_tap.inputs["To Min"].default_value = 0.45
    z_tap.inputs["To Max"].default_value = 0.08
    nt.links.new(sep.outputs["Z"], z_tap.inputs["Value"])

    # Máscara de chama = clamp((z_tap - rad) * 3.0 + (noise - 0.42) * 1.4)
    sub_r = nt.nodes.new("ShaderNodeMath"); sub_r.operation = "SUBTRACT"
    nt.links.new(z_tap.outputs["Result"], sub_r.inputs[0])
    nt.links.new(rad.outputs["Value"], sub_r.inputs[1])
    mul_r = nt.nodes.new("ShaderNodeMath"); mul_r.operation = "MULTIPLY"; mul_r.inputs[1].default_value = 2.8
    nt.links.new(sub_r.outputs["Value"], mul_r.inputs[0])

    sub_n = nt.nodes.new("ShaderNodeMath"); sub_n.operation = "SUBTRACT"; sub_n.inputs[1].default_value = 0.44
    nt.links.new(noise.outputs["Fac"], sub_n.inputs[0])
    mul_n = nt.nodes.new("ShaderNodeMath"); mul_n.operation = "MULTIPLY"; mul_n.inputs[1].default_value = 1.35
    nt.links.new(sub_n.outputs["Value"], mul_n.inputs[0])

    comb = nt.nodes.new("ShaderNodeMath"); comb.operation = "ADD"; comb.use_clamp = True
    nt.links.new(mul_r.outputs["Value"], comb.inputs[0])
    nt.links.new(mul_n.outputs["Value"], comb.inputs[1])

    # Z fade na base e topo para zero bordas cúbicas!
    z_fade = nt.nodes.new("ShaderNodeValToRGB")
    z_fade.color_ramp.elements[0].position = 0.0
    z_fade.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    e1 = z_fade.color_ramp.elements.new(0.10); e1.color = (1.0, 1.0, 1.0, 1.0)
    e2 = z_fade.color_ramp.elements.new(0.70); e2.color = (0.65, 0.65, 0.65, 1.0)
    z_fade.color_ramp.elements[-1].position = 1.0
    z_fade.color_ramp.elements[-1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(sep.outputs["Z"], z_fade.inputs["Fac"])

    flame_mask = nt.nodes.new("ShaderNodeMath"); flame_mask.operation = "MULTIPLY"
    nt.links.new(comb.outputs["Value"], flame_mask.inputs[0])
    nt.links.new(z_fade.outputs["Color"], flame_mask.inputs[1])

    # Cor de corpo negro do fogo (vermelho profundo -> laranja vivo -> amarelo incandescente)
    col_ramp = nt.nodes.new("ShaderNodeValToRGB")
    col_ramp.color_ramp.elements[0].position = 0.08
    col_ramp.color_ramp.elements[0].color = (0.18, 0.01, 0.00, 1.0)
    c1 = col_ramp.color_ramp.elements.new(0.32); c1.color = (0.92, 0.14, 0.01, 1.0)
    c2 = col_ramp.color_ramp.elements.new(0.62); c2.color = (1.00, 0.48, 0.05, 1.0)
    col_ramp.color_ramp.elements[-1].position = 0.88
    col_ramp.color_ramp.elements[-1].color = (1.00, 0.90, 0.55, 1.0)
    nt.links.new(flame_mask.outputs["Value"], col_ramp.inputs["Fac"])

    # Emissão de chama
    em_mul = nt.nodes.new("ShaderNodeMath"); em_mul.operation = "MULTIPLY"; em_mul.inputs[1].default_value = intensity
    nt.links.new(flame_mask.outputs["Value"], em_mul.inputs[0])

    # Densidade de fumaça escura subindo junto ao fogo
    sm_mul = nt.nodes.new("ShaderNodeMath"); sm_mul.operation = "MULTIPLY"; sm_mul.inputs[1].default_value = smoke_density
    nt.links.new(flame_mask.outputs["Value"], sm_mul.inputs[0])

    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.04, 0.03, 0.03, 1.0)  # Fumaça densa de madeira/palha!
    vol.inputs["Anisotropy"].default_value = 0.35
    nt.links.new(sm_mul.outputs["Value"], vol.inputs["Density"])
    nt.links.new(col_ramp.outputs["Color"], vol.inputs["Emission Color"])
    nt.links.new(em_mul.outputs["Value"], vol.inputs["Emission Strength"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat, mapping


def build_palace_embers(center, count=260, rx=9.0, ry=6.0, max_z=8.5, seed=404):
    """Nuvem 3D de brasas incandescentes sopradas pelo vento no incêndio do palácio."""
    rng = random.Random(seed)
    bm = bmesh.new()
    for _ in range(count):
        x = center[0] + rng.uniform(-rx, rx)
        y = center[1] + rng.uniform(-ry, ry)
        z = rng.uniform(0.35, max_z)
        r = rng.uniform(0.004, 0.010)
        ret = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r)
        bmesh.ops.translate(bm, vec=(x, y, z), verts=ret["verts"])
    m = bpy.data.meshes.new("PalaceEmbersMesh")
    bm.to_mesh(m)
    bm.free()
    obj = bpy.data.objects.new("PalaceEmbers", m)
    bpy.context.scene.collection.objects.link(obj)
    mat, _, bsdf, _ = _new_mat("PalaceEmberGlow")
    bsdf.inputs["Base Color"].default_value = (1.0, 0.28, 0.03, 1.0)
    set_input(bsdf, "Emission Color", (1.0, 0.26, 0.02, 1.0))
    set_input(bsdf, "Emission Strength", 18.0)
    obj.data.materials.append(mat)
    obj.visible_shadow = False
    return obj


def build_royal_brazier(name, loc, bronze_mat, fire_mat):
    """Braseiro cerimonial de ferro/bronze do pátio real do Ààfin com chama viva."""
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    root.location = Vector(loc)

    # Pedestal + tigela de ferro batido
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.14, depth=0.95, location=(0, 0, 0.47))
    stand = bpy.context.active_object
    stand.name = f"{name}_Stand"
    stand.parent = root
    stand.data.materials.append(bronze_mat)

    bpy.ops.mesh.primitive_cone_add(vertices=14, radius1=0.22, radius2=0.40, depth=0.28, location=(0, 0, 1.02))
    bowl = bpy.context.active_object
    bowl.name = f"{name}_Bowl"
    bowl.parent = root
    bowl.data.materials.append(bronze_mat)

    # Chama volumétrica compacta do braseiro
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 1.52))
    flame = bpy.context.active_object
    flame.name = f"{name}_Flame"
    flame.scale = (0.48, 0.48, 0.85)
    flame.parent = root
    flame.data.materials.append(fire_mat)
    flame.visible_shadow = False

    # Luz física quente do braseiro (invisível à câmera!)
    ld = bpy.data.lights.new(f"{name}_Light", type="POINT")
    ld.energy = 85.0
    ld.color = (1.0, 0.42, 0.12)
    ld.shadow_soft_size = 0.22
    lobj = bpy.data.objects.new(f"{name}_Light", ld)
    bpy.context.scene.collection.objects.link(lobj)
    lobj.parent = root
    lobj.location = Vector((0, 0, 1.48))
    lobj.visible_camera = False
    lobj.visible_glossy = False
    return root, lobj


# =============================================================================
# 3. CONSTRUÇÃO DO PALÁCIO REAL ÀÀFIN DE Ọ̀YỌ́-ILÉ + ṢÀNGÓ + GUARDA ẸṢỌ́
# =============================================================================
def build_cena04_world(scene):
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
            mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(245.0))
            nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
            env = nt.nodes.new("ShaderNodeTexEnvironment")
            env.image = _load_image(hpath, colorspace="Linear Rec.709")
            nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
            sky_src_sock = env.outputs["Color"]

    sky_mix = nt.nodes.new("ShaderNodeMix")
    sky_mix.data_type = "RGBA"
    sky_mix.inputs["Factor"].default_value = 0.18
    sky_mix.inputs["B"].default_value = (0.025, 0.042, 0.082, 1.0)  # Noite azul-ardósia #0F1B29!
    if sky_src_sock is not None:
        nt.links.new(sky_src_sock, sky_mix.inputs["A"])
    else:
        sky_mix.inputs["A"].default_value = (0.45, 0.34, 0.24, 1.0)
    nt.links.new(sky_mix.outputs["Result"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.58
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Caixa limitada de neblina atmosférica (5x mais rápido que VolumeScatter infinito no World!)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 8.0, 10.0))
    fog_box = bpy.context.active_object
    fog_box.name = "PalaceHazeDomain"
    fog_box.scale = (120.0, 120.0, 26.0)
    fmat, fnt, fbsdf, fout = _new_mat("PalaceHazeMat")
    fnt.nodes.remove(fbsdf)
    vol = fnt.nodes.new("ShaderNodeVolumeScatter")
    vol.inputs["Color"].default_value = (0.58, 0.46, 0.38, 1.0)
    vol.inputs["Density"].default_value = 0.0020
    vol.inputs["Anisotropy"].default_value = 0.65
    fnt.links.new(vol.outputs["Volume"], fout.inputs["Volume"])
    fog_box.data.materials.append(fmat)
    fog_box.visible_shadow = False

    # Sol baixo quente rasante (~4.076 K, elevação 21° — estilo.md!)
    sun_ld = bpy.data.lights.new("PalaceGoldenSun", type="SUN")
    sun_ld.energy = 3.8
    sun_ld.color = (1.0, 0.78, 0.54)
    sun_ld.angle = math.radians(2.0)
    sun_obj = bpy.data.objects.new("PalaceGoldenSun", sun_ld)
    scene.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = Euler((math.radians(69.0), 0.0, math.radians(134.0)), "XYZ")

    # Luz chave dourada rasante (~4.076 K, elevação 22°, azimute 48° — estilo.md!) iluminando Ṣàngó sob o beiral real!
    key_ld = bpy.data.lights.new("RoyalKeyWarm4076K", type="AREA")
    key_ld.energy = 320.0
    key_ld.color = (1.0, 0.78, 0.54)
    key_ld.shape = "RECTANGLE"
    key_ld.size = 2.6
    key_ld.size_y = 2.8
    key_obj = bpy.data.objects.new("RoyalKeyWarm4076K", key_ld)
    scene.collection.objects.link(key_obj)
    key_obj.location = Vector((3.2, -3.4, 2.8))
    key_obj.rotation_euler = (Vector((0.0, 0.65, 1.65)) - key_obj.location).to_track_quat("-Z", "Y").to_euler()
    key_obj.visible_camera = False
    key_obj.visible_glossy = False

    # Luz de recorte azul-ardósia (#4B627A) para volume cinematográfico de Ṣàngó!
    rim_ld = bpy.data.lights.new("RoyalRimCool", type="AREA")
    rim_ld.energy = 160.0
    rim_ld.color = (0.45, 0.66, 0.90)
    rim_ld.shape = "RECTANGLE"
    rim_ld.size = 3.0
    rim_ld.size_y = 3.5
    rim_obj = bpy.data.objects.new("RoyalRimCool", rim_ld)
    scene.collection.objects.link(rim_obj)
    rim_obj.location = Vector((-2.6, 3.2, 3.4))
    rim_obj.rotation_euler = (Vector((0.0, 0.25, 1.65)) - rim_obj.location).to_track_quat("-Z", "Y").to_euler()
    rim_obj.visible_camera = False
    rim_obj.visible_glossy = False

    # Materiais 2K fotogramétricos do Palácio Ààfin
    if polyhaven_ready():
        courtyard_mat = make_ph_pbr_material(
            "red_laterite_soil_stones", name="AafinCourtyardLaterite",
            uv_scale=(18.0, 18.0, 1.0), tint_rgb=(0.88, 0.56, 0.38),
            tint_fac=0.40, rough_add=0.05, normal_strength=1.0, disp_scale=0.02,
        )
        wall_mat = make_multilayer_oyo_stone_mud_material("AafinPalaceWall6Layer")
        wood_mat = make_weathered_wood_ph_material("AafinIrokoPillarPH2K")
        bronze_mat = make_ph_pbr_material(
            "rusty_metal_04", name="AafinIronBronze",
            uv_scale=(2.0, 2.0, 2.0), tint_rgb=(0.24, 0.16, 0.11),
            tint_fac=0.65, rough_add=-0.05, normal_strength=0.8, disp_scale=0.0,
        )
        thatch_mat = make_ph_pbr_material(
            "hessian_380", name="AafinThatchRoof",
            uv_scale=(10.0, 6.0, 1.0), tint_rgb=(0.36, 0.24, 0.12),
            tint_fac=0.68, rough_add=0.22, normal_strength=1.1, disp_scale=0.02,
        )
    else:
        courtyard_mat, _, b0, _ = _new_mat("CourtyardFallback")
        b0.inputs["Base Color"].default_value = (0.30, 0.14, 0.08, 1.0)
        wall_mat = wood_mat = bronze_mat = thatch_mat = courtyard_mat

    # 1. PÁTIO REAL + ESCADARIA EM DEGRAUS DE TERRA BATIDA / LATERITA!
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=60, y_subdivisions=60, size=110.0, location=(0, 0, 0))
    ground = bpy.context.active_object
    ground.name = "AafinCourtyardGround"
    ground.data.materials.append(courtyard_mat)

    # Plataforma real em 3 degraus onde Aláàfin Ṣàngó se ergue (topo z = 0.45 m!)
    for step_i, (sy, depth, width, h) in enumerate((
        (0.8, 4.6, 12.0, 0.15),
        (1.3, 3.8, 10.6, 0.30),
        (1.9, 3.0,  9.2, 0.45),
    )):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, sy, h * 0.5))
        st = bpy.context.active_object
        st.name = f"RoyalPlatformStep_{step_i}"
        st.scale = (width, depth, h)
        st.data.materials.append(wall_mat)

    # 2. COLUNATA DE PILARES ENTALHADOS DE IROKO (OPÓN) + BEIRAL DE PALHA REAL DO ÀÀFIN!
    pillar_xs = [-4.2, -2.2, 2.2, 4.2, -6.2, 6.2]
    for pi, px in enumerate(pillar_xs):
        build_carved_opon_pillar(
            name=f"AafinOponPillar_{pi}",
            height=4.4,
            mat=wood_mat,
            loc=(px, 3.0 if abs(px) < 5.0 else 4.2, 0.45 if abs(px) < 5.0 else 0.0),
        )

    # Viga frontal + grande telhado inclinado real (arquitetura Yorùbá do Ààfin Ọ̀yọ́!)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 3.4, 4.95))
    beam = bpy.context.active_object
    beam.name = "AafinFrontBeam"
    beam.scale = (14.8, 0.55, 0.42)
    beam.data.materials.append(wood_mat)

    # Telhado de duas águas acentuadas com UV métrico real + fiadas de palha + caibros de madeira Iroko!
    bm_r = bmesh.new()
    v0 = bm_r.verts.new((-8.2, 2.4, 4.85))
    v1 = bm_r.verts.new(( 8.2, 2.4, 4.85))
    v2 = bm_r.verts.new(( 8.2, 9.8, 4.85))
    v3 = bm_r.verts.new((-8.2, 9.8, 4.85))
    v4 = bm_r.verts.new((-6.8, 6.1, 8.60))
    v5 = bm_r.verts.new(( 6.8, 6.1, 8.60))
    bm_r.faces.new((v0, v1, v5, v4))
    bm_r.faces.new((v1, v2, v5))
    bm_r.faces.new((v2, v3, v4, v5))
    bm_r.faces.new((v3, v0, v4))
    bmesh.ops.recalc_face_normals(bm_r, faces=bm_r.faces)
    rmesh = bpy.data.meshes.new("AafinRoyalRoofMesh")
    bm_r.to_mesh(rmesh)
    bm_r.free()
    uv_r = rmesh.uv_layers.new(name="UVMap")
    for poly in rmesh.polygons:
        for li in poly.loop_indices:
            co = rmesh.vertices[rmesh.loops[li].vertex_index].co
            uv_r.data[li].uv = (co.x * 0.45, (co.y + co.z) * 0.45)
    roof = bpy.data.objects.new("AafinRoyalRoof", rmesh)
    scene.collection.objects.link(roof)
    roof.data.materials.append(thatch_mat)
    # Vigas/caibros de madeira ao longo da cumeeira e beiral do telhado
    for r_i, (ry_p, rz_p, rlen) in enumerate(((2.45, 4.86, 16.5), (6.10, 8.62, 13.7))):
        bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.14, depth=rlen, location=(0.0, ry_p, rz_p))
        rb = bpy.context.active_object
        rb.name = f"AafinRoofRidge_{r_i}"
        rb.rotation_euler = Euler((0.0, math.radians(90.0), 0.0), "XYZ")
        rb.data.materials.append(wood_mat)

    # Muralhas maciças do palácio atrás e nas laterais do pátio
    for wi, (wx, wy, sx, sz, rz) in enumerate((
        (  0.0,  6.8, 1.85, 1.55,   0.0),
        (-11.0,  4.5, 1.40, 1.40,  48.0),
        ( 11.0,  4.5, 1.40, 1.40, -48.0),
        (-14.5, -5.0, 1.30, 1.25,  82.0),
        ( 14.5, -5.0, 1.30, 1.25, -82.0),
    )):
        w = build_ruined_odi_wall(
            location=(wx, wy, -0.15), with_roots=False, seed=400 + wi * 13,
            mud_mat=wall_mat, root_mat=None, include_procedural_grass=False,
        )
        w.scale = Vector((sx, 1.25, sz))
        w.rotation_euler = Euler((0.0, 0.0, math.radians(rz)), "XYZ")

    # Vegetação africana e montanhas Òkè Ajaka ao longe
    if polyhaven_ready():
        cliffs = load_ph_model_prototypes("namaqualand_cliff_01", name_filter=lambda n: n.endswith("_LOD2"))
        trees = load_ph_model_prototypes("searsia_burchellii", name_filter=lambda n: n.endswith("_LOD2") and ("medium" in n or "small" in n), dry_savannah_tint=(0.74, 0.54, 0.40))
        if cliffs:
            for ci, (cx, cy, sc, rz) in enumerate(((-28, 45, 3.0, 15), (30, 48, 3.2, -18), (0, 56, 3.6, 5))):
                spawn_instance(f"PalaceCliff_{ci}", cliffs[0], (cx, cy, 0.0), (0, 0, rz), sc, sink_z=2.4)
        if trees:
            for ti, (tx, ty, sc, rz) in enumerate(((-12.5, 11.0, 1.9, 25), (13.0, 12.0, 2.0, -45), (-18.0, 2.0, 2.1, 80), (18.5, 1.5, 1.95, -100))):
                spawn_instance(f"PalaceTree_{ti}", trees[ti % len(trees)], (tx, ty, 0.0), (0, 0, rz), sc, sink_z=0.12)

    # 3. BRASEIROS CERIMONIAIS ACESOS NO PÁTIO REAL (enquadrando Ṣàngó no Plano 1 e iluminando a noite!)
    brazier_fire_mat, brazier_fire_map = make_palace_fire_volume_material("BrazierFireVol", intensity=22.0, smoke_density=0.45)
    brazier_lights = []
    for bi, bloc in enumerate(((-1.85, -0.55, 0.15), (1.85, -0.55, 0.15), (-4.8, -3.5, 0.0), (4.8, -3.5, 0.0))):
        _, bl = build_royal_brazier(f"RoyalBrazier_{bi}", bloc, bronze_mat, brazier_fire_mat)
        brazier_lights.append(bl)

    # 4. ALÁÀFIN ṢÀNGÓ DE CARNE E OSSO NO TOPO DA ESCADARIA REAL + 4 GUARDAS ẸṢỌ́!
    # Ambos já trazem poses naturais gravadas no .blend; aplicamos ajustes precisos em espaço Armature!
    sango_arm, _ = load_alaafin_sango(location=(0.0, 0.65, 0.45), rot_z_deg=4.0, tag="AafinSango")
    # Braço esquerdo relaxado ao lado do corpo (+ry abaixa braço esquerdo!), braço direito firme empunhando o Oṣé!
    pose_bone_euler(sango_arm, "upperarm_r", rx_deg=-16, ry_deg=-46, rz_deg=10)
    pose_bone_euler(sango_arm, "lowerarm_r", rx_deg=-38, ry_deg=-6, rz_deg=8)
    pose_bone_euler(sango_arm, "upperarm_l", rx_deg=8,   ry_deg=40,  rz_deg=-14)
    pose_bone_euler(sango_arm, "lowerarm_l", rx_deg=-6,  ry_deg=4,   rz_deg=-8)
    # Fecha os dedos da mão direita ao redor do cabo do Oṣé Ṣàngó!
    for finger in ("index", "middle", "ring", "pinky"):
        for seg in ("01", "02", "03"):
            pose_bone_euler(sango_arm, f"{finger}_{seg}_r", rx_deg=55, ry_deg=0, rz_deg=0)
    pose_bone_euler(sango_arm, "thumb_02_r", rx_deg=25, ry_deg=20, rz_deg=15)

    guard_arms = []
    for gi, (gx, gy, gz, rz_d, dist_f) in enumerate((
        (-2.15, 2.25, 0.45, -14.0, False),
        ( 2.15, 2.25, 0.45,  26.0, False),
        (-3.90, 1.40, 0.30, -24.0, True),
        ( 3.90, 1.40, 0.30,  24.0, True),
    )):
        ga, _ = load_soldado_eso(
            location=(gx, gy, gz),
            rot_z_deg=rz_d,
            tag=f"PalaceGuard_{gi}",
            hide_fur_for_distant=dist_f,
            variant=gi % 2,
        )
        # Mantém a postura marcial firme já calibrada no soldado_eso_oyo.blend (braços abaixados, lança vertical!)
        guard_arms.append(ga)

    # 5. COLUNAS DE FOGO DO INCÊNDIO DO PALÁCIO (ANCORADAS NO CHÃO/TELHADO, COR LARANJA-RUBRO LOW-KEY!)
    inferno_fire_mat, inferno_fire_map = make_palace_fire_volume_material("InfernoFireVol", intensity=9.5, smoke_density=1.45)
    inferno_objs = []
    fire_specs = [
        # (x, y, z_center, sx, sy, sz, rot_y) — base sempre fincada no chão ou sobre o telhado (ZERO fogo flutuando!)
        ( 0.0, 5.4, 3.2, 4.6, 3.2, 6.8, -6.0),
        (-4.5, 4.2, 2.8, 3.4, 2.8, 6.0, -10.0),
        ( 4.6, 4.2, 2.8, 3.6, 2.8, 6.0, -4.0),
        (-2.0, 5.8, 8.4, 3.2, 2.4, 4.2, -8.0),   # chamas rasgando a cumeeira do telhado!
        ( 2.4, 5.8, 8.2, 3.0, 2.4, 4.0, -5.0),
        (-7.8, 5.2, 2.6, 3.4, 2.8, 5.6, -12.0),
        ( 7.8, 5.2, 2.6, 3.4, 2.8, 5.6, -3.0),
    ]
    for fi, (fx, fy, fz, sx, sy, sz, ry) in enumerate(fire_specs):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(fx, fy, fz))
        fo = bpy.context.active_object
        fo.name = f"PalaceInfernoVol_{fi}"
        fo.scale = (sx, sy, sz)
        fo.rotation_euler = Euler((0.0, math.radians(ry), math.radians(fi * 35)), "XYZ")
        fo.data.materials.append(inferno_fire_mat)
        fo.visible_shadow = False
        inferno_objs.append(fo)

    # Luz física gigante do incêndio iluminando colunas e chão de laterita (invisível à câmera!)
    inf_ld = bpy.data.lights.new("PalaceInfernoLight", type="POINT")
    inf_ld.energy = 4200.0
    inf_ld.color = (1.0, 0.28, 0.04)
    inf_ld.shadow_soft_size = 1.4
    inf_light = bpy.data.objects.new("PalaceInfernoLight", inf_ld)
    scene.collection.objects.link(inf_light)
    inf_light.location = Vector((0.0, 2.2, 4.5))
    inf_light.visible_camera = False
    inf_light.visible_glossy = False

    # Segunda luz lateral quente de incêndio
    inf2_ld = bpy.data.lights.new("PalaceInfernoLight2", type="POINT")
    inf2_ld.energy = 2400.0
    inf2_ld.color = (1.0, 0.34, 0.06)
    inf2_ld.shadow_soft_size = 1.2
    inf2_light = bpy.data.objects.new("PalaceInfernoLight2", inf2_ld)
    scene.collection.objects.link(inf2_light)
    inf2_light.location = Vector((-4.5, 1.5, 3.6))
    inf2_light.visible_camera = False
    inf2_light.visible_glossy = False

    embers_obj = build_palace_embers((0.0, 2.0, 0.0), count=280, rx=9.5, ry=6.0, max_z=9.0, seed=404)

    return {
        "sango_arm": sango_arm,
        "guard_arms": guard_arms,
        "sky_mix": sky_mix,
        "bg": bg,
        "vol": vol,
        "sun": sun_obj,
        "key": key_obj,
        "rim": rim_obj,
        "brazier_lights": brazier_lights,
        "brazier_fire_map": brazier_fire_map,
        "inferno_objs": inferno_objs,
        "inferno_fire_map": inferno_fire_map,
        "inf_light": inf_light,
        "inf2_light": inf2_light,
        "embers": embers_obj,
    }


def _set_hierarchy_hidden(obj, hidden):
    obj.hide_render = hidden
    obj.hide_viewport = hidden
    for ch in obj.children:
        _set_hierarchy_hidden(ch, hidden)


def update_cena04_for_frame(handles, fnum, t_sec):
    # Anima turbulência subindo nas chamas e brasas voando
    handles["brazier_fire_map"].inputs["Location"].default_value = (0.0, 0.0, -t_sec * 1.8)
    handles["inferno_fire_map"].inputs["Location"].default_value = (t_sec * 0.25, 0.0, -t_sec * 2.2)
    handles["embers"].location.z = (t_sec * 0.85) % 2.2
    handles["embers"].location.x = math.sin(t_sec * 0.9) * 0.45

    flicker = 0.88 + 0.16 * math.sin(t_sec * 11.3) + 0.08 * math.cos(t_sec * 19.1)

    if fnum <= 180:
        # PLANO 1: Aláàfin Ṣàngó de carne e osso na glória do pátio real (sem incêndio!)
        _set_hierarchy_hidden(handles["sango_arm"], False)
        for ga in handles["guard_arms"]:
            _set_hierarchy_hidden(ga, False)
        for fo in handles["inferno_objs"]:
            fo.hide_render = True
        handles["embers"].hide_render = True

        handles["sky_mix"].inputs["Factor"].default_value = 0.16
        handles["bg"].inputs["Strength"].default_value = 0.56
        handles["sun"].data.energy = 3.9
        handles["key"].data.energy = 340.0
        handles["rim"].data.energy = 165.0
        handles["inf_light"].data.energy = 0.0
        handles["inf2_light"].data.energy = 0.0
        handles["vol"].inputs["Color"].default_value = (0.72, 0.56, 0.44, 1.0)
        handles["vol"].inputs["Density"].default_value = 0.0018
        for bl in handles["brazier_lights"]:
            bl.data.energy = 125.0 * flicker

        # Movimento orgânico de vida de Aláàfin Ṣàngó (respiração, giro firme do olhar, erguer sutil do Oṣé!)
        u = (fnum - 1) / 179.0
        breathe = math.sin(t_sec * 1.9)
        pose_bone_euler(handles["sango_arm"], "spine_02", rx_deg=1.5 * breathe, ry_deg=0.0, rz_deg=-4.0 + 7.5 * u)
        pose_bone_euler(handles["sango_arm"], "head", rx_deg=-4.0 + 2.5 * math.sin(t_sec * 0.7), ry_deg=0.0, rz_deg=-8.0 + 12.0 * u)
        pose_bone_euler(handles["sango_arm"], "upperarm_r", rx_deg=-16.0 - 12.0 * u, ry_deg=-46.0 + 6.0 * u, rz_deg=10.0)
        pose_bone_euler(handles["sango_arm"], "lowerarm_r", rx_deg=-38.0 - 4.0 * u, ry_deg=-6.0, rz_deg=8.0)

    elif fnum <= 324:
        # PLANO 2: A tragédia devastadora — o palácio Ààfin tomado por chamas na noite escura!
        _set_hierarchy_hidden(handles["sango_arm"], True)
        for ga in handles["guard_arms"]:
            _set_hierarchy_hidden(ga, True)
        for fo in handles["inferno_objs"]:
            fo.hide_render = False
        handles["embers"].hide_render = False

        handles["sky_mix"].inputs["Factor"].default_value = 0.88
        handles["bg"].inputs["Strength"].default_value = 0.16
        handles["sun"].data.energy = 0.15
        handles["key"].data.energy = 0.0
        handles["rim"].data.energy = 45.0
        handles["inf_light"].data.energy = 1550.0 * flicker
        handles["inf2_light"].data.energy = 880.0 * (1.05 - 0.15 * math.sin(t_sec * 14.0))
        handles["vol"].inputs["Color"].default_value = (0.48, 0.24, 0.14, 1.0)
        handles["vol"].inputs["Density"].default_value = 0.0028
        for bl in handles["brazier_lights"]:
            bl.data.energy = 110.0 * flicker

    else:
        # PLANO 3: Encerramento épico — Ṣàngó no alto da escadaria diante das brasas ao crepúsculo!
        _set_hierarchy_hidden(handles["sango_arm"], False)
        for ga in handles["guard_arms"]:
            _set_hierarchy_hidden(ga, False)
        # Mantém apenas 2 focos laterais traseiros de fogo/fumaça atrás do telhado (deixa Ṣàngó e o céu do título limpos!)
        for idx, fo in enumerate(handles["inferno_objs"]):
            fo.hide_render = idx not in (5, 6)
        handles["embers"].hide_render = False

        handles["sky_mix"].inputs["Factor"].default_value = 0.52
        handles["bg"].inputs["Strength"].default_value = 0.34
        handles["sun"].data.energy = 1.65
        handles["key"].data.energy = 220.0
        handles["rim"].data.energy = 175.0
        handles["inf_light"].data.energy = 520.0 * flicker
        handles["inf2_light"].data.energy = 340.0 * flicker
        handles["vol"].inputs["Color"].default_value = (0.46, 0.38, 0.42, 1.0)
        handles["vol"].inputs["Density"].default_value = 0.0022
        for bl in handles["brazier_lights"]:
            bl.data.energy = 105.0 * flicker

        # Pose monumental erguendo o Oṣé Ṣàngó para o título final!
        pose_bone_euler(handles["sango_arm"], "spine_02", rx_deg=-2.0, ry_deg=0.0, rz_deg=0.0)
        pose_bone_euler(handles["sango_arm"], "head", rx_deg=-6.0, ry_deg=0.0, rz_deg=0.0)
        pose_bone_euler(handles["sango_arm"], "upperarm_r", rx_deg=-40.0, ry_deg=-34.0, rz_deg=12.0)
        pose_bone_euler(handles["sango_arm"], "lowerarm_r", rx_deg=-46.0, ry_deg=-8.0, rz_deg=10.0)


def main():
    args = parse_args()
    cam_path = (PROJECT_ROOT / args.camera).resolve()
    cam_data = ensure_cena04_camera_json(cam_path)

    scene = reset_scene()
    configure_cycles(scene, quality=args.quality, samples=args.samples, exposure=-0.18)
    scene.cycles.volume_bounces = 0
    scene.cycles.volume_step_rate = 4.5
    scene.cycles.volume_max_steps = 20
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

    handles = build_cena04_world(scene)
    apply_estilo_md_compositor(scene)

    cam_d = bpy.data.cameras.new("Cena04Cam")
    cam_d.sensor_width = 36.0
    cam_d.clip_start = 0.1
    cam_d.clip_end = 400.0
    cam_d.dof.use_dof = True
    cam_d.dof.aperture_fstop = 4.2
    cam_obj = bpy.data.objects.new("Cena04Cam", cam_d)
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
    print(f"[Cena 04 Palácio Ààfin & Incêndio] Renderizando {len(selected)} frame(s) ({args.quality}, {scene.cycles.samples} smp)...", flush=True)

    for fr in selected:
        fnum = fr["frame"]
        t_sec = fr["t"]
        scene.frame_set(fnum)
        update_cena04_for_frame(handles, fnum, t_sec)
        bpy.context.view_layer.update()

        cam_d.lens = float(fr["focal_mm"])
        pos = Vector(fr["pos_blender"])
        tgt = Vector(fr["target_blender"])
        cam_d.dof.focus_distance = max(2.2, (tgt - pos).length)
        aim_camera(cam_obj, pos, tgt)
        cam_obj.rotation_euler.y += math.radians(fr.get("shake_deg", 0.0))

        out_path = out_dir / f"frame_{fnum:06d}.png"
        scene.render.filepath = str(out_path)
        bpy.ops.render.render(write_still=True)
        print(f"  [OK] Frame {fnum:04d} ({fr['shot']}) -> {out_path.name}", flush=True)


if __name__ == "__main__":
    main()

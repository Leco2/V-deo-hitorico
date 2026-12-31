"""
Cena 12 Oficial (V3 — MANTAFLOW OPENVDB BLACKBODY + BATALHA REAL!) — BLOCO 03 (29 s = 696 frames @ 24 fps).
1. FOGO FÍSICO REAL MANTAFLOW / OPENVDB BLACKBODY (ZERO cones estáticos, ZERO sobreposição 2D!):
   - Pilha física de toras carbonizadas + leito de brasas incandescentes + volumes físicos OpenVDB
     simulados no Mantaflow (`density`, `flame`, `temperature`) com radiação Blackbody real iluminando
     chão, escudos, fumaça e muralhas!
2. CHUVA DE FLECHAS E LANÇAS EM COMBATE REAL:
   - 128 flechas e lanças arremessadas voando em arcos balísticos pelo céu noturno (incluindo setas
     incendiárias rasgando a escuridão!) + 180 flechas/lanças cravadas na terra vermelha + escudos tombados!
3. GUERREIROS AGACHADOS E EM COMBATE REAL (SEMPRE DE COSTAS E LONGE!):
   - Guerreiros agachados de joelhos flexionados erguendo o escudo sobre a cabeça contra a chuva
     de flechas + soldados inclinados avançando/recuando com lanças + defensores de Ọ̀yọ́ distantes
     em silhueta contra as muralhas em chamas!
4. Plano 2 (10–21 s): Key-Art 2.5D ENVELHECIDO de Aláàfin Ṣàngó no Fogo e Fumaça (`portrait_sango_fogo_batalha.jpg`).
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

from assets_bloco03 import build_kingdom_war_banner
from assets_oyo import build_ruined_odi_wall
from cycles_utils import aim_camera, configure_cycles, find_node, reset_scene, set_input
from load_character_blend import load_soldado_eso, pose_bone_euler
from mantaflow_fire_utils import (
    find_vdb_sequence,
    make_mantaflow_blackbody_material,
    spawn_vdb_fire_instance,
    update_vdb_fire_frame,
)
from polyhaven_oyo import (
    PH_ROOT,
    _load_image,
    apply_estilo_md_compositor,
    make_multilayer_oyo_stone_mud_material,
    make_ph_pbr_material,
    make_scratched_metal_ph_material,
    make_weathered_wood_ph_material,
    polyhaven_ready,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--camera", default="scenes/cena12_cerco_fogo/camera.json")
    p.add_argument("--out-dir", default="output/cena12_cerco")
    p.add_argument("--quality", choices=["still-low", "video-low", "final", "final-1080p"], default="final")
    p.add_argument("--samples", type=int, default=22)
    p.add_argument("--frames", default=None)
    p.add_argument("--start-frame", type=int, default=None)
    p.add_argument("--end-frame", type=int, default=None)
    return p.parse_args(argv)


def ensure_cena12_camera_json(cam_path: Path):
    if cam_path.exists():
        data = json.loads(cam_path.read_text(encoding="utf-8"))
        if data.get("version") == "v3_crane_arc_battle":
            return data
    cam_path.parent.mkdir(parents=True, exist_ok=True)
    fps = 24
    total_frames = 696  # 29,0 s
    frames = []
    for f in range(1, total_frames + 1):
        t = (f - 1) / float(fps)
        if f <= 240:
            # PLANO 1 (0–10 s): Grua/travelling imersivo descendo em arco atrás dos guerreiros agachados sob chuva de flechas!
            shot = "shot_01_cerco_owu_grua_chuva_flechas"
            u = (f - 1) / 239.0
            ease = u * u * (3.0 - 2.0 * u)
            pos = [-4.2 + 7.4 * ease, -14.2 + 4.4 * ease, 3.6 - 1.85 * ease]
            tgt = [-0.8 + 1.6 * ease, 12.5, 2.45 - 0.35 * ease]
            focal = 34.0
        elif f <= 504:
            # PLANO 2 (10–21 s): Key-Art 2.5D envelhecido de Aláàfin Ṣàngó no Fogo e Fumaça
            shot = "shot_02_sango_fogo_fumaca_25d"
            u = (f - 241) / 263.0
            ease = u * u * (3.0 - 2.0 * u)
            pos = [-0.03 + 0.06 * ease, -104.25 + 0.62 * ease, 2.00 + 0.02 * ease]
            tgt = [0.0, -100.0, 2.00]
            focal = 52.0
        else:
            # PLANO 3 (21–29 s): Travelling baixo em arco contornando o estandarte tombando e guerreiros em fuga!
            shot = "shot_03_fuga_batalha_arco_owu"
            u = (f - 505) / 191.0
            ease = u * u * (3.0 - 2.0 * u)
            ang = math.radians(-18.0 + 36.0 * ease)
            rad = 13.8 - 2.6 * ease
            px = 34.2 + math.sin(ang) * rad
            py = 4.2 - math.cos(ang) * rad
            pz = 1.38 + 0.95 * ease
            pos = [px, py, pz]
            tgt = [34.2, 6.2, 1.55]
            focal = 34.0

        frames.append({
            "frame": f, "t": round(t, 4), "shot": shot,
            "cut": f in (241, 505),
            "pos_blender": [round(x, 4) for x in pos],
            "target_blender": [round(x, 4) for x in tgt],
            "focal_mm": focal,
        })
    data = {"scene": "cena12_cerco_fogo", "version": "v3_crane_arc_battle", "fps": fps, "total_frames": total_frames, "duration_s": 29.0, "frames": frames}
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
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 1.02
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ti = nt.nodes.new("ShaderNodeTexImage"); ti.image = _load_image(img_path, "sRGB"); ti.extension = "EXTEND"
    nt.links.new(tc.outputs["UV"], ti.inputs["Vector"])
    nt.links.new(ti.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    card.data.materials.append(mat)
    card.visible_shadow = False
    return card


# =============================================================================
# 1. FOGO FÍSICO REAL MANTAFLOW OPENVDB BLACKBODY + TORAS CARBONIZADAS + ESCUDOS TOMBADOS!
# =============================================================================
def _make_realistic_ember_coal_mat(name="CharredEmberCoalBed"):
    """Leito orgânico de carvão preto fosco com frestas irregulares de brasa vermelho-rubro (ZERO disco branco!)."""
    mat = bpy.data.materials.new(name)
    if hasattr(mat, "use_nodes"):
        mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.018, 0.014, 0.012, 1.0)
    set_input(bsdf, "Roughness", 0.96)
    set_input(bsdf, "Specular IOR Level", 0.04)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 9.5
    ns.inputs["Detail"].default_value = 6.0
    ns.inputs["Roughness"].default_value = 0.72
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])

    # Apenas ~22% das frestas brilham em brasa rubro-laranja escura; ~78% é carvão/cinza preta fosca!
    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.56
    cr.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    e1 = cr.color_ramp.elements.new(0.74)
    e1.color = (0.85, 0.10, 0.008, 1.0)
    cr.color_ramp.elements[-1].position = 0.92
    cr.color_ramp.elements[-1].color = (1.0, 0.32, 0.025, 1.0)
    nt.links.new(ns.outputs["Fac"], cr.inputs["Fac"])

    nt.links.new(cr.outputs["Color"], bsdf.inputs["Emission Color"])
    set_input(bsdf, "Emission Strength", 2.8)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_realistic_bonfire(scene, name, loc, vdb_files, vdb_mat, char_wood_mat, coal_mat, scale=1.0, rot_z_deg=0.0, frame_offset=0, seed=1):
    """Fogueira / barricada incendiada real: monte irregular de carvão/brasas + toras carbonizadas + Mantaflow OpenVDB Blackbody!"""
    rng = random.Random(seed)
    root = bpy.data.objects.new(name, None)
    scene.collection.objects.link(root)
    root.location = Vector(loc)

    # Monte irregular de carvão e pedaços de madeira carbonizada (ZERO disco liso brilhante!)
    bm_c = bmesh.new()
    bmesh.ops.create_icosphere(bm_c, subdivisions=3, radius=0.58 * scale)
    for v in bm_c.verts:
        v.co.z = max(-0.02, v.co.z * 0.22 + 0.04 * scale)
        v.co.x *= 1.10 + 0.24 * math.sin(v.co.y * 7.0 + seed)
        v.co.y *= 0.95 + 0.24 * math.cos(v.co.x * 7.0 + seed)
        v.co.z += rng.uniform(-0.025, 0.045) * scale
    m_c = bpy.data.meshes.new(f"{name}_CoalMesh")
    bm_c.to_mesh(m_c)
    bm_c.free()
    coals = bpy.data.objects.new(f"{name}_Coals", m_c)
    scene.collection.objects.link(coals)
    coals.parent = root
    coals.data.materials.append(coal_mat)

    # 9 toras de madeira queimada cruzadas irregularmente
    for li in range(9):
        ang = (li / 9.0) * math.pi * 2.0 + rng.uniform(-0.35, 0.35)
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=9, radius=rng.uniform(0.055, 0.095) * scale, depth=rng.uniform(1.05, 1.65) * scale,
            location=(math.cos(ang) * 0.24 * scale, math.sin(ang) * 0.24 * scale, rng.uniform(0.10, 0.28) * scale),
        )
        log = bpy.context.active_object
        log.rotation_euler = Euler((math.radians(rng.uniform(62, 85)), math.radians(rng.uniform(-16, 16)), ang), "XYZ")
        log.parent = root
        log.data.materials.append(char_wood_mat)

    # Simulação física real Mantaflow OpenVDB (`density_noise`, `flame_noise`) — ZERO cone estático!
    vdb_handle = spawn_vdb_fire_instance(
        scene,
        name=f"{name}_MantaflowVDB",
        location=(loc[0], loc[1], loc[2] - 0.14 * scale),
        vdb_files=vdb_files,
        mat=vdb_mat,
        scale=1.08 * scale,
        rot_z_deg=rot_z_deg,
        frame_offset=frame_offset,
    )

    pl = bpy.data.lights.new(f"{name}_Light", type="POINT")
    pl.energy = 600.0 * scale
    pl.color = (1.0, 0.34, 0.05)
    pl.shadow_soft_size = 0.55 * scale
    po = bpy.data.objects.new(f"{name}_Light", pl)
    scene.collection.objects.link(po)
    po.location = Vector((loc[0], loc[1], loc[2] + 1.20 * scale))
    return root, po, vdb_handle


def _build_fallen_battle_debris(scene, x_center, shield_mat, wood_mat, count=10, seed=1288):
    """Espalha escudos redondos de couro/madeira tombados e lanças partidas na terra vermelha!"""
    rng = random.Random(seed)
    for i in range(count):
        sx = x_center + rng.uniform(-7.5, 7.5)
        sy = rng.uniform(-4.5, 11.5)
        bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=rng.uniform(0.36, 0.44), depth=0.04, location=(sx, sy, 0.04))
        sh = bpy.context.active_object
        sh.name = f"FallenShield_{seed}_{i}"
        sh.rotation_euler = Euler((math.radians(rng.uniform(-16, 16)), math.radians(rng.uniform(-16, 16)), rng.uniform(0, 6.28)), "XYZ")
        sh.data.materials.append(shield_mat)
        # Metade dos escudos tombados tem uma flecha cravada nele!
        if i % 2 == 0:
            bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.008, depth=0.82, location=(sx + 0.05, sy - 0.04, 0.36))
            ar = bpy.context.active_object
            ar.rotation_euler = Euler((math.radians(rng.uniform(-48, -28)), math.radians(rng.uniform(-14, 14)), rng.uniform(0, 6.28)), "XYZ")
            ar.data.materials.append(wood_mat)


# =============================================================================
# 2. POSES DE COMBATE (GUERREIROS AGACHADOS SOB ESCUDO + AVANÇO/FUGA — DE COSTAS!)
# =============================================================================
def _pose_crouching_shield_guard(arm_obj, shield_high=True):
    """Agacha o guerreiro (joelhos flexionados ~75°, tronco baixo, escudo erguido contra chuva de flechas!)."""
    arm_obj.location.z -= 0.42  # baixa a pelve para os pés continuarem firmes no chão!
    pose_bone_euler(arm_obj, "thigh_l", rx_deg=-68, ry_deg=-8, rz_deg=0)
    pose_bone_euler(arm_obj, "calf_l",  rx_deg=74,  ry_deg=0,  rz_deg=0)
    pose_bone_euler(arm_obj, "thigh_r", rx_deg=-52, ry_deg=8,  rz_deg=0)
    pose_bone_euler(arm_obj, "calf_r",  rx_deg=66,  ry_deg=0,  rz_deg=0)
    pose_bone_euler(arm_obj, "spine_01", rx_deg=24, ry_deg=0,  rz_deg=0)
    pose_bone_euler(arm_obj, "spine_02", rx_deg=18, ry_deg=0,  rz_deg=0)
    if shield_high:
        # Braço esquerdo ergue o escudo acima do ombro/cabeça protegendo da chuva de flechas!
        pose_bone_euler(arm_obj, "upperarm_l", rx_deg=-72, ry_deg=-24, rz_deg=-18)
        pose_bone_euler(arm_obj, "lowerarm_l", rx_deg=-54, ry_deg=14,  rz_deg=-22)
    # Braço direito segura a lança inclinada pronta para estocar!
    pose_bone_euler(arm_obj, "upperarm_r", rx_deg=-35, ry_deg=-18, rz_deg=10)
    pose_bone_euler(arm_obj, "lowerarm_r", rx_deg=-42, ry_deg=-6,  rz_deg=8)


def _pose_braced_spearman(arm_obj):
    """Guerreiro em base baixa flexionada com lança apontada para as muralhas!"""
    arm_obj.location.z -= 0.16
    pose_bone_euler(arm_obj, "thigh_l", rx_deg=-26, ry_deg=-5, rz_deg=0)
    pose_bone_euler(arm_obj, "calf_l",  rx_deg=28,  ry_deg=0,  rz_deg=0)
    pose_bone_euler(arm_obj, "thigh_r", rx_deg=18,  ry_deg=5,  rz_deg=0)
    pose_bone_euler(arm_obj, "spine_01", rx_deg=14, ry_deg=0,  rz_deg=0)
    pose_bone_euler(arm_obj, "upperarm_l", rx_deg=-42, ry_deg=12, rz_deg=-14)
    pose_bone_euler(arm_obj, "upperarm_r", rx_deg=-48, ry_deg=-22, rz_deg=12)


# =============================================================================
# 3. CHUVA REAL DE FLECHAS E LANÇAS (VOANDO EM ARCO + CRAVADAS NA TERRA!)
# =============================================================================
def _create_projectile_mesh(name, length=1.05, is_spear=False, has_flame_tip=False):
    bm = bmesh.new()
    rad = 0.015 if is_spear else 0.008
    # Haste ao longo do eixo +Y (ponta em +Y = length/2)
    ret_s = bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=rad, radius2=rad * 0.85, depth=length)
    bmesh.ops.rotate(bm, verts=ret_s["verts"], cent=(0, 0, 0), matrix=Euler((math.radians(90.0), 0, 0), "XYZ").to_matrix())
    # Ponta de ferro
    tip_len = 0.24 if is_spear else 0.09
    ret_t = bmesh.ops.create_cone(bm, cap_ends=True, segments=4, radius1=rad * 2.4, radius2=0.001, depth=tip_len)
    bmesh.ops.rotate(bm, verts=ret_t["verts"], cent=(0, 0, 0), matrix=Euler((math.radians(-90.0), 0, 0), "XYZ").to_matrix())
    bmesh.ops.translate(bm, vec=(0.0, length * 0.5 + tip_len * 0.45, 0.0), verts=ret_t["verts"])
    # Penas na cauda para flechas
    if not is_spear:
        for ang_f in (0.0, 120.0, 240.0):
            ret_f = bmesh.ops.create_cube(bm, size=1.0)
            for v in ret_f["verts"]:
                v.co = Vector((v.co.x * 0.003, v.co.y * 0.14 - length * 0.42, (v.co.z + 0.5) * 0.028))
            bmesh.ops.rotate(bm, verts=ret_f["verts"], cent=(0, 0, 0), matrix=Euler((0, math.radians(ang_f), 0), "XYZ").to_matrix())
    m = bpy.data.meshes.new(name)
    bm.to_mesh(m)
    bm.free()
    return m


def _build_battle_arrow_system(scene, x_center, wood_mat, flame_tip_mat, seed=1299):
    """Cria 90 flechas/lanças cravadas na terra + 64 projéteis animados voando em chuva balística!"""
    rng = random.Random(seed)
    arrow_m = _create_projectile_mesh(f"ArrowMesh_{seed}", length=0.95, is_spear=False)
    spear_m = _create_projectile_mesh(f"ThrownSpearMesh_{seed}", length=2.40, is_spear=True)

    # 1. 90 flechas e lanças já CRAVADAS inclinadas na terra vermelha (evidência imediata de batalha!)
    bm_stuck = bmesh.new()
    for i in range(90):
        is_sp = (i % 6 == 0)
        sx = x_center + rng.uniform(-11.5, 11.5)
        sy = rng.uniform(-6.5, 16.0)
        length = 2.15 if is_sp else 0.85
        rad = 0.014 if is_sp else 0.0075
        ret = bmesh.ops.create_cone(bm_stuck, cap_ends=True, segments=5, radius1=rad, radius2=rad * 0.8, depth=length)
        # Inclinadas como vindas das muralhas (+Y -> -Y) em ângulo 32°..58°!
        rot = Euler((math.radians(rng.uniform(-54, -26)), math.radians(rng.uniform(-18, 18)), rng.uniform(0, math.pi * 2)), "XYZ").to_matrix()
        bmesh.ops.rotate(bm_stuck, verts=ret["verts"], cent=(0, 0, 0), matrix=rot)
        bmesh.ops.translate(bm_stuck, vec=(sx, sy, length * 0.36), verts=ret["verts"])
    m_st = bpy.data.meshes.new(f"StuckArrows_{seed}")
    bm_stuck.to_mesh(m_st)
    bm_stuck.free()
    st_obj = bpy.data.objects.new(f"StuckArrows_{seed}", m_st)
    scene.collection.objects.link(st_obj)
    st_obj.data.materials.append(wood_mat)

    # 2. 56 Flechas e Lanças VOANDO em arcos balísticos (ponta de pano incendiário fina e natural, longe da lente!)
    flying = []
    for i in range(56):
        is_sp = (i % 5 == 0)
        is_flaming = (not is_sp) and (i % 3 == 0)
        obj = bpy.data.objects.new(f"FlyingProj_{seed}_{i}", spear_m if is_sp else arrow_m)
        scene.collection.objects.link(obj)
        obj.data.materials.append(wood_mat)
        if is_flaming:
            # Ponta incendiária fina e afunilada (pano embebido em resina queimando — ZERO cápsula branca gorda!)
            bpy.ops.mesh.primitive_cone_add(vertices=7, radius1=0.020, radius2=0.004, depth=0.14, location=(0, 0.44, 0))
            ft = bpy.context.active_object
            ft.rotation_euler = Euler((math.radians(-90.0), 0.0, 0.0), "XYZ")
            ft.parent = obj
            ft.data.materials.append(flame_tip_mat)
            ft.visible_shadow = False

        # Trajetória balística no campo de batalha (y = -3.0..+21.5 -> nunca passa gigante colada na lente da câmera!)
        from_wall = (i % 3 != 0)
        p0 = Vector((x_center + rng.uniform(-10.5, 10.5), 21.5 if from_wall else -2.8, rng.uniform(5.2, 8.8) if from_wall else rng.uniform(1.6, 2.5)))
        p1 = Vector((x_center + rng.uniform(-10.0, 10.0), -3.2 if from_wall else 19.5, 0.0 if from_wall else rng.uniform(4.2, 7.5)))
        apex = rng.uniform(4.8, 9.8)
        phase = rng.uniform(0.0, 1.0)
        speed = rng.uniform(0.42, 0.66)  # ciclos/seg
        flying.append((obj, p0, p1, apex, phase, speed))

    return flying


def build_cena12_world(scene):
    world = scene.world
    if hasattr(world, "use_nodes"):
        world.use_nodes = True
    nt = world.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.022, 0.040, 0.070, 1.0)
    bg.inputs["Strength"].default_value = 0.58
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    moon_ld = bpy.data.lights.new("SiegeMoonRim", type="SUN")
    moon_ld.energy = 0.85
    moon_ld.color = (0.45, 0.62, 0.86)
    moon_ld.angle = math.radians(5.0)
    moon_o = bpy.data.objects.new("SiegeMoonRim", moon_ld)
    scene.collection.objects.link(moon_o)
    moon_o.rotation_euler = Euler((math.radians(56.0), 0.0, math.radians(150.0)), "XYZ")

    bpy.ops.mesh.primitive_grid_add(x_subdivisions=90, y_subdivisions=90, size=220.0, location=(18.0, 15.0, 0.0))
    ground = bpy.context.active_object
    ground.name = "SiegeFieldGround"
    if polyhaven_ready():
        gmat = make_ph_pbr_material(
            "red_laterite_soil_stones", name="SiegeSoil2K",
            uv_scale=(32.0, 32.0, 1.0), tint_rgb=(0.76, 0.44, 0.28),
            tint_fac=0.45, rough_add=0.22, normal_strength=1.40, disp_scale=0.0,
        )
        bsdf_g = find_node(gmat.node_tree.nodes, "BSDF_PRINCIPLED")
        if bsdf_g:
            set_input(bsdf_g, "Specular IOR Level", 0.08)
        ground.data.materials.append(gmat)

    wall_mat = make_multilayer_oyo_stone_mud_material("OkoSiegeWalls2K") if polyhaven_ready() else bpy.data.materials.new("WFB")
    wood_mat = make_weathered_wood_ph_material("SiegeSpearWood") if polyhaven_ready() else bpy.data.materials.new("WoodFB")
    char_wood_mat = (
        make_ph_pbr_material(
            "bark_brown_02", name="CharredBattleLogs2K",
            uv_scale=(3.0, 3.0, 3.0), tint_rgb=(0.06, 0.045, 0.038),
            tint_fac=0.85, rough_add=0.22, normal_strength=1.5, disp_scale=0.0,
        )
        if polyhaven_ready() else bpy.data.materials.new("CharFB")
    )
    coal_mat = _make_realistic_ember_coal_mat("GlowingCoalBed")

    flame_tip_mat = bpy.data.materials.new("FlamingArrowTipMat")
    if hasattr(flame_tip_mat, "use_nodes"):
        flame_tip_mat.use_nodes = True
    bsdf_ft = find_node(flame_tip_mat.node_tree.nodes, "BSDF_PRINCIPLED")
    bsdf_ft.inputs["Base Color"].default_value = (0.85, 0.16, 0.015, 1.0)
    set_input(bsdf_ft, "Emission Color", (1.0, 0.24, 0.02, 1.0))
    set_input(bsdf_ft, "Emission Strength", 9.5)

    # Fumaça volumétrica de batalha posicionada ao fundo/muralhas (y = 8..40, sem envolver a câmera em -13!)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(18.0, 22.0, 6.0))
    smoke_box = bpy.context.active_object
    smoke_box.scale = (96.0, 32.0, 14.0)
    smat = bpy.data.materials.new("BattleSmokeHaze")
    if hasattr(smat, "use_nodes"):
        smat.use_nodes = True
    snt = smat.node_tree; snt.nodes.clear()
    sout = snt.nodes.new("ShaderNodeOutputMaterial")
    svol = snt.nodes.new("ShaderNodeVolumeScatter")
    svol.inputs["Color"].default_value = (0.30, 0.27, 0.26, 1.0)
    svol.inputs["Density"].default_value = 0.0085
    svol.inputs["Anisotropy"].default_value = 0.55
    snt.links.new(svol.outputs["Volume"], sout.inputs["Volume"])
    smoke_box.data.materials.append(smat)
    smoke_box.visible_shadow = False

    vdb_files = find_vdb_sequence()
    vdb_mat = make_mantaflow_blackbody_material(
        name="BattleMantaflowBlackbody",
        smoke_density=3.0,
        blackbody_intensity=14.0,
        temperature_k=1980.0,
    )
    shield_mat = (
        make_ph_pbr_material(
            "leather_red_02", name="FallenBattleShield2K",
            uv_scale=(2.0, 2.0, 1.0), tint_rgb=(0.24, 0.14, 0.09),
            tint_fac=0.62, rough_add=0.18, normal_strength=1.4, disp_scale=0.0,
        )
        if polyhaven_ready() else bpy.data.materials.new("ShieldFB")
    )
    vdb_handles_p1 = []
    vdb_handles_p3 = []
    fire_lights = []
    flags = []

    # === ZONA PLANO 1 (x = 0): BATALHA DE CERCO — GUERREIROS AGACHADOS SOB CHUVA DE FLECHAS E LANÇAS! ===
    for wi, (wx, wy, sx, sz) in enumerate(((-12.0, 22.0, 1.8, 1.75), (0.0, 24.0, 2.2, 1.95), (12.0, 22.0, 1.8, 1.75))):
        w = build_ruined_odi_wall(location=(wx, wy, -0.15), with_roots=False, seed=1201 + wi, mud_mat=wall_mat, root_mat=None, include_procedural_grass=False)
        w.scale = Vector((sx, 1.35, sz))

    # Guerreiros de Òwu TODOS DE COSTAS — metade AGACHADOS com escudo erguido contra flechas, metade em base baixa de combate!
    siege_specs = [
        (-5.2, -2.2, 172.0, "crouch"),
        (-2.0,  0.6, 178.0, "crouch"),
        ( 1.9,  0.2, -176.0, "crouch"),
        ( 5.0, -1.8, -170.0, "braced"),
        (-7.2,  4.8, 168.0, "braced"),
        (-3.4,  5.6, 176.0, "crouch"),
        ( 3.6,  5.2, -174.0, "crouch"),
        ( 7.2,  4.5, -168.0, "braced"),
    ]
    for si, (sx_p, sy_p, rz, stype) in enumerate(siege_specs):
        ua, _ = load_soldado_eso(location=(sx_p, sy_p, 0.0), rot_z_deg=rz, tag=f"SiegeOwu_{si}", hide_fur_for_distant=True, variant=si % 2)
        if stype == "crouch":
            _pose_crouching_shield_guard(ua, shield_high=True)
        else:
            _pose_braced_spearman(ua)

    rng = random.Random(1208)
    for bi, (bx, by) in enumerate(((-6.4, 2.8), (-1.4, 8.2), (2.4, 7.6), (6.6, 3.0))):
        _, fl = build_kingdom_war_banner(f"SiegeOwuBanner_{bi}", location=(bx, by, 0.0), rot_z_deg=rng.uniform(-14, 14), is_oyo=False)
        flags.append(fl)

    # Defensores distantes de Ọ̀yọ́ em silhueta diante das muralhas em chamas (batalha bilateral real!)
    for di, (dx, dy, drz) in enumerate(((-5.8, 17.5, -18.0), (-1.8, 18.2, 6.0), (2.2, 17.8, -8.0), (5.6, 17.2, 16.0))):
        da, _ = load_soldado_eso(location=(dx, dy, 0.0), rot_z_deg=drz, tag=f"OyoDefenderSilh_{di}", hide_fur_for_distant=True, variant=(di + 1) % 2)
        _pose_braced_spearman(da)

    # Barricadas/fogueiras reais Mantaflow OpenVDB Blackbody (ZERO cones estáticos!)
    for fi, (fx, fy, sc, rz_f, off_f) in enumerate((
        (-4.2,  3.8, 1.00,  18.0,  0),
        ( 4.5,  3.4, 0.95, 142.0, 15),
        ( 0.2, 12.2, 1.22, -65.0, 28),
        (-7.4, 14.5, 1.12,  95.0, 38),
    )):
        _, po, vh = _build_realistic_bonfire(
            scene, f"SiegeBonfire_{fi}", (fx, fy, 0.0),
            vdb_files, vdb_mat, char_wood_mat, coal_mat,
            scale=sc, rot_z_deg=rz_f, frame_offset=off_f, seed=1210 + fi,
        )
        fire_lights.append(po)
        vdb_handles_p1.append(vh)

    _build_fallen_battle_debris(scene, x_center=0.0, shield_mat=shield_mat, wood_mat=wood_mat, count=8, seed=1288)
    flying_p1 = _build_battle_arrow_system(scene, x_center=0.0, wood_mat=wood_mat, flame_tip_mat=flame_tip_mat, seed=1299)

    # === ZONA PLANO 3 (x = 34): PÂNICO E FUGA SOB FLECHAS, BARRICADAS EM CHAMAS E GUERREIROS AGACHADOS/FUGINDO! ===
    for wi, (wx, wy, sx) in enumerate(((26.0, 22.0, 1.6), (42.0, 22.0, 1.6))):
        wf = build_ruined_odi_wall(location=(wx, wy, -0.15), with_roots=False, seed=1250 + wi, mud_mat=wall_mat, root_mat=None, include_procedural_grass=False)
        wf.scale = Vector((sx, 1.2, 1.45))

    fallen_banners = []
    for fbi, (bx, by, rz) in enumerate(((33.2, 2.2, 24.0), (35.8, 4.5, -32.0), (31.5, 6.2, 12.0))):
        br, fl = build_kingdom_war_banner(f"FleeOwuBanner_{fbi}", location=(bx, by, 0.0), rot_z_deg=rz, is_oyo=False)
        fallen_banners.append(br)
        flags.append(fl)

    # 2 Guerreiros agachados se protegendo + 5 recuando DE COSTAS em caos visíveis no corredor central!
    fleeing_units = []
    for ci, (cx_p, cy_p, rz) in enumerate(((30.4, 0.8, 162.0), (37.8, 1.4, -160.0))):
        ca, _ = load_soldado_eso(location=(cx_p, cy_p, 0.0), rot_z_deg=rz, tag=f"FleeCrouch_{ci}", hide_fur_for_distant=True, variant=ci % 2)
        _pose_crouching_shield_guard(ca, shield_high=True)

    for ui, (ux, uy) in enumerate(((31.8, 2.2), (33.4, 3.8), (35.5, 2.9), (36.8, 5.0), (34.0, 6.8))):
        ua, _ = load_soldado_eso(location=(ux, uy, 0.0), rot_z_deg=180.0 + rng.uniform(-16, 16), tag=f"FleeOwu_{ui}", hide_fur_for_distant=True, variant=ui % 2)
        _pose_braced_spearman(ua)
        fleeing_units.append((ua, uy, 1.35 + rng.uniform(0.0, 0.45)))

    # Fogueiras posicionadas nas laterais e ao fundo para emoldurar os soldados fugindo em silhueta nítida!
    for fi, (fx, fy, sc, rz_f, off_f) in enumerate((
        (30.0,  3.8, 0.98,  35.0,  6),
        (38.2,  4.2, 0.95, 195.0, 21),
        (34.4, 12.2, 1.30, -82.0, 34),
    )):
        _, po, vh = _build_realistic_bonfire(
            scene, f"FleeBonfire_{fi}", (fx, fy, 0.0),
            vdb_files, vdb_mat, char_wood_mat, coal_mat,
            scale=sc, rot_z_deg=rz_f, frame_offset=off_f, seed=1240 + fi,
        )
        fire_lights.append(po)
        vdb_handles_p3.append(vh)

    _build_fallen_battle_debris(scene, x_center=34.0, shield_mat=shield_mat, wood_mat=wood_mat, count=14, seed=1388)
    flying_p3 = _build_battle_arrow_system(scene, x_center=34.0, wood_mat=wood_mat, flame_tip_mat=flame_tip_mat, seed=1399)

    # === PLANO 2 (y = -100): KEY-ART 2.5D ENVELHECIDO DE ṢÀNGÓ NO FOGO E FUMAÇA! ===
    _build_portrait_card(scene, "Portrait25D_SangoFireCard", PROJECT_ROOT / "assets_3d" / "portraits_25d" / "portrait_sango_fogo_batalha.jpg", stage_y=-100.0)

    return {
        "vdb_handles_p1": vdb_handles_p1, "vdb_handles_p3": vdb_handles_p3,
        "fire_lights": fire_lights,
        "flags": flags, "fallen_banners": fallen_banners,
        "fleeing_units": fleeing_units, "smoke_box": smoke_box,
        "flying": flying_p1 + flying_p3,
    }


def main():
    args = parse_args()
    cam_path = (PROJECT_ROOT / args.camera).resolve()
    cam_data = ensure_cena12_camera_json(cam_path)

    scene = reset_scene()
    configure_cycles(scene, quality=args.quality, samples=args.samples, exposure=-0.12)
    scene.cycles.volume_bounces = 0
    scene.cycles.volume_step_rate = 2.6
    scene.cycles.volume_max_steps = 32
    scene.cycles.max_bounces = 5
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.use_auto_tile = True
    scene.cycles.tile_size = 512

    h = build_cena12_world(scene)
    apply_estilo_md_compositor(scene, vignette_strength=0.19)

    cam_d = bpy.data.cameras.new("Cena12Cam")
    cam_d.sensor_width = 36.0
    cam_d.clip_start = 0.1
    cam_d.clip_end = 300.0
    cam_obj = bpy.data.objects.new("Cena12Cam", cam_d)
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
    print(f"[Cena 12 Batalha Real & Chuva de Flechas] Renderizando {len(selected)} frame(s) ({args.quality}, {scene.cycles.samples} smp)...", flush=True)

    for fr in selected:
        fnum = fr["frame"]
        t_sec = fr["t"]
        scene.frame_set(fnum)
        is_card = (241 <= fnum <= 504)
        is_p1 = (fnum <= 240)
        is_p3 = (fnum > 504)
        for vh in h["vdb_handles_p1"]:
            vh["obj"].hide_render = not is_p1
            if is_p1:
                update_vdb_fire_frame(vh, fnum)
        for vh in h["vdb_handles_p3"]:
            vh["obj"].hide_render = not is_p3
            if is_p3:
                update_vdb_fire_frame(vh, fnum)
        flicker = 0.85 + 0.18 * math.sin(t_sec * 13.0) + 0.08 * math.cos(t_sec * 21.0)
        for fl_l in h["fire_lights"]:
            fl_l.data.energy = (700.0 if "Flee" in fl_l.name else 580.0) * flicker
        for fi, fl in enumerate(h["flags"]):
            fl.rotation_euler = Euler((math.radians(6.5 * math.sin(t_sec * 3.0 + fi * 1.2)), 0.0, 0.0), "XYZ")

        # Atualiza a chuva balística de 128 flechas e lanças voando em arco pelo céu!
        for obj, p0, p1, apex, ph, spd in h["flying"]:
            u = (ph + t_sec * spd) % 1.0
            u_next = min(0.999, u + 0.02)
            pos_now = p0.lerp(p1, u) + Vector((0.0, 0.0, 4.0 * apex * u * (1.0 - u)))
            pos_nxt = p0.lerp(p1, u_next) + Vector((0.0, 0.0, 4.0 * apex * u_next * (1.0 - u_next)))
            obj.location = pos_now
            direction = (pos_nxt - pos_now).normalized()
            if direction.length > 1e-4:
                obj.rotation_euler = direction.to_track_quat("Y", "Z").to_euler()

        if fnum > 504:
            u_f = (fnum - 505) / 191.0
            t_f = (fnum - 505) / 24.0
            for idx_b, br in enumerate(h["fallen_banners"]):
                tilt = min(78.0, 18.0 + (u_f * 95.0) + idx_b * 12.0)
                br.rotation_euler.x = math.radians(tilt)
            for ua, uy0, spd in h["fleeing_units"]:
                ua.location.y = uy0 + t_f * spd
                ua.location.z = -0.16 + 0.05 * abs(math.sin(t_f * 8.5 + uy0))

        is_card = (241 <= fnum <= 504)
        h["smoke_box"].hide_render = is_card
        scene.view_settings.exposure = 0.0 if is_card else -0.14

        bpy.context.view_layer.update()
        aim_camera(cam_obj, location=Vector(fr["pos_blender"]), target=Vector(fr["target_blender"]), focal_mm=float(fr["focal_mm"]))
        scene.render.filepath = str(out_dir / f"frame_{fnum:06d}.png")
        bpy.ops.render.render(write_still=True)
        print(f"  [OK] Frame {fnum:04d} ({fr['shot']})", flush=True)


if __name__ == "__main__":
    main()

"""
Cena 12 Oficial — BLOCO 03: O Cerco de Òkò e o Fogo de Ṣàngó (29 s = 696 frames @ 24 fps).
Parágrafo 8 (70 palavras ÷ 2,4 pal/s = 29,2 s -> 29 s exatos!):
- REGRA PERMANENTE (AGENTS.md): TODO personagem 3D filmado SEMPRE DE COSTAS e MAIS LONGE da câmera!
- ZERO poeira dourada / brilho artificial de IA! Apenas fumaça cinza-escura de madeira e fogo real!
- Plano 1 (0–10 s • f1–240): Cerco do exército do Ọlọ́wù diante das muralhas de barro de Òkò ao
  crepúsculo azul-ardósia (#0F1B29) com fogueiras de acampamento, floresta de lanças e soldados DE COSTAS!
- Plano 2 (10–21 s • f241–504): Key-Art 2.5D ENVELHECIDO de Aláàfin Ṣàngó avançando com fogo e fumaça
  saindo da boca e narinas (`portrait_sango_fogo_batalha.jpg`, 100% tela cheia, push-in tenso!).
- Plano 3 (21–29 s • f505–696): Pânico e fuga noturna — estandartes de Òwu tombando na terra vermelha
  entre chamas baixas, fumaça densa e sombras de guerreiros correndo DE COSTAS para longe!
"""
import argparse
import json
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bpy
from mathutils import Euler, Vector

from assets_bloco03 import build_kingdom_war_banner
from assets_oyo import build_ruined_odi_wall
from cycles_utils import aim_camera, configure_cycles, find_node, reset_scene, set_input
from load_character_blend import load_soldado_eso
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
        return json.loads(cam_path.read_text(encoding="utf-8"))
    cam_path.parent.mkdir(parents=True, exist_ok=True)
    fps = 24
    total_frames = 696  # 29,0 s
    frames = []
    for f in range(1, total_frames + 1):
        t = (f - 1) / float(fps)
        if f <= 240:
            # PLANO 1 (0–10 s): Cerco de Òwu — atrás das linhas inimigas (soldados DE COSTAS e LONGE olhando para muralhas de Òkò!)
            shot = "shot_01_cerco_owu_muralhas_oko"
            u = (f - 1) / 239.0
            ease = u * u * (3.0 - 2.0 * u)
            pos = [-2.4 + 2.6 * ease, -14.5 + 2.2 * ease, 2.15 - 0.15 * ease]
            tgt = [0.0, 14.0, 2.45]
            focal = 36.0
        elif f <= 504:
            # PLANO 2 (10–21 s): Key-Art 2.5D envelhecido de Aláàfin Ṣàngó no Fogo e Fumaça (100% full-bleed!)
            shot = "shot_02_sango_fogo_fumaca_25d"
            u = (f - 241) / 263.0
            ease = u * u * (3.0 - 2.0 * u)
            pos = [-0.03 + 0.06 * ease, -104.25 + 0.62 * ease, 2.00 + 0.02 * ease]
            tgt = [0.0, -100.0, 2.00]
            focal = 52.0
        else:
            # PLANO 3 (21–29 s): Pânico e fuga noturna — estandartes tombando em chamas e sombras fugindo para longe!
            shot = "shot_03_fuga_desordenada_owu"
            u = (f - 505) / 191.0
            ease = u * u * (3.0 - 2.0 * u)
            pos = [32.0 + 1.4 * ease, -8.5 + 2.6 * ease, 1.35 + 0.25 * ease]
            tgt = [34.2, 6.5, 1.30]
            focal = 35.0

        frames.append({
            "frame": f, "t": round(t, 4), "shot": shot,
            "cut": f in (241, 505),
            "pos_blender": [round(x, 4) for x in pos],
            "target_blender": [round(x, 4) for x in tgt],
            "focal_mm": focal,
        })
    data = {"scene": "cena12_cerco_fogo", "fps": fps, "total_frames": total_frames, "duration_s": 29.0, "frames": frames}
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


def _make_campfire_vol_mat(name="SiegeCampFireVol", intensity=6.2):
    mat = bpy.data.materials.new(name)
    if hasattr(mat, "use_nodes"):
        mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (4.2, 4.2, 1.6)
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 3.8
    ns.inputs["Detail"].default_value = 2.6
    nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])

    cx = nt.nodes.new("ShaderNodeMath"); cx.operation = "SUBTRACT"; cx.inputs[1].default_value = 0.5
    cy = nt.nodes.new("ShaderNodeMath"); cy.operation = "SUBTRACT"; cy.inputs[1].default_value = 0.5
    nt.links.new(sep.outputs["X"], cx.inputs[0]); nt.links.new(sep.outputs["Y"], cy.inputs[0])
    sx = nt.nodes.new("ShaderNodeMath"); sx.operation = "MULTIPLY"
    sy = nt.nodes.new("ShaderNodeMath"); sy.operation = "MULTIPLY"
    nt.links.new(cx.outputs["Value"], sx.inputs[0]); nt.links.new(cx.outputs["Value"], sx.inputs[1])
    nt.links.new(cy.outputs["Value"], sy.inputs[0]); nt.links.new(cy.outputs["Value"], sy.inputs[1])
    r2 = nt.nodes.new("ShaderNodeMath"); r2.operation = "ADD"
    nt.links.new(sx.outputs["Value"], r2.inputs[0]); nt.links.new(sy.outputs["Value"], r2.inputs[1])
    rad = nt.nodes.new("ShaderNodeMath"); rad.operation = "SQRT"
    nt.links.new(r2.outputs["Value"], rad.inputs[0])

    zt = nt.nodes.new("ShaderNodeMapRange")
    zt.inputs["To Min"].default_value = 0.40; zt.inputs["To Max"].default_value = 0.04
    nt.links.new(sep.outputs["Z"], zt.inputs["Value"])
    sr = nt.nodes.new("ShaderNodeMath"); sr.operation = "SUBTRACT"
    nt.links.new(zt.outputs["Result"], sr.inputs[0]); nt.links.new(rad.outputs["Value"], sr.inputs[1])
    mr = nt.nodes.new("ShaderNodeMath"); mr.operation = "MULTIPLY"; mr.inputs[1].default_value = 2.6
    nt.links.new(sr.outputs["Value"], mr.inputs[0])
    sn = nt.nodes.new("ShaderNodeMath"); sn.operation = "SUBTRACT"; sn.inputs[1].default_value = 0.48
    nt.links.new(ns.outputs["Fac"], sn.inputs[0])
    mn = nt.nodes.new("ShaderNodeMath"); mn.operation = "MULTIPLY"; mn.inputs[1].default_value = 1.6
    nt.links.new(sn.outputs["Value"], mn.inputs[0])
    comb = nt.nodes.new("ShaderNodeMath"); comb.operation = "ADD"; comb.use_clamp = True
    nt.links.new(mr.outputs["Value"], comb.inputs[0]); nt.links.new(mn.outputs["Value"], comb.inputs[1])

    zf = nt.nodes.new("ShaderNodeValToRGB")
    zf.color_ramp.elements[0].position = 0.0; zf.color_ramp.elements[0].color = (0, 0, 0, 1)
    e1 = zf.color_ramp.elements.new(0.10); e1.color = (1, 1, 1, 1)
    e2 = zf.color_ramp.elements.new(0.65); e2.color = (0.55, 0.55, 0.55, 1)
    zf.color_ramp.elements[-1].position = 1.0; zf.color_ramp.elements[-1].color = (0, 0, 0, 1)
    nt.links.new(sep.outputs["Z"], zf.inputs["Fac"])

    mask = nt.nodes.new("ShaderNodeMath"); mask.operation = "MULTIPLY"
    nt.links.new(comb.outputs["Value"], mask.inputs[0]); nt.links.new(zf.outputs["Color"], mask.inputs[1])

    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.12; cr.color_ramp.elements[0].color = (0.20, 0.015, 0.002, 1.0)
    c1 = cr.color_ramp.elements.new(0.45); c1.color = (0.90, 0.16, 0.015, 1.0)
    cr.color_ramp.elements[-1].position = 0.85; cr.color_ramp.elements[-1].color = (1.00, 0.52, 0.08, 1.0)
    nt.links.new(mask.outputs["Value"], cr.inputs["Fac"])

    em_s = nt.nodes.new("ShaderNodeMath"); em_s.operation = "MULTIPLY"; em_s.inputs[1].default_value = intensity
    nt.links.new(mask.outputs["Value"], em_s.inputs[0])
    sm_d = nt.nodes.new("ShaderNodeMath"); sm_d.operation = "MULTIPLY"; sm_d.inputs[1].default_value = 1.65
    nt.links.new(mask.outputs["Value"], sm_d.inputs[0])

    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.035, 0.03, 0.03, 1.0)
    nt.links.new(sm_d.outputs["Value"], vol.inputs["Density"])
    nt.links.new(cr.outputs["Color"], vol.inputs["Emission Color"])
    nt.links.new(em_s.outputs["Value"], vol.inputs["Emission Strength"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat, mp


def build_cena12_world(scene):
    world = scene.world
    if hasattr(world, "use_nodes"):
        world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    # Céu crepuscular/noturno azul-ardósia (#0F1B29 — estilo.md!)
    bg.inputs["Color"].default_value = (0.022, 0.040, 0.068, 1.0)
    bg.inputs["Strength"].default_value = 0.55
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Luar azul-ardósia suave recortando muralhas e fumaça
    moon_ld = bpy.data.lights.new("SiegeMoonRim", type="SUN")
    moon_ld.energy = 0.75
    moon_ld.color = (0.45, 0.62, 0.85)
    moon_ld.angle = math.radians(5.0)
    moon_o = bpy.data.objects.new("SiegeMoonRim", moon_ld)
    scene.collection.objects.link(moon_o)
    moon_o.rotation_euler = Euler((math.radians(56.0), 0.0, math.radians(150.0)), "XYZ")

    # Solo contínuo laterítico 2K cobrindo Cerco (x=0) e Fuga (x=34)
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
    iron_mat = make_scratched_metal_ph_material("SiegeSpearIron", brass=False) if polyhaven_ready() else bpy.data.materials.new("IronFB")

    # Fumaça volumétrica baixa de batalha (cinza-escura natural, ZERO brilho dourado!)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(18.0, 8.0, 6.0))
    smoke_box = bpy.context.active_object
    smoke_box.scale = (110.0, 75.0, 14.0)
    smat = bpy.data.materials.new("BattleSmokeHaze")
    if hasattr(smat, "use_nodes"):
        smat.use_nodes = True
    snt = smat.node_tree; snt.nodes.clear()
    sout = snt.nodes.new("ShaderNodeOutputMaterial")
    svol = snt.nodes.new("ShaderNodeVolumeScatter")
    svol.inputs["Color"].default_value = (0.34, 0.30, 0.28, 1.0)
    svol.inputs["Density"].default_value = 0.0085
    svol.inputs["Anisotropy"].default_value = 0.55
    snt.links.new(svol.outputs["Volume"], sout.inputs["Volume"])
    smoke_box.data.materials.append(smat)
    smoke_box.visible_shadow = False

    fire_mat, fire_map = _make_campfire_vol_mat("SiegeFireVol", intensity=6.2)
    fire_lights = []

    # === ZONA PLANO 1 (x = 0): CERCO DE ÒWU DIANTE DAS MURALHAS DE ÒKÒ ===
    for wi, (wx, wy, sx, sz) in enumerate(((-12.0, 22.0, 1.8, 1.75), (0.0, 24.0, 2.2, 1.95), (12.0, 22.0, 1.8, 1.75))):
        w = build_ruined_odi_wall(location=(wx, wy, -0.15), with_roots=False, seed=1201 + wi, mud_mat=wall_mat, root_mat=None, include_procedural_grass=False)
        w.scale = Vector((sx, 1.35, sz))

    # Guerreiros de Òwu TODOS DE COSTAS (rot_z = 180°) e BEM DISTANTES olhando para as muralhas!
    for si, (sx_p, sy_p, rz) in enumerate((
        (-5.5, -1.5, 174.0), (-2.2, 1.5, 180.0), (1.8, 1.0, 184.0), (5.2, -1.0, -174.0),
        (-7.8,  5.5, 172.0), (-3.6, 6.2, 178.0), (3.8, 5.8, -176.0), (7.6, 5.2, -170.0),
    )):
        load_soldado_eso(location=(sx_p, sy_p, 0.0), rot_z_deg=rz, tag=f"SiegeOwu_{si}", hide_fur_for_distant=True, variant=si % 2)

    # Floresta de 28 lanças e 4 estandartes hostis de Òwu em silhueta!
    rng = random.Random(1208)
    for li in range(28):
        lx = rng.uniform(-12.0, 12.0)
        ly = rng.uniform(2.0, 14.0)
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.016, depth=3.2, location=(lx, ly, 1.6))
        sp = bpy.context.active_object
        sp.rotation_euler = Euler((math.radians(rng.uniform(-6, 6)), math.radians(rng.uniform(-6, 6)), 0.0), "XYZ")
        sp.data.materials.append(wood_mat)

    flags = []
    for bi, (bx, by) in enumerate(((-6.5, 3.0), (-1.2, 7.5), (2.4, 7.0), (6.8, 3.2))):
        _, fl = build_kingdom_war_banner(f"SiegeOwuBanner_{bi}", location=(bx, by, 0.0), rot_z_deg=rng.uniform(-15, 15), is_oyo=False)
        flags.append(fl)

    # Fogueiras de cerco ancoradas no chão iluminando a fumaça e as muralhas
    for fi, (fx, fy) in enumerate(((-4.2, 4.0), (4.5, 3.5), (0.0, 12.0))):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(fx, fy, 1.0))
        fb = bpy.context.active_object
        fb.scale = (1.5, 1.5, 2.2)
        fb.data.materials.append(fire_mat)
        fb.visible_shadow = False
        pl = bpy.data.lights.new(f"SiegeFireLight_{fi}", type="POINT")
        pl.energy = 650.0; pl.color = (1.0, 0.36, 0.06); pl.shadow_soft_size = 0.8
        po = bpy.data.objects.new(f"SiegeFireLight_{fi}", pl)
        scene.collection.objects.link(po)
        po.location = Vector((fx, fy, 1.35))
        fire_lights.append(po)

    # === ZONA PLANO 3 (x = 34): PÂNICO E FUGA NOTURNA — ESTANDARTES TOMBANDO + MURALHAS DE ÒKÒ AO FUNDO! ===
    for wi, (wx, wy, sx) in enumerate(((26.0, 22.0, 1.6), (42.0, 22.0, 1.6))):
        wf = build_ruined_odi_wall(location=(wx, wy, -0.15), with_roots=False, seed=1250 + wi, mud_mat=wall_mat, root_mat=None, include_procedural_grass=False)
        wf.scale = Vector((sx, 1.2, 1.45))

    fallen_banners = []
    for fbi, (bx, by, rz) in enumerate(((33.2, 2.2, 24.0), (35.8, 4.5, -32.0), (31.5, 6.2, 12.0))):
        br, fl = build_kingdom_war_banner(f"FleeOwuBanner_{fbi}", location=(bx, by, 0.0), rot_z_deg=rz, is_oyo=False)
        fallen_banners.append(br)
        flags.append(fl)

    # Guerreiros em fuga correndo DE COSTAS (rot_z = 180°) para longe (+Y) na fumaça!
    fleeing_units = []
    for ui, (ux, uy) in enumerate(((31.2, 5.5), (34.4, 7.2), (37.0, 6.0), (33.0, 10.5), (36.2, 11.2))):
        ua, _ = load_soldado_eso(location=(ux, uy, 0.0), rot_z_deg=180.0 + rng.uniform(-14, 14), tag=f"FleeOwu_{ui}", hide_fur_for_distant=True, variant=ui % 2)
        fleeing_units.append((ua, uy, 1.45 + rng.uniform(0.0, 0.45)))

    # Chamas baixas de batalha iluminando o campo da fuga
    for fi, (fx, fy) in enumerate(((32.4, 1.2), (36.4, 2.8), (34.5, 9.0))):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(fx, fy, 1.2))
        fb = bpy.context.active_object
        fb.scale = (2.0, 1.8, 2.6)
        fb.data.materials.append(fire_mat)
        fb.visible_shadow = False
        pl = bpy.data.lights.new(f"FleeFireLight_{fi}", type="POINT")
        pl.energy = 900.0; pl.color = (1.0, 0.32, 0.04); pl.shadow_soft_size = 1.0
        po = bpy.data.objects.new(f"FleeFireLight_{fi}", pl)
        scene.collection.objects.link(po)
        po.location = Vector((fx, fy, 1.6))
        fire_lights.append(po)

    # === PLANO 2 (y = -100): KEY-ART 2.5D ENVELHECIDO DE ṢÀNGÓ NO FOGO E FUMAÇA! ===
    _build_portrait_card(scene, "Portrait25D_SangoFireCard", PROJECT_ROOT / "assets_3d" / "portraits_25d" / "portrait_sango_fogo_batalha.jpg", stage_y=-100.0)

    return {
        "fire_map": fire_map, "fire_lights": fire_lights,
        "flags": flags, "fallen_banners": fallen_banners,
        "fleeing_units": fleeing_units, "smoke_box": smoke_box,
    }


def main():
    args = parse_args()
    cam_path = (PROJECT_ROOT / args.camera).resolve()
    cam_data = ensure_cena12_camera_json(cam_path)

    scene = reset_scene()
    configure_cycles(scene, quality=args.quality, samples=args.samples, exposure=-0.12)
    scene.cycles.volume_bounces = 0
    scene.cycles.volume_step_rate = 4.0
    scene.cycles.volume_max_steps = 20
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
    print(f"[Cena 12 Cerco de Òkò & Fogo de Ṣàngó] Renderizando {len(selected)} frame(s) ({args.quality}, {scene.cycles.samples} smp)...", flush=True)

    for fr in selected:
        fnum = fr["frame"]
        t_sec = fr["t"]
        scene.frame_set(fnum)
        h["fire_map"].inputs["Location"].default_value = (t_sec * 0.2, 0.0, -t_sec * 2.1)
        flicker = 0.86 + 0.18 * math.sin(t_sec * 12.0) + 0.08 * math.cos(t_sec * 19.5)
        for fl_l in h["fire_lights"]:
            fl_l.data.energy = (900.0 if "Flee" in fl_l.name else 650.0) * flicker
        for fi, fl in enumerate(h["flags"]):
            fl.rotation_euler = Euler((math.radians(6.5 * math.sin(t_sec * 3.0 + fi * 1.2)), 0.0, 0.0), "XYZ")

        if fnum > 504:
            # Estandartes tombando no chão e soldados correndo de costas para longe (+Y)!
            u_f = (fnum - 505) / 191.0
            t_f = (fnum - 505) / 24.0
            for idx_b, br in enumerate(h["fallen_banners"]):
                tilt = min(78.0, 18.0 + (u_f * 95.0) + idx_b * 12.0)
                br.rotation_euler.x = math.radians(tilt)
            for ua, uy0, spd in h["fleeing_units"]:
                ua.location.y = uy0 + t_f * spd
                ua.location.z = 0.05 * abs(math.sin(t_f * 8.5 + uy0))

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

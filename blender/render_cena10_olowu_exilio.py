"""
Cena 10 Oficial — BLOCO 03: A Exigência do Ọlọ́wù e o Exílio de Àjàká (34 s = 816 frames @ 24 fps).
Parágrafos 3 e 4 (80 palavras ÷ 2,4 pal/s = 33,3 s -> 34 s exatos!):
- REGRA PERMANENTE (AGENTS.md): TODO personagem 3D filmado SEMPRE DE COSTAS e MAIS LONGE da câmera!
- Plano 1 (0–12 s • f1–288): Retrato 2.5D hiper-realista ENVELHECIDO do Rei Ọlọ́wù de Òwu (full-bleed,
  push-in lento estilo.md 3%/s, ZERO poeira dourada artificial).
- Plano 2 (12–21 s • f289–504): Conselho noturno de chefes militares e nobres de Ọ̀yọ́ — foco no
  braseiro real aceso em primeiro plano, enquanto os chefes ficam DE COSTAS/3/4 TRASEIRO e DISTANTES
  em silhueta escura e desfoque f/2.0 diante das muralhas!
- Plano 3 (21–34 s • f505–816): O Exílio de Àjàká — plano amplo poético ao entardecer dourado com
  neblina: Àjàká DE COSTAS e BEM LONGE atravessando os portões de barro de Òkò rumo à savana!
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

from assets_oyo import build_ruined_odi_wall
from cycles_utils import aim_camera, configure_cycles, find_node, reset_scene, set_input
from load_character_blend import load_ajaka, load_soldado_eso
from polyhaven_oyo import (
    PH_ROOT,
    _load_image,
    apply_estilo_md_compositor,
    load_ph_model_prototypes,
    make_multilayer_oyo_stone_mud_material,
    make_ph_pbr_material,
    make_scratched_metal_ph_material,
    polyhaven_ready,
    spawn_instance,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--camera", default="scenes/cena10_olowu_exilio/camera.json")
    p.add_argument("--out-dir", default="output/cena10_exilio")
    p.add_argument("--quality", choices=["still-low", "video-low", "final", "final-1080p"], default="final")
    p.add_argument("--samples", type=int, default=22)
    p.add_argument("--frames", default=None)
    p.add_argument("--start-frame", type=int, default=None)
    p.add_argument("--end-frame", type=int, default=None)
    return p.parse_args(argv)


def ensure_cena10_camera_json(cam_path: Path):
    if cam_path.exists():
        return json.loads(cam_path.read_text(encoding="utf-8"))
    cam_path.parent.mkdir(parents=True, exist_ok=True)
    fps = 24
    total_frames = 816  # 34,0 s
    frames = []
    for f in range(1, total_frames + 1):
        t = (f - 1) / float(fps)
        if f <= 288:
            # PLANO 1 (0–12 s): Retrato 2.5D envelhecido do Rei Ọlọ́wù de Òwu (full-bleed)
            shot = "shot_01_retrato_25d_olowu"
            u = (f - 1) / 287.0
            ease = u * u * (3.0 - 2.0 * u)
            pos = [0.04 - 0.08 * ease, -104.25 + 0.56 * ease, 2.00 + 0.02 * ease]
            tgt = [0.0, -100.0, 2.00]
            focal = 52.0
        elif f <= 504:
            # PLANO 2 (12–21 s): Conselho noturno — câmera baixa atrás dos chefes DE COSTAS olhando para o braseiro!
            shot = "shot_02_conselho_noturno_costas_braseiro"
            u = (f - 289) / 215.0
            ease = u * u * (3.0 - 2.0 * u)
            pos = [-0.6 + 1.2 * ease, -6.2 + 0.9 * ease, 1.48]
            tgt = [0.0, 2.4, 1.25]
            focal = 44.0
        else:
            # PLANO 3 (21–34 s): Exílio de Àjàká — plano amplo poético com Àjàká DE COSTAS e LONGE cruzando os portões!
            shot = "shot_03_exilio_ajaka_costas_longe"
            u = (f - 505) / 311.0
            ease = u * u * (3.0 - 2.0 * u)
            pos = [0.0, 20.0 - 0.8 * ease, 1.85 + 0.25 * ease]
            tgt = [0.0, 38.0, 1.75]
            focal = 42.0

        frames.append({
            "frame": f, "t": round(t, 4), "shot": shot,
            "cut": f in (289, 505),
            "pos_blender": [round(x, 4) for x in pos],
            "target_blender": [round(x, 4) for x in tgt],
            "focal_mm": focal,
        })
    data = {"scene": "cena10_olowu_exilio", "fps": fps, "total_frames": total_frames, "duration_s": 34.0, "frames": frames}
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


def _make_brazier_flame_mat(name="CouncilBrazierFlame"):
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
    mp.inputs["Scale"].default_value = (3.0, 3.0, 1.4)
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 3.2
    ns.inputs["Detail"].default_value = 2.0
    nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])

    # Máscara cônica limpa para chama orgânica ancorada na tigela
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
    zt.inputs["To Min"].default_value = 0.42; zt.inputs["To Max"].default_value = 0.05
    nt.links.new(sep.outputs["Z"], zt.inputs["Value"])
    sr = nt.nodes.new("ShaderNodeMath"); sr.operation = "SUBTRACT"
    nt.links.new(zt.outputs["Result"], sr.inputs[0]); nt.links.new(rad.outputs["Value"], sr.inputs[1])
    mr = nt.nodes.new("ShaderNodeMath"); mr.operation = "MULTIPLY"; mr.inputs[1].default_value = 3.0
    nt.links.new(sr.outputs["Value"], mr.inputs[0])
    addn = nt.nodes.new("ShaderNodeMath"); addn.operation = "ADD"; addn.use_clamp = True
    sn = nt.nodes.new("ShaderNodeMath"); sn.operation = "SUBTRACT"; sn.inputs[1].default_value = 0.45
    nt.links.new(ns.outputs["Fac"], sn.inputs[0])
    nt.links.new(mr.outputs["Value"], addn.inputs[0]); nt.links.new(sn.outputs["Value"], addn.inputs[1])

    zf = nt.nodes.new("ShaderNodeValToRGB")
    zf.color_ramp.elements[0].position = 0.0; zf.color_ramp.elements[0].color = (0, 0, 0, 1)
    e1 = zf.color_ramp.elements.new(0.12); e1.color = (1, 1, 1, 1)
    zf.color_ramp.elements[-1].position = 1.0; zf.color_ramp.elements[-1].color = (0, 0, 0, 1)
    nt.links.new(sep.outputs["Z"], zf.inputs["Fac"])

    mask = nt.nodes.new("ShaderNodeMath"); mask.operation = "MULTIPLY"
    nt.links.new(addn.outputs["Value"], mask.inputs[0]); nt.links.new(zf.outputs["Color"], mask.inputs[1])
    em_s = nt.nodes.new("ShaderNodeMath"); em_s.operation = "MULTIPLY"; em_s.inputs[1].default_value = 18.0
    nt.links.new(mask.outputs["Value"], em_s.inputs[0])

    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.05, 0.04, 0.035, 1.0)
    vol.inputs["Emission Color"].default_value = (1.0, 0.36, 0.05, 1.0)
    nt.links.new(mask.outputs["Value"], vol.inputs["Density"])
    nt.links.new(em_s.outputs["Value"], vol.inputs["Emission Strength"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat, mp


def build_cena10_world(scene):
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
            mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(176.0))
            nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
            env = nt.nodes.new("ShaderNodeTexEnvironment")
            env.image = _load_image(hpath, colorspace="Linear Rec.709")
            nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
            sky_src = env.outputs["Color"]

    sky_mix = nt.nodes.new("ShaderNodeMix")
    sky_mix.data_type = "RGBA"
    sky_mix.inputs[7].default_value = (0.014, 0.024, 0.042, 1.0)  # Noite azul-ardósia (#0F1B29) para Plano 2!
    if sky_src is not None:
        nt.links.new(sky_src, sky_mix.inputs[6])
    else:
        sky_mix.inputs[6].default_value = (0.38, 0.28, 0.20, 1.0)
    nt.links.new(sky_mix.outputs[2], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.48
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Sol baixo dourado em CONTRALUZ para o Exílio de Àjàká (Plano 3)
    sun_ld = bpy.data.lights.new("ExileBacklightSun", type="SUN")
    sun_ld.energy = 6.2
    sun_ld.color = (1.0, 0.72, 0.42)
    sun_ld.angle = math.radians(1.6)
    sun_o = bpy.data.objects.new("ExileBacklightSun", sun_ld)
    scene.collection.objects.link(sun_o)
    sun_o.rotation_euler = Euler((math.radians(78.0), 0.0, math.radians(178.0)), "XYZ")

    # Terreno contínuo laterítico 2K cobrindo pátio do conselho (y=0) e saída do exílio (y=20..80)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=90, y_subdivisions=90, size=220.0, location=(0.0, 45.0, 0.0))
    ground = bpy.context.active_object
    ground.name = "Cena10LateriteGround"
    for v in ground.data.vertices:
        v.co.z = math.sin(v.co.x * 0.06) * 0.22 + math.cos(v.co.y * 0.05) * 0.20
        if abs(v.co.x) < 8.0:
            v.co.z *= 0.15
    for p in ground.data.polygons:
        p.use_smooth = True
    if polyhaven_ready():
        gmat = make_ph_pbr_material(
            "red_laterite_soil_stones", name="Cena10Soil2K",
            uv_scale=(28.0, 28.0, 1.0), tint_rgb=(0.82, 0.50, 0.32),
            tint_fac=0.45, rough_add=0.20, normal_strength=1.35, disp_scale=0.02,
        )
        bsdf_g = find_node(gmat.node_tree.nodes, "BSDF_PRINCIPLED")
        if bsdf_g:
            set_input(bsdf_g, "Specular IOR Level", 0.10)
        ground.data.materials.append(gmat)

    wall_mat = make_multilayer_oyo_stone_mud_material("Cena10MudWalls2K") if polyhaven_ready() else bpy.data.materials.new("WFB")
    iron_mat = make_scratched_metal_ph_material("CouncilBrazierIron", brass=False) if polyhaven_ready() else bpy.data.materials.new("IFB")

    # === ZONA PLANO 2 (y = 0): CONSELHO NOTURNO — BRASEIRO + CHEFES MILITARES DE COSTAS E LONGE! ===
    bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.14, depth=0.92, location=(0.0, 2.2, 0.46))
    bpy.context.active_object.data.materials.append(iron_mat)
    bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=0.20, radius2=0.42, depth=0.28, location=(0.0, 2.2, 1.00))
    bpy.context.active_object.data.materials.append(iron_mat)

    flame_mat, flame_map = _make_brazier_flame_mat()
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 2.2, 1.48))
    fl_box = bpy.context.active_object
    fl_box.scale = (0.72, 0.72, 1.05)
    fl_box.data.materials.append(flame_mat)
    fl_box.visible_shadow = False

    b_ld = bpy.data.lights.new("CouncilBrazierLight", type="POINT")
    b_ld.energy = 260.0
    b_ld.color = (1.0, 0.42, 0.10)
    b_ld.shadow_soft_size = 0.25
    b_light = bpy.data.objects.new("CouncilBrazierLight", b_ld)
    scene.collection.objects.link(b_light)
    b_light.location = Vector((0.0, 2.2, 1.45))

    # Muralha ao fundo do pátio noturno (y = 7.2)
    w_bg = build_ruined_odi_wall(location=(0.0, 7.2, -0.15), with_roots=False, seed=1001, mud_mat=wall_mat, root_mat=None, include_procedural_grass=False)
    w_bg.scale = Vector((1.8, 1.2, 1.4))

    # 4 Chefes militares Ẹṣọ́ TODOS DE COSTAS / 3/4 TRASEIRO enquadrando o braseiro!
    council_guards = []
    for ci, (cx, cy, rz) in enumerate((
        (-1.45, -1.2, 152.0),
        ( 1.45, -1.2, -152.0),
        (-2.35,  0.5, 134.0),
        ( 2.35,  0.5, -134.0),
    )):
        ga, _ = load_soldado_eso(location=(cx, cy, 0.0), rot_z_deg=rz, tag=f"CouncilChief_{ci}", hide_fur_for_distant=True, variant=ci % 2)
        council_guards.append(ga)

    # === ZONA PLANO 3 (y = 20..80): PORTÕES DE ÒKÒ ABERTOS (±12,5 m) E EXÍLIO DE ÀJÀKÁ (DE COSTAS E BEM LONGE!) ===
    for wi, (wx, wy, sx, rz) in enumerate(((-12.8, 30.0, 1.25, 6.0), (12.8, 30.0, 1.25, -6.0))):
        wg = build_ruined_odi_wall(location=(wx, wy, -0.15), with_roots=False, seed=1020 + wi, mud_mat=wall_mat, root_mat=None, include_procedural_grass=False)
        wg.scale = Vector((sx, 1.2, 1.45))
        wg.rotation_euler = Euler((0.0, 0.0, math.radians(rz)), "XYZ")

    # Neblina dourada densa APENAS na zona do exílio (y = 24..90)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 56.0, 11.0))
    fog = bpy.context.active_object
    fog.scale = (110.0, 72.0, 24.0)
    fmat = bpy.data.materials.new("ExileHazeMat")
    if hasattr(fmat, "use_nodes"):
        fmat.use_nodes = True
    fnt = fmat.node_tree; fnt.nodes.clear()
    fout = fnt.nodes.new("ShaderNodeOutputMaterial")
    vol = fnt.nodes.new("ShaderNodeVolumeScatter")
    vol.inputs["Color"].default_value = (0.86, 0.62, 0.40, 1.0)
    vol.inputs["Density"].default_value = 0.0055
    vol.inputs["Anisotropy"].default_value = 0.74
    fnt.links.new(vol.outputs["Volume"], fout.inputs["Volume"])
    fog.data.materials.append(fmat)
    fog.visible_shadow = False

    if polyhaven_ready():
        cliffs = load_ph_model_prototypes("namaqualand_cliff_01", name_filter=lambda n: n.endswith("_LOD2"))
        trees = load_ph_model_prototypes("searsia_burchellii", name_filter=lambda n: n.endswith("_LOD2") and ("medium" in n or "small" in n), dry_savannah_tint=(0.74, 0.56, 0.38))
        grass = load_ph_model_prototypes("grass_medium_01", name_filter=lambda n: ("tall_" in n or "med_" in n) and n.endswith("_LOD1") and "geonodes" not in n, dry_savannah_tint=(0.80, 0.62, 0.38))
        if cliffs:
            for ci, (cx, cy, sc, rz) in enumerate(((-28, 78, 3.4, 15), (30, 82, 3.6, -20))):
                spawn_instance(f"ExileCliff_{ci}", cliffs[0], (cx, cy, 0.0), (0, 0, rz), sc, sink_z=2.5)
        if trees:
            for ti, (tx, ty, sc, rz) in enumerate(((-12, 42, 2.2, 22), (13, 45, 2.3, -44), (-16, 58, 2.5, 80), (17, 60, 2.4, -95))):
                spawn_instance(f"ExileTree_{ti}", trees[ti % len(trees)], (tx, ty, 0.0), (0, 0, rz), sc, sink_z=0.14)
        if grass:
            rng_g = random.Random(1010)
            for gi in range(220):
                gx = rng_g.uniform(-16.0, 16.0)
                gy = rng_g.uniform(22.0, 62.0)
                if abs(gx) < 2.2 and rng_g.random() < 0.85:
                    continue
                spawn_instance(f"ExileGrass_{gi}", grass[gi % len(grass)], (gx, gy, 0.0), (0, 0, rng_g.uniform(0, 360)), rng_g.uniform(2.2, 3.2), sink_z=0.04)

    # Àjàká DE COSTAS (rot_z = 180° -> caminha para +Y, afastando-se a 14..20 m da câmera!)
    ajaka_arm, _ = load_ajaka(location=(0.0, 34.0, 0.0), rot_z_deg=180.0, tag="ExileAjaka")

    # Retrato 2.5D envelhecido do Rei Ọlọ́wù (y = -100)
    _build_portrait_card(scene, "Portrait25D_OlowuCard", PROJECT_ROOT / "assets_3d" / "portraits_25d" / "portrait_olowu.jpg", stage_y=-100.0)

    return {
        "sky_mix": sky_mix, "bg": bg, "sun": sun_o,
        "b_light": b_light, "flame_map": flame_map,
        "ajaka": ajaka_arm, "fog": fog,
    }


def main():
    args = parse_args()
    cam_path = (PROJECT_ROOT / args.camera).resolve()
    cam_data = ensure_cena10_camera_json(cam_path)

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

    h = build_cena10_world(scene)
    apply_estilo_md_compositor(scene, vignette_strength=0.19)

    cam_d = bpy.data.cameras.new("Cena10Cam")
    cam_d.sensor_width = 36.0
    cam_d.clip_start = 0.1
    cam_d.clip_end = 300.0
    cam_obj = bpy.data.objects.new("Cena10Cam", cam_d)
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
    print(f"[Cena 10 Ọlọ́wù & Exílio de Àjàká] Renderizando {len(selected)} frame(s) ({args.quality}, {scene.cycles.samples} smp)...", flush=True)

    for fr in selected:
        fnum = fr["frame"]
        t_sec = fr["t"]
        scene.frame_set(fnum)

        h["flame_map"].inputs["Location"].default_value = (0.0, 0.0, -t_sec * 1.9)
        flicker = 0.88 + 0.16 * math.sin(t_sec * 11.0) + 0.07 * math.cos(t_sec * 17.5)

        if fnum <= 288:
            # Plano 1: Retrato 2.5D Ọlọ́wù
            scene.view_settings.exposure = 0.0
            h["fog"].hide_render = True
            cam_d.dof.use_dof = False
        elif fnum <= 504:
            # Plano 2: Conselho noturno ao braseiro (chefes DE COSTAS em silhueta escura!)
            scene.view_settings.exposure = -0.15
            h["sky_mix"].inputs["Factor"].default_value = 0.92
            h["bg"].inputs["Strength"].default_value = 0.22
            h["sun"].data.energy = 0.0
            h["b_light"].data.energy = 320.0 * flicker
            h["fog"].hide_render = True
            cam_d.dof.use_dof = True
            cam_d.dof.focus_distance = 7.6
            cam_d.dof.aperture_fstop = 2.2
        else:
            # Plano 3: Exílio de Àjàká (DE COSTAS caminhando devagar para longe na neblina dourada!)
            t_ex = (fnum - 505) / 24.0
            h["ajaka"].location.y = 33.5 + t_ex * 0.55
            h["ajaka"].location.z = 0.025 * abs(math.sin(t_ex * 3.8))
            scene.view_settings.exposure = -0.14
            h["sky_mix"].inputs["Factor"].default_value = 0.0
            h["bg"].inputs["Strength"].default_value = 0.44
            h["sun"].data.energy = 6.2
            h["b_light"].data.energy = 0.0
            h["fog"].hide_render = False
            cam_d.dof.use_dof = False

        bpy.context.view_layer.update()
        cam_d.lens = float(fr["focal_mm"])
        aim_camera(cam_obj, location=Vector(fr["pos_blender"]), target=Vector(fr["target_blender"]), focal_mm=float(fr["focal_mm"]))
        scene.render.filepath = str(out_dir / f"frame_{fnum:06d}.png")
        bpy.ops.render.render(write_still=True)
        print(f"  [OK] Frame {fnum:04d} ({fr['shot']})", flush=True)


if __name__ == "__main__":
    main()

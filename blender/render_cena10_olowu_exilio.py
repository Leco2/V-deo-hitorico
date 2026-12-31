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
    load_ph_model_prototypes,
    make_multilayer_oyo_stone_mud_material,
    make_oyo_palace_mural_wall_material,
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
        data = json.loads(cam_path.read_text(encoding="utf-8"))
        if data.get("version") == "v2_orbital_brazier":
            return data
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
            # PLANO 2 (12–21 s): Arco cinematográfico semi-orbital 46° atrás dos chefes DE COSTAS ao redor do braseiro!
            shot = "shot_02_conselho_orbital_braseiro"
            u = (f - 289) / 215.0
            ease = u * u * (3.0 - 2.0 * u)
            ang = math.radians(-23.0 + 46.0 * ease)
            rad = 8.0 - 1.1 * ease
            px = math.sin(ang) * rad
            py = 2.2 - math.cos(ang) * rad
            pz = 1.42 + 0.24 * ease
            pos = [px, py, pz]
            tgt = [0.0, 2.2, 1.32]
            focal = 42.0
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
    data = {"scene": "cena10_olowu_exilio", "version": "v2_orbital_brazier", "fps": fps, "total_frames": total_frames, "duration_s": 34.0, "frames": frames}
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


def _make_brazier_coal_mat(name="CouncilBrazierCoals"):
    mat = bpy.data.materials.new(name)
    if hasattr(mat, "use_nodes"):
        mat.use_nodes = True
    bsdf = find_node(mat.node_tree.nodes, "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.04, 0.02, 0.015, 1.0)
    set_input(bsdf, "Roughness", 0.92)
    set_input(bsdf, "Emission Color", (1.0, 0.16, 0.015, 1.0))
    set_input(bsdf, "Emission Strength", 2.4)
    return mat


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

    # === ZONA PLANO 2 (y = 0): CONSELHO NOTURNO — BRASEIRO MANTAFLOW OPENVDB BLACKBODY + CHEFES DE COSTAS! ===
    bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.14, depth=0.92, location=(0.0, 2.2, 0.46))
    bpy.context.active_object.data.materials.append(iron_mat)
    bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=0.20, radius2=0.44, depth=0.28, location=(0.0, 2.2, 1.00))
    bpy.context.active_object.data.materials.append(iron_mat)

    # Leito de brasas reais dentro da tigela de ferro
    coal_mat = _make_brazier_coal_mat()
    bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=8, radius=0.36, location=(0.0, 2.2, 1.08))
    coals = bpy.context.active_object
    coals.name = "CouncilBrazierCoals"
    coals.scale = (1.0, 1.0, 0.28)
    coals.data.materials.append(coal_mat)

    # Simulação física real Mantaflow OpenVDB Blackbody saindo da tigela do braseiro (ZERO cone estático!)
    vdb_files = find_vdb_sequence()
    vdb_mat = make_mantaflow_blackbody_material(
        name="CouncilMantaflowBlackbody",
        smoke_density=2.6,
        blackbody_intensity=12.0,
        temperature_k=1950.0,
    )
    brazier_vdb = spawn_vdb_fire_instance(
        scene,
        name="CouncilBrazierVDBFire",
        location=(0.0, 2.2, 1.04),
        vdb_files=vdb_files,
        mat=vdb_mat,
        scale=0.46,
        rot_z_deg=18.0,
        frame_offset=12,
    )

    b_ld = bpy.data.lights.new("CouncilBrazierLight", type="POINT")
    b_ld.energy = 240.0
    b_ld.color = (1.0, 0.40, 0.08)
    b_ld.shadow_soft_size = 0.22
    b_light = bpy.data.objects.new("CouncilBrazierLight", b_ld)
    scene.collection.objects.link(b_light)
    b_light.location = Vector((0.0, 2.2, 1.55))

    # Muro sagrado do palácio de Ọ̀yọ́ ao fundo do conselho noturno (y = 6.8) pintado em branco efun e marrom com guerreiros!
    palace_mural_mat = make_oyo_palace_mural_wall_material("CouncilPalaceMural2K", uv_scale=(1.0, 1.0, 1.0), darken=0.86)
    import bmesh as _bm10
    bm_mw = _bm10.new()
    _bm10.ops.create_cube(bm_mw, size=1.0)
    _bm10.ops.subdivide_edges(bm_mw, edges=bm_mw.edges, cuts=8, use_grid_fill=True)
    rng_mw = random.Random(1009)
    for v in bm_mw.verts:
        vx = v.co.x * 16.0
        vy = v.co.y * 0.78
        vz = (v.co.z + 0.5) * 4.4
        if vz > 3.8:
            vz += 0.14 * math.sin(vx * 0.9) + rng_mw.uniform(-0.06, 0.06)
        vy += rng_mw.uniform(-0.02, 0.02)
        v.co = Vector((vx, vy, vz))
    _bm10.ops.recalc_face_normals(bm_mw, faces=bm_mw.faces)
    m_mw = bpy.data.meshes.new("CouncilSacredMuralWallMesh")
    bm_mw.to_mesh(m_mw)
    bm_mw.free()
    # UV frontal explícito (guerreiros 100% em pé e na proporção real 2:1!)
    uv_mw = m_mw.uv_layers.new(name="UVMap")
    for poly in m_mw.polygons:
        for li in poly.loop_indices:
            co = m_mw.vertices[m_mw.loops[li].vertex_index].co
            uv_mw.data[li].uv = ((co.x + 8.0) / 8.0, co.z / 4.2)
    for p in m_mw.polygons:
        p.use_smooth = True
    mural_wall = bpy.data.objects.new("CouncilSacredMuralWall", m_mw)
    scene.collection.objects.link(mural_wall)
    mural_wall.location = Vector((0.0, 6.8, 0.0))
    mural_wall.data.materials.append(palace_mural_mat)
    # Muralhas laterais de barro emoldurando o pátio
    for wi, wx in enumerate((-11.5, 11.5)):
        w_bg = build_ruined_odi_wall(location=(wx, 7.2, -0.15), with_roots=False, seed=1001 + wi, mud_mat=wall_mat, root_mat=None, include_procedural_grass=False)
        w_bg.scale = Vector((1.1, 1.2, 1.4))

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
        "b_light": b_light, "brazier_vdb": brazier_vdb,
        "ajaka": ajaka_arm, "fog": fog,
    }


def main():
    args = parse_args()
    cam_path = (PROJECT_ROOT / args.camera).resolve()
    cam_data = ensure_cena10_camera_json(cam_path)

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

        update_vdb_fire_frame(h["brazier_vdb"], fnum)
        flicker = 0.86 + 0.18 * math.sin(t_sec * 11.0) + 0.08 * math.cos(t_sec * 17.5)

        if fnum <= 288:
            # Plano 1: Retrato 2.5D Ọlọ́wù
            scene.view_settings.exposure = 0.0
            h["fog"].hide_render = True
            h["brazier_vdb"]["obj"].hide_render = True
            cam_d.dof.use_dof = False
        elif fnum <= 504:
            # Plano 2: Conselho noturno ao braseiro Mantaflow VDB Blackbody (chefes DE COSTAS em silhueta!)
            scene.view_settings.exposure = -0.14
            h["sky_mix"].inputs["Factor"].default_value = 0.92
            h["bg"].inputs["Strength"].default_value = 0.22
            h["sun"].data.energy = 0.0
            h["b_light"].data.energy = 240.0 * flicker
            h["fog"].hide_render = True
            h["brazier_vdb"]["obj"].hide_render = False
            cam_d.dof.use_dof = True
            cam_d.dof.focus_distance = 7.6
            cam_d.dof.aperture_fstop = 2.4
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
            h["brazier_vdb"]["obj"].hide_render = True
            cam_d.dof.use_dof = False

        bpy.context.view_layer.update()
        cam_d.lens = float(fr["focal_mm"])
        aim_camera(cam_obj, location=Vector(fr["pos_blender"]), target=Vector(fr["target_blender"]), focal_mm=float(fr["focal_mm"]))
        scene.render.filepath = str(out_dir / f"frame_{fnum:06d}.png")
        bpy.ops.render.render(write_still=True)
        print(f"  [OK] Frame {fnum:04d} ({fr['shot']})", flush=True)


if __name__ == "__main__":
    main()

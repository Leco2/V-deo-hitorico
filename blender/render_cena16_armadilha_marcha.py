"""
Cena 16 Oficial — BLOCO 04: A Armadilha Política na Corte e a Marcha de Gbonka até Ẹdẹ (35 s = 840 frames @ 24 fps).
Parágrafos 4 e 5 (81 palavras ÷ 2,4 = 33,8 s -> 35 s exatos!):
- 100% Blender 3D Cycles (ZERO livro, ZERO poeira dourada, ZERO cone de fogo estático!).
- Plano 1 (0–17 s • f1–408): Bastidores noturnos da corte real — arco semi-orbital 50° atrás de Ṣàngó
  DE COSTAS diante de dois generais nas sombras com braseiro físico Mantaflow OpenVDB iluminando o
  muro sagrado pintado em branco *efun* e marrom!
- Plano 2 (17–35 s • f409–840): Voo Aéreo 3D panorâmico com horizonte aberto (escarpas rochosas 3-escalas 2K
  firmes, estrada de terra rachada larga, céu crepuscular) acompanhando Gbonka e 6 cavaleiros 3D reais
  (`Horse_animated.glb` com `WELD+SUBSURF`) NAS SOMBRAS marchando rumo à fronteira de Ẹdẹ!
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

from assets_bloco04 import build_painted_palace_wall_segment, make_charred_ember_coal_mat
from cycles_utils import aim_camera, configure_cycles, find_node, reset_scene, set_input
from load_character_blend import load_alaafin_sango, load_soldado_eso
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
    make_oyo_palace_mural_wall_material,
    make_ph_pbr_material,
    make_scratched_metal_ph_material,
    polyhaven_ready,
    spawn_instance,
)
from render_cena09_trono_ajaka import (
    _build_real_3d_horse_caravan,
    _make_blended_savannah_road_terrain_mat,
    _make_crisp_3scale_rock_cliff_mat,
    _river_x_from_y,
    _road_dist,
    _road_xy_from_u,
    _terrain_height,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--camera", default="scenes/cena16_armadilha_marcha/camera.json")
    p.add_argument("--out-dir", default="output/cena16_armadilha")
    p.add_argument("--quality", choices=["still-low", "video-low", "final", "final-1080p"], default="final")
    p.add_argument("--samples", type=int, default=22)
    p.add_argument("--frames", default=None)
    p.add_argument("--start-frame", type=int, default=None)
    p.add_argument("--end-frame", type=int, default=None)
    return p.parse_args(argv)


def ensure_cena16_camera_json(cam_path: Path):
    if cam_path.exists():
        data = json.loads(cam_path.read_text(encoding="utf-8"))
        if data.get("version") == "v2_b04_distant_aerial_march":
            return data
    cam_path.parent.mkdir(parents=True, exist_ok=True)
    fps = 24
    total_frames = 840  # 35,0 s
    frames = []
    for f in range(1, total_frames + 1):
        t = (f - 1) / float(fps)
        if f <= 408:
            # PLANO 1 (0–17 s): Arco semi-orbital suave de 40° nos bastidores noturnos da corte ao redor do braseiro Mantaflow!
            shot = "shot_01_bastidores_corte_armadilha"
            u = (f - 1) / 407.0
            ease = u * u * (3.0 - 2.0 * u)
            ang = math.radians(-20.0 + 40.0 * ease)
            rad = 7.6 - 1.0 * ease
            px = math.sin(ang) * rad
            py = 2.0 - math.cos(ang) * rad
            pz = 1.50 + 0.22 * ease
            pos = [px, py, pz]
            tgt = [0.0, 2.5, 1.38]
            focal = 42.0
        else:
            # PLANO 2 (17–35 s): Voo Aéreo 3D ALTO E DISTANTE (>34 m dos cavaleiros -> 100% silhueta na estrada, NUNCA perto!)
            shot = "shot_02_voo_aereo_distante_marcha_gbonka"
            u = (f - 409) / 431.0
            ease = u * u * (3.0 - 2.0 * u)
            px = -22.0 + 26.0 * ease
            py = 158.0 + 30.0 * ease
            pz = 15.2 - 1.8 * ease
            tx = 12.0 + 26.0 * ease
            ty = 235.0 + 38.0 * ease
            tz = 5.5
            pos = [px, py, pz]
            tgt = [tx, ty, tz]
            focal = 34.0

        frames.append({
            "frame": f, "t": round(t, 4), "shot": shot,
            "cut": f == 409,
            "pos_blender": [round(x, 4) for x in pos],
            "target_blender": [round(x, 4) for x in tgt],
            "focal_mm": focal,
        })
    data = {"scene": "cena16_armadilha_marcha", "version": "v2_b04_distant_aerial_march", "fps": fps, "total_frames": total_frames, "duration_s": 35.0, "frames": frames}
    cam_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return data


def build_cena16_world(scene):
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
            mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(150.0))
            nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
            env = nt.nodes.new("ShaderNodeTexEnvironment")
            env.image = _load_image(hpath, colorspace="Linear Rec.709")
            nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
            sky_src = env.outputs["Color"]

    sky_mix = nt.nodes.new("ShaderNodeMix")
    sky_mix.data_type = "RGBA"
    sky_mix.inputs[7].default_value = (0.012, 0.022, 0.040, 1.0)
    if sky_src is not None:
        nt.links.new(sky_src, sky_mix.inputs[6])
    else:
        sky_mix.inputs[6].default_value = (0.36, 0.24, 0.16, 1.0)
    nt.links.new(sky_mix.outputs[2], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.24
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # === PALCO 1 (Y = 0): BASTIDORES NOTURNOS DA CORTE (MURO PINTADO + BRASEIRO MANTAFLOW + ṢÀNGÓ DE COSTAS) ===
    bpy.ops.mesh.primitive_plane_add(size=40.0, location=(0.0, 0.0, 0.0))
    fl = bpy.context.active_object
    if polyhaven_ready():
        fmat = make_ph_pbr_material("red_laterite_soil_stones", name="CourtFloor16_2K", uv_scale=(12.0, 12.0, 1.0), tint_rgb=(0.56, 0.32, 0.18), tint_fac=0.55, rough_add=0.20, normal_strength=1.4, disp_scale=0.0)
        fl.data.materials.append(fmat)

    mural_mat = make_oyo_palace_mural_wall_material("Court16WarriorMural2K", uv_scale=(1.0, 1.0, 1.0), darken=0.84)
    build_painted_palace_wall_segment(scene, "CourtBackMural", (0.0, 6.8, 0.0), length=18.0, height=4.6, rot_z_deg=0.0, mat=mural_mat, seed=1601)

    iron_mat = make_scratched_metal_ph_material("Court16BrazierIron", brass=False) if polyhaven_ready() else bpy.data.materials.new("IFB")
    coal_mat = make_charred_ember_coal_mat("Court16Coals")
    bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.14, depth=0.92, location=(0.0, 2.2, 0.46))
    bpy.context.active_object.data.materials.append(iron_mat)
    bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=0.20, radius2=0.44, depth=0.28, location=(0.0, 2.2, 1.00))
    bpy.context.active_object.data.materials.append(iron_mat)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.35, location=(0.0, 2.2, 1.06))
    co = bpy.context.active_object; co.scale = (1.0, 1.0, 0.25); co.data.materials.append(coal_mat)

    vdb_files = find_vdb_sequence()
    vdb_mat = make_mantaflow_blackbody_material("Court16MantaflowFire", smoke_density=2.8, blackbody_intensity=12.5, temperature_k=1950.0)
    brazier_vdb = spawn_vdb_fire_instance(scene, "Court16VDBFire", (0.0, 2.2, 1.04), vdb_files, vdb_mat, scale=0.48, rot_z_deg=22.0, frame_offset=18)

    b_ld = bpy.data.lights.new("Court16FireLight", type="POINT")
    b_ld.energy = 260.0
    b_ld.color = (1.0, 0.40, 0.08)
    b_ld.shadow_soft_size = 0.24
    b_light = bpy.data.objects.new("Court16FireLight", b_ld)
    scene.collection.objects.link(b_light)
    b_light.location = Vector((0.0, 2.2, 1.62))

    # Ṣàngó DE COSTAS no primeiro plano sombrio dando a ordem a 2 comandantes em silhueta escura!
    load_alaafin_sango(location=(-1.45, -1.25, 0.0), rot_z_deg=155.0, tag="Court16SangoBack")
    load_soldado_eso(location=(1.65, -0.95, 0.0), rot_z_deg=-148.0, tag="Court16GbonkaOrder", hide_fur_for_distant=True, variant=0)
    load_soldado_eso(location=(-2.65, 1.45, 0.0), rot_z_deg=126.0, tag="Court16NobleL", hide_fur_for_distant=True, variant=1)
    load_soldado_eso(location=(2.65, 1.55, 0.0), rot_z_deg=-126.0, tag="Court16NobleR", hide_fur_for_distant=True, variant=0)

    # === PALCO 2 (Y = 180): VOO AÉREO 3D — MARCHA DE GBONKA RUMO A ẸDẸ (HORIZONTE ABERTO + CAVALEIROS NAS SOMBRAS!) ===
    y_c = 180.0
    sun_ld = bpy.data.lights.new("MarchTwilightSun", type="SUN")
    sun_ld.energy = 5.6
    sun_ld.color = (1.0, 0.66, 0.34)  # Crepúsculo dramático alaranjado-âmbar em contraluz!
    sun_ld.angle = math.radians(1.6)
    sun_o = bpy.data.objects.new("MarchTwilightSun", sun_ld)
    scene.collection.objects.link(sun_o)
    sun_o.rotation_euler = Euler((math.radians(76.0), 0.0, math.radians(156.0)), "XYZ")

    bpy.ops.mesh.primitive_grid_add(x_subdivisions=140, y_subdivisions=140, size=460.0, location=(0.0, y_c, 0.0))
    terr = bpy.context.active_object
    m_t = terr.data
    road_col = m_t.color_attributes.new(name="RoadMask", type="BYTE_COLOR", domain="CORNER")
    v_road = []
    for v in m_t.vertices:
        z_t = _terrain_height(v.co.x, v.co.y)
        d_rd = _road_dist(v.co.x, v.co.y)
        if d_rd < 4.2:
            z_t -= 0.16 * math.exp(-((d_rd / 2.4) ** 2))
        v.co.z = z_t
        v_road.append(max(0.0, min(1.0, 1.0 - max(0.0, d_rd - 2.2) / 2.4)))
    for poly in m_t.polygons:
        poly.use_smooth = True
        for li in poly.loop_indices:
            mk = v_road[m_t.loops[li].vertex_index]
            road_col.data[li].color = (mk, mk, mk, 1.0)
    terr.data.materials.append(_make_blended_savannah_road_terrain_mat("MarchRoadBlended2K", use_road_mask=True))

    bpy.ops.mesh.primitive_plane_add(size=420.0, location=(0.0, y_c, -1.35))
    riv = bpy.context.active_object
    w_mat = bpy.data.materials.new("MarchRiverMat")
    if hasattr(w_mat, "use_nodes"):
        w_mat.use_nodes = True
    wbsdf = find_node(w_mat.node_tree.nodes, "BSDF_PRINCIPLED")
    wbsdf.inputs["Base Color"].default_value = (0.045, 0.054, 0.052, 1.0)
    set_input(wbsdf, "Roughness", 0.22)
    riv.data.materials.append(w_mat)

    caravan = _build_real_3d_horse_caravan(scene, y_c)
    crisp_rock = _make_crisp_3scale_rock_cliff_mat("MarchCliffRock3Scale2K")
    if polyhaven_ready():
        cliffs = load_ph_model_prototypes("namaqualand_cliff_01", name_filter=lambda n: n.endswith("_LOD1"))
        if not cliffs:
            cliffs = load_ph_model_prototypes("namaqualand_cliff_01", name_filter=lambda n: n.endswith("_LOD2"))
        for cp in cliffs:
            mc = cp[0] if isinstance(cp, tuple) else getattr(cp, "data", cp)
            if mc and hasattr(mc, "materials"):
                mc.materials.clear()
                mc.materials.append(crisp_rock)
        trees = load_ph_model_prototypes("searsia_burchellii", name_filter=lambda n: n.endswith("_LOD2") and ("medium" in n or "small" in n), dry_savannah_tint=(0.64, 0.48, 0.30))
        grass = load_ph_model_prototypes("grass_medium_01", name_filter=lambda n: ("tall_" in n or "med_" in n) and n.endswith("_LOD1") and "geonodes" not in n, dry_savannah_tint=(0.72, 0.54, 0.32))
        if cliffs:
            for ci, (cx, cy_l, sc, rz) in enumerate(((-78, 108, 5.2, 22), (82, 105, 5.8, -34), (44, 48, 2.8, -55), (-46, 56, 2.6, 38))):
                spawn_instance(f"MarchCliff_{ci}", cliffs[0], (cx, y_c + cy_l, _terrain_height(cx, cy_l)), (0, 0, rz), sc, sink_z=8.5 if sc > 4.0 else 3.2)
            rng_rb = random.Random(1682)
            for rbi in range(30):
                ry_r = rng_rb.uniform(-16.0, 96.0)
                side = -1.0 if (rbi % 2 == 0) else 1.0
                rx_r = _river_x_from_y(ry_r) + side * rng_rb.uniform(5.2, 7.6)
                if _road_dist(rx_r, ry_r) < 5.0:
                    continue
                spawn_instance(f"MarchRiverRock_{rbi}", cliffs[0], (rx_r, y_c + ry_r, _terrain_height(rx_r, ry_r)), (0, 0, rng_rb.uniform(0, 360)), rng_rb.uniform(0.32, 0.72), sink_z=0.35)
        rng_t = random.Random(1677)
        if trees:
            for ti in range(85):
                tx, ty_l = rng_t.uniform(-75.0, 88.0), rng_t.uniform(-22.0, 118.0)
                if _road_dist(tx, ty_l) < 5.2:
                    continue
                tz = _terrain_height(tx, ty_l)
                if tz >= -1.05:
                    spawn_instance(f"MarchTree_{ti}", trees[ti % len(trees)], (tx, y_c + ty_l, tz), (0, 0, rng_t.uniform(0, 360)), rng_t.uniform(1.9, 3.3), sink_z=0.18)
        if grass:
            for gi in range(480):
                gx, gy_l = rng_t.uniform(-52.0, 68.0), rng_t.uniform(-20.0, 108.0)
                if _road_dist(gx, gy_l) < 2.8:
                    continue
                gz = _terrain_height(gx, gy_l)
                if gz >= -1.20:
                    spawn_instance(f"MarchGrass_{gi}", grass[gi % len(grass)], (gx, y_c + gy_l, gz), (0, 0, rng_t.uniform(0, 360)), rng_t.uniform(2.6, 4.2), sink_z=0.06)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, y_c + 125.0, 18.0))
    fog = bpy.context.active_object
    fog.scale = (360.0, 150.0, 44.0)
    fmat = bpy.data.materials.new("MarchHazeMat")
    if hasattr(fmat, "use_nodes"):
        fmat.use_nodes = True
    fnt = fmat.node_tree; fnt.nodes.clear()
    fout = fnt.nodes.new("ShaderNodeOutputMaterial")
    vol = fnt.nodes.new("ShaderNodeVolumeScatter")
    vol.inputs["Color"].default_value = (0.86, 0.62, 0.42, 1.0)
    vol.inputs["Density"].default_value = 0.0014
    vol.inputs["Anisotropy"].default_value = 0.72
    fnt.links.new(vol.outputs["Volume"], fout.inputs["Volume"])
    fog.data.materials.append(fmat)
    fog.visible_shadow = False

    return {
        "sky_mix": sky_mix, "bg": bg, "sun": sun_o,
        "b_light": b_light, "brazier_vdb": brazier_vdb,
        "caravan": caravan, "fog": fog, "y_c": y_c,
    }


def main():
    args = parse_args()
    cam_path = (PROJECT_ROOT / args.camera).resolve()
    cam_data = ensure_cena16_camera_json(cam_path)

    scene = reset_scene()
    configure_cycles(scene, quality=args.quality, samples=args.samples, exposure=-0.14)
    scene.cycles.volume_bounces = 0
    scene.cycles.volume_step_rate = 2.6
    scene.cycles.volume_max_steps = 32
    scene.cycles.max_bounces = 5
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.use_auto_tile = True
    scene.cycles.tile_size = 512

    h = build_cena16_world(scene)
    apply_estilo_md_compositor(scene, vignette_strength=0.19)

    cam_d = bpy.data.cameras.new("Cena16Cam")
    cam_d.sensor_width = 36.0
    cam_d.clip_start = 0.1
    cam_d.clip_end = 500.0
    cam_obj = bpy.data.objects.new("Cena16Cam", cam_d)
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
    print(f"[Cena 16 Armadilha Política & Marcha] Renderizando {len(selected)} frame(s) ({args.quality}, {scene.cycles.samples} smp)...", flush=True)

    for fr in selected:
        fnum = fr["frame"]
        t_sec = fr["t"]
        scene.frame_set(fnum)
        flicker = 0.88 + 0.16 * math.sin(t_sec * 11.5) + 0.07 * math.cos(t_sec * 18.0)

        if fnum <= 408:
            update_vdb_fire_frame(h["brazier_vdb"], fnum)
            h["brazier_vdb"]["obj"].hide_render = False
            h["fog"].hide_render = True
            h["sky_mix"].inputs["Factor"].default_value = 0.94
            h["bg"].inputs["Strength"].default_value = 0.22
            h["sun"].data.energy = 0.0
            h["b_light"].data.energy = 260.0 * flicker
        else:
            t_m = (fnum - 409) / 24.0
            h["brazier_vdb"]["obj"].hide_render = True
            h["fog"].hide_render = False
            h["sky_mix"].inputs["Factor"].default_value = 0.0
            h["bg"].inputs["Strength"].default_value = 0.44
            h["sun"].data.energy = 5.6
            h["b_light"].data.energy = 0.0
            y_c = h["y_c"]
            for root_u, ui in h["caravan"]:
                u_c = 0.28 + (ui * 0.042) + t_m * 0.015
                rx, ry_l = _road_xy_from_u(u_c)
                rx2, ry_l2 = _road_xy_from_u(min(0.99, u_c + 0.02))
                root_u.location = Vector((rx + (0.75 if ui % 2 else -0.75), y_c + ry_l, _terrain_height(rx, ry_l)))
                root_u.rotation_euler = Euler((0.0, 0.0, math.atan2(ry_l2 - ry_l, rx2 - rx)), "XYZ")

        bpy.context.view_layer.update()
        cam_d.lens = float(fr["focal_mm"])
        aim_camera(cam_obj, location=Vector(fr["pos_blender"]), target=Vector(fr["target_blender"]), focal_mm=float(fr["focal_mm"]))
        scene.render.filepath = str(out_dir / f"frame_{fnum:06d}.png")
        bpy.ops.render.render(write_still=True)
        print(f"  [OK] Frame {fnum:04d} ({fr['shot']})", flush=True)


if __name__ == "__main__":
    main()

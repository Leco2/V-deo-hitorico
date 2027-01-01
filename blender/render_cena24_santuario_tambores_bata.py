"""
Cena 24 Oficial (ENCERRAMENTO DO BLOCO 05!) — O Santuário de Kòso e os Tambores do Amanhecer (22,5 s = 540 frames @ 24 fps).
Consulta estilo.md + AGENTS.md:
- Plano 1 (3:31–3:42 • f1–264 | 11,0 s): O lugar chamado Kòso transformado em santuário sagrado sob luz dourada
  do amanhecer (~4.076 K); Grande Árvore de Karité + altar limpo de pedra/laterita + comitiva real em silhueta
  distante DE COSTAS prestando reverência; crane-up poético lento!
- Plano 2 (3:42–3:53,5 • f265–540 | 11,5 s): Corte seco para o interior do Palácio Imperial ao nascer do sol;
  feixes de luz dourada rasante volumétrica entre pilares entalhados de Iroko e muro pintado branco/marrom
  iluminando em dolly-in macro 85 mm os Tambores Sagrados Bàtá de Kòso! Encerra em corte seco limpo.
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

from assets_bloco04 import build_painted_palace_wall_segment
from assets_bloco05 import (
    aim_obj_at,
    animate_karite_wind_leaves,
    build_bata_drums_ensemble,
    build_koso_sacred_shrine_altar,
    build_sacred_karite_tree,
    make_potsherd_pavement_material,
    spawn_ph_obj,
    spawn_unarmed_yoruba_citizen,
)
from assets_oyo import build_carved_opon_pillar
from cycles_utils import aim_camera, configure_cycles, reset_scene
from load_character_blend import load_ajaka, load_soldado_eso, pose_bone_euler
from polyhaven_oyo import (
    PH_ROOT,
    _load_image,
    apply_estilo_md_compositor,
    load_ph_model_prototypes,
    make_oyo_palace_mural_wall_material,
    make_ph_pbr_material,
    make_weathered_wood_ph_material,
    polyhaven_ready,
    spawn_instance,
)
from render_cena09_trono_ajaka import _make_blended_savannah_road_terrain_mat

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--camera", default="scenes/cena24_santuario_bata/camera.json")
    p.add_argument("--out-dir", default="output/cena24_santuario_bata")
    p.add_argument("--quality", choices=["still-low", "video-low", "final", "final-1080p"], default="final")
    p.add_argument("--samples", type=int, default=22)
    p.add_argument("--frames", default=None)
    p.add_argument("--start-frame", type=int, default=None)
    p.add_argument("--end-frame", type=int, default=None)
    return p.parse_args(argv)


def ensure_cena24_camera_json(cam_path: Path):
    if cam_path.exists():
        data = json.loads(cam_path.read_text(encoding="utf-8"))
        if data.get("version") == "v2_b05_koso_dawn_bata":
            return data
    cam_path.parent.mkdir(parents=True, exist_ok=True)
    fps = 24
    total_frames = 540  # 22,5 s -> fecha exatos 233,5 s = 5.604 frames no Bloco 05!
    frames = []
    for f in range(1, total_frames + 1):
        t = (f - 1) / float(fps)
        if f <= 264:
            # PLANO 1 (3:31–3:42): Crane-up poético no Santuário de Kòso ao amanhecer (~4.076 K)!
            shot = "shot_01_santuario_koso_amanhecer"
            u = (f - 1) / 263.0
            ease = u * u * (3.0 - 2.0 * u)
            pos = [-2.2 + 3.4 * ease, -14.8 - 2.6 * ease, 1.85 + 4.4 * ease]
            tgt = [0.0, 4.8, 2.2 + 2.0 * ease]
            focal = 36.0
        else:
            # PLANO 2 (3:42–3:53,5): Dolly-in macro 85 mm nos Tambores Sagrados Bàtá + feixes de sol entre pilares de Iroko!
            shot = "shot_02_tambores_bata_amanhecer_macro"
            u = (f - 265) / 275.0
            ease = u * u * (3.0 - 2.0 * u)
            pos = [139.58 + 0.34 * ease, -3.38 + 0.62 * ease, 0.88 - 0.10 * ease]
            tgt = [140.0, 0.04, 0.28]
            focal = 85.0

        frames.append({
            "frame": f, "t": round(t, 4), "shot": shot,
            "cut": f == 265,
            "pos_blender": [round(x, 4) for x in pos],
            "target_blender": [round(x, 4) for x in tgt],
            "focal_mm": focal,
        })
    data = {"scene": "cena24_santuario_bata", "version": "v2_b05_koso_dawn_bata", "fps": fps, "total_frames": total_frames, "duration_s": 22.5, "frames": frames}
    cam_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return data


def _add_sunbeam_haze(scene, name, center, size, density=0.018):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=center)
    box = bpy.context.active_object
    box.name = name
    box.scale = size
    bpy.ops.object.transform_apply(scale=True)
    mat = bpy.data.materials.new(f"{name}_VolMat")
    if hasattr(mat, "use_nodes"):
        mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.86, 0.72, 0.54, 1.0)
    vol.inputs["Anisotropy"].default_value = 0.65
    vol.inputs["Density"].default_value = density
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    box.data.materials.append(mat)
    box.visible_shadow = False
    return box


def build_cena24_world(scene):
    world = scene.world
    if hasattr(world, "use_nodes"):
        world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")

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
            nt.links.new(env.outputs["Color"], bg.inputs["Color"])
        else:
            bg.inputs["Color"].default_value = (0.48, 0.34, 0.20, 1.0)
    bg.inputs["Strength"].default_value = 0.44
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Sol dourado rasante do amanhecer (~4.076 K, elevação 18°!)
    dawn_ld = bpy.data.lights.new("KosoDawnSun", type="SUN")
    dawn_ld.energy = 6.4
    dawn_ld.color = (1.0, 0.72, 0.38)
    dawn_ld.angle = math.radians(1.4)
    dawn_o = bpy.data.objects.new("KosoDawnSun", dawn_ld)
    scene.collection.objects.link(dawn_o)
    dawn_o.rotation_euler = Euler((math.radians(74.0), 0.0, math.radians(136.0)), "XYZ")

    # === PALCO 1 (X = 0): SANTUÁRIO SAGRADO DE KÒSO AO AMANHECER ===
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=80, y_subdivisions=80, size=180.0, location=(0.0, 12.0, 0.0))
    terr = bpy.context.active_object
    for v in terr.data.vertices:
        d = math.hypot(v.co.x, v.co.y + 12.0 - 5.0)
        flat = min(1.0, max(0.0, (d - 11.0) / 16.0))
        v.co.z = flat * (0.9 * math.sin(v.co.x * 0.04 + v.co.y * 0.03) + 0.5 * math.cos(v.co.x * 0.09))
    for p in terr.data.polygons:
        p.use_smooth = True
    terr.data.materials.append(_make_blended_savannah_road_terrain_mat("KosoDawnSoil2K", use_road_mask=False))

    # Árvore Sagrada de Karité + Altar limpo de pedra/laterita aos pés da árvore!
    _, wind_leaves = build_sacred_karite_tree(scene, location=(0.0, 8.8, 0.0), scale=1.18, seed=2250)
    build_koso_sacred_shrine_altar(scene, location=(0.0, 3.6, 0.0))

    # Vegetação distante nas bordas da clareira de Kòso
    rng = random.Random(2424)
    if polyhaven_ready():
        trees = load_ph_model_prototypes("searsia_burchellii", dry_savannah_tint=(0.30, 0.28, 0.14))
        bushes = load_ph_model_prototypes("wild_rooibos_bush", dry_savannah_tint=(0.32, 0.26, 0.14))
        for i in range(18):
            ang = rng.uniform(-0.8, 3.9)
            rad = rng.uniform(22.0, 56.0)
            tx, ty = rad * math.cos(ang), 8.0 + rad * math.sin(ang)
            if trees:
                spawn_ph_obj(scene, trees[i % len(trees)], f"KosoBgTree_{i}", location=(tx, ty, 0.0), rot_z_deg=rng.uniform(0, 360), scale=rng.uniform(1.2, 2.0), sink_z=0.2)
        for i in range(18):
            side = -1 if i % 2 == 0 else 1
            bx, by = side * rng.uniform(8.5, 24.0), rng.uniform(-6.0, 22.0)
            if bushes:
                spawn_ph_obj(scene, bushes[i % len(bushes)], f"KosoBgBush_{i}", location=(bx, by, 0.0), rot_z_deg=rng.uniform(0, 360), scale=rng.uniform(0.8, 1.3), sink_z=0.05)

    # Comitiva real de 6 figuras em silhueta distante DE COSTAS prestando reverência diante do altar de Kòso!
    ritual_specs = [
        (-2.6, -2.4, 158.0, True),
        ( 0.0, -3.2, 180.0, True),
        ( 2.6, -2.4, 202.0, True),
        (-4.8, -4.2, 152.0, False),
        ( 4.8, -4.2, 208.0, False),
        ( 0.0, -5.8, 180.0, False),
    ]
    for ri, (rx, ry, rrz, bowed) in enumerate(ritual_specs):
        if ri in (3, 4):
            arm_r, _ = load_soldado_eso(location=(rx, ry, 0.0), rot_z_deg=rrz, scale=0.96, tag=f"KosoHonorGuard_{ri}", hide_fur_for_distant=True, variant=ri)
        else:
            arm_r, _ = spawn_unarmed_yoruba_citizen(location=(rx, ry, 0.0), rot_z_deg=rrz, scale=0.97, tag=f"KosoEnvoy_{ri}", variant=ri)
        if bowed:
            pose_bone_euler(arm_r, "spine_02", rx_deg=20.0, ry_deg=0.0, rz_deg=0.0)
            pose_bone_euler(arm_r, "head", rx_deg=22.0, ry_deg=0.0, rz_deg=0.0)

    haze_p1 = _add_sunbeam_haze(scene, "KosoDawnMist", (0.0, 5.0, 3.8), (44.0, 36.0, 8.0), density=0.014)

    # === PALCO 2 (X = 140): INTERIOR DO PALÁCIO IMPERIAL AO AMANHECER — PAVIMENTO CERÂMICO + MACRO 85 MM BÀTÁ ===
    bpy.ops.mesh.primitive_plane_add(size=24.0, location=(140.0, 0.0, 0.0))
    fl2 = bpy.context.active_object
    fl2.data.materials.append(make_potsherd_pavement_material("PalaceDawnPotsherd2K"))

    mural_mat = make_oyo_palace_mural_wall_material("PalaceDawnMural2K", uv_scale=(1.0, 1.0, 1.0), darken=0.84)
    wood_mat = make_weathered_wood_ph_material("PalaceDawnIroko2K") if polyhaven_ready() else bpy.data.materials.new("WFB")
    build_painted_palace_wall_segment(scene, "PalaceDawnWallBack", (140.0, 4.8, 0.0), length=14.0, height=4.6, mat=mural_mat, seed=2460)
    # Teto parcial com aberturas entre vigas para projetar feixes reais de luz solar rasante!
    for sx in (-3.2, -1.1, 1.1, 3.2):
        build_carved_opon_pillar(name=f"PalaceDawnPillar_{sx:+.1f}", height=4.4, parent=None, mat=wood_mat, loc=(140.0 + sx, 3.0, 0.0))

    # Tambores Sagrados Bàtá de Kòso em destaque heroico no centro!
    build_bata_drums_ensemble(scene, location=(140.0, 0.0, 0.0), scale=1.05)

    # Feixe de sol rasante real (SPOT estreito volumétrico ~4.076 K + preenchimento frio suave!)
    beam_ld = bpy.data.lights.new("BataDawnSunbeam", type="SPOT")
    beam_ld.energy = 1150.0
    beam_ld.color = (1.0, 0.72, 0.36)
    beam_ld.spot_size = math.radians(34.0)
    beam_ld.spot_blend = 0.45
    beam_ld.shadow_soft_size = 0.25
    beam_o = bpy.data.objects.new("BataDawnSunbeam", beam_ld)
    scene.collection.objects.link(beam_o)
    beam_o.location = Vector((144.2, -1.8, 2.85))
    aim_obj_at(beam_o, Vector((140.0, 0.0, 0.22)))

    fill_ld = bpy.data.lights.new("BataCoolFill", type="AREA")
    fill_ld.energy = 38.0
    fill_ld.color = (0.52, 0.68, 0.88)
    fill_ld.size = 2.6
    fill_o = bpy.data.objects.new("BataCoolFill", fill_ld)
    scene.collection.objects.link(fill_o)
    fill_o.location = Vector((137.2, -1.5, 2.2))
    aim_obj_at(fill_o, Vector((140.0, 0.0, 0.22)))

    haze_p2 = _add_sunbeam_haze(scene, "PalaceDawnSunbeamHaze", (140.5, 0.8, 1.5), (10.0, 8.5, 3.6), density=0.024)

    return {
        "bg": bg, "dawn_o": dawn_o, "wind_leaves": wind_leaves,
        "haze_p1": haze_p1, "haze_p2": haze_p2, "beam_o": beam_o, "fill_o": fill_o,
    }


def main():
    args = parse_args()
    cam_path = (PROJECT_ROOT / args.camera).resolve()
    out_dir = (PROJECT_ROOT / args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    cam_data = ensure_cena24_camera_json(cam_path)
    frames_meta = cam_data["frames"]

    scene = reset_scene()
    configure_cycles(scene, quality=args.quality, samples=args.samples)
    scene.cycles.volume_bounces = 0
    scene.cycles.volume_step_rate = 4.0
    scene.cycles.volume_max_steps = 64
    scene.view_settings.exposure = 0.08
    apply_estilo_md_compositor(scene, vignette_strength=0.18)

    h = build_cena24_world(scene)

    cam_d = bpy.data.cameras.new("Cena24Cam")
    cam_d.sensor_width = 36.0
    cam_d.clip_end = 700.0
    cam_o = bpy.data.objects.new("Cena24Cam", cam_d)
    scene.collection.objects.link(cam_o)
    scene.camera = cam_o

    if args.frames:
        frame_list = [int(x.strip()) for x in args.frames.split(",") if x.strip()]
    elif args.start_frame is not None and args.end_frame is not None:
        frame_list = list(range(args.start_frame, args.end_frame + 1))
    else:
        frame_list = [130, 420]

    for fn in frame_list:
        meta = frames_meta[fn - 1]
        is_p1 = (fn <= 264)
        h["dawn_o"].hide_render = not is_p1
        h["haze_p1"].hide_render = not is_p1
        h["haze_p2"].hide_render = is_p1
        h["beam_o"].hide_render = is_p1
        h["fill_o"].hide_render = is_p1
        h["bg"].inputs["Strength"].default_value = 0.44 if is_p1 else 0.14

        if is_p1:
            animate_karite_wind_leaves(h["wind_leaves"], (fn - 1) / 24.0)

        cam_d.dof.use_dof = not is_p1
        if not is_p1:
            cam_d.dof.focus_distance = (Vector(meta["pos_blender"]) - Vector(meta["target_blender"])).length
            cam_d.dof.aperture_fstop = 2.8
        aim_camera(cam_o, meta["pos_blender"], meta["target_blender"], focal_mm=meta["focal_mm"])

        scene.frame_set(fn)
        out_file = out_dir / f"frame_{fn:06d}.png"
        scene.render.filepath = str(out_file)
        bpy.ops.render.render(write_still=True)
        print(f"RENDERED {out_file} ({meta['shot']})", flush=True)


if __name__ == "__main__":
    main()

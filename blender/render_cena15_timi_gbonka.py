"""
Cena 15 Oficial — BLOCO 04: Os Dois Gigantes — Timi de Ẹdẹ e Gbonka (29 s = 696 frames @ 24 fps).
Parágrafo 3 (67 palavras ÷ 2,4 = 27,9 s -> 29 s exatos!):
- Plano 1 (0–7 s • f1–168): Voo Aéreo 3D em arco sobre a cidade estratégica de fronteira de Ẹdẹ
  (território rochoso separado com escarpas 3-escalas 2K firmes, muralhas de barro, telhados de sapê
  volumosos e alvos de arquearia cravados de flechas no pátio!).
- Plano 2 (7–18 s • f169–432): Retrato 2.5D envelhecido (`estilo.md`) do General Timi de Ẹdẹ.
- Plano 3 (18–29 s • f433–696): Retrato 2.5D envelhecido (`estilo.md`) do General Gbonka.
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

from assets_bloco04 import build_archery_target_stand
from cycles_utils import aim_camera, configure_cycles, reset_scene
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
from render_cena09_trono_ajaka import (
    _build_portrait_card,
    _build_west_african_citadel,
    _make_blended_savannah_road_terrain_mat,
    _make_crisp_3scale_rock_cliff_mat,
    _terrain_height_owu,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--camera", default="scenes/cena15_timi_gbonka/camera.json")
    p.add_argument("--out-dir", default="output/cena15_timi_gbonka")
    p.add_argument("--quality", choices=["still-low", "video-low", "final", "final-1080p"], default="final")
    p.add_argument("--samples", type=int, default=22)
    p.add_argument("--frames", default=None)
    p.add_argument("--start-frame", type=int, default=None)
    p.add_argument("--end-frame", type=int, default=None)
    return p.parse_args(argv)


def ensure_cena15_camera_json(cam_path: Path):
    if cam_path.exists():
        data = json.loads(cam_path.read_text(encoding="utf-8"))
        if data.get("version") == "v1_b04_ede_timi_gbonka":
            return data
    cam_path.parent.mkdir(parents=True, exist_ok=True)
    fps = 24
    total_frames = 696  # 29,0 s
    frames = []
    for f in range(1, total_frames + 1):
        t = (f - 1) / float(fps)
        if f <= 168:
            # PLANO 1 (0–7 s): Voo Aéreo 3D em arco sobre a fortaleza de fronteira de Ẹdẹ + alvos de flechas!
            shot = "shot_01_voo_aereo_fronteira_ede"
            u = (f - 1) / 167.0
            ease = u * u * (3.0 - 2.0 * u)
            ang = math.radians(-32.0 + 64.0 * ease)
            rad = 44.0 - 9.0 * ease
            px = math.sin(ang) * rad
            py = -math.cos(ang) * rad
            pz = 16.5 - 3.5 * ease
            pos = [px, py, pz]
            tgt = [0.0, 0.0, 4.8]
            focal = 36.0
        elif f <= 432:
            # PLANO 2 (7–18 s): Retrato 2.5D envelhecido de General Timi de Ẹdẹ (stage_y = -100)
            shot = "shot_02_retrato_25d_timi"
            u = (f - 169) / 263.0
            ease = u * u * (3.0 - 2.0 * u)
            pos = [-0.04 + 0.08 * ease, -104.25 + 0.54 * ease, 2.00 + 0.02 * ease]
            tgt = [0.0, -100.0, 2.00]
            focal = 52.0
        else:
            # PLANO 3 (18–29 s): Retrato 2.5D envelhecido de General Gbonka (stage_y = -130)
            shot = "shot_03_retrato_25d_gbonka"
            u = (f - 433) / 263.0
            ease = u * u * (3.0 - 2.0 * u)
            pos = [0.04 - 0.08 * ease, -134.25 + 0.54 * ease, 2.00 + 0.02 * ease]
            tgt = [0.0, -130.0, 2.00]
            focal = 52.0

        frames.append({
            "frame": f, "t": round(t, 4), "shot": shot,
            "cut": f in (169, 433),
            "pos_blender": [round(x, 4) for x in pos],
            "target_blender": [round(x, 4) for x in tgt],
            "focal_mm": focal,
        })
    data = {"scene": "cena15_timi_gbonka", "version": "v1_b04_ede_timi_gbonka", "fps": fps, "total_frames": total_frames, "duration_s": 29.0, "frames": frames}
    cam_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return data


def build_cena15_world(scene):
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
            mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(155.0))
            nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
            env = nt.nodes.new("ShaderNodeTexEnvironment")
            env.image = _load_image(hpath, colorspace="Linear Rec.709")
            nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
            nt.links.new(env.outputs["Color"], bg.inputs["Color"])
        else:
            bg.inputs["Color"].default_value = (0.40, 0.28, 0.18, 1.0)
    bg.inputs["Strength"].default_value = 0.50
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    sun_ld = bpy.data.lights.new("EdeFrontierSun", type="SUN")
    sun_ld.energy = 6.0
    sun_ld.color = (1.0, 0.74, 0.42)
    sun_ld.angle = math.radians(1.5)
    sun_o = bpy.data.objects.new("EdeFrontierSun", sun_ld)
    scene.collection.objects.link(sun_o)
    sun_o.rotation_euler = Euler((math.radians(72.0), 0.0, math.radians(148.0)), "XYZ")

    # Terreno rochoso de fronteira de Ẹdẹ (320×320 m, textura 3-escalas 2K nítida!)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=90, y_subdivisions=90, size=320.0, location=(0.0, 0.0, 0.0))
    terr = bpy.context.active_object
    for v in terr.data.vertices:
        v.co.z = _terrain_height_owu(v.co.x, v.co.y)
    for p in terr.data.polygons:
        p.use_smooth = True
    terr.data.materials.append(_make_blended_savannah_road_terrain_mat("EdeFrontierSoil3Scale2K", use_road_mask=False))

    citadel_mud = make_multilayer_oyo_stone_mud_material("EdeCitadelMud2K") if polyhaven_ready() else bpy.data.materials.new("CMFB")
    oyo_mural_mat = make_oyo_palace_mural_wall_material("EdePalaceMural2K", uv_scale=(1.0, 1.0, 1.0), darken=0.88)
    thatch_mat = (
        make_ph_pbr_material("bark_brown_02", name="EdeThatch2K", uv_scale=(3.5, 3.5, 1.0), tint_rgb=(0.56, 0.42, 0.22), tint_fac=0.60, rough_add=0.26, normal_strength=1.85, disp_scale=0.0)
        if polyhaven_ready() else bpy.data.materials.new("ThFB")
    )
    flags = _build_west_african_citadel(
        scene, "Citadel_Frontier_Ede", cx=0.0, cy_world=0.0, y_center=0.0, radius=15.5,
        outer_mud_mat=citadel_mud, palace_mural_mat=oyo_mural_mat, thatch_mat=thatch_mat, is_oyo=True, seed=1510,
        height_fn=lambda wx, wy: _terrain_height_owu(wx, wy),
    )

    # 3 Alvos de arquearia de Timi cravados de flechas no terreno diante do portão de Ẹdẹ!
    for ti, (tx, ty, trz) in enumerate(((-4.5, -18.5, 18.0), (0.0, -19.2, 0.0), (4.5, -18.5, -18.0))):
        build_archery_target_stand(scene, f"EdeTarget_{ti}", location=(tx, ty, _terrain_height_owu(tx, ty)), rot_z_deg=trz, seed=1520 + ti)

    crisp_rock = _make_crisp_3scale_rock_cliff_mat("EdeCliffRock3Scale2K")
    if polyhaven_ready():
        cliffs = load_ph_model_prototypes("namaqualand_cliff_01", name_filter=lambda n: n.endswith("_LOD1"))
        if not cliffs:
            cliffs = load_ph_model_prototypes("namaqualand_cliff_01", name_filter=lambda n: n.endswith("_LOD2"))
        for cp in cliffs:
            mc = cp[0] if isinstance(cp, tuple) else getattr(cp, "data", cp)
            if mc and hasattr(mc, "materials"):
                mc.materials.clear()
                mc.materials.append(crisp_rock)
        trees = load_ph_model_prototypes("searsia_burchellii", name_filter=lambda n: n.endswith("_LOD2") and ("medium" in n or "small" in n), dry_savannah_tint=(0.68, 0.52, 0.32))
        grass = load_ph_model_prototypes("grass_medium_01", name_filter=lambda n: ("tall_" in n or "med_" in n) and n.endswith("_LOD1") and "geonodes" not in n, dry_savannah_tint=(0.76, 0.58, 0.34))
        if cliffs:
            for ci, (cx, cy_l, sc, rz) in enumerate(((-46, 52, 5.2, 18), (48, 56, 5.6, -28), (-2, 72, 6.0, 12), (-26, -22, 2.0, 62), (28, -18, 2.2, -44))):
                spawn_instance(f"EdeCliff_{ci}", cliffs[0], (cx, cy_l, _terrain_height_owu(cx, cy_l)), (0, 0, rz), sc, sink_z=8.5 if sc > 4.0 else 3.0)
        rng_t = random.Random(1555)
        if trees:
            for ti in range(48):
                tx, ty = rng_t.uniform(-65.0, 65.0), rng_t.uniform(-50.0, 60.0)
                if math.hypot(tx, ty) < 20.5:
                    continue
                spawn_instance(f"EdeTree_{ti}", trees[ti % len(trees)], (tx, ty, _terrain_height_owu(tx, ty)), (0, 0, rng_t.uniform(0, 360)), rng_t.uniform(1.8, 3.0), sink_z=0.18)
        if grass:
            for gi in range(260):
                gx, gy = rng_t.uniform(-48.0, 48.0), rng_t.uniform(-42.0, 46.0)
                if math.hypot(gx, gy) < 18.0:
                    continue
                spawn_instance(f"EdeGrass_{gi}", grass[gi % len(grass)], (gx, gy, _terrain_height_owu(gx, gy)), (0, 0, rng_t.uniform(0, 360)), rng_t.uniform(2.4, 3.8), sink_z=0.06)

    # Retratos 2.5D envelhecidos de Timi (y = -100) e Gbonka (y = -130)
    _build_portrait_card(scene, "Portrait25D_TimiCard", PROJECT_ROOT / "assets_3d" / "portraits_25d" / "portrait_timi_ede.jpg", stage_y=-100.0)
    _build_portrait_card(scene, "Portrait25D_GbonkaCard", PROJECT_ROOT / "assets_3d" / "portraits_25d" / "portrait_gbonka.jpg", stage_y=-130.0)
    return {"flags": flags}


def main():
    args = parse_args()
    cam_path = (PROJECT_ROOT / args.camera).resolve()
    cam_data = ensure_cena15_camera_json(cam_path)

    scene = reset_scene()
    configure_cycles(scene, quality=args.quality, samples=args.samples, exposure=-0.14)
    scene.cycles.max_bounces = 5
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.use_auto_tile = True
    scene.cycles.tile_size = 512

    h = build_cena15_world(scene)
    apply_estilo_md_compositor(scene, vignette_strength=0.19)

    cam_d = bpy.data.cameras.new("Cena15Cam")
    cam_d.sensor_width = 36.0
    cam_d.clip_start = 0.1
    cam_d.clip_end = 400.0
    cam_obj = bpy.data.objects.new("Cena15Cam", cam_d)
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
    print(f"[Cena 15 Ẹdẹ, Timi e Gbonka] Renderizando {len(selected)} frame(s) ({args.quality}, {scene.cycles.samples} smp)...", flush=True)

    for fr in selected:
        fnum = fr["frame"]
        t_sec = fr["t"]
        scene.frame_set(fnum)
        scene.view_settings.exposure = -0.14 if fnum <= 168 else 0.0
        if fnum <= 168:
            for fi, fl in enumerate(h["flags"]):
                fl.rotation_euler = Euler((math.radians(7.0 * math.sin(t_sec * 3.2 + fi)), 0.0, 0.0), "XYZ")
        bpy.context.view_layer.update()
        cam_d.lens = float(fr["focal_mm"])
        aim_camera(cam_obj, location=Vector(fr["pos_blender"]), target=Vector(fr["target_blender"]), focal_mm=float(fr["focal_mm"]))
        scene.render.filepath = str(out_dir / f"frame_{fnum:06d}.png")
        bpy.ops.render.render(write_still=True)
        print(f"  [OK] Frame {fnum:04d} ({fr['shot']})", flush=True)


if __name__ == "__main__":
    main()

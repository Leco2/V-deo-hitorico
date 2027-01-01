"""
Cena 20 Oficial — BLOCO 05: O Raio e o Incêndio do Palácio Real (24,0 s = 576 frames @ 24 fps).
Consulta estilo.md + AGENTS.md:
- Plano 1 (0:49–0:59 • f1–240): Nuvens negras volumétricas reais (#0F1B29) fechando o céu sobre Ọ̀yọ́;
  tilt-down acompanhando um RAIO FRACTAL FINÍSSIMO VERTICAL atingindo em cheio o telhado do Palácio Real (Ààfin)
  e iluminando as nuvens por dentro!
- Plano 2 (0:59–1:07 • f241–432): Corte seco para o incêndio devastador no pátio real usando EXCLUSIVAMENTE
  simulação física real Mantaflow OpenVDB Blackbody (7 volumes de fogo+fumaça densa) tomando telhados, pilares e muros!
- Plano 3 (1:07–1:13 • f433–576): Corte seco para o pátio em cinzas fumegantes no silêncio da tragédia (ZERO gore!).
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

from assets_bloco04 import (
    _apply_cubic_uv,
    build_painted_palace_wall_segment,
    make_charred_ember_coal_mat,
)
from assets_bloco05 import (
    aim_obj_at,
    build_fractal_storm_lightning,
    build_oyo_palace_valley_complex,
    build_volumetric_storm_clouds,
)
from assets_oyo import build_carved_opon_pillar
from cycles_utils import aim_camera, configure_cycles, find_node, reset_scene, set_input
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
    make_oyo_palace_mural_wall_material,
    make_ph_pbr_material,
    make_weathered_wood_ph_material,
    polyhaven_ready,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--camera", default="scenes/cena20_raio_incendio/camera.json")
    p.add_argument("--out-dir", default="output/cena20_raio_incendio")
    p.add_argument("--quality", choices=["still-low", "video-low", "final", "final-1080p"], default="final")
    p.add_argument("--samples", type=int, default=22)
    p.add_argument("--frames", default=None)
    p.add_argument("--start-frame", type=int, default=None)
    p.add_argument("--end-frame", type=int, default=None)
    return p.parse_args(argv)


def ensure_cena20_camera_json(cam_path: Path):
    if cam_path.exists():
        data = json.loads(cam_path.read_text(encoding="utf-8"))
        if data.get("version") == "v2_b05_raio_incendio_mantaflow":
            return data
    cam_path.parent.mkdir(parents=True, exist_ok=True)
    fps = 24
    total_frames = 576  # 24,0 s
    frames = []
    for f in range(1, total_frames + 1):
        t = (f - 1) / float(fps)
        if f <= 240:
            # PLANO 1 (0:49–0:59): Ângulo 3/4 épico com tilt-down acompanhando o raio fractal finíssimo até o telhado do Palácio!
            shot = "shot_01_raio_vertical_palacio"
            u = (f - 1) / 239.0
            tilt_u = min(1.0, max(0.0, (u - 0.10) / 0.60))
            ease = tilt_u * tilt_u * (3.0 - 2.0 * tilt_u)
            pos = [-21.0 + 4.5 * u, -46.0 + 4.5 * u, 11.2 - 1.4 * ease]
            tgt = [0.0, 2.0, 25.5 - 16.5 * ease]
            focal = 32.0
            shake = math.sin(f * 3.3) * 0.24 * math.exp(-((f - 128) / 7.0) ** 2)
        elif f <= 432:
            # PLANO 2 (0:59–1:07): Travelling lento pelo pátio real em chamas Mantaflow OpenVDB Blackbody!
            shot = "shot_02_incendio_patio_mantaflow"
            u = (f - 241) / 191.0
            ease = u * u * (3.0 - 2.0 * u)
            # Palco 2 centrado em X=140, Y=0
            pos = [132.5 + 9.2 * ease, -14.2 + 2.2 * ease, 2.15 + 0.35 * ease]
            tgt = [140.0 + 1.5 * ease, 2.8, 2.65]
            focal = 35.0
            shake = 0.0
        else:
            # PLANO 3 (1:07–1:13): Pátio em cinzas fumegantes no silêncio da tragédia (dolly-in quase imperceptível, zero gore)
            shot = "shot_03_patio_cinzas_silencio"
            u = (f - 433) / 143.0
            ease = u * u * (3.0 - 2.0 * u)
            # Palco 3 centrado em X=280, Y=0
            pos = [278.4 + 0.8 * ease, -10.8 + 1.8 * ease, 1.85 - 0.12 * ease]
            tgt = [280.0, 2.2, 1.15]
            focal = 38.0
            shake = 0.0

        frames.append({
            "frame": f, "t": round(t, 4), "shot": shot,
            "cut": f in (241, 433),
            "pos_blender": [round(x, 4) for x in pos],
            "target_blender": [round(x, 4) for x in tgt],
            "focal_mm": focal,
            "roll_deg": round(shake, 3),
        })
    data = {"scene": "cena20_raio_incendio", "version": "v2_b05_raio_incendio_mantaflow", "fps": fps, "total_frames": total_frames, "duration_s": 24.0, "frames": frames}
    cam_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return data


def _build_courtyard_stage(scene, stage_x, charred=False, seed=2020):
    """Constrói o pátio interno do Ààfin (Palco 2 em chamas ou Palco 3 em cinzas fumegantes)."""
    rng = random.Random(seed)
    bpy.ops.mesh.primitive_plane_add(size=60.0, location=(stage_x, 0.0, 0.0))
    fl = bpy.context.active_object
    fl.name = f"CourtyardFloor_{stage_x}"
    if polyhaven_ready():
        fl.data.materials.append(make_ph_pbr_material(
            "cracked_red_ground", name=f"CourtyardAshFloor_{stage_x}",
            uv_scale=(14.0, 14.0, 1.0),
            tint_rgb=(0.11, 0.095, 0.09) if charred else (0.34, 0.20, 0.13),
            tint_fac=0.82 if charred else 0.62, rough_add=0.25, normal_strength=1.65, disp_scale=0.0,
        ))

    mural_mat = make_oyo_palace_mural_wall_material(f"CourtMural_{stage_x}", uv_scale=(1.0, 1.0, 1.0), darken=0.28 if charred else 0.68)
    wood_mat = (
        make_ph_pbr_material(
            "bark_brown_02", name=f"CharredTimber_{stage_x}",
            uv_scale=(3.0, 3.0, 1.0), tint_rgb=(0.06, 0.05, 0.045),
            tint_fac=0.88, rough_add=0.26, normal_strength=2.0, disp_scale=0.0,
        )
        if polyhaven_ready() else bpy.data.materials.new("ChFB")
    )

    # Muros pintados cercando o pátio
    build_painted_palace_wall_segment(scene, f"CourtWallBack_{stage_x}", (stage_x, 9.5, 0.0), length=22.0, height=5.0, mat=mural_mat, seed=seed + 1)
    build_painted_palace_wall_segment(scene, f"CourtWallL_{stage_x}", (stage_x - 10.5, 0.5, 0.0), length=19.0, height=4.6, rot_z_deg=90.0, mat=mural_mat, seed=seed + 2)
    build_painted_palace_wall_segment(scene, f"CourtWallR_{stage_x}", (stage_x + 10.5, 0.5, 0.0), length=19.0, height=4.6, rot_z_deg=90.0, mat=mural_mat, seed=seed + 3)

    # Pilares de Iroko (alguns tombados/chamuscados no palco 3!)
    for pi, (px, py) in enumerate(((-5.8, 5.2), (-2.0, 5.2), (2.0, 5.2), (5.8, 5.2), (-5.8, -1.5), (5.8, -1.5))):
        p = build_carved_opon_pillar(name=f"CourtPillar_{stage_x}_{pi}", height=4.2, parent=None, mat=wood_mat, loc=(stage_x + px, py, 0.0))
        if charred and pi in (1, 4):
            p.rotation_euler = Euler((math.radians(78.0), math.radians(rng.uniform(-12, 12)), math.radians(rng.uniform(0, 180))), "XYZ")
            p.location.z = 0.22

    # Vigas caídas de telhado queimado + montes irregulares de carvão/cinza
    ember_mat = make_charred_ember_coal_mat(f"CourtEmbers_{stage_x}")
    for bi in range(10):
        bx = stage_x + rng.uniform(-7.5, 7.5)
        by = rng.uniform(-4.0, 7.2)
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=rng.uniform(0.08, 0.14), depth=rng.uniform(2.6, 5.2), location=(bx, by, 0.14))
        bm_o = bpy.context.active_object
        bm_o.rotation_euler = Euler((math.radians(86.0 + rng.uniform(-5, 5)), math.radians(rng.uniform(-4, 4)), math.radians(rng.uniform(0, 360))), "XYZ")
        bm_o.data.materials.append(wood_mat)

    # Montes irregulares de escombros carbonizados e brasas parcialmente enterrados no chão (ZERO disco redondo!)
    for ci, (cx, cy, cr) in enumerate(((-3.8, 3.0, 1.45), (0.2, 4.4, 1.75), (4.0, 2.6, 1.45), (-1.4, -0.8, 1.15), (2.4, -0.5, 1.25))):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=cr, location=(stage_x + cx, cy, -0.06))
        cm = bpy.context.active_object
        cm.scale = (1.25, 0.88, 0.14)
        bpy.ops.object.transform_apply(scale=True)
        for v in cm.data.vertices:
            r_xy = math.hypot(v.co.x, v.co.y)
            edge_sink = max(0.0, (r_xy - cr * 0.55) / max(0.2, cr * 0.65)) * 0.18
            v.co.x += rng.uniform(-0.18, 0.18)
            v.co.y += rng.uniform(-0.16, 0.16)
            v.co.z += rng.uniform(-0.04, 0.06) - edge_sink
        for p in cm.data.polygons:
            p.use_smooth = True
        cm.data.materials.append(ember_mat)
        # 2 toras queimadas atravessadas sobre cada monte de brasa para quebrar totalmente qualquer silhueta circular!
        for ti in range(2):
            bpy.ops.mesh.primitive_cylinder_add(
                vertices=7, radius=rng.uniform(0.06, 0.11), depth=rng.uniform(1.6, 2.8),
                location=(stage_x + cx + rng.uniform(-0.5, 0.5), cy + rng.uniform(-0.4, 0.4), 0.10),
            )
            lg = bpy.context.active_object
            lg.rotation_euler = Euler((math.radians(86.0), math.radians(rng.uniform(-6, 6)), math.radians(rng.uniform(0, 360))), "XYZ")
            lg.data.materials.append(wood_mat)


def build_cena20_world(scene):
    world = scene.world
    if hasattr(world, "use_nodes"):
        world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.014, 0.026, 0.048, 1.0)  # Noite tempestuosa #0F1B29
    bg.inputs["Strength"].default_value = 0.28
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # === PALCO 1 (X = 0): PALÁCIO REAL ÀÀFIN SOB NUVENS VOLUMÉTRICAS + RAIO FRACTAL VERTICAL ===
    bpy.ops.mesh.primitive_plane_add(size=240.0, location=(0.0, 0.0, 0.0))
    g1 = bpy.context.active_object
    if polyhaven_ready():
        g1.data.materials.append(make_ph_pbr_material(
            "red_laterite_soil_stones", name="PalaceStormGround2K",
            uv_scale=(36.0, 36.0, 1.0), tint_rgb=(0.24, 0.15, 0.12),
            tint_fac=0.72, rough_add=-0.10, normal_strength=1.5, disp_scale=0.0,
        ))
    build_oyo_palace_valley_complex(scene, center=(0.0, 2.0, 0.0), scale=1.0, charred=False, seed=2005)
    build_volumetric_storm_clouds(scene, name="PalaceStrikeClouds", center=(0.0, 8.0, 31.0), size=(120.0, 85.0, 16.0), density=0.062)

    # Raio fractal ultra-fino atingindo em cheio a cumeeira do Grande Pavilhão Central (0, 2, 10.0)!
    bolt_root, bolt_em = build_fractal_storm_lightning(
        scene, "PalaceStrikeBolt",
        p_top=(1.8, 4.0, 38.0), p_bottom=(0.0, 2.0, 9.6),
        core_radius=0.028, branches=5, seed=2024, strength=195.0,
    )
    # Clarão volumétrico dentro das nuvens + recorte azul-prata contido no telhado (sem estourar paredes para branco!)
    cloud_flash_ld = bpy.data.lights.new("CloudInternalFlash", type="POINT")
    cloud_flash_ld.energy = 110000.0
    cloud_flash_ld.color = (0.58, 0.78, 1.0)
    cloud_flash_ld.shadow_soft_size = 5.5
    cloud_flash_o = bpy.data.objects.new("CloudInternalFlash", cloud_flash_ld)
    scene.collection.objects.link(cloud_flash_o)
    cloud_flash_o.location = Vector((2.5, 6.0, 28.5))

    strike_flash_ld = bpy.data.lights.new("RoofStrikeFlash", type="POINT")
    strike_flash_ld.energy = 24000.0
    strike_flash_ld.color = (0.68, 0.84, 1.0)
    strike_flash_ld.shadow_soft_size = 2.6
    strike_flash_o = bpy.data.objects.new("RoofStrikeFlash", strike_flash_ld)
    scene.collection.objects.link(strike_flash_o)
    strike_flash_o.location = Vector((1.5, 4.5, 13.8))

    # Fogo de ignição no telhado após o raio (Mantaflow OpenVDB real!)
    vdb_files = find_vdb_sequence()
    use_noise = any("noise" in str(p).lower() for p in vdb_files[:1])
    fire_mat = make_mantaflow_blackbody_material("PalaceInfernoVDBMat", smoke_density=3.8, blackbody_intensity=16.5, use_noise_grids=use_noise)
    smoke_mat = make_mantaflow_blackbody_material("PalaceAshSmokeVDBMat", smoke_density=3.0, blackbody_intensity=0.04, use_noise_grids=use_noise)

    roof_vdb = spawn_vdb_fire_instance(scene, "RoofIgnitionVDB", (0.0, 2.0, 8.6), vdb_files, fire_mat, scale=2.6, rot_z_deg=20.0, frame_offset=12)
    roof_fire_ld = bpy.data.lights.new("RoofIgnitionGlow", type="POINT")
    roof_fire_ld.energy = 28000.0
    roof_fire_ld.color = (1.0, 0.36, 0.08)
    roof_fire_ld.shadow_soft_size = 2.2
    roof_fire_o = bpy.data.objects.new("RoofIgnitionGlow", roof_fire_ld)
    scene.collection.objects.link(roof_fire_o)
    roof_fire_o.location = Vector((0.0, -1.0, 11.2))

    # === PALCO 2 (X = 140): INCÊNDIO DEVASTADOR NO PÁTIO REAL (4 VOLUMES MANTAFLOW OPENVDB OTIMIZADOS!) ===
    _build_courtyard_stage(scene, stage_x=140.0, charred=False, seed=2040)
    fire_spots = [
        (136.0, 3.0, 0.15, 1.95, 15.0, 0),
        (140.2, 4.5, 0.15, 2.35, 95.0, 14),
        (144.4, 2.8, 0.15, 1.95, 210.0, 28),
        (139.2, 0.5, 0.10, 1.45, 52.0, 36),
    ]
    inferno_vdbs = []
    for fi, (fx, fy, fz, fsc, frz, foff) in enumerate(fire_spots):
        h = spawn_vdb_fire_instance(scene, f"PalaceInfernoVDB_{fi}", (fx, fy, fz), vdb_files, fire_mat, scale=fsc, rot_z_deg=frz, frame_offset=foff)
        if hasattr(h["vol_data"], "render"):
            h["vol_data"].render.step_size = 0.085
        inferno_vdbs.append(h)

    fire_lights = []
    for li, (lx, ly, lz, en) in enumerate(((136.0, 2.0, 2.6, 4200.0), (140.5, 3.5, 3.2, 6800.0), (144.2, 2.0, 2.6, 4400.0))):
        ld = bpy.data.lights.new(f"InfernoLight_{li}", type="POINT")
        ld.energy = en
        ld.color = (1.0, 0.36, 0.08)
        ld.shadow_soft_size = 1.4
        lo = bpy.data.objects.new(f"InfernoLight_{li}", ld)
        scene.collection.objects.link(lo)
        lo.location = Vector((lx, ly, lz))
        fire_lights.append((lo, ld, en))

    # === PALCO 3 (X = 280): PÁTIO EM CINZAS FUMEGANTES NO SILÊNCIO (3 VOLUMES DE FUMAÇA LENTA!) ===
    _build_courtyard_stage(scene, stage_x=280.0, charred=True, seed=2080)
    ash_vdbs = []
    for si, (sx, sy, sz, ssc, soff) in enumerate(((277.6, 2.4, 0.05, 1.5, 10), (280.4, 4.0, 0.05, 1.8, 25), (283.2, 1.8, 0.05, 1.4, 40))):
        h = spawn_vdb_fire_instance(scene, f"AshSmokeVDB_{si}", (sx, sy, sz), vdb_files, smoke_mat, scale=ssc, rot_z_deg=si * 95.0, frame_offset=soff)
        ash_vdbs.append(h)

    # Luar/céu frio azul-ardósia sobre as cinzas do palco 3 (contraste trágico com o calor do palco 2!)
    ash_moon_ld = bpy.data.lights.new("AshColdSkyKey", type="AREA")
    ash_moon_ld.energy = 2600.0
    ash_moon_ld.color = (0.44, 0.60, 0.82)
    ash_moon_ld.size = 12.0
    ash_moon_o = bpy.data.objects.new("AshColdSkyKey", ash_moon_ld)
    scene.collection.objects.link(ash_moon_o)
    ash_moon_o.location = Vector((276.0, -7.0, 12.0))
    aim_obj_at(ash_moon_o, Vector((280.0, 2.5, 0.5)))

    ash_ember_ld = bpy.data.lights.new("AshDyingEmber", type="POINT")
    ash_ember_ld.energy = 260.0
    ash_ember_ld.color = (1.0, 0.28, 0.05)
    ash_ember_ld.shadow_soft_size = 1.6
    ash_ember_o = bpy.data.objects.new("AshDyingEmber", ash_ember_ld)
    scene.collection.objects.link(ash_ember_o)
    ash_ember_o.location = Vector((280.2, 3.2, 0.85))

    return {
        "bg": bg,
        "bolt_root": bolt_root,
        "bolt_em": bolt_em,
        "cloud_flash_ld": cloud_flash_ld,
        "strike_flash_ld": strike_flash_ld,
        "roof_vdb": roof_vdb,
        "roof_fire_ld": roof_fire_ld,
        "inferno_vdbs": inferno_vdbs,
        "fire_lights": fire_lights,
        "ash_vdbs": ash_vdbs,
    }


def _set_bolt_visible(root, vis: bool):
    root.hide_render = not vis
    for c in root.children_recursive:
        c.hide_render = not vis


def main():
    args = parse_args()
    cam_path = (PROJECT_ROOT / args.camera).resolve()
    out_dir = (PROJECT_ROOT / args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    cam_data = ensure_cena20_camera_json(cam_path)
    frames_meta = cam_data["frames"]

    scene = reset_scene()
    configure_cycles(scene, quality=args.quality, samples=args.samples)
    scene.cycles.volume_bounces = 0
    scene.cycles.volume_step_rate = 4.0
    scene.cycles.volume_max_steps = 64
    scene.view_settings.exposure = 0.10
    apply_estilo_md_compositor(scene, vignette_strength=0.20)

    h = build_cena20_world(scene)

    cam_d = bpy.data.cameras.new("Cena20Cam")
    cam_d.sensor_width = 36.0
    cam_d.clip_end = 700.0
    cam_o = bpy.data.objects.new("Cena20Cam", cam_d)
    scene.collection.objects.link(cam_o)
    scene.camera = cam_o

    if args.frames:
        frame_list = [int(x.strip()) for x in args.frames.split(",") if x.strip()]
    elif args.start_frame is not None and args.end_frame is not None:
        frame_list = list(range(args.start_frame, args.end_frame + 1))
    else:
        frame_list = [128, 340, 510]

    for fn in frame_list:
        meta = frames_meta[fn - 1]
        shot = meta["shot"]
        is_p1 = (shot == "shot_01_raio_vertical_palacio")
        is_p2 = (shot == "shot_02_incendio_patio_mantaflow")
        is_p3 = (shot == "shot_03_patio_cinzas_silencio")

        # Otimização: oculta volumes OpenVDB dos outros palcos em cada shot!
        h["roof_vdb"]["obj"].hide_render = not (is_p1 and fn >= 132)
        for v in h["inferno_vdbs"]:
            v["obj"].hide_render = not is_p2
            if is_p2:
                update_vdb_fire_frame(v, fn)
        for v in h["ash_vdbs"]:
            v["obj"].hide_render = not is_p3
            if is_p3:
                update_vdb_fire_frame(v, fn // 2)

        if is_p1:
            # Clarão realista de tempestade: pré-clarão sutil (f88..96) + RAIO PRINCIPAL (f118..140, pico f128!) + pós-clarão (f158..164)
            pulse = (
                0.35 * math.exp(-((fn - 92) / 3.0) ** 2)
                + 1.00 * math.exp(-((fn - 128) / 4.2) ** 2)
                + 0.72 * math.exp(-((fn - 137) / 2.5) ** 2)
                + 0.40 * math.exp(-((fn - 160) / 3.0) ** 2)
            )
            bolt_on = (118 <= fn <= 144) or (157 <= fn <= 163)
            _set_bolt_visible(h["bolt_root"], bolt_on)
            h["bolt_em"].inputs["Strength"].default_value = 195.0 * max(0.30, pulse)
            h["cloud_flash_ld"].energy = 10000.0 + 135000.0 * pulse
            h["strike_flash_ld"].energy = 26000.0 * pulse if bolt_on else 0.0
            if fn >= 132:
                update_vdb_fire_frame(h["roof_vdb"], fn - 130)
                ramp = min(1.0, (fn - 132) / 38.0)
                h["roof_fire_ld"].energy = 32000.0 * ramp * (0.88 + 0.14 * math.sin(fn * 1.1))
            else:
                h["roof_fire_ld"].energy = 0.0
            h["bg"].inputs["Strength"].default_value = 0.24 + 0.16 * pulse
        else:
            _set_bolt_visible(h["bolt_root"], False)
            h["cloud_flash_ld"].energy = 0.0
            h["strike_flash_ld"].energy = 0.0
            h["roof_fire_ld"].energy = 0.0
            h["bg"].inputs["Strength"].default_value = 0.14 if is_p2 else 0.22

        if is_p2:
            for idx, (_, ld, base_e) in enumerate(h["fire_lights"]):
                ld.energy = base_e * (0.86 + 0.18 * math.sin(fn * 0.85 + idx * 2.1))

        aim_camera(cam_o, meta["pos_blender"], meta["target_blender"], focal_mm=meta["focal_mm"], roll_deg=meta.get("roll_deg", 0.0))

        scene.frame_set(fn)
        out_file = out_dir / f"frame_{fn:06d}.png"
        scene.render.filepath = str(out_file)
        bpy.ops.render.render(write_still=True)
        print(f"RENDERED {out_file} ({shot})", flush=True)


if __name__ == "__main__":
    main()

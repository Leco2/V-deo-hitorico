"""
Cena 23 Oficial — BLOCO 05: O Luto em Ọ̀yọ́, Ọya e o Grito "Ọba Kòso!" (51,0 s = 1.224 frames @ 24 fps).
Consulta estilo.md + AGENTS.md:
- Plano 1 (2:40–2:50 • f1–240): Noite de luto diante dos portões pintados de Ọ̀yọ́ — travelling lento pelos
  braseiros acesos (fogo físico real Mantaflow OpenVDB suave) e silhuetas de cabeça baixa nas sombras
  (luto por Biri e Omiran, sem violência gráfica).
- Plano 2 (2:50–2:55 • f241–360): Corte seco para o Retrato 2.5D envelhecido (`estilo.md`) de Ọya em Irá
  (push-in majestoso lento).
- Plano 3 (2:55–3:11 • f361–744): Corte seco para multidão de seguidores leais em silhueta diante das muralhas
  pintadas de Ọ̀yọ́ erguendo braços e estandartes carmesim sob clarão de relâmpago fractal distante nas nuvens
  ("Ọba Kòso — o rei não se enforcou!"), arco baixo épico de 34°.
- Plano 4 (3:11–3:31 • f745–1224): Corte seco para o Retrato 2.5D envelhecido (`estilo.md`) de Ṣàngó (Ọba Kòso)
  com luz fria de tempestade e remorso/transcendência (push-in lento contemplativo).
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
    build_organic_mud_gate_tower,
    build_volumetric_storm_clouds,
    spawn_unarmed_yoruba_citizen,
)
from cycles_utils import aim_camera, configure_cycles, reset_scene
from load_character_blend import load_ajaka, load_soldado_eso, pose_bone_euler
from mantaflow_fire_utils import (
    find_vdb_sequence,
    make_mantaflow_blackbody_material,
    spawn_vdb_fire_instance,
    update_vdb_fire_frame,
)
from polyhaven_oyo import (
    apply_estilo_md_compositor,
    make_oyo_palace_mural_wall_material,
    make_ph_pbr_material,
    make_scratched_metal_ph_material,
    make_weathered_wood_ph_material,
    polyhaven_ready,
)
from render_cena09_trono_ajaka import _build_portrait_card

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--camera", default="scenes/cena23_luto_oya_koso/camera.json")
    p.add_argument("--out-dir", default="output/cena23_luto_oya_koso")
    p.add_argument("--quality", choices=["still-low", "video-low", "final", "final-1080p"], default="final")
    p.add_argument("--samples", type=int, default=22)
    p.add_argument("--frames", default=None)
    p.add_argument("--start-frame", type=int, default=None)
    p.add_argument("--end-frame", type=int, default=None)
    return p.parse_args(argv)


def ensure_cena23_camera_json(cam_path: Path):
    if cam_path.exists():
        data = json.loads(cam_path.read_text(encoding="utf-8"))
        if data.get("version") == "v2_b05_luto_oya_obakoso":
            return data
    cam_path.parent.mkdir(parents=True, exist_ok=True)
    fps = 24
    total_frames = 1224  # 51,0 s
    frames = []
    for f in range(1, total_frames + 1):
        t = (f - 1) / float(fps)
        if f <= 240:
            # PLANO 1 (2:40–2:50): Travelling lento pelos braseiros de luto e silhuetas de cabeça baixa nos portões!
            shot = "shot_01_braseiros_luto_noite"
            u = (f - 1) / 239.0
            ease = u * u * (3.0 - 2.0 * u)
            pos = [-5.4 + 4.8 * ease, -11.4 + 1.4 * ease, 1.55 + 0.12 * ease]
            tgt = [-0.4 + 1.2 * ease, 1.8, 1.45]
            focal = 40.0
        elif f <= 360:
            # PLANO 2 (2:50–2:55): Retrato 2.5D envelhecido de Ọya em Irá (stage_y = -110, enquadramento completo!)
            shot = "shot_02_retrato_25d_oya"
            u = (f - 241) / 119.0
            ease = u * u * (3.0 - 2.0 * u)
            pos = [-0.03 + 0.06 * ease, -115.25 + 0.44 * ease, 2.02 + 0.02 * ease]
            tgt = [0.0, -110.0, 2.02]
            focal = 50.0
        elif f <= 744:
            # PLANO 3 (2:55–3:11): Arco baixo épico (34°) atrás da multidão erguendo braços e estandartes sob relâmpago!
            shot = "shot_03_multidao_oba_koso_relampago"
            u = (f - 361) / 383.0
            ease = u * u * (3.0 - 2.0 * u)
            ang = math.radians(-17.0 + 34.0 * ease)
            rad = 15.6 - 1.6 * ease
            px = 120.0 + math.sin(ang) * rad
            py = 2.0 - math.cos(ang) * rad
            pz = 1.42 + 0.35 * ease
            pos = [px, py, pz]
            tgt = [120.0, 9.5, 4.2]
            focal = 34.0
        else:
            # PLANO 4 (3:11–3:31): Retrato 2.5D envelhecido de Ṣàngó — Ọba Kòso (stage_y = -150, enquadramento completo!)
            shot = "shot_04_retrato_25d_sango_oba_koso"
            u = (f - 745) / 479.0
            ease = u * u * (3.0 - 2.0 * u)
            pos = [0.04 - 0.08 * ease, -155.30 + 0.56 * ease, 2.02 + 0.03 * ease]
            tgt = [0.0, -150.0, 2.02]
            focal = 50.0

        frames.append({
            "frame": f, "t": round(t, 4), "shot": shot,
            "cut": f in (241, 361, 745),
            "pos_blender": [round(x, 4) for x in pos],
            "target_blender": [round(x, 4) for x in tgt],
            "focal_mm": focal,
        })
    data = {"scene": "cena23_luto_oya_koso", "version": "v2_b05_luto_oya_obakoso", "fps": fps, "total_frames": total_frames, "duration_s": 51.0, "frames": frames}
    cam_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return data


def _set_bolt_visible(root, vis: bool):
    root.hide_render = not vis
    for c in root.children_recursive:
        c.hide_render = not vis


def build_cena23_world(scene):
    world = scene.world
    if hasattr(world, "use_nodes"):
        world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.014, 0.025, 0.046, 1.0)  # Noite tempestuosa #0F1B29
    bg.inputs["Strength"].default_value = 0.24
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    soil_mat = (
        make_ph_pbr_material(
            "red_laterite_soil_stones", name="Cena23NightSoil2K",
            uv_scale=(18.0, 18.0, 1.0), tint_rgb=(0.38, 0.22, 0.14),
            tint_fac=0.65, rough_add=0.20, normal_strength=1.5, disp_scale=0.0,
        )
        if polyhaven_ready() else bpy.data.materials.new("SFB")
    )
    mural_mat = make_oyo_palace_mural_wall_material("Cena23NightMural2K", uv_scale=(1.0, 1.0, 1.0), darken=0.64)
    iron_mat = make_scratched_metal_ph_material("Cena23BrazierIron2K", brass=False) if polyhaven_ready() else bpy.data.materials.new("IFB")
    wood_mat = make_weathered_wood_ph_material("Cena23BannerPole2K") if polyhaven_ready() else bpy.data.materials.new("WFB")
    banner_mat = (
        make_ph_pbr_material(
            "rough_linen", name="ObaKosoCrimsonBanner2K",
            uv_scale=(3.0, 3.0, 1.0), tint_rgb=(0.38, 0.045, 0.032),
            tint_fac=0.84, rough_add=0.18, normal_strength=1.4, disp_scale=0.0,
        )
        if polyhaven_ready() else bpy.data.materials.new("BFB")
    )

    # === PALCO 1 (X = 0): NOITE DE LUTO DIANTE DOS PORTÕES — BRASEIROS MANTAFLOW + SILHUETAS DE CABEÇA BAIXA ===
    bpy.ops.mesh.primitive_plane_add(size=55.0, location=(0.0, 0.0, 0.0))
    bpy.context.active_object.data.materials.append(soil_mat)
    build_painted_palace_wall_segment(scene, "MournWallL", (-10.5, 7.5, 0.0), length=15.0, height=5.0, mat=mural_mat, seed=2301)
    build_painted_palace_wall_segment(scene, "MournWallR", ( 10.5, 7.5, 0.0), length=15.0, height=5.0, mat=mural_mat, seed=2302)

    vdb_files = find_vdb_sequence()
    use_noise = any("noise" in str(p).lower() for p in vdb_files[:1])
    brazier_vdb_mat = make_mantaflow_blackbody_material("MournBrazierVDBMat", smoke_density=2.8, blackbody_intensity=13.5, use_noise_grids=use_noise)
    coal_mat = make_charred_ember_coal_mat("MournCoalBed")

    mourn_vdbs = []
    mourn_lights = []
    for bi, (bx, by) in enumerate(((-3.2, -2.0), (0.0, -0.6), (3.4, -2.2))):
        bpy.ops.mesh.primitive_cone_add(vertices=18, radius1=0.32, radius2=0.48, depth=0.58, location=(bx, by, 0.29))
        bpy.context.active_object.data.materials.append(iron_mat)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=0.40, location=(bx, by, 0.56))
        co = bpy.context.active_object
        co.scale = (1.0, 1.0, 0.28)
        co.data.materials.append(coal_mat)
        h = spawn_vdb_fire_instance(scene, f"MournBrazierVDB_{bi}", (bx, by, 0.56), vdb_files, brazier_vdb_mat, scale=0.68, rot_z_deg=bi * 110.0, frame_offset=bi * 15)
        mourn_vdbs.append(h)

        ld = bpy.data.lights.new(f"MournFireLight_{bi}", type="POINT")
        ld.energy = 850.0
        ld.color = (1.0, 0.40, 0.10)
        ld.shadow_soft_size = 0.45
        lo = bpy.data.objects.new(f"MournFireLight_{bi}", ld)
        scene.collection.objects.link(lo)
        lo.location = Vector((bx, by, 1.15))
        mourn_lights.append((lo, ld, 850.0))

    # 8 silhuetas de súditos em luto de costas/3/4 traseiro com cabeça inclinada nas sombras
    mourn_spots = [
        (-4.6, 1.2, 162.0), (-2.2, 2.4, 174.0), (0.4, 3.2, 182.0), (2.6, 2.0, 195.0),
        ( 4.8, 1.5, 202.0), (-1.2, 4.8, 178.0), (1.8, 4.6, 184.0), (-3.8, 4.2, 168.0),
    ]
    for mi, (mx, my, mrz) in enumerate(mourn_spots):
        arm_m, _ = spawn_unarmed_yoruba_citizen(location=(mx, my, 0.0), rot_z_deg=mrz, scale=0.96, tag=f"Mourner_{mi}", variant=mi)
        pose_bone_euler(arm_m, "head", rx_deg=26.0, ry_deg=0.0, rz_deg=0.0)
        pose_bone_euler(arm_m, "spine_02", rx_deg=12.0, ry_deg=0.0, rz_deg=0.0)

    # === PALCO 2 (Y = -110): RETRATO 2.5D ENVELHECIDO DE ỌYA EM IRÁ ===
    p_oya = PROJECT_ROOT / "assets_3d" / "portraits_25d" / "portrait_oya_ira.jpg"
    _build_portrait_card(scene, "Portrait25D_Oya_Ira", p_oya, stage_y=-110.0)

    # === PALCO 4 (Y = -150): RETRATO 2.5D ENVELHECIDO DE ṢÀNGÓ (ỌBA KÒSO) ===
    p_sango = PROJECT_ROOT / "assets_3d" / "portraits_25d" / "portrait_sango_oba_koso.jpg"
    _build_portrait_card(scene, "Portrait25D_Sango_ObaKoso", p_sango, stage_y=-150.0)

    # === PALCO 3 (X = 120): MULTIDÃO LEAL ERGUENDO BRAÇOS E ESTANDARTES CARMESIM SOB RELÂMPAGO ("ỌBA KÒSO!") ===
    bpy.ops.mesh.primitive_plane_add(size=90.0, location=(120.0, 4.0, 0.0))
    bpy.context.active_object.data.materials.append(soil_mat)
    build_painted_palace_wall_segment(scene, "ObaKosoWallL", (107.0, 14.0, 0.0), length=20.0, height=5.8, mat=mural_mat, seed=2320)
    build_painted_palace_wall_segment(scene, "ObaKosoWallR", (133.0, 14.0, 0.0), length=20.0, height=5.8, mat=mural_mat, seed=2321)
    for sx in (115.2, 124.8):
        build_organic_mud_gate_tower(scene, f"ObaKosoTower_{sx:.1f}", (sx, 14.0, 0.0), width=3.4, height=7.4, mat=mural_mat, seed=2325 + int(sx))

    # Nuvens volumétricas + raio fractal distante sobre as muralhas de Ọ̀yọ́!
    build_volumetric_storm_clouds(scene, name="ObaKosoStormClouds", center=(120.0, 32.0, 26.0), size=(110.0, 68.0, 15.0), density=0.055)
    bolt_root, bolt_em = build_fractal_storm_lightning(
        scene, "ObaKosoDistantBolt",
        p_top=(125.0, 38.0, 32.0), p_bottom=(122.0, 36.0, 6.2),
        core_radius=0.028, branches=5, seed=2355, strength=185.0,
    )
    flash_ld = bpy.data.lights.new("ObaKosoBoltFlash", type="POINT")
    flash_ld.energy = 140000.0
    flash_ld.color = (0.64, 0.82, 1.0)
    flash_ld.shadow_soft_size = 4.0
    flash_o = bpy.data.objects.new("ObaKosoBoltFlash", flash_ld)
    scene.collection.objects.link(flash_o)
    flash_o.location = Vector((124.0, 32.0, 22.0))

    # 2 tochas/braseiros laterais aquecendo as bordas das silhuetas da multidão
    crowd_fire_ld = bpy.data.lights.new("ObaKosoCrowdAmberRim", type="AREA")
    crowd_fire_ld.energy = 1650.0
    crowd_fire_ld.color = (1.0, 0.44, 0.14)
    crowd_fire_ld.size = 6.0
    crowd_fire_o = bpy.data.objects.new("ObaKosoCrowdAmberRim", crowd_fire_ld)
    scene.collection.objects.link(crowd_fire_o)
    crowd_fire_o.location = Vector((120.0, 11.5, 3.2))
    aim_obj_at(crowd_fire_o, Vector((120.0, 0.0, 1.4)))

    # 14 seguidores fiéis em silhueta DE COSTAS erguendo braços ao céu + 4 estandartes carmesim!
    rng = random.Random(2388)
    for ci in range(14):
        cx = 120.0 + rng.uniform(-7.8, 7.8)
        cy = rng.uniform(-3.2, 6.2)
        if ci % 3 == 0:
            arm_c, _ = load_soldado_eso(location=(cx, cy, 0.0), rot_z_deg=180.0 + rng.uniform(-14, 14), scale=rng.uniform(0.95, 1.03), tag=f"KosoGuard_{ci}", hide_fur_for_distant=True, variant=ci)
        else:
            arm_c, _ = spawn_unarmed_yoruba_citizen(location=(cx, cy, 0.0), rot_z_deg=180.0 + rng.uniform(-16, 16), scale=rng.uniform(0.93, 1.02), tag=f"KosoLoyal_{ci}", variant=ci)
        # Braços erguidos saudando "Ọba Kòso!" (nomes exatos dos ossos do rig!)
        pose_bone_euler(arm_c, "upperarm_r", rx_deg=-126.0 + rng.uniform(-12, 12), ry_deg=-22.0, rz_deg=0.0)
        if ci % 2 == 0:
            pose_bone_euler(arm_c, "upperarm_l", rx_deg=-118.0 + rng.uniform(-14, 14), ry_deg=22.0, rz_deg=0.0)

    # 4 estandartes carmesim erguidos acima da multidão (flâmula ondulada ao vento!)
    banner_objs = []
    for bi, (bx, by) in enumerate(((115.8, 2.2), (118.8, 4.5), (121.6, 3.8), (124.4, 2.0))):
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.025, depth=4.6, location=(bx, by, 2.3))
        pole = bpy.context.active_object
        pole.rotation_euler = Euler((math.radians(rng.uniform(-5, 5)), math.radians(rng.uniform(-4, 4)), 0.0), "XYZ")
        pole.data.materials.append(wood_mat)

        bpy.ops.mesh.primitive_grid_add(x_subdivisions=8, y_subdivisions=4, size=1.0, location=(bx + 0.52, by, 3.85))
        fl = bpy.context.active_object
        fl.scale = (1.05, 0.72, 1.0)
        fl.rotation_euler = Euler((math.radians(90.0), 0.0, math.radians(rng.uniform(-14, 14))), "XYZ")
        fl.data.materials.append(banner_mat)
        banner_objs.append(fl)

    return {
        "bg": bg, "mourn_vdbs": mourn_vdbs, "mourn_lights": mourn_lights,
        "bolt_root": bolt_root, "bolt_em": bolt_em, "flash_ld": flash_ld,
        "banner_objs": banner_objs,
    }


def main():
    args = parse_args()
    cam_path = (PROJECT_ROOT / args.camera).resolve()
    out_dir = (PROJECT_ROOT / args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    cam_data = ensure_cena23_camera_json(cam_path)
    frames_meta = cam_data["frames"]

    scene = reset_scene()
    configure_cycles(scene, quality=args.quality, samples=args.samples)
    scene.cycles.volume_bounces = 0
    scene.cycles.volume_step_rate = 4.0
    scene.cycles.volume_max_steps = 64
    scene.view_settings.exposure = 0.08
    apply_estilo_md_compositor(scene, vignette_strength=0.19)

    h = build_cena23_world(scene)

    cam_d = bpy.data.cameras.new("Cena23Cam")
    cam_d.sensor_width = 36.0
    cam_d.clip_end = 700.0
    cam_o = bpy.data.objects.new("Cena23Cam", cam_d)
    scene.collection.objects.link(cam_o)
    scene.camera = cam_o

    if args.frames:
        frame_list = [int(x.strip()) for x in args.frames.split(",") if x.strip()]
    elif args.start_frame is not None and args.end_frame is not None:
        frame_list = list(range(args.start_frame, args.end_frame + 1))
    else:
        frame_list = [120, 300, 560, 980]

    for fn in frame_list:
        meta = frames_meta[fn - 1]
        shot = meta["shot"]
        is_p1 = (shot == "shot_01_braseiros_luto_noite")
        is_p3 = (shot == "shot_03_multidao_oba_koso_relampago")
        is_portrait = shot in ("shot_02_retrato_25d_oya", "shot_04_retrato_25d_sango_oba_koso")

        for v in h["mourn_vdbs"]:
            v["obj"].hide_render = not is_p1
            if is_p1:
                update_vdb_fire_frame(v, fn)
        if is_p1:
            for idx, (_, ld, base_e) in enumerate(h["mourn_lights"]):
                ld.energy = base_e * (0.86 + 0.16 * math.sin(fn * 0.75 + idx * 1.9))

        if is_p3:
            # Clarões periódicos épicos no grito "Ọba Kòso!" (picos f440, f560, f675!)
            pulse = (
                0.75 * math.exp(-((fn - 440) / 5.0) ** 2)
                + 1.00 * math.exp(-((fn - 560) / 6.0) ** 2)
                + 0.80 * math.exp(-((fn - 675) / 5.0) ** 2)
            )
            bolt_on = (435 <= fn <= 446) or (552 <= fn <= 568) or (670 <= fn <= 680)
            _set_bolt_visible(h["bolt_root"], bolt_on)
            h["bolt_em"].inputs["Strength"].default_value = 140.0 * max(0.35, pulse)
            h["flash_ld"].energy = 14000.0 + 180000.0 * pulse
            h["bg"].inputs["Strength"].default_value = 0.24 + 0.14 * pulse
            for bi, bo in enumerate(h["banner_objs"]):
                bo.rotation_euler.z = math.radians(10.0 * math.sin(fn * 0.24 + bi * 1.4))
        else:
            _set_bolt_visible(h["bolt_root"], False)
            h["flash_ld"].energy = 0.0
            h["bg"].inputs["Strength"].default_value = 0.0 if is_portrait else 0.18

        scene.view_settings.exposure = 0.0 if is_portrait else 0.08
        aim_camera(cam_o, meta["pos_blender"], meta["target_blender"], focal_mm=meta["focal_mm"])

        scene.frame_set(fn)
        out_file = out_dir / f"frame_{fn:06d}.png"
        scene.render.filepath = str(out_file)
        bpy.ops.render.render(write_still=True)
        print(f"RENDERED {out_file} ({shot})", flush=True)


if __name__ == "__main__":
    main()

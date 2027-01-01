"""
Cena 21 Oficial — BLOCO 05: A Culpa, a Abdicação e a Fúria na Cidade (43,0 s = 1.032 frames @ 24 fps).
Consulta estilo.md + AGENTS.md:
- Plano 1 (1:13–1:27 • f1–336): Salão real carbonizado e silencioso; grua lenta recuando atrás da silhueta
  solitária de Ṣàngó DE COSTAS E LONGE diante do trono vazio coberto de cinzas decidindo abdicar.
- Plano 2 (1:27–1:38 • f337–600): Corte seco para os portões pintados de Ọ̀yọ́ ao entardecer; travelling baixo
  com multidão de súditos leais em silhueta distante correndo na poeira para tentar segurá-lo.
- Plano 3 (1:38–1:47 • f601–816): Corte seco para clímax da fúria em contraluz e fumaça densa (ZERO violência
  gráfica!): silhueta escura e distante de Ṣàngó de costas erguendo a lâmina/Oṣé na poeira contra luz âmbar.
- Plano 4 (1:47–1:56 • f817–1032): Corte seco para plano amplo estático da praça deserta ao crepúsculo com
  lanças, escudos e panos caídos na terra vermelha ("160 mortos naquele dia sombrio" — elipse respeitosa, ZERO gore!).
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
    build_oyo_royal_throne_dais,
    build_painted_palace_wall_segment,
    make_charred_ember_coal_mat,
)
from assets_bloco05 import aim_obj_at, build_fallen_spears_and_cloths, build_organic_mud_gate_tower, spawn_unarmed_yoruba_citizen
from assets_oyo import build_carved_opon_pillar
from cycles_utils import aim_camera, configure_cycles, find_node, reset_scene, set_input
from load_character_blend import load_ajaka, load_alaafin_sango, load_soldado_eso, pose_bone_euler
from polyhaven_oyo import (
    PH_ROOT,
    _load_image,
    apply_estilo_md_compositor,
    make_oyo_palace_mural_wall_material,
    make_ph_pbr_material,
    polyhaven_ready,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--camera", default="scenes/cena21_abdicacao_furia/camera.json")
    p.add_argument("--out-dir", default="output/cena21_abdicacao_furia")
    p.add_argument("--quality", choices=["still-low", "video-low", "final", "final-1080p"], default="final")
    p.add_argument("--samples", type=int, default=22)
    p.add_argument("--frames", default=None)
    p.add_argument("--start-frame", type=int, default=None)
    p.add_argument("--end-frame", type=int, default=None)
    return p.parse_args(argv)


def ensure_cena21_camera_json(cam_path: Path):
    if cam_path.exists():
        data = json.loads(cam_path.read_text(encoding="utf-8"))
        if data.get("version") == "v1_b05_abdicacao_furia":
            return data
    cam_path.parent.mkdir(parents=True, exist_ok=True)
    fps = 24
    total_frames = 1032  # 43,0 s
    frames = []
    for f in range(1, total_frames + 1):
        t = (f - 1) / float(fps)
        if f <= 336:
            # PLANO 1 (1:13–1:27): Grua lenta recuando atrás de Ṣàngó DE COSTAS E LONGE diante do trono vazio em cinzas!
            shot = "shot_01_salao_cinzas_trono_vazio"
            u = (f - 1) / 335.0
            ease = u * u * (3.0 - 2.0 * u)
            pos = [-0.6 + 1.2 * ease, -7.8 - 2.8 * ease, 2.05 + 1.15 * ease]
            tgt = [0.0, 2.2, 1.45]
            focal = 36.0
        elif f <= 600:
            # PLANO 2 (1:27–1:38): Travelling baixo nos portões pintados de Ọ̀yọ́ com súditos em silhueta correndo na poeira!
            shot = "shot_02_portoes_multidao_silhueta"
            u = (f - 337) / 263.0
            ease = u * u * (3.0 - 2.0 * u)
            # Palco 2 em Y = 100
            pos = [-6.8 + 4.4 * ease, 81.5 + 2.2 * ease, 1.42 + 0.18 * ease]
            tgt = [0.0, 101.0, 2.35]
            focal = 38.0
        elif f <= 816:
            # PLANO 3 (1:38–1:47): Clímax da fúria em contraluz extremo + poeira/fumaça (Ṣàngó de costas erguendo a lâmina!)
            shot = "shot_03_furia_contraluz_silhueta"
            u = (f - 601) / 215.0
            ease = u * u * (3.0 - 2.0 * u)
            # Palco 3 em Y = 200
            pos = [0.8 - 1.4 * ease, 190.2 + 1.6 * ease, 1.38 + 0.14 * ease]
            tgt = [0.0, 200.5, 1.62]
            focal = 42.0
        else:
            # PLANO 4 (1:47–1:56): Plano amplo ESTÁTICO da praça deserta ao crepúsculo com lanças e panos caídos!
            shot = "shot_04_praca_deserta_lancas_caidas"
            # Palco 4 em Y = 300 — câmera estática (estilo.md: planos estáticos aumentam o peso dramático!)
            pos = [-2.4, 286.5, 2.65]
            tgt = [0.2, 301.2, 0.72]
            focal = 35.0

        frames.append({
            "frame": f, "t": round(t, 4), "shot": shot,
            "cut": f in (337, 601, 817),
            "pos_blender": [round(x, 4) for x in pos],
            "target_blender": [round(x, 4) for x in tgt],
            "focal_mm": focal,
        })
    data = {"scene": "cena21_abdicacao_furia", "version": "v1_b05_abdicacao_furia", "fps": fps, "total_frames": total_frames, "duration_s": 43.0, "frames": frames}
    cam_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return data


def _add_dust_haze_volume(scene, name, center, size, density=0.022, color=(0.45, 0.32, 0.22)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=center)
    box = bpy.context.active_object
    box.name = name
    box.scale = size
    bpy.ops.object.transform_apply(scale=True)
    mat = bpy.data.materials.new(f"{name}_Mat")
    if hasattr(mat, "use_nodes"):
        mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (color[0], color[1], color[2], 1.0)
    vol.inputs["Anisotropy"].default_value = 0.55

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    zf = nt.nodes.new("ShaderNodeMapRange")
    zf.clamp = True
    zf.inputs["From Min"].default_value = 0.0
    zf.inputs["From Max"].default_value = 0.85
    zf.inputs["To Min"].default_value = density
    zf.inputs["To Max"].default_value = 0.0
    nt.links.new(sep.outputs["Z"], zf.inputs["Value"])
    nt.links.new(zf.outputs["Result"], vol.inputs["Density"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    box.data.materials.append(mat)
    box.visible_shadow = False
    return box


def build_cena21_world(scene):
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
            mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(168.0))
            nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
            env = nt.nodes.new("ShaderNodeTexEnvironment")
            env.image = _load_image(hpath, colorspace="Linear Rec.709")
            nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
            sky_src = env.outputs["Color"]

    sky_mix = nt.nodes.new("ShaderNodeMix")
    sky_mix.data_type = "RGBA"
    sky_mix.inputs[7].default_value = (0.016, 0.028, 0.050, 1.0)
    if sky_src is not None:
        nt.links.new(sky_src, sky_mix.inputs[6])
    else:
        sky_mix.inputs[6].default_value = (0.32, 0.22, 0.16, 1.0)
    sky_mix.inputs[0].default_value = 0.65
    nt.links.new(sky_mix.outputs[2], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.28
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    ash_floor_mat = (
        make_ph_pbr_material(
            "cracked_red_ground", name="Cena21AshFloor2K",
            uv_scale=(14.0, 14.0, 1.0), tint_rgb=(0.12, 0.10, 0.095),
            tint_fac=0.80, rough_add=0.25, normal_strength=1.6, disp_scale=0.0,
        )
        if polyhaven_ready() else bpy.data.materials.new("AFB")
    )
    red_floor_mat = (
        make_ph_pbr_material(
            "red_laterite_soil_stones", name="Cena21Laterite2K",
            uv_scale=(18.0, 18.0, 1.0), tint_rgb=(0.56, 0.31, 0.19),
            tint_fac=0.55, rough_add=0.22, normal_strength=1.55, disp_scale=0.0,
        )
        if polyhaven_ready() else bpy.data.materials.new("RFB")
    )
    charred_mural = make_oyo_palace_mural_wall_material("Cena21CharredMural2K", uv_scale=(1.0, 1.0, 1.0), darken=0.32)
    mural_mat = make_oyo_palace_mural_wall_material("Cena21GateMural2K", uv_scale=(1.0, 1.0, 1.0), darken=0.78)
    charred_wood = (
        make_ph_pbr_material(
            "bark_brown_02", name="Cena21CharredWood2K",
            uv_scale=(3.0, 3.0, 1.0), tint_rgb=(0.07, 0.055, 0.05),
            tint_fac=0.88, rough_add=0.25, normal_strength=2.0, disp_scale=0.0,
        )
        if polyhaven_ready() else bpy.data.materials.new("WFB")
    )

    # === PALCO 1 (Y = 0): SALÃO REAL CARBONIZADO + TRONO VAZIO + ṢÀNGÓ DE COSTAS E LONGE ===
    bpy.ops.mesh.primitive_plane_add(size=45.0, location=(0.0, 0.0, 0.0))
    bpy.context.active_object.data.materials.append(ash_floor_mat)
    build_painted_palace_wall_segment(scene, "HallCharredBack", (0.0, 7.2, 0.0), length=20.0, height=5.2, mat=charred_mural, seed=2101)
    build_painted_palace_wall_segment(scene, "HallCharredL", (-9.0, 0.0, 0.0), length=16.0, height=5.0, rot_z_deg=90.0, mat=charred_mural, seed=2102)
    build_painted_palace_wall_segment(scene, "HallCharredR", ( 9.0, 0.0, 0.0), length=16.0, height=5.0, rot_z_deg=90.0, mat=charred_mural, seed=2103)
    for sx in (-4.8, 4.8):
        for sy in (-2.5, 2.0):
            build_carved_opon_pillar(name=f"AshHallPillar_{sx:+.1f}_{sy:+.1f}", height=4.8, parent=None, mat=charred_wood, loc=(sx, sy, 0.0))

    build_oyo_royal_throne_dais(scene, location=(0.0, 3.6, 0.0))
    # Ṣàngó sozinho, DE COSTAS (olhando +Y para o trono vazio carbonizado!) e distante da câmera!
    s1_arm, _ = load_alaafin_sango(location=(0.0, -2.4, 0.0), rot_z_deg=180.0, scale=1.0, tag="SangoAbdic")
    pose_bone_euler(s1_arm, "head", rx_deg=14.0, ry_deg=0.0, rz_deg=0.0)  # cabeça ligeiramente inclinada em remorso!

    # Luz fria rasgando o teto aberto destruído pelo fogo sobre o trono vazio + cinza no chão!
    hall_sky_ld = bpy.data.lights.new("CharredHallRoofShaft", type="SPOT")
    hall_sky_ld.energy = 8500.0
    hall_sky_ld.color = (0.58, 0.72, 0.90)
    hall_sky_ld.spot_size = math.radians(48.0)
    hall_sky_ld.spot_blend = 0.65
    hall_sky_o = bpy.data.objects.new("CharredHallRoofShaft", hall_sky_ld)
    scene.collection.objects.link(hall_sky_o)
    hall_sky_o.location = Vector((-2.4, 1.5, 11.5))
    aim_obj_at(hall_sky_o, Vector((0.0, 2.8, 0.9)))

    hall_warm_ld = bpy.data.lights.new("CharredHallLowRim", type="AREA")
    hall_warm_ld.energy = 420.0
    hall_warm_ld.color = (1.0, 0.56, 0.24)
    hall_warm_ld.size = 3.2
    hall_warm_o = bpy.data.objects.new("CharredHallLowRim", hall_warm_ld)
    scene.collection.objects.link(hall_warm_o)
    hall_warm_o.location = Vector((5.8, 5.2, 2.2))
    aim_obj_at(hall_warm_o, Vector((0.0, -1.8, 1.2)))

    # === PALCO 2 (Y = 100): PORTÕES DE BARRO PINTADOS DE Ọ̀YỌ́ + MULTIDÃO EM SILHUETA NA POEIRA ===
    bpy.ops.mesh.primitive_plane_add(size=75.0, location=(0.0, 100.0, 0.0))
    bpy.context.active_object.data.materials.append(red_floor_mat)
    build_painted_palace_wall_segment(scene, "OyoGateWallL", (-12.5, 104.0, 0.0), length=17.0, height=5.4, thickness=1.1, mat=mural_mat, seed=2110)
    build_painted_palace_wall_segment(scene, "OyoGateWallR", ( 12.5, 104.0, 0.0), length=17.0, height=5.4, thickness=1.1, mat=mural_mat, seed=2111)
    for sx in (-4.4, 4.4):
        build_organic_mud_gate_tower(scene, f"OyoGateTower21_{sx:+.1f}", (sx, 104.0, 0.0), width=3.4, height=7.0, mat=mural_mat, seed=2115 + int(sx))

    # 12 súditos leais em silhueta distante correndo em direção aos portões (todos de costas/3/4 traseiro e desarmados!)
    crowd_runners = []
    rng = random.Random(2121)
    for ci in range(12):
        cx = rng.uniform(-7.2, 7.2)
        cy = 91.5 + rng.uniform(0.0, 9.5)
        arm_c, _ = spawn_unarmed_yoruba_citizen(location=(cx, cy, 0.0), rot_z_deg=180.0 + rng.uniform(-16, 16), scale=rng.uniform(0.92, 1.02), tag=f"GateCitizen_{ci}", variant=ci)
        pose_bone_euler(arm_c, "spine_02", rx_deg=14.0, ry_deg=0.0, rz_deg=0.0)
        pose_bone_euler(arm_c, "upperarm_l", rx_deg=-42.0, ry_deg=18.0, rz_deg=0.0)
        crowd_runners.append((arm_c, Vector((cx, cy, 0.0)), rng.uniform(0.75, 1.25)))

    dust_p2 = _add_dust_haze_volume(scene, "GateDustHaze", (0.0, 98.0, 2.6), (34.0, 28.0, 5.2), density=0.026, color=(0.56, 0.36, 0.20))

    # === PALCO 3 (Y = 200): FÚRIA EM CONTRALUZ + FUMAÇA DENSA (ṢÀNGÓ DE COSTAS ERGUENDO LÂMINA — ZERO GORE!) ===
    bpy.ops.mesh.primitive_plane_add(size=60.0, location=(0.0, 200.0, 0.0))
    bpy.context.active_object.data.materials.append(red_floor_mat)
    build_painted_palace_wall_segment(scene, "FuryBackWallL", (-11.0, 209.0, 0.0), length=15.0, height=5.0, mat=mural_mat, seed=2130)
    build_painted_palace_wall_segment(scene, "FuryBackWallR", ( 11.0, 209.0, 0.0), length=15.0, height=5.0, mat=mural_mat, seed=2131)

    s3_arm, _ = load_alaafin_sango(location=(0.0, 199.8, 0.0), rot_z_deg=168.0, scale=1.04, tag="SangoFury")
    pose_bone_euler(s3_arm, "spine_02", rx_deg=10.0, ry_deg=0.0, rz_deg=-12.0)
    pose_bone_euler(s3_arm, "upperarm_r", rx_deg=-118.0, ry_deg=-26.0, rz_deg=12.0)
    pose_bone_euler(s3_arm, "lowerarm_r", rx_deg=-22.0, ry_deg=0.0, rz_deg=0.0)
    # Luz de contraluz âmbar-fogo mais alta (fora do eixo direto da câmera para não mostrar ponto branco de lâmpada!)
    fury_back_ld = bpy.data.lights.new("FuryBacklight", type="SPOT")
    fury_back_ld.energy = 24000.0
    fury_back_ld.color = (1.0, 0.50, 0.18)
    fury_back_ld.spot_size = math.radians(56.0)
    fury_back_ld.spot_blend = 0.65
    fury_back_o = bpy.data.objects.new("FuryBacklight", fury_back_ld)
    scene.collection.objects.link(fury_back_o)
    fury_back_o.location = Vector((-1.4, 213.5, 6.4))
    aim_obj_at(fury_back_o, Vector((0.0, 199.8, 1.4)))
    dust_p3 = _add_dust_haze_volume(scene, "FurySmokeHaze", (0.0, 202.0, 2.8), (28.0, 24.0, 5.6), density=0.042, color=(0.48, 0.30, 0.18))

    # === PALCO 4 (Y = 300): PRAÇA DESERTA AO CREPÚSCULO — LANÇAS, ESCUDOS E PANOS CAÍDOS BEM LEGÍVEIS (ZERO CORPOS!) ===
    bpy.ops.mesh.primitive_plane_add(size=75.0, location=(0.0, 300.0, 0.0))
    bpy.context.active_object.data.materials.append(red_floor_mat)
    build_painted_palace_wall_segment(scene, "SquareBackWall", (0.0, 311.5, 0.0), length=26.0, height=4.8, mat=mural_mat, seed=2140)
    build_painted_palace_wall_segment(scene, "SquareWallR", ( 13.0, 302.0, 0.0), length=20.0, height=4.6, rot_z_deg=90.0, mat=mural_mat, seed=2142)
    build_fallen_spears_and_cloths(scene, center=(0.0, 300.0, 0.0), seed=2145)

    # Iluminação dedicada do crepúsculo na praça deserta (céu azul-ardósia #4B627A + feixe âmbar rasante lateral!)
    sq_sky_ld = bpy.data.lights.new("SquareTwilightSky", type="AREA")
    sq_sky_ld.energy = 2600.0
    sq_sky_ld.color = (0.46, 0.62, 0.84)
    sq_sky_ld.size = 14.0
    sq_sky_o = bpy.data.objects.new("SquareTwilightSky", sq_sky_ld)
    scene.collection.objects.link(sq_sky_o)
    sq_sky_o.location = Vector((-4.0, 294.0, 11.5))
    aim_obj_at(sq_sky_o, Vector((0.0, 301.0, 0.2)))

    sq_rake_ld = bpy.data.lights.new("SquareDuskRakingKey", type="SPOT")
    sq_rake_ld.energy = 11500.0
    sq_rake_ld.color = (1.0, 0.60, 0.28)
    sq_rake_ld.spot_size = math.radians(62.0)
    sq_rake_ld.spot_blend = 0.55
    sq_rake_o = bpy.data.objects.new("SquareDuskRakingKey", sq_rake_ld)
    scene.collection.objects.link(sq_rake_o)
    sq_rake_o.location = Vector((-16.5, 295.0, 4.8))
    aim_obj_at(sq_rake_o, Vector((0.5, 301.0, 0.3)))

    # Sol crepuscular rasante para Palcos 2 e 4 (sombras compridas na terra vermelha!)
    dusk_ld = bpy.data.lights.new("OyoDuskSun21", type="SUN")
    dusk_ld.energy = 4.8
    dusk_ld.color = (1.0, 0.62, 0.30)
    dusk_ld.angle = math.radians(2.0)
    dusk_o = bpy.data.objects.new("OyoDuskSun21", dusk_ld)
    scene.collection.objects.link(dusk_o)
    dusk_o.rotation_euler = Euler((math.radians(80.0), 0.0, math.radians(156.0)), "XYZ")

    return {
        "sky_mix": sky_mix, "bg": bg, "dusk_o": dusk_o,
        "crowd_runners": crowd_runners, "dust_p2": dust_p2, "dust_p3": dust_p3,
    }


def main():
    args = parse_args()
    cam_path = (PROJECT_ROOT / args.camera).resolve()
    out_dir = (PROJECT_ROOT / args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    cam_data = ensure_cena21_camera_json(cam_path)
    frames_meta = cam_data["frames"]

    scene = reset_scene()
    configure_cycles(scene, quality=args.quality, samples=args.samples)
    scene.cycles.volume_bounces = 0
    scene.cycles.volume_step_rate = 4.0
    scene.cycles.volume_max_steps = 64
    scene.view_settings.exposure = 0.08
    apply_estilo_md_compositor(scene, vignette_strength=0.20)

    h = build_cena21_world(scene)

    cam_d = bpy.data.cameras.new("Cena21Cam")
    cam_d.sensor_width = 36.0
    cam_d.clip_end = 600.0
    cam_o = bpy.data.objects.new("Cena21Cam", cam_d)
    scene.collection.objects.link(cam_o)
    scene.camera = cam_o

    if args.frames:
        frame_list = [int(x.strip()) for x in args.frames.split(",") if x.strip()]
    elif args.start_frame is not None and args.end_frame is not None:
        frame_list = list(range(args.start_frame, args.end_frame + 1))
    else:
        frame_list = [180, 480, 710, 920]

    for fn in frame_list:
        meta = frames_meta[fn - 1]
        shot = meta["shot"]
        is_p1 = (shot == "shot_01_salao_cinzas_trono_vazio")
        is_p2 = (shot == "shot_02_portoes_multidao_silhueta")
        is_p3 = (shot == "shot_03_furia_contraluz_silhueta")

        h["dusk_o"].hide_render = (is_p1 or is_p3)
        h["dust_p2"].hide_render = not is_p2
        h["dust_p3"].hide_render = not is_p3
        h["sky_mix"].inputs[0].default_value = 0.85 if (is_p1 or is_p3) else (0.52 if is_p2 else 0.72)
        h["bg"].inputs["Strength"].default_value = 0.16 if (is_p1 or is_p3) else (0.38 if is_p2 else 0.28)

        if is_p2:
            dt = (fn - 337) / 24.0
            for arm_c, base_p, spd in h["crowd_runners"]:
                arm_c.location = Vector((base_p.x, base_p.y + dt * spd * 0.55, 0.0))

        aim_camera(cam_o, meta["pos_blender"], meta["target_blender"], focal_mm=meta["focal_mm"])

        scene.frame_set(fn)
        out_file = out_dir / f"frame_{fn:06d}.png"
        scene.render.filepath = str(out_file)
        bpy.ops.render.render(write_still=True)
        print(f"RENDERED {out_file} ({shot})", flush=True)


if __name__ == "__main__":
    main()

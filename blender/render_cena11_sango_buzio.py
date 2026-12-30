"""
Cena 11 Oficial — BLOCO 03: A Ascensão de Ṣàngó e a Recusa do Último Búzio (34 s = 816 frames @ 24 fps).
Parágrafos 5, 6 e 7 (78 palavras ÷ 2,4 pal/s = 32,5 s -> 34 s exatos!):
- REGRA PERMANENTE (AGENTS.md): TODO personagem 3D filmado SEMPRE DE COSTAS e MAIS LONGE da câmera!
- Plano 1 (0–10 s • f1–240): Ascensão de Ṣàngó como 4º Aláàfin — Ṣàngó filmado DE COSTAS / 3/4 traseiro
  à distância (destacando as 48 tranças longas, pele de leopardo e Oṣé erguido!) entre pilares entalhados
  de Iroko com braseiros acesos à frente!
- Plano 2 (10–23 s • f241–552): Mensageiros do Ọlọ́wù — plano amplo tenso filmado DE TRÁS DOS PORTÕES
  de Òkò com os mensageiros e estandartes índigo hostis de Òwu bem distantes na poeira!
- Plano 3 (23–34 s • f553–816): Close macro 85 mm dramático nos Búzios Reais (*Owó Ẹyọ*) caídos na
  terra vermelha laterítica diante do brilho quente do fogo (*"recusou-se a pagar um único búzio"*).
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

from assets_bloco03 import build_cowrie_shells_cluster, build_kingdom_war_banner
from assets_oyo import build_carved_opon_pillar, build_ruined_odi_wall
from cycles_utils import aim_camera, configure_cycles, find_node, reset_scene, set_input
from load_character_blend import load_alaafin_sango, load_soldado_eso, pose_bone_euler
from polyhaven_oyo import (
    PH_ROOT,
    _load_image,
    apply_estilo_md_compositor,
    load_ph_model_prototypes,
    make_multilayer_oyo_stone_mud_material,
    make_ph_pbr_material,
    make_weathered_wood_ph_material,
    polyhaven_ready,
    spawn_instance,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--camera", default="scenes/cena11_sango_buzio/camera.json")
    p.add_argument("--out-dir", default="output/cena11_buzio")
    p.add_argument("--quality", choices=["still-low", "video-low", "final", "final-1080p"], default="final")
    p.add_argument("--samples", type=int, default=22)
    p.add_argument("--frames", default=None)
    p.add_argument("--start-frame", type=int, default=None)
    p.add_argument("--end-frame", type=int, default=None)
    return p.parse_args(argv)


def ensure_cena11_camera_json(cam_path: Path):
    if cam_path.exists():
        return json.loads(cam_path.read_text(encoding="utf-8"))
    cam_path.parent.mkdir(parents=True, exist_ok=True)
    fps = 24
    total_frames = 816  # 34,0 s
    frames = []
    for f in range(1, total_frames + 1):
        t = (f - 1) / float(fps)
        if f <= 240:
            # PLANO 1 (0–10 s): Ṣàngó DE COSTAS e a 6,5 m da câmera olhando para o pátio real iluminado!
            shot = "shot_01_ascensao_sango_costas_pilares"
            u = (f - 1) / 239.0
            ease = u * u * (3.0 - 2.0 * u)
            pos = [-0.85 + 0.70 * ease, -6.4 + 0.9 * ease, 1.32 + 0.45 * ease]
            tgt = [0.0, 2.2, 1.58 + 0.25 * ease]
            focal = 42.0
        elif f <= 552:
            # PLANO 2 (10–23 s): Mensageiros de Òwu BEM DISTANTES (18 m!) na poeira sob estandartes hostis!
            shot = "shot_02_mensageiros_owu_distantes"
            u = (f - 241) / 311.0
            ease = u * u * (3.0 - 2.0 * u)
            pos = [0.0, 22.0 + 2.2 * ease, 1.75]
            tgt = [0.0, 42.0, 1.85]
            focal = 46.0
        else:
            # PLANO 3 (23–34 s): Close macro 85 mm nos Búzios Reais (*Owó Ẹyọ*) na terra vermelha (x = 24.0)!
            shot = "shot_03_recusa_buzios_macro"
            u = (f - 553) / 263.0
            ease = u * u * (3.0 - 2.0 * u)
            pos = [24.22 - 0.14 * ease, -0.44 + 0.12 * ease, 0.25 - 0.05 * ease]
            tgt = [24.0, 0.0, 0.015]
            focal = 85.0

        frames.append({
            "frame": f, "t": round(t, 4), "shot": shot,
            "cut": f in (241, 553),
            "pos_blender": [round(x, 4) for x in pos],
            "target_blender": [round(x, 4) for x in tgt],
            "focal_mm": focal,
        })
    data = {"scene": "cena11_sango_buzio", "fps": fps, "total_frames": total_frames, "duration_s": 34.0, "frames": frames}
    cam_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return data


def build_cena11_world(scene):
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
            mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(174.0))
            nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
            env = nt.nodes.new("ShaderNodeTexEnvironment")
            env.image = _load_image(hpath, colorspace="Linear Rec.709")
            nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
            nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    else:
        bg.inputs["Color"].default_value = (0.28, 0.22, 0.18, 1.0)
    bg.inputs["Strength"].default_value = 0.42
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Sol baixo rasante dourado (~4.076 K)
    sun_ld = bpy.data.lights.new("Cena11BackSun", type="SUN")
    sun_ld.energy = 5.4
    sun_ld.color = (1.0, 0.74, 0.44)
    sun_ld.angle = math.radians(1.6)
    sun_o = bpy.data.objects.new("Cena11BackSun", sun_ld)
    scene.collection.objects.link(sun_o)
    sun_o.rotation_euler = Euler((math.radians(74.0), 0.0, math.radians(168.0)), "XYZ")

    # Solo contínuo laterítico 2K
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=90, y_subdivisions=90, size=220.0, location=(10.0, 35.0, 0.0))
    ground = bpy.context.active_object
    ground.name = "Cena11Ground"
    if polyhaven_ready():
        gmat = make_ph_pbr_material(
            "red_laterite_soil_stones", name="Cena11Soil2K",
            uv_scale=(30.0, 30.0, 1.0), tint_rgb=(0.82, 0.48, 0.30),
            tint_fac=0.46, rough_add=0.18, normal_strength=1.45, disp_scale=0.0,
        )
        bsdf_g = find_node(gmat.node_tree.nodes, "BSDF_PRINCIPLED")
        if bsdf_g:
            set_input(bsdf_g, "Specular IOR Level", 0.10)
        ground.data.materials.append(gmat)

    wall_mat = make_multilayer_oyo_stone_mud_material("Cena11Walls2K") if polyhaven_ready() else bpy.data.materials.new("WFB")
    wood_mat = make_weathered_wood_ph_material("Cena11Iroko2K") if polyhaven_ready() else bpy.data.materials.new("WoodFB")

    # === ZONA PLANO 1 (x=0, y=0): ASCENSÃO DE ṢÀNGÓ DE COSTAS ENTRE PILARES DE IROKO! ===
    for pi, px in enumerate((-2.8, 2.8, -5.2, 5.2)):
        build_carved_opon_pillar(name=f"AscensionIrokoPillar_{pi}", height=3.6, mat=wood_mat, loc=(px, 3.2, 0.0))
    w_p1 = build_ruined_odi_wall(location=(0.0, 8.2, -0.15), with_roots=False, seed=1101, mud_mat=wall_mat, root_mat=None, include_procedural_grass=False)
    w_p1.scale = Vector((2.0, 1.2, 1.5))

    # Luz quente forte de fogo vinda da frente de Ṣàngó (recortando sua silhueta DE COSTAS!)
    fire_ld = bpy.data.lights.new("AscensionFireBackLight", type="POINT")
    fire_ld.energy = 850.0
    fire_ld.color = (1.0, 0.42, 0.10)
    fire_ld.shadow_soft_size = 0.65
    fire_o = bpy.data.objects.new("AscensionFireBackLight", fire_ld)
    scene.collection.objects.link(fire_o)
    fire_o.location = Vector((0.0, 3.2, 1.85))

    # Ṣàngó DE COSTAS (rot_z = 162° -> 3/4 traseiro olhando para o palácio, exibindo tranças, leopardo e Oṣé!)
    sango_arm, _ = load_alaafin_sango(location=(0.0, 0.2, 0.0), rot_z_deg=162.0, tag="AscensionSangoBack")
    pose_bone_euler(sango_arm, "upperarm_r", rx_deg=-24, ry_deg=-42, rz_deg=12)
    pose_bone_euler(sango_arm, "lowerarm_r", rx_deg=-46, ry_deg=-6, rz_deg=10)
    pose_bone_euler(sango_arm, "upperarm_l", rx_deg=8, ry_deg=38, rz_deg=-10)

    # 2 Guardas Ẹṣọ́ também DE COSTAS e bem afastados nas laterais
    load_soldado_eso(location=(-3.8, 1.6, 0.0), rot_z_deg=168.0, tag="AscGuardL", hide_fur_for_distant=True, variant=0)
    load_soldado_eso(location=( 3.8, 1.6, 0.0), rot_z_deg=-168.0, tag="AscGuardR", hide_fur_for_distant=True, variant=1)

    # === ZONA PLANO 2 (x=0, y=22..60): PORTÕES ABERTOS DE ÒKÒ (±12,4 m) + MENSAGEIROS DE ÒWU DISTANTES NA POEIRA! ===
    for wi, (wx, wy, rz) in enumerate(((-12.4, 29.0, 8.0), (12.4, 29.0, -8.0))):
        wg = build_ruined_odi_wall(location=(wx, wy, -0.15), with_roots=False, seed=1120 + wi, mud_mat=wall_mat, root_mat=None, include_procedural_grass=False)
        wg.scale = Vector((1.15, 1.15, 1.40))
        wg.rotation_euler = Euler((0.0, 0.0, math.radians(rz)), "XYZ")

    # 2 Sentinelas de Ọ̀yọ́ em primeiro plano DE COSTAS olhando para os mensageiros distantes!
    load_soldado_eso(location=(-2.8, 29.2, 0.0), rot_z_deg=172.0, tag="GateGuardL", hide_fur_for_distant=True, variant=0)
    load_soldado_eso(location=( 2.8, 29.2, 0.0), rot_z_deg=-172.0, tag="GateGuardR", hide_fur_for_distant=True, variant=1)

    # Mensageiros hostis de Òwu BEM LONGE (y = 43 m -> ~20 m da câmera, em silhueta na neblina + estandartes índigo!)
    load_soldado_eso(location=(-1.4, 43.0, 0.0), rot_z_deg=12.0, tag="OwuMsg1", hide_fur_for_distant=True, variant=1)
    load_soldado_eso(location=( 1.4, 43.2, 0.0), rot_z_deg=-12.0, tag="OwuMsg2", hide_fur_for_distant=True, variant=0)
    _, fl1 = build_kingdom_war_banner("OwuMsgBanner1", location=(-3.0, 44.5, 0.0), rot_z_deg=8.0, is_oyo=False)
    _, fl2 = build_kingdom_war_banner("OwuMsgBanner2", location=( 3.0, 44.5, 0.0), rot_z_deg=-8.0, is_oyo=False)

    # Neblina seca volumétrica na zona dos portões (y = 26..75)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 50.0, 10.0))
    fog = bpy.context.active_object
    fog.scale = (90.0, 55.0, 22.0)
    fmat = bpy.data.materials.new("GateDustHaze")
    if hasattr(fmat, "use_nodes"):
        fmat.use_nodes = True
    fnt = fmat.node_tree; fnt.nodes.clear()
    fout = fnt.nodes.new("ShaderNodeOutputMaterial")
    vol = fnt.nodes.new("ShaderNodeVolumeScatter")
    vol.inputs["Color"].default_value = (0.82, 0.60, 0.40, 1.0)
    vol.inputs["Density"].default_value = 0.0060
    vol.inputs["Anisotropy"].default_value = 0.72
    fnt.links.new(vol.outputs["Volume"], fout.inputs["Volume"])
    fog.data.materials.append(fmat)
    fog.visible_shadow = False

    if polyhaven_ready():
        trees = load_ph_model_prototypes("searsia_burchellii", name_filter=lambda n: n.endswith("_LOD2") and ("medium" in n or "small" in n), dry_savannah_tint=(0.74, 0.56, 0.38))
        if trees:
            for ti, (tx, ty, sc, rz) in enumerate(((-12, 46, 2.2, 20), (13, 48, 2.3, -45), (-15, 60, 2.4, 80))):
                spawn_instance(f"GateTree_{ti}", trees[ti % len(trees)], (tx, ty, 0.0), (0, 0, rz), sc, sink_z=0.14)

    # === ZONA PLANO 3 (x = 24.0, y = 0.0): CLOSE MACRO 85 MM NOS BÚZIOS REAIS (*OWÓ ẸYỌ*) ===
    build_cowrie_shells_cluster(location=(24.0, 0.0, 0.0), count=38, spread=0.24, seed=1103)
    cw_ld = bpy.data.lights.new("CowrieFireGlow", type="AREA")
    cw_ld.energy = 18.0
    cw_ld.color = (1.0, 0.48, 0.14)
    cw_ld.size = 0.45
    cw_l = bpy.data.objects.new("CowrieFireGlow", cw_ld)
    scene.collection.objects.link(cw_l)
    cw_l.location = Vector((23.55, 0.45, 0.32))
    cw_l.rotation_euler = (Vector((24.0, 0.0, 0.01)) - cw_l.location).to_track_quat("-Z", "Y").to_euler()

    return {"fire_o": fire_o, "cw_l": cw_l, "flags": [fl1, fl2], "fog": fog}


def main():
    args = parse_args()
    cam_path = (PROJECT_ROOT / args.camera).resolve()
    cam_data = ensure_cena11_camera_json(cam_path)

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

    h = build_cena11_world(scene)
    apply_estilo_md_compositor(scene, vignette_strength=0.19)

    cam_d = bpy.data.cameras.new("Cena11Cam")
    cam_d.sensor_width = 36.0
    cam_d.clip_start = 0.05
    cam_d.clip_end = 300.0
    cam_obj = bpy.data.objects.new("Cena11Cam", cam_d)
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
    print(f"[Cena 11 Ascensão Ṣàngó & Búzios] Renderizando {len(selected)} frame(s) ({args.quality}, {scene.cycles.samples} smp)...", flush=True)

    for fr in selected:
        fnum = fr["frame"]
        t_sec = fr["t"]
        scene.frame_set(fnum)
        flicker = 0.88 + 0.14 * math.sin(t_sec * 10.5) + 0.06 * math.cos(t_sec * 18.2)
        h["fire_o"].data.energy = 850.0 * flicker
        h["cw_l"].data.energy = 20.0 * flicker
        for fi, fl in enumerate(h["flags"]):
            fl.rotation_euler = Euler((math.radians(5.0 * math.sin(t_sec * 2.4 + fi * 1.5)), 0.0, 0.0), "XYZ")

        h["fog"].hide_render = not (241 <= fnum <= 552)
        pos = Vector(fr["pos_blender"])
        tgt = Vector(fr["target_blender"])
        aim_camera(cam_obj, location=pos, target=tgt, focal_mm=float(fr["focal_mm"]))
        if fnum > 552:
            cam_d.dof.use_dof = True
            cam_d.dof.focus_distance = (tgt - pos).length
            cam_d.dof.aperture_fstop = 2.6
        else:
            cam_d.dof.use_dof = False

        bpy.context.view_layer.update()
        scene.render.filepath = str(out_dir / f"frame_{fnum:06d}.png")
        bpy.ops.render.render(write_still=True)
        print(f"  [OK] Frame {fnum:04d} ({fr['shot']})", flush=True)


if __name__ == "__main__":
    main()

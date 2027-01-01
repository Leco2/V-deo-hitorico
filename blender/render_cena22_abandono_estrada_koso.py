"""
Cena 22 Oficial — BLOCO 05: O Abandono na Estrada e a Solidão em Kòso (44,0 s = 1.056 frames @ 24 fps).
Consulta estilo.md + AGENTS.md:
- Plano 1 (1:56–2:15 • f1–456): Voo aéreo 3D afastando-se sobre longa estrada de terra vermelha na savana ao crepúsculo
  (#0F1B29 + horizonte âmbar); silhuetas distantes de Ṣàngó seguindo adiante enquanto os grupos de Biri e Omiran
  param, viram e regressam em direção às muralhas distantes de Ọ̀yọ́.
- Plano 2 (2:15–2:32 • f457–864): Corte seco para plano aberto monumental imóvel isolando Ṣàngó COMPLETAMENTE SOZINHO
  DE COSTAS e pequeno na imensidão vazia da estrada sob céu azul-ardósia #0F1B29.
- Plano 3 (2:32–2:40 • f865–1056): Corte seco para Kòso — silhueta muito distante parada diante da GRANDE ÁRVORE
  SAGRADA DE KARITÉ, vento agitando folhas secas caindo no crepúsculo; grua lenta subindo pela copa contra o céu
  noturno (ZERO corda ou enforcamento explícito — elipse poética e respeitosa!).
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

from assets_bloco05 import (
    aim_obj_at,
    animate_karite_wind_leaves,
    build_oyo_palace_valley_complex,
    build_sacred_karite_tree,
    spawn_ph_obj,
    spawn_unarmed_yoruba_citizen,
)
from cycles_utils import aim_camera, configure_cycles, reset_scene
from load_character_blend import load_ajaka, load_alaafin_sango, load_soldado_eso
from polyhaven_oyo import (
    PH_ROOT,
    _load_image,
    apply_estilo_md_compositor,
    load_ph_model_prototypes,
    polyhaven_ready,
    spawn_instance,
)
from render_cena09_trono_ajaka import (
    _make_blended_savannah_road_terrain_mat,
    _make_crisp_3scale_rock_cliff_mat,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--camera", default="scenes/cena22_abandono_koso/camera.json")
    p.add_argument("--out-dir", default="output/cena22_abandono_koso")
    p.add_argument("--quality", choices=["still-low", "video-low", "final", "final-1080p"], default="final")
    p.add_argument("--samples", type=int, default=22)
    p.add_argument("--frames", default=None)
    p.add_argument("--start-frame", type=int, default=None)
    p.add_argument("--end-frame", type=int, default=None)
    return p.parse_args(argv)


def ensure_cena22_camera_json(cam_path: Path):
    if cam_path.exists():
        data = json.loads(cam_path.read_text(encoding="utf-8"))
        if data.get("version") == "v2_b05_estrada_karite_koso":
            return data
    cam_path.parent.mkdir(parents=True, exist_ok=True)
    fps = 24
    total_frames = 1056  # 44,0 s
    frames = []
    for f in range(1, total_frames + 1):
        t = (f - 1) / float(fps)
        if f <= 456:
            # PLANO 1 (1:56–2:15): Voo aéreo 3D afastando-se sobre a longa estrada vermelha enquanto a comitiva se divide!
            shot = "shot_01_voo_aereo_abandono_estrada"
            u = (f - 1) / 455.0
            ease = u * u * (3.0 - 2.0 * u)
            pos = [-16.0 - 6.0 * ease, -24.0 - 12.0 * ease, 13.5 + 4.5 * ease]
            tgt = [0.0, 26.0 + 10.0 * ease, 1.8]
            focal = 35.0
        elif f <= 864:
            # PLANO 2 (2:15–2:32): Plano longo IMÓVEL / monumental isolando Ṣàngó SOZINHO DE COSTAS na imensidão da estrada!
            shot = "shot_02_solidao_monumental_estrada"
            # Palco 2 isolado em X = -260, Y = 0 (ZERO sobreposição com Palco 1!)
            pos = [-259.6, -24.0, 2.55]
            tgt = [-260.0, 28.0, 2.8]
            focal = 35.0
        else:
            # PLANO 3 (2:32–2:40): Kòso — silhueta muito distante ao lado da Grande Árvore de Karité + grua subindo pela copa!
            shot = "shot_03_arvore_karite_koso_elipse"
            u = (f - 865) / 191.0
            ease = u * u * (3.0 - 2.0 * u)
            # Palco 3 isolado em X = 360, Y = 0 (horizonte 100% limpo sem borda de outro terreno!)
            pos = [360.0 - 1.2 + 2.4 * ease, -8.5 - 1.8 * ease, 1.90 + 3.9 * ease]
            tgt = [360.0, 18.0, 3.8 + 4.5 * ease]
            focal = 36.0

        frames.append({
            "frame": f, "t": round(t, 4), "shot": shot,
            "cut": f in (457, 865),
            "pos_blender": [round(x, 4) for x in pos],
            "target_blender": [round(x, 4) for x in tgt],
            "focal_mm": focal,
        })
    data = {"scene": "cena22_abandono_koso", "version": "v2_b05_estrada_karite_koso", "fps": fps, "total_frames": total_frames, "duration_s": 44.0, "frames": frames}
    cam_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return data


def _savanna_road_z(wx, wy):
    # Estrada reta suave em X ~ 3*sin(wy*0.025)
    rx = 3.2 * math.sin(wy * 0.022)
    d = abs(wx - rx)
    flat = min(1.0, max(0.0, (d - 6.5) / 14.0))
    return flat * (1.25 * math.sin(wx * 0.038 + wy * 0.026) + 0.7 * math.cos(wx * 0.075 - wy * 0.04))


def _build_road_terrain(scene, name, center_xy, size=240.0, has_road=True):
    cx, cy = center_xy
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=100, y_subdivisions=100, size=size, location=(cx, cy, 0.0))
    t = bpy.context.active_object
    t.name = name
    for v in t.data.vertices:
        wx = v.co.x + cx
        wy = v.co.y + cy
        v.co.z = _savanna_road_z(wx - cx, wy) if has_road else (
            0.55 * math.sin(wx * 0.05 + wy * 0.04) * min(1.0, max(0.0, (math.hypot(wx - cx, wy - 15.0) - 10.0) / 16.0))
        )
    for p in t.data.polygons:
        p.use_smooth = True

    if has_road:
        col_attr = t.data.color_attributes.new(name="RoadMask", type="BYTE_COLOR", domain="CORNER")
        verts = t.data.vertices
        for poly in t.data.polygons:
            for li in poly.loop_indices:
                co = verts[t.data.loops[li].vertex_index].co
                rx = 3.2 * math.sin((co.y + cy) * 0.022)
                d = abs(co.x - rx)
                m = max(0.0, min(1.0, 1.0 - (d - 3.0) / 3.8))
                col_attr.data[li].color = (m, m, m, 1.0)
        t.data.materials.append(_make_blended_savannah_road_terrain_mat(f"{name}_RoadMat", use_road_mask=True))
    else:
        t.data.materials.append(_make_blended_savannah_road_terrain_mat(f"{name}_KosoSoilMat", use_road_mask=False))
    return t


def build_cena22_world(scene):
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
    sky_mix.inputs[7].default_value = (0.015, 0.030, 0.056, 1.0)  # Crepúsculo azul-ardósia #0F1B29!
    if sky_src is not None:
        nt.links.new(sky_src, sky_mix.inputs[6])
    else:
        sky_mix.inputs[6].default_value = (0.26, 0.20, 0.16, 1.0)
    sky_mix.inputs[0].default_value = 0.72
    nt.links.new(sky_mix.outputs[2], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.34
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Sol muito baixo de crepúsculo (âmbar morrendo no horizonte para silhuetas épicas!)
    dusk_ld = bpy.data.lights.new("ExileDuskSun", type="SUN")
    dusk_ld.energy = 3.6
    dusk_ld.color = (1.0, 0.56, 0.28)
    dusk_ld.angle = math.radians(2.2)
    dusk_o = bpy.data.objects.new("ExileDuskSun", dusk_ld)
    scene.collection.objects.link(dusk_o)
    dusk_o.rotation_euler = Euler((math.radians(82.5), 0.0, math.radians(175.0)), "XYZ")

    # === PALCO 1 (X=0, Y=30) & PALCO 2 (X=-260, Y=30): LONGA ESTRADA VERMELHA NA SAVANA ===
    _build_road_terrain(scene, "SavannaExileRoad1", (0.0, 30.0), size=220.0, has_road=True)
    _build_road_terrain(scene, "SavannaExileRoad2", (-260.0, 30.0), size=220.0, has_road=True)

    # Muralhas distantes de Ọ̀yọ́ lá atrás no horizonte do Palco 1 (Y = 128 -> longe, para onde os desertores retornam!)
    build_oyo_palace_valley_complex(scene, center=(12.0, 125.0, 0.0), scale=0.85, charred=True, seed=2209)

    # Vegetação seca esparsa flanqueando as estradas (nunca obstruindo a estrada!)
    rng = random.Random(2222)
    if polyhaven_ready():
        trees = load_ph_model_prototypes("searsia_burchellii", dry_savannah_tint=(0.30, 0.28, 0.14))
        bushes = load_ph_model_prototypes("wild_rooibos_bush", dry_savannah_tint=(0.32, 0.26, 0.14))
        boulders = load_ph_model_prototypes("namaqualand_boulder_02")
        rock_mat = _make_crisp_3scale_rock_cliff_mat("Cena22SavannaRock2K")
        for base_x in (0.0, -260.0):
            for i in range(22):
                side = -1 if i % 2 == 0 else 1
                dx = side * rng.uniform(11.0, 62.0)
                wy = 30.0 + rng.uniform(-55.0, 75.0)
                wz = _savanna_road_z(dx, wy)
                if trees:
                    spawn_ph_obj(scene, trees[i % len(trees)], f"SavTree_{int(base_x)}_{i}", location=(base_x + dx, wy, wz), rot_z_deg=rng.uniform(0, 360), scale=rng.uniform(1.2, 2.0), sink_z=0.2)
            for i in range(26):
                side = -1 if i % 2 == 0 else 1
                dx = side * rng.uniform(7.5, 42.0)
                wy = 30.0 + rng.uniform(-40.0, 65.0)
                wz = _savanna_road_z(dx, wy)
                if bushes:
                    spawn_ph_obj(scene, bushes[i % len(bushes)], f"SavBush_{int(base_x)}_{i}", location=(base_x + dx, wy, wz), rot_z_deg=rng.uniform(0, 360), scale=rng.uniform(0.9, 1.4), sink_z=0.06)
            for i in range(8):
                side = -1 if i % 2 == 0 else 1
                dx = side * rng.uniform(16.0, 52.0)
                wy = 30.0 + rng.uniform(-20.0, 55.0)
                wz = _savanna_road_z(dx, wy)
                if boulders:
                    inst = spawn_ph_obj(scene, boulders[i % len(boulders)], f"SavRock_{int(base_x)}_{i}", location=(base_x + dx, wy, wz), rot_z_deg=rng.uniform(0, 360), scale=rng.uniform(1.8, 3.0), sink_z=0.7)
                    for ob in ([inst] + list(inst.children_recursive)):
                        if ob.type == "MESH":
                            ob.data.materials.clear()
                            ob.data.materials.append(rock_mat)

    # Palco 1 Personagens: Ṣàngó seguindo adiante na estrada (-Y -> +Y? Espera: Ṣàngó vai em direção a -Y ou +Y?
    # Como a câmera está em Y=-24 olhando +Y, Ṣàngó caminha de costas para frente (+Y), e Biri/Omiran + comitiva viram
    # para regressar em direção às muralhas/lado oposto ou param olhando para trás!)
    s_p1, _ = load_alaafin_sango(location=(1.8, 22.0, 0.0), rot_z_deg=180.0, scale=1.0, tag="SangoRoadSplit")
    returning_group = []
    # 7 figuras (Biri, Omiran e cortesãos) atrás dele na estrada virando para voltar em direção a -Y / lateral!
    split_specs = [
        (-1.4,  8.5,   8.0),
        ( 2.6,  9.2, -12.0),
        (-3.2,  5.5,  14.0),
        ( 0.8,  4.8,  -6.0),
        ( 4.1,  6.2, -18.0),
        (-2.2,  2.2,  10.0),
        ( 2.2,  1.8, -10.0),
    ]
    for ri, (rx, ry, rrz) in enumerate(split_specs):
        arm_r, _ = spawn_unarmed_yoruba_citizen(location=(rx, ry, 0.0), rot_z_deg=rrz, scale=0.96, tag=f"RetinueReturn_{ri}", variant=ri)
        returning_group.append((arm_r, Vector((rx, ry, 0.0))))

    # Palco 2 Personagem: Ṣàngó COMPLETAMENTE SOZINHO, pequeno e DE COSTAS no meio da estrada vazia!
    s_p2, _ = load_alaafin_sango(location=(-259.4, 2.5, 0.0), rot_z_deg=180.0, scale=1.0, tag="SangoAloneRoad")

    # === PALCO 3 (X = 360, Y = 0): KÒSO — GRANDE ÁRVORE SAGRADA DE KARITÉ + SILHUETA DISTANTE + VEGETAÇÃO REAL ===
    _build_road_terrain(scene, "KosoSacredGround", (360.0, 12.0), size=200.0, has_road=False)
    karite_root, wind_leaves = build_sacred_karite_tree(scene, location=(360.0, 18.0, 0.0), scale=1.18, seed=2250)

    # Vegetação seca e afloramentos graníticos reais da savana de Kòso ao redor da base da árvore!
    if polyhaven_ready():
        for i in range(18):
            side = -1 if i % 2 == 0 else 1
            bx = 360.0 + side * rng.uniform(4.5, 22.0)
            by = rng.uniform(2.0, 26.0)
            if bushes:
                spawn_ph_obj(scene, bushes[i % len(bushes)], f"KosoBush_{i}", location=(bx, by, 0.0), rot_z_deg=rng.uniform(0, 360), scale=rng.uniform(0.75, 1.35), sink_z=0.06)
        for i, (rx, ry, rsc) in enumerate(((352.5, 16.0, 1.4), (368.0, 15.5, 1.7), (355.0, 21.5, 1.2))):
            if boulders:
                inst = spawn_ph_obj(scene, boulders[i % len(boulders)], f"KosoGranite_{i}", location=(rx, ry, 0.0), rot_z_deg=rng.uniform(0, 360), scale=rsc, sink_z=0.45 * rsc)
                for ob in ([inst] + list(inst.children_recursive)):
                    if ob.type == "MESH":
                        ob.data.materials.clear()
                        ob.data.materials.append(rock_mat)

    # Silhueta MUITO DISTANTE e solene de Ṣàngó ligeiramente à esquerda do tronco para leitura perfeita (ZERO corda!)
    s_p3, _ = load_alaafin_sango(location=(356.6, 8.8, 0.0), rot_z_deg=165.0, scale=0.96, tag="SangoKosoDistant")

    # Luz fria azul-ardósia recortando a copa monumental da Árvore de Karité contra a noite!
    koso_rim_ld = bpy.data.lights.new("KosoTreeTwilightRim", type="AREA")
    koso_rim_ld.energy = 6800.0
    koso_rim_ld.color = (0.42, 0.58, 0.84)
    koso_rim_ld.size = 14.0
    koso_rim_o = bpy.data.objects.new("KosoTreeTwilightRim", koso_rim_ld)
    scene.collection.objects.link(koso_rim_o)
    koso_rim_o.location = Vector((360.0, 34.0, 11.0))
    aim_obj_at(koso_rim_o, Vector((360.0, 16.0, 4.5)))

    return {
        "sky_mix": sky_mix, "bg": bg, "dusk_o": dusk_o,
        "s_p1": s_p1, "returning_group": returning_group, "s_p2": s_p2,
        "wind_leaves": wind_leaves,
    }


def main():
    args = parse_args()
    cam_path = (PROJECT_ROOT / args.camera).resolve()
    out_dir = (PROJECT_ROOT / args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    cam_data = ensure_cena22_camera_json(cam_path)
    frames_meta = cam_data["frames"]

    scene = reset_scene()
    configure_cycles(scene, quality=args.quality, samples=args.samples)
    scene.cycles.volume_bounces = 0
    scene.cycles.volume_step_rate = 4.0
    scene.cycles.volume_max_steps = 64
    scene.view_settings.exposure = 0.08
    apply_estilo_md_compositor(scene, vignette_strength=0.20)

    h = build_cena22_world(scene)

    cam_d = bpy.data.cameras.new("Cena22Cam")
    cam_d.sensor_width = 36.0
    cam_d.clip_end = 750.0
    cam_o = bpy.data.objects.new("Cena22Cam", cam_d)
    scene.collection.objects.link(cam_o)
    scene.camera = cam_o

    if args.frames:
        frame_list = [int(x.strip()) for x in args.frames.split(",") if x.strip()]
    elif args.start_frame is not None and args.end_frame is not None:
        frame_list = list(range(args.start_frame, args.end_frame + 1))
    else:
        frame_list = [240, 660, 960]

    for fn in frame_list:
        meta = frames_meta[fn - 1]
        shot = meta["shot"]
        is_p1 = (shot == "shot_01_voo_aereo_abandono_estrada")
        is_p2 = (shot == "shot_02_solidao_monumental_estrada")
        is_p3 = (shot == "shot_03_arvore_karite_koso_elipse")

        if is_p1:
            dt = (fn - 1) / 24.0
            h["s_p1"].location = Vector((1.8 + 0.06 * dt, 22.0 + dt * 0.65, 0.0))
            for arm_r, bp in h["returning_group"]:
                arm_r.location = Vector((bp.x, bp.y - dt * 0.48, 0.0))
            h["sky_mix"].inputs[0].default_value = 0.60
            h["bg"].inputs["Strength"].default_value = 0.36
        elif is_p2:
            dt = (fn - 457) / 24.0
            h["s_p2"].location = Vector((-259.4, 2.5 + dt * 0.45, 0.0))
            h["sky_mix"].inputs[0].default_value = 0.64
            h["bg"].inputs["Strength"].default_value = 0.36
        else:
            dt = (fn - 865) / 24.0
            animate_karite_wind_leaves(h["wind_leaves"], dt)
            h["sky_mix"].inputs[0].default_value = 0.84
            h["bg"].inputs["Strength"].default_value = 0.28

        aim_camera(cam_o, meta["pos_blender"], meta["target_blender"], focal_mm=meta["focal_mm"])

        scene.frame_set(fn)
        out_file = out_dir / f"frame_{fn:06d}.png"
        scene.render.filepath = str(out_file)
        bpy.ops.render.render(write_still=True)
        print(f"RENDERED {out_file} ({shot})", flush=True)


if __name__ == "__main__":
    main()

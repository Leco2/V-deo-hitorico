"""
Cena 19 Oficial — BLOCO 05: A Colina e o Teste do Relâmpago (49,0 s = 1.176 frames @ 24 fps).
Consulta estilo.md + AGENTS.md:
- Plano 1 (0:00–0:25 • f1–600): Interior sombrio do pátio real ao entardecer; dolly-in macro 85 mm lento
  na Cabaça Ritualística (Àdó/Ìgbá) sobre rocha vulcânica escura ao lado de braseiro baixo (ZERO livro, ZERO brilho neon!).
- Plano 2 (0:25–0:49 • f601–1176): Corte seco para arco panorâmico suave (36°) na colina rochosa nos arredores de Ọ̀yọ́;
  silhuetas distantes e DE COSTAS de Ṣàngó (braço erguido apontando o preparo para o vale), cortesãos e os dois servos
  Biri e Omiran observando o Palácio Real (Ààfin) no vale ao longe sob nuvens carregadas.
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
from assets_bloco05 import (
    aim_obj_at,
    build_oyo_palace_valley_complex,
    build_ritual_ado_gourd,
    build_volumetric_storm_clouds,
    make_potsherd_pavement_material,
    spawn_ph_obj,
    spawn_unarmed_yoruba_citizen,
)
from assets_oyo import build_carved_opon_pillar
from cycles_utils import aim_camera, configure_cycles, find_node, reset_scene, set_input
from load_character_blend import load_ajaka, load_alaafin_sango, load_soldado_eso, pose_bone_euler
from polyhaven_oyo import (
    PH_ROOT,
    _load_image,
    apply_estilo_md_compositor,
    load_ph_model_prototypes,
    make_oyo_palace_mural_wall_material,
    make_ph_pbr_material,
    make_scratched_metal_ph_material,
    make_weathered_wood_ph_material,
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
    p.add_argument("--camera", default="scenes/cena19_colina_raio/camera.json")
    p.add_argument("--out-dir", default="output/cena19_colina_raio")
    p.add_argument("--quality", choices=["still-low", "video-low", "final", "final-1080p"], default="final")
    p.add_argument("--samples", type=int, default=22)
    p.add_argument("--frames", default=None)
    p.add_argument("--start-frame", type=int, default=None)
    p.add_argument("--end-frame", type=int, default=None)
    return p.parse_args(argv)


def ensure_cena19_camera_json(cam_path: Path):
    if cam_path.exists():
        data = json.loads(cam_path.read_text(encoding="utf-8"))
        if data.get("version") == "v3_b05_colina_arqueologica":
            return data
    cam_path.parent.mkdir(parents=True, exist_ok=True)
    fps = 24
    total_frames = 1176  # 49,0 s
    frames = []
    for f in range(1, total_frames + 1):
        t = (f - 1) / float(fps)
        if f <= 600:
            # PLANO 1 (0:00–0:25): Dolly-in macro 85 mm lento enquadrando TODA a cabaça Àdó + rolha com folga superior!
            shot = "shot_01_macro_cabaca_ado_patio"
            u = (f - 1) / 599.0
            ease = u * u * (3.0 - 2.0 * u)
            pos = [-0.26 + 0.16 * ease, -3.12 + 0.50 * ease, 0.84 - 0.04 * ease]
            tgt = [0.06, 0.04, 0.54]
            focal = 85.0
        else:
            # PLANO 2 (0:25–0:49): Arco panorâmico suave (32°) mais elevado atrás de Ṣàngó, Biri, Omiran e cortesãos DE COSTAS
            # na colina rochosa revelando o Palácio Real Ààfin Ọ̀yọ́ inteiro lá embaixo no vale!
            shot = "shot_02_colina_silhuetas_palacio_vale"
            u = (f - 601) / 575.0
            ease = u * u * (3.0 - 2.0 * u)
            ang = math.radians(-16.0 + 32.0 * ease)
            rad = 15.8 - 1.4 * ease
            px = math.sin(ang) * rad
            py = 140.0 - math.cos(ang) * rad
            pz = 21.8 + 0.9 * ease
            pos = [px, py, pz]
            tgt = [0.0, 202.0, 7.6 - 0.6 * ease]
            focal = 35.0

        frames.append({
            "frame": f, "t": round(t, 4), "shot": shot,
            "cut": f == 601,
            "pos_blender": [round(x, 4) for x in pos],
            "target_blender": [round(x, 4) for x in tgt],
            "focal_mm": focal,
        })
    data = {"scene": "cena19_colina_raio", "version": "v3_b05_colina_arqueologica", "fps": fps, "total_frames": total_frames, "duration_s": 49.0, "frames": frames}
    cam_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return data


def _hill_valley_z(x, y):
    """Relevo natural: colina rochosa em y ~ 140 (z ~ 16.5 m) descendo suavemente ao vale do Palácio em y ~ 238 (z = 0)."""
    # Perfil Y: platô da colina para y <= 146, descida natural até y = 200, vale plano em y >= 205
    if y <= 146.0:
        base_z = 16.5 - max(0.0, (132.0 - y)) * 0.14
    elif y >= 206.0:
        base_z = 0.0
    else:
        u = (y - 146.0) / 60.0
        s = u * u * (3.0 - 2.0 * u)
        base_z = 16.5 * (1.0 - s)

    # Ondulação orgânica sutil fora da área central do palácio
    d_pal = math.hypot(x, y - 238.0)
    pal_flat = min(1.0, max(0.0, (d_pal - 42.0) / 28.0))
    d_hill = math.hypot(x, y - 140.0)
    hill_flat = min(1.0, max(0.0, (d_hill - 9.5) / 10.0))
    und = (
        1.45 * math.sin(x * 0.045 + y * 0.032)
        + 0.85 * math.cos(x * 0.09 - y * 0.05)
        + 0.35 * math.sin(x * 0.21 + y * 0.18)
    )
    # Encostas laterais emoldurando o horizonte do vale ao longe
    ridge_side = max(0.0, (abs(x) - 52.0) * 0.18)
    return base_z + und * pal_flat * hill_flat + ridge_side * pal_flat


def build_cena19_world(scene):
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
            mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(172.0))
            nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
            env = nt.nodes.new("ShaderNodeTexEnvironment")
            env.image = _load_image(hpath, colorspace="Linear Rec.709")
            nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
            sky_src = env.outputs["Color"]

    sky_mix = nt.nodes.new("ShaderNodeMix")
    sky_mix.data_type = "RGBA"
    sky_mix.inputs[7].default_value = (0.020, 0.034, 0.058, 1.0)  # Céu crepuscular/tempestuoso #0F1B29
    if sky_src is not None:
        nt.links.new(sky_src, sky_mix.inputs[6])
    else:
        sky_mix.inputs[6].default_value = (0.28, 0.22, 0.18, 1.0)
    sky_mix.inputs[0].default_value = 0.70
    nt.links.new(sky_mix.outputs[2], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.36
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # === PALCO 1 (Y = 0): PÁTIO SOMBRIO COM PAVIMENTO CERÂMICO ARQUEOLÓGICO (POTSHERD PAVEMENT) + CABAÇA ÀDÓ ===
    bpy.ops.mesh.primitive_plane_add(size=22.0, location=(0.0, 0.0, 0.0))
    fl = bpy.context.active_object
    fl.data.materials.append(make_potsherd_pavement_material("Cena19PotsherdPavement2K"))

    mural_mat = make_oyo_palace_mural_wall_material("Cena19PalaceMural2K", uv_scale=(1.0, 1.0, 1.0), darken=0.72)
    wood_mat = make_weathered_wood_ph_material("Cena19PillarWood2K") if polyhaven_ready() else bpy.data.materials.new("WFB")
    build_painted_palace_wall_segment(scene, "Cena19BackWall", (0.0, 3.8, 0.0), length=12.0, height=4.4, mat=mural_mat, seed=1905)
    for sx in (-2.4, 2.4):
        build_carved_opon_pillar(name=f"Cena19Pillar_{sx:+.1f}", height=4.0, parent=None, mat=wood_mat, loc=(sx, 2.5, 0.0))

    # Cabaça ritualística hero sobre rocha vulcânica no centro do palco 1!
    build_ritual_ado_gourd(scene, location=(0.0, 0.0, 0.0), scale=1.05, seed=1901)

    # Braseiro baixo de ferro/barro à direita em plano médio-fundo (brasas orgânicas reais, ZERO brilho neon!)
    iron_mat = make_scratched_metal_ph_material("Cena19BrazierIron2K", brass=False) if polyhaven_ready() else bpy.data.materials.new("IFB")
    bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=0.26, radius2=0.38, depth=0.32, location=(0.95, 0.55, 0.16))
    brz = bpy.context.active_object
    brz.data.materials.append(iron_mat)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=0.30, location=(0.95, 0.55, 0.30))
    coals = bpy.context.active_object
    coals.scale = (1.0, 1.0, 0.28)
    coals.data.materials.append(make_charred_ember_coal_mat("Cena19LowEmbers"))

    # Iluminação Rembrandt rasante 4076K para o Macro 85 mm (sem luz artificial azulada na cabaça!)
    key_ld = bpy.data.lights.new("AdoMacroKey", type="AREA")
    key_ld.energy = 155.0
    key_ld.color = (1.0, 0.64, 0.30)  # calor rasante do braseiro / fim de tarde
    key_ld.size = 1.4
    key_o = bpy.data.objects.new("AdoMacroKey", key_ld)
    scene.collection.objects.link(key_o)
    key_o.location = Vector((2.6, -1.6, 1.75))
    aim_obj_at(key_o, Vector((0.0, 0.0, 0.45)))

    rim_ld = bpy.data.lights.new("AdoMacroCoolRim", type="AREA")
    rim_ld.energy = 42.0
    rim_ld.color = (0.45, 0.62, 0.85)  # recorte frio azul-ardósia do céu tempestuoso vindo pela abertura do pátio
    rim_ld.size = 2.2
    rim_o = bpy.data.objects.new("AdoMacroCoolRim", rim_ld)
    scene.collection.objects.link(rim_o)
    rim_o.location = Vector((-2.4, 1.9, 2.2))
    aim_obj_at(rim_o, Vector((0.0, 0.0, 0.45)))

    # === PALCO 2 (Y = 120..320): COLINA ROCHOSA + VALE PANORÂMICO COM PALÁCIO ÀÀFIN Ọ̀YỌ́ ===
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=110, y_subdivisions=110, size=280.0, location=(0.0, 225.0, 0.0))
    terr = bpy.context.active_object
    terr.name = "HillValleyTerrain"
    for v in terr.data.vertices:
        wx = v.co.x
        wy = v.co.y + 225.0
        v.co.z = _hill_valley_z(wx, wy)
    for p in terr.data.polygons:
        p.use_smooth = True
    terr.data.materials.append(_make_blended_savannah_road_terrain_mat("Cena19HillSavanna2K", use_road_mask=False))

    # Escarpas rochosas 3-escalas 2K cravadas na encosta da colina (sempre afundadas no terreno!)
    rock_mat = _make_crisp_3scale_rock_cliff_mat("Cena19HillRock3Scale2K")
    if polyhaven_ready():
        cliffs = load_ph_model_prototypes("namaqualand_boulder_02") + load_ph_model_prototypes("namaqualand_boulder_03")
        rng = random.Random(1919)
        boulder_spots = [
            (-9.5, 144.5, 2.6), (-5.2, 147.8, 1.8), (6.4, 146.5, 2.2), (10.5, 143.5, 2.9),
            (-14.0, 152.0, 3.6), (14.8, 151.0, 3.4), (-3.8, 149.2, 1.3), (4.2, 148.8, 1.4),
            # ARQUEOLOGIA REAL (Old Oyo National Park): Inselbergs monumentais de granito (*Òkè*) flanqueando Ọ̀yọ́-Ilé!
            (-76.0, 232.0, 16.0), (80.0, 244.0, 18.0), (-84.0, 274.0, 22.0), (86.0, 278.0, 20.0),
        ]
        for bi, (bx, by, bsc) in enumerate(boulder_spots):
            if cliffs:
                proto = cliffs[bi % len(cliffs)]
                inst = spawn_ph_obj(
                    scene, proto, f"HillBoulder_{bi}",
                    location=(bx, by, _hill_valley_z(bx, by)),
                    rot_z_deg=rng.uniform(0, 360), scale=bsc, sink_z=0.55 * bsc,
                )
                for ob in ([inst] + list(inst.children_recursive)):
                    if ob.type == "MESH":
                        ob.data.materials.clear()
                        ob.data.materials.append(rock_mat)

        # Vegetação seca da savana na encosta e no vale (sempre afastada da linha de visão central!)
        trees = load_ph_model_prototypes("searsia_burchellii", dry_savannah_tint=(0.30, 0.28, 0.14))
        bushes = load_ph_model_prototypes("wild_rooibos_bush", dry_savannah_tint=(0.32, 0.26, 0.14))
        for ti in range(28):
            tx = rng.uniform(-68.0, 68.0)
            ty = rng.uniform(158.0, 222.0)
            if abs(tx) < 12.0 and ty < 178.0:
                continue
            proto = trees[ti % len(trees)] if trees else None
            if proto:
                spawn_ph_obj(scene, proto, f"ValleyTree_{ti}", location=(tx, ty, _hill_valley_z(tx, ty)), rot_z_deg=rng.uniform(0, 360), scale=rng.uniform(1.3, 2.2), sink_z=0.25)
        for bui in range(26):
            bx = rng.uniform(-18.0, 18.0)
            by = rng.uniform(135.0, 154.0)
            if abs(bx) < 5.5 and 138.0 < by < 146.5:
                continue
            proto = bushes[bui % len(bushes)] if bushes else None
            if proto:
                spawn_ph_obj(scene, proto, f"HillBush_{bui}", location=(bx, by, _hill_valley_z(bx, by)), rot_z_deg=rng.uniform(0, 360), scale=rng.uniform(0.9, 1.5), sink_z=0.08)

    # Complexo Panorâmico do Palácio Real Ààfin Ọ̀yọ́ no vale ao longe (Y = 238, Z = 0)!
    build_oyo_palace_valley_complex(scene, center=(0.0, 238.0, 0.0), scale=1.05, charred=False, seed=1920)

    # Nuvens volumétricas pesadas acumulando no céu acima do palácio no vale!
    build_volumetric_storm_clouds(scene, name="HillStormClouds", center=(0.0, 255.0, 44.0), size=(155.0, 95.0, 22.0), density=0.048)

    # Personagens na colina — 100% DE COSTAS (olhando +Y para o palácio no vale) e LONGE da câmera em silhueta!
    z_hill = _hill_valley_z(0.0, 142.8)
    sango_arm, _ = load_alaafin_sango(location=(0.0, 143.2, z_hill), rot_z_deg=180.0, scale=1.02, tag="SangoHill")
    # Braço direito de Ṣàngó erguido apontando o preparo ritual em direção ao próprio palácio no vale!
    pose_bone_euler(sango_arm, "upperarm_r", rx_deg=-72.0, ry_deg=-24.0, rz_deg=10.0)
    pose_bone_euler(sango_arm, "lowerarm_r", rx_deg=-18.0, ry_deg=0.0, rz_deg=0.0)
    # Pequena cabaça ritual na mão estendida de Ṣàngó (escala realista ~18 cm)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=0.09, location=(0.42, 143.85, z_hill + 1.62))
    hand_ado = bpy.context.active_object
    hand_ado.scale = (0.85, 0.85, 1.35)
    hand_ado.data.materials.append(make_weathered_wood_ph_material("HandAdoMat2K") if polyhaven_ready() else bpy.data.materials.new("HFB"))

    # Biri e Omiran (seus dois servos fiéis) + 3 cortesãos recuados atrás/aos lados, TODOS de costas e nas sombras!
    retinue_specs = [
        ("BiriServo",    (-2.35, 141.6, 174.0), True),
        ("OmiranServo",  ( 2.45, 141.8, 186.0), True),
        ("Cortesao_1",   (-4.40, 140.4, 168.0), False),
        ("Cortesao_2",   ( 4.35, 140.5, 192.0), False),
        ("Cortesao_3",   (-6.20, 139.6, 164.0), False),
    ]
    for ci, (cname, (cx, cy, crz), is_servant) in enumerate(retinue_specs):
        cz = _hill_valley_z(cx, cy)
        if is_servant:
            spawn_unarmed_yoruba_citizen(location=(cx, cy, cz), rot_z_deg=crz, scale=0.98, tag=cname, variant=ci)
        else:
            load_soldado_eso(location=(cx, cy, cz), rot_z_deg=crz, scale=0.97, tag=cname, hide_fur_for_distant=True, variant=ci)

    # Sol baixo rasante de fim de tarde rasgando por baixo das nuvens para projetar sombras longas e contraluz dramático!
    sun_ld = bpy.data.lights.new("HillStormSun", type="SUN")
    sun_ld.energy = 5.4
    sun_ld.color = (1.0, 0.66, 0.34)
    sun_ld.angle = math.radians(1.8)
    sun_o = bpy.data.objects.new("HillStormSun", sun_ld)
    scene.collection.objects.link(sun_o)
    sun_o.rotation_euler = Euler((math.radians(77.0), 0.0, math.radians(164.0)), "XYZ")

    return {"sky_mix": sky_mix, "bg": bg, "sun_o": sun_o, "key_o": key_o, "rim_o": rim_o}


def main():
    args = parse_args()
    cam_path = (PROJECT_ROOT / args.camera).resolve()
    out_dir = (PROJECT_ROOT / args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    cam_data = ensure_cena19_camera_json(cam_path)
    frames_meta = cam_data["frames"]

    scene = reset_scene()
    configure_cycles(scene, quality=args.quality, samples=args.samples)
    scene.cycles.volume_bounces = 0
    scene.cycles.volume_step_rate = 4.0
    scene.cycles.volume_max_steps = 64
    scene.view_settings.exposure = 0.08
    apply_estilo_md_compositor(scene, vignette_strength=0.19)

    handles = build_cena19_world(scene)

    cam_d = bpy.data.cameras.new("Cena19Cam")
    cam_d.sensor_width = 36.0
    cam_d.clip_end = 900.0
    cam_o = bpy.data.objects.new("Cena19Cam", cam_d)
    scene.collection.objects.link(cam_o)
    scene.camera = cam_o

    if args.frames:
        frame_list = [int(x.strip()) for x in args.frames.split(",") if x.strip()]
    elif args.start_frame is not None and args.end_frame is not None:
        frame_list = list(range(args.start_frame, args.end_frame + 1))
    else:
        frame_list = [300, 900]

    for fn in frame_list:
        meta = frames_meta[fn - 1]
        is_macro = (fn <= 600)
        handles["sun_o"].hide_render = is_macro
        handles["key_o"].hide_render = not is_macro
        handles["rim_o"].hide_render = not is_macro
        handles["sky_mix"].inputs[0].default_value = 0.85 if is_macro else 0.52
        handles["bg"].inputs["Strength"].default_value = 0.14 if is_macro else 0.42

        cam_d.dof.use_dof = is_macro
        if is_macro:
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

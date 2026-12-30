"""
Cena 05 Oficial — BLOCO 02: O Obelisco Ọ̀pá Ọ̀rànmíyàn em Ilé-Ifẹ̀ (42 s = 1.008 frames @ 24 fps).
Parágrafos 1 e 2 (~99 palavras ÷ 2,4 pal/s = 41,25 s -> 42 s exatos!):
- REGRA 1: ZERO livro em tela (Samuel Johnson é citado apenas na narração; foco 100% no monólito!).
- REGRA 2: Duração real de 42 s (5 planos com cortes secos estilo.md de 8–9 s cada).
- REGRA 3: Realismo em 3 escalas (granito cinza deslocado fisicamente + 141 cravos de ferro forjado
  oxidado + bosque sagrado fotogramétrico 2K de Ilé-Ifẹ̀ + raios solares volumétricos na névoa).
- REGRA 4: Sem texto queimado, sem fade brusco, corte seco limpo.

Planos (42 s = 1.008 frames):
  * Plano 1 (0–8 s • f1–192): Plano aberto do bosque sagrado de Ilé-Ifẹ̀ ao amanhecer rasante
    (névoa dourada, árvores africanas ao vento, monólito ao fundo em contraluz).
  * Plano 2 (8–17 s • f193–408): Dolly-in lento revelando toda a escala real de 5,27 m de granito
    cinza erodido e a base de pedras rituais.
  * Plano 3 (17–26 s • f409–624): Close macro 85 mm subindo suavemente pelos 141 cravos de ferro
    forjado oxidado cravados nas linhas geométricas do granito (luz rasante a 22°!).
  * Plano 4 (26–34 s • f625–816): Close lateral rasante na bifurcação histórica em Y/tridente de
    pregos de ferro (micro-relevo real de pedra, musgo e ferrugem contra o fundo desfocado!).
  * Plano 5 (34–42 s • f817–1008): Contraplongée monumental subindo até o topo do obelisco
    recortado contra as copas sagradas e o céu azul-ardósia (#4B627A).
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

from assets_bloco02 import build_opa_oranmiyan
from cycles_utils import aim_camera, configure_cycles, find_node, reset_scene
from polyhaven_oyo import (
    PH_ROOT,
    _load_image,
    apply_estilo_md_compositor,
    load_ph_model_prototypes,
    make_ph_pbr_material,
    polyhaven_ready,
    spawn_instance,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--camera", default="scenes/cena05_opa_oranmiyan/camera.json")
    p.add_argument("--out-dir", default="output/cena05_opa")
    p.add_argument("--quality", choices=["still-low", "video-low", "final", "final-1080p"], default="final")
    p.add_argument("--samples", type=int, default=22)
    p.add_argument("--frames", default=None)
    p.add_argument("--start-frame", type=int, default=None)
    p.add_argument("--end-frame", type=int, default=None)
    return p.parse_args(argv)


def ensure_cena05_camera_json(cam_path: Path):
    if cam_path.exists():
        return json.loads(cam_path.read_text(encoding="utf-8"))
    cam_path.parent.mkdir(parents=True, exist_ok=True)
    fps = 24
    total_frames = 1008  # 42,0 s exatos!
    frames = []
    for f in range(1, total_frames + 1):
        t = (f - 1) / float(fps)
        if f <= 192:
            # PLANO 1 (0–8 s): Bosque sagrado de Ilé-Ifẹ̀ ao amanhecer — estabelecimento monumental!
            shot = "shot_01_bosque_sagrado_ile_ife"
            u = (f - 1) / 191.0
            ease = u * u * (3.0 - 2.0 * u)
            pos = [-3.6 + 1.1 * ease, -14.8 + 2.4 * ease, 1.55 + 0.15 * ease]
            tgt = [0.0, 0.0, 2.55]
            focal = 36.0
            fstop = 4.5
        elif f <= 408:
            # PLANO 2 (8–17 s): Dolly-in lento na face frontal do obelisco de 5,27 m!
            shot = "shot_02_monolito_5m_dolly"
            u = (f - 193) / 215.0
            ease = u * u * (3.0 - 2.0 * u)
            pos = [1.55 - 0.55 * ease, -8.2 + 2.2 * ease, 1.45 + 0.45 * ease]
            tgt = [0.0, 0.0, 2.65 + 0.35 * ease]
            focal = 42.0
            fstop = 3.8
        elif f <= 624:
            # PLANO 3 (17–26 s): Close macro 85 mm subindo pelas fileiras geométricas dos 141 cravos de ferro!
            shot = "shot_03_macro_cravos_ferro"
            u = (f - 409) / 215.0
            ease = u * u * (3.0 - 2.0 * u)
            pos = [0.68 - 0.18 * ease, -1.75 + 0.12 * ease, 1.35 + 1.65 * ease]
            tgt = [0.02, -0.22, 1.48 + 1.68 * ease]
            focal = 85.0
            fstop = 2.6
        elif f <= 816:
            # PLANO 4 (26–34 s): Close rasante lateral 22° na bifurcação em tridente/Y no alto do monólito!
            shot = "shot_04_tridente_pregos_rasante"
            u = (f - 625) / 191.0
            ease = u * u * (3.0 - 2.0 * u)
            pos = [-0.95 + 0.25 * ease, -1.45 + 0.15 * ease, 3.25 + 0.85 * ease]
            tgt = [0.04, -0.18, 3.40 + 0.78 * ease]
            focal = 80.0
            fstop = 2.8
        else:
            # PLANO 5 (34–42 s): Contraplongée monumental subindo ao topo do obelisco contra o céu azul-ardósia!
            shot = "shot_05_contraplongee_monumental"
            u = (f - 817) / 191.0
            ease = u * u * (3.0 - 2.0 * u)
            pos = [-1.45 + 0.45 * ease, -4.6 + 0.55 * ease, 0.75 + 0.25 * ease]
            tgt = [0.04, 0.0, 3.35 + 1.65 * ease]
            focal = 32.0
            fstop = 4.5

        frames.append({
            "frame": f,
            "t": round(t, 4),
            "shot": shot,
            "cut": f in (193, 409, 625, 817),
            "pos_blender": [round(x, 4) for x in pos],
            "target_blender": [round(x, 4) for x in tgt],
            "focal_mm": focal,
            "fstop": fstop,
        })
    data = {
        "scene": "cena05_opa_oranmiyan",
        "fps": fps,
        "total_frames": total_frames,
        "duration_s": round(total_frames / float(fps), 3),
        "frames": frames,
    }
    cam_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return data


def build_cena05_world(scene):
    # Céu africano real (goegap_road_2k.exr) + sol rasante 20° (~4.076 K) + neblina volumétrica limitada!
    world = scene.world
    if hasattr(world, "use_nodes"):
        world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    if polyhaven_ready():
        hdir = PH_ROOT / "hdris" / "goegap_road"
        manifest_p = hdir / "manifest.json"
        if manifest_p.exists():
            hpath = (PH_ROOT / json.loads(manifest_p.read_text(encoding="utf-8"))["hdri"]).resolve()
            tc = nt.nodes.new("ShaderNodeTexCoord")
            mp = nt.nodes.new("ShaderNodeMapping")
            mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(210.0))
            nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
            env = nt.nodes.new("ShaderNodeTexEnvironment")
            env.image = _load_image(hpath, colorspace="Linear Rec.709")
            nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
            hsv = nt.nodes.new("ShaderNodeHueSaturation")
            hsv.inputs["Saturation"].default_value = 0.84
            hsv.inputs["Value"].default_value = 0.78
            nt.links.new(env.outputs["Color"], hsv.inputs["Color"])
            nt.links.new(hsv.outputs["Color"], bg.inputs["Color"])
    else:
        bg.inputs["Color"].default_value = (0.28, 0.34, 0.42, 1.0)
    bg.inputs["Strength"].default_value = 0.62
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Sol rasante quente (~4.076 K, elevação 21°, azimute lateral 58° -> esculpe cada um dos 141 cravos de ferro!)
    sun_ld = bpy.data.lights.new("IleIfeSacredSun", type="SUN")
    sun_ld.energy = 4.9
    sun_ld.color = (1.0, 0.80, 0.58)
    sun_ld.angle = math.radians(1.3)
    sun_obj = bpy.data.objects.new("IleIfeSacredSun", sun_ld)
    scene.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = Euler((math.radians(69.0), 0.0, math.radians(122.0)), "XYZ")

    # Preenchimento frio azul-ardósia (#4B627A — Key:Fill ~ 4:1 conforme estilo.md!)
    fill_ld = bpy.data.lights.new("IleIfeCoolFill", type="SUN")
    fill_ld.energy = 0.95
    fill_ld.color = (0.44, 0.60, 0.82)
    fill_ld.angle = math.radians(8.0)
    fill_obj = bpy.data.objects.new("IleIfeCoolFill", fill_ld)
    scene.collection.objects.link(fill_obj)
    fill_obj.rotation_euler = Euler((math.radians(54.0), 0.0, math.radians(-48.0)), "XYZ")

    # Caixa limitada de névoa do bosque sagrado (rápida em Cycles!)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 4.0, 8.0))
    fog = bpy.context.active_object
    fog.name = "SacredGroveMistBox"
    fog.scale = (90.0, 90.0, 20.0)
    fmat = bpy.data.materials.new("SacredGroveMistMat")
    if hasattr(fmat, "use_nodes"):
        fmat.use_nodes = True
    fnt = fmat.node_tree
    fnt.nodes.clear()
    fout = fnt.nodes.new("ShaderNodeOutputMaterial")
    vol = fnt.nodes.new("ShaderNodeVolumeScatter")
    vol.inputs["Color"].default_value = (0.76, 0.66, 0.56, 1.0)
    vol.inputs["Density"].default_value = 0.0026
    vol.inputs["Anisotropy"].default_value = 0.68
    fnt.links.new(vol.outputs["Volume"], fout.inputs["Volume"])
    fog.data.materials.append(fmat)
    fog.visible_shadow = False

    # Terreno do bosque sagrado de Ilé-Ifẹ̀ com solo laterítico + folhas secas + relevo físico!
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=90, y_subdivisions=90, size=90.0, location=(0, 0, 0))
    ground = bpy.context.active_object
    ground.name = "IleIfeGroveTerrain"
    for v in ground.data.vertices:
        d = math.hypot(v.co.x, v.co.y)
        flat = 1.0 - math.exp(-((d / 6.5) ** 2))
        v.co.z = (math.sin(v.co.x * 0.14) * 0.28 + math.cos(v.co.y * 0.12) * 0.24) * flat
    for p in ground.data.polygons:
        p.use_smooth = True
    if polyhaven_ready():
        earth_mat = make_ph_pbr_material(
            "red_laterite_soil_stones", name="IleIfeEarth2K",
            uv_scale=(18.0, 18.0, 1.0), tint_rgb=(0.82, 0.56, 0.38),
            tint_fac=0.42, rough_add=0.06, normal_strength=1.25, disp_scale=0.035,
        )
    else:
        earth_mat = bpy.data.materials.new("IleIfeEarthFB")
    ground.data.materials.append(earth_mat)

    # HERÓI ÚNICO DA CENA 05: O OBELISCO Ọ̀PÁ Ọ̀RÀNMÍYÀN (5,27 m + 141 CRAVOS DE FERRO!)
    build_opa_oranmiyan(location=(0.0, 0.0, 0.0), rot_z_deg=0.0, height=5.27)

    # Bosque sagrado fotogramétrico 2K ao redor (árvores africanas, pedras com musgo, raízes e capim ao vento!)
    wind_items = []
    if polyhaven_ready():
        trees = load_ph_model_prototypes("searsia_burchellii", name_filter=lambda n: n.endswith("_LOD2") and ("medium" in n or "small" in n), dry_savannah_tint=(0.62, 0.52, 0.38))
        bushes = load_ph_model_prototypes("wild_rooibos_bush", name_filter=lambda n: n.endswith("_LOD1"), dry_savannah_tint=(0.64, 0.52, 0.36))
        grass = load_ph_model_prototypes("grass_medium_01", name_filter=lambda n: ("tall_" in n or "med_" in n) and n.endswith("_LOD1") and "geonodes" not in n, dry_savannah_tint=(0.72, 0.58, 0.38))
        rocks = load_ph_model_prototypes("rock_moss_set_01", dry_savannah_tint=(0.56, 0.56, 0.52))
        debris = load_ph_model_prototypes("bark_debris_01")
        cliffs = load_ph_model_prototypes("namaqualand_cliff_01", name_filter=lambda n: n.endswith("_LOD2"))

        if cliffs:
            for ci, (cx, cy, sc, rz) in enumerate(((-28, 34, 2.8, 12), (26, 36, 3.0, -24))):
                spawn_instance(f"IfeHill_{ci}", cliffs[0], (cx, cy, 0.0), (0, 0, rz), sc, sink_z=2.0)
        if trees:
            tree_locs = [
                (-6.2, 4.5, 2.2, 18), (6.8, 4.2, 2.4, -55),
                (-9.5, -2.5, 2.3, 95), (9.8, -1.8, 2.1, -120),
                (-4.2, 11.5, 2.6, 40), (5.2, 12.0, 2.5, -80),
                (-12.0, 8.5, 2.7, 150), (13.0, 9.5, 2.6, -15),
                (0.5, 16.5, 2.9, 65),
            ]
            for ti, (tx, ty, sc, rz) in enumerate(tree_locs):
                o = spawn_instance(f"SacredTree_{ti}", trees[ti % len(trees)], (tx, ty, 0.0), (0, 0, rz), sc, sink_z=0.14)
                wind_items.append((o, 0.0, 0.0, math.radians(rz), 0.75, 0.85, ti * 0.7))
        if bushes:
            rng_b = random.Random(501)
            for bi in range(42):
                a = rng_b.uniform(0, math.pi * 2.0)
                r = rng_b.uniform(3.4, 15.0)
                bx, by = math.cos(a) * r, math.sin(a) * r
                if -2.4 < bx < 2.4 and -15.5 < by < -1.0:
                    continue
                rz = rng_b.uniform(0, 360)
                o = spawn_instance(f"SacredBush_{bi}", bushes[bi % len(bushes)], (bx, by, 0.0), (0, 0, rz), rng_b.uniform(1.1, 1.8), sink_z=0.06)
                wind_items.append((o, 0.0, 0.0, math.radians(rz), 1.6, 1.2, bi * 0.4))
        if rocks:
            rng_r = random.Random(502)
            for ri in range(28):
                a = rng_r.uniform(0, math.pi * 2.0)
                r = rng_r.uniform(1.6, 11.0)
                rx, ry = math.cos(a) * r, math.sin(a) * r
                if abs(rx) < 1.8 and -9.0 < ry < -1.0:
                    continue
                spawn_instance(f"SacredRock_{ri}", rocks[ri % len(rocks)], (rx, ry, 0.0), (rng_r.uniform(-8, 8), rng_r.uniform(-8, 8), rng_r.uniform(0, 360)), rng_r.uniform(0.18, 0.48), sink_z=0.04)
        if debris:
            rng_d = random.Random(503)
            for di in range(36):
                a = rng_d.uniform(0, math.pi * 2.0)
                r = rng_d.uniform(0.8, 7.5)
                spawn_instance(f"GroveDebris_{di}", debris[di % len(debris)], (math.cos(a) * r, math.sin(a) * r, 0.0), (0, 0, rng_d.uniform(0, 360)), rng_d.uniform(0.7, 1.3), sink_z=0.01)
        if grass:
            rng_g = random.Random(504)
            for gi in range(240):
                a = rng_g.uniform(0, math.pi * 2.0)
                r = rng_g.uniform(1.4, 16.5)
                gx, gy = math.cos(a) * r, math.sin(a) * r
                if abs(gx) < 1.5 and -9.5 < gy < -0.9:
                    continue
                rz = rng_g.uniform(0, 360)
                o = spawn_instance(f"GroveGrass_{gi}", grass[gi % len(grass)], (gx, gy, 0.0), (0, 0, rz), rng_g.uniform(2.0, 3.2), sink_z=0.04)
                wind_items.append((o, 0.0, 0.0, math.radians(rz), 3.0, 1.55, gi * 0.13))

    return wind_items


def _animate_wind(wind_items, t_sec):
    gust = 1.0 + 0.35 * math.sin(t_sec * 0.42)
    for obj, bx, by, bz, amp_deg, freq, ph in wind_items:
        s = math.sin(t_sec * freq + ph) * gust
        obj.rotation_euler = Euler((bx + math.radians(amp_deg * 0.5 * s), by + math.radians(amp_deg * s), bz), "XYZ")


def main():
    args = parse_args()
    cam_path = (PROJECT_ROOT / args.camera).resolve()
    cam_data = ensure_cena05_camera_json(cam_path)

    scene = reset_scene()
    configure_cycles(scene, quality=args.quality, samples=args.samples, exposure=-0.08)
    scene.cycles.volume_bounces = 0
    scene.cycles.volume_step_rate = 3.5
    scene.cycles.volume_max_steps = 24
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.use_auto_tile = True
    scene.cycles.tile_size = 512
    try:
        scene.render.use_simplify = True
        scene.render.texture_limit_render = "2048"
    except Exception:
        pass

    wind_items = build_cena05_world(scene)
    apply_estilo_md_compositor(scene)

    cam_d = bpy.data.cameras.new("Cena05Cam")
    cam_d.sensor_width = 36.0
    cam_d.clip_start = 0.08
    cam_d.clip_end = 300.0
    cam_d.dof.use_dof = True
    cam_obj = bpy.data.objects.new("Cena05Cam", cam_d)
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
    print(f"[Cena 05 Ọ̀pá Ọ̀rànmíyàn] Renderizando {len(selected)} frame(s) ({args.quality}, {scene.cycles.samples} smp)...", flush=True)

    for fr in selected:
        fnum = fr["frame"]
        t_sec = fr["t"]
        scene.frame_set(fnum)
        _animate_wind(wind_items, t_sec)
        bpy.context.view_layer.update()

        cam_d.lens = float(fr["focal_mm"])
        cam_d.dof.aperture_fstop = float(fr.get("fstop", 4.0))
        pos = Vector(fr["pos_blender"])
        tgt = Vector(fr["target_blender"])
        cam_d.dof.focus_distance = max(0.8, (tgt - pos).length)
        aim_camera(cam_obj, pos, tgt)

        out_path = out_dir / f"frame_{fnum:06d}.png"
        scene.render.filepath = str(out_path)
        bpy.ops.render.render(write_still=True)
        print(f"  [OK] Frame {fnum:04d} ({fr['shot']}) -> {out_path.name}", flush=True)


if __name__ == "__main__":
    main()

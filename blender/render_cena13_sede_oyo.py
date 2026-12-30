"""
Cena 13 Oficial — BLOCO 03: De Òkò a Ọ̀yọ́ — O Embrião de um Império (20 s = 480 frames @ 24 fps).
Parágrafo 9 (48 palavras ÷ 2,4 pal/s = 20,0 s exatos!):
- REGRA PERMANENTE (AGENTS.md): personagens/cavalos SEMPRE distantes, em perfil amplo ou de costas!
- ZERO texto grande queimado, ZERO fade-out brusco, corte seco limpo no final para entrada do apresentador!
- Plano 1 (0–10 s • f1–240): Travessia da corte real deixando Òkò rumo às novas terras ao amanhecer
  dourado (~4.076 K) — caravana em PERFIL PURO marchando para a direita com estandartes carmesim de Ọ̀yọ́!
- Plano 2 (10–20 s • f241–480): Crane-up épico revelando as novas muralhas monumentais e a sede real
  de Ọ̀yọ́ erguendo-se contra as montanhas e a savana infinita ao amanhecer!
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

from assets_bloco03 import build_kingdom_war_banner
from assets_oyo import build_ruined_odi_wall
from cycles_utils import aim_camera, configure_cycles, find_node, reset_scene, set_input
from load_character_blend import load_alaafin_sango, load_soldado_eso
from polyhaven_oyo import (
    PH_ROOT,
    _load_image,
    apply_estilo_md_compositor,
    load_ph_model_prototypes,
    make_multilayer_oyo_stone_mud_material,
    make_ph_pbr_material,
    polyhaven_ready,
    spawn_instance,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--camera", default="scenes/cena13_sede_oyo/camera.json")
    p.add_argument("--out-dir", default="output/cena13_oyo")
    p.add_argument("--quality", choices=["still-low", "video-low", "final", "final-1080p"], default="final")
    p.add_argument("--samples", type=int, default=22)
    p.add_argument("--frames", default=None)
    p.add_argument("--start-frame", type=int, default=None)
    p.add_argument("--end-frame", type=int, default=None)
    return p.parse_args(argv)


def ensure_cena13_camera_json(cam_path: Path):
    if cam_path.exists():
        return json.loads(cam_path.read_text(encoding="utf-8"))
    cam_path.parent.mkdir(parents=True, exist_ok=True)
    fps = 24
    total_frames = 480  # 20,0 s
    frames = []
    for f in range(1, total_frames + 1):
        t = (f - 1) / float(fps)
        if f <= 240:
            # PLANO 1 (0–10 s): Corte real marchando EM PERFIL PURO para a direita (+X) bem distante (24 m!), ZERO giro!
            shot = "shot_01_marcha_corte_real_oko_oyo"
            u = (f - 1) / 239.0
            ease = u * u * (3.0 - 2.0 * u)
            pos = [-2.5 + 2.2 * ease, -24.0 + 1.4 * ease, 2.05]
            tgt = [-1.0 + 3.2 * ease, 1.5, 1.85]
            focal = 52.0
        else:
            # PLANO 2 (10–20 s): Crane-up épico revelando as muralhas e a nova sede real de Ọ̀yọ́ ao amanhecer!
            shot = "shot_02_crane_up_nova_sede_oyo"
            u = (f - 241) / 239.0
            ease = u * u * (3.0 - 2.0 * u)
            pos = [0.0, 26.0 - 3.5 * ease, 2.4 + 4.8 * ease]
            tgt = [0.0, 52.0, 3.2 + 1.8 * ease]
            focal = 36.0

        frames.append({
            "frame": f, "t": round(t, 4), "shot": shot,
            "cut": f == 241,
            "pos_blender": [round(x, 4) for x in pos],
            "target_blender": [round(x, 4) for x in tgt],
            "focal_mm": focal,
        })
    data = {"scene": "cena13_sede_oyo", "fps": fps, "total_frames": total_frames, "duration_s": 20.0, "frames": frames}
    cam_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return data


def build_cena13_world(scene):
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
            mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(170.0))
            nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
            env = nt.nodes.new("ShaderNodeTexEnvironment")
            env.image = _load_image(hpath, colorspace="Linear Rec.709")
            nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
            nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    else:
        bg.inputs["Color"].default_value = (0.36, 0.28, 0.22, 1.0)
    bg.inputs["Strength"].default_value = 0.48
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Sol dourado nascente (~4.076 K, elevação 15° — contraluz épico!)
    sun_ld = bpy.data.lights.new("OyoEmpireDawnSun", type="SUN")
    sun_ld.energy = 6.0
    sun_ld.color = (1.0, 0.76, 0.46)
    sun_ld.angle = math.radians(1.6)
    sun_o = bpy.data.objects.new("OyoEmpireDawnSun", sun_ld)
    scene.collection.objects.link(sun_o)
    sun_o.rotation_euler = Euler((math.radians(75.0), 0.0, math.radians(164.0)), "XYZ")

    # Neblina dourada de amanhecer (caixa limitada)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 36.0, 12.0))
    fog = bpy.context.active_object
    fog.scale = (160.0, 150.0, 26.0)
    fmat = bpy.data.materials.new("EmpireDawnHaze")
    if hasattr(fmat, "use_nodes"):
        fmat.use_nodes = True
    fnt = fmat.node_tree; fnt.nodes.clear()
    fout = fnt.nodes.new("ShaderNodeOutputMaterial")
    vol = fnt.nodes.new("ShaderNodeVolumeScatter")
    vol.inputs["Color"].default_value = (0.86, 0.64, 0.42, 1.0)
    vol.inputs["Density"].default_value = 0.0044
    vol.inputs["Anisotropy"].default_value = 0.74
    fnt.links.new(vol.outputs["Volume"], fout.inputs["Volume"])
    fog.data.materials.append(fmat)
    fog.visible_shadow = False

    # Terreno contínuo laterítico 2K (260 m)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=96, y_subdivisions=96, size=260.0, location=(0.0, 48.0, 0.0))
    ground = bpy.context.active_object
    ground.name = "OyoEmpirePlain"
    for v in ground.data.vertices:
        v.co.z = math.sin(v.co.x * 0.05) * 0.35 + math.cos(v.co.y * 0.04) * 0.30
        if abs(v.co.x) < 12.0 and -10.0 < v.co.y < 60.0:
            v.co.z *= 0.18
    for p in ground.data.polygons:
        p.use_smooth = True
    if polyhaven_ready():
        gmat = make_ph_pbr_material(
            "red_laterite_soil_stones", name="EmpireSoil2K",
            uv_scale=(34.0, 34.0, 1.0), tint_rgb=(0.82, 0.50, 0.32),
            tint_fac=0.44, rough_add=0.20, normal_strength=1.35, disp_scale=0.02,
        )
        bsdf_g = find_node(gmat.node_tree.nodes, "BSDF_PRINCIPLED")
        if bsdf_g:
            set_input(bsdf_g, "Specular IOR Level", 0.10)
        ground.data.materials.append(gmat)

    wall_mat = make_multilayer_oyo_stone_mud_material("NewOyoWalls2K") if polyhaven_ready() else bpy.data.materials.new("WFB")

    if polyhaven_ready():
        cliffs = load_ph_model_prototypes("namaqualand_cliff_01", name_filter=lambda n: n.endswith("_LOD2"))
        trees = load_ph_model_prototypes("searsia_burchellii", name_filter=lambda n: n.endswith("_LOD2") and ("medium" in n or "small" in n), dry_savannah_tint=(0.74, 0.56, 0.38))
        grass = load_ph_model_prototypes("grass_medium_01", name_filter=lambda n: ("tall_" in n or "med_" in n) and n.endswith("_LOD1") and "geonodes" not in n, dry_savannah_tint=(0.80, 0.62, 0.38))
        if cliffs:
            for ci, (cx, cy, sc, rz) in enumerate(((-38, 92, 4.0, 16), (40, 96, 4.2, -22), (0, 108, 4.8, 4))):
                spawn_instance(f"EmpireCliff_{ci}", cliffs[0], (cx, cy, 0.0), (0, 0, rz), sc, sink_z=2.8)
        if trees:
            for ti, (tx, ty, sc, rz) in enumerate((
                (-16, 12, 2.3, 25), (18, 14, 2.4, -40), (-20, 46, 2.6, 80), (22, 48, 2.5, -90),
                (-14, 64, 2.4, 15), (15, 66, 2.5, -55),
            )):
                spawn_instance(f"EmpireTree_{ti}", trees[ti % len(trees)], (tx, ty, 0.0), (0, 0, rz), sc, sink_z=0.14)
        if grass:
            rng_g = random.Random(1303)
            for gi in range(280):
                gx = rng_g.uniform(-26.0, 26.0)
                gy = rng_g.uniform(-16.0, 68.0)
                if abs(gx) < 3.5 and rng_g.random() < 0.72:
                    continue
                spawn_instance(f"EmpireGrass_{gi}", grass[gi % len(grass)], (gx, gy, 0.0), (0, 0, rng_g.uniform(0, 360)), rng_g.uniform(2.2, 3.4), sink_z=0.04)

    # === ZONA PLANO 1 (y = 1.5): CORTE REAL EM MARCHA DE PERFIL PURO (+X) BEM DISTANTE (24 m!) ===
    caravan = bpy.data.objects.new("RoyalCourtMarchRoot", None)
    scene.collection.objects.link(caravan)
    flags = []
    # Local -Y girado +88° aponta para +X (perfil esquerdo -> direita!)
    s_arm, _ = load_alaafin_sango(location=(0.0, 1.4, 0.0), rot_z_deg=88.0, tag="MarchSango")
    s_arm.parent = caravan
    for mi, (mx, my) in enumerate(((-4.2, 1.8), (-2.1, 1.2), (2.2, 1.6), (4.4, 1.1))):
        ga, _ = load_soldado_eso(location=(mx, my, 0.0), rot_z_deg=86.0, tag=f"MarchGuard_{mi}", hide_fur_for_distant=True, variant=mi % 2)
        ga.parent = caravan
    for bi, (bx, by) in enumerate(((-3.2, 2.2), (1.2, 2.2), (3.4, 2.0))):
        br, fl = build_kingdom_war_banner(f"MarchOyoBanner_{bi}", location=(bx, by, 0.0), rot_z_deg=8.0, is_oyo=True)
        br.parent = caravan
        flags.append(fl)

    # === ZONA PLANO 2 (y = 44..62): NOVA SEDE REAL DE Ọ̀YỌ́ — PORTÃO MONUMENTAL ABERTO (±12,8 m) & ESTANDARTES! ===
    for wi, (wx, wy, sx, sz, rz) in enumerate((
        (-24.0, 50.0, 1.8, 1.55,  14.0),
        (-12.6, 46.5, 1.2, 1.65,   6.0),
        ( 12.6, 46.5, 1.2, 1.65,  -6.0),
        ( 24.0, 50.0, 1.8, 1.55, -14.0),
        (  0.0, 66.0, 2.2, 1.85,   0.0),
    )):
        w = build_ruined_odi_wall(location=(wx, wy, -0.15), with_roots=False, seed=1310 + wi, mud_mat=wall_mat, root_mat=None, include_procedural_grass=False)
        w.scale = Vector((sx, 1.4, sz))
        w.rotation_euler = Euler((0.0, 0.0, math.radians(rz)), "XYZ")

    for bi, (bx, by) in enumerate(((-4.2, 44.5), (4.2, 44.5), (-9.0, 47.0), (9.0, 47.0))):
        _, fl = build_kingdom_war_banner(f"NewOyoGateBanner_{bi}", location=(bx, by, 0.0), rot_z_deg=0.0, is_oyo=True)
        flags.append(fl)

    # Ṣàngó em silhueta distante DE COSTAS (rot_z = 180°) diante do grande portão da nova sede real!
    s_gate, _ = load_alaafin_sango(location=(0.0, 38.0, 0.0), rot_z_deg=180.0, tag="NewOyoSangoBack")

    return {"caravan": caravan, "flags": flags, "s_gate": s_gate}


def main():
    args = parse_args()
    cam_path = (PROJECT_ROOT / args.camera).resolve()
    cam_data = ensure_cena13_camera_json(cam_path)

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

    h = build_cena13_world(scene)
    apply_estilo_md_compositor(scene, vignette_strength=0.19)

    cam_d = bpy.data.cameras.new("Cena13Cam")
    cam_d.sensor_width = 36.0
    cam_d.clip_start = 0.1
    cam_d.clip_end = 320.0
    cam_obj = bpy.data.objects.new("Cena13Cam", cam_d)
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
    print(f"[Cena 13 De Òkò a Ọ̀yọ́] Renderizando {len(selected)} frame(s) ({args.quality}, {scene.cycles.samples} smp)...", flush=True)

    def _set_tree_hidden(obj, hidden):
        obj.hide_render = hidden
        obj.hide_viewport = hidden
        for ch in obj.children:
            _set_tree_hidden(ch, hidden)

    for fr in selected:
        fnum = fr["frame"]
        t_sec = fr["t"]
        scene.frame_set(fnum)
        _set_tree_hidden(h["caravan"], fnum > 240)
        _set_tree_hidden(h["s_gate"], fnum <= 240)
        if fnum <= 240:
            h["caravan"].location.x = -2.4 + t_sec * 0.45
        for fi, fl in enumerate(h["flags"]):
            fl.rotation_euler = Euler((math.radians(4.8 * math.sin(t_sec * 2.2 + fi * 1.1)), 0.0, 0.0), "XYZ")

        bpy.context.view_layer.update()
        aim_camera(cam_obj, location=Vector(fr["pos_blender"]), target=Vector(fr["target_blender"]), focal_mm=float(fr["focal_mm"]))
        scene.render.filepath = str(out_dir / f"frame_{fnum:06d}.png")
        bpy.ops.render.render(write_still=True)
        print(f"  [OK] Frame {fnum:04d} ({fr['shot']})", flush=True)


if __name__ == "__main__":
    main()

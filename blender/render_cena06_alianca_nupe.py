"""
Cena 06 Oficial — BLOCO 02: A Aliança Ọ̀yọ́–Nupe (Ọ̀rànmíyàn, Rei Elempe & Torôsi) (29 s = 696 frames @ 24 fps).
Parágrafos 3 e 4 (~69 palavras ÷ 2,4 pal/s = 28,75 s -> 29 s exatos!):
- REGRA 1: ZERO livro/anacronismo.
- REGRA 2: Duração real de 29 s (3 planos com cortes secos estilo.md).
- REGRA 3 (Realismo máximo):
  * Planos 1 e 2 (0–19 s): Fronteira do norte ao pôr do sol rasante em CONTRALUZ e névoa/poeira
    dourada espessa — as comitivas reais de Ọ̀rànmíyàn (carmesim) e Rei Elempe (anil/ouro) se
    encontram em plano amplo/distante e silhueta monumental (ZERO close em malha low-poly!).
  * Plano 3 (19–29 s): RETRATO HIPER-REALISTA 2.5D DE PRINCESA TORÔSI (`portrait_torosi_nupe.jpg`)
    com paralaxe lenta estilo.md (3,2%/s) + poeira dourada 3D flutuando na frente da lente!
- REGRA 4: Sem texto queimado, sem fade brusco, cortes secos limpos.
"""
import argparse
import json
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bmesh
import bpy
from mathutils import Euler, Vector

from assets_bloco02 import build_nupe_banner
from cycles_utils import aim_camera, configure_cycles, reset_scene
from load_character_blend import load_oranmiyan, load_rei_elempe, load_soldado_eso, load_torosi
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
    p.add_argument("--camera", default="scenes/cena06_alianca_nupe/camera.json")
    p.add_argument("--out-dir", default="output/cena06_alianca")
    p.add_argument("--quality", choices=["still-low", "video-low", "final", "final-1080p"], default="final")
    p.add_argument("--samples", type=int, default=22)
    p.add_argument("--frames", default=None)
    p.add_argument("--start-frame", type=int, default=None)
    p.add_argument("--end-frame", type=int, default=None)
    return p.parse_args(argv)


def ensure_cena06_camera_json(cam_path: Path):
    if cam_path.exists():
        return json.loads(cam_path.read_text(encoding="utf-8"))
    cam_path.parent.mkdir(parents=True, exist_ok=True)
    fps = 24
    total_frames = 696  # 29,0 s!
    frames = []
    for f in range(1, total_frames + 1):
        t = (f - 1) / float(fps)
        if f <= 240:
            # PLANO 1 (0–10 s): Plano amplo épico na savana do norte em CONTRALUZ forte — silhuetas reais das duas comitivas!
            shot = "shot_01_fronteira_norte_comitivas_contraluz"
            u = (f - 1) / 239.0
            ease = u * u * (3.0 - 2.0 * u)
            pos = [-2.6 + 2.2 * ease, -19.5 + 2.4 * ease, 2.25 - 0.20 * ease]
            tgt = [0.0, 2.0, 1.85]
            focal = 38.0
        elif f <= 456:
            # PLANO 2 (10–19 s): Plano médio-amplo em silhueta escura dramática contra o pôr do sol e bandeiras ao vento!
            shot = "shot_02_alianca_bandeiras_silhueta"
            u = (f - 241) / 215.0
            ease = u * u * (3.0 - 2.0 * u)
            pos = [2.2 - 1.6 * ease, -14.2 + 1.8 * ease, 1.40 + 0.15 * ease]
            tgt = [0.0, 1.5, 1.85]
            focal = 46.0
        else:
            # PLANO 3 (19–29 s): Retrato hiper-realista 2.5D de Princesa Torôsi (100% tela cheia, ZERO borda, ZERO poeira artificial!)
            shot = "shot_03_retrato_25d_torosi"
            u = (f - 457) / 239.0
            ease = u * u * (3.0 - 2.0 * u)
            # Push-in lento estilo.md (3,2%/s) dentro do quadro 100% full-bleed!
            pos = [-0.04 + 0.08 * ease, -104.25 + 0.55 * ease, 2.00 + 0.02 * ease]
            tgt = [0.0, -100.0, 2.00]
            focal = 52.0

        frames.append({
            "frame": f,
            "t": round(t, 4),
            "shot": shot,
            "cut": f in (241, 457),
            "pos_blender": [round(x, 4) for x in pos],
            "target_blender": [round(x, 4) for x in tgt],
            "focal_mm": focal,
        })
    data = {
        "scene": "cena06_alianca_nupe",
        "fps": fps,
        "total_frames": total_frames,
        "duration_s": round(total_frames / float(fps), 3),
        "frames": frames,
    }
    cam_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return data


def _build_25d_portrait_stage(scene, img_path: Path, stage_y=-100.0):
    """Palco 100% full-bleed para retrato hiper-realista 2.5D (ZERO borda, ZERO partículas artificiais de IA!)."""
    # Tela 16:9 generosa (5,20 m x 2,925 m) cobrindo 100% do enquadramento 52 mm em toda a faixa de dolly-in!
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, stage_y, 2.0))
    card = bpy.context.active_object
    card.name = "Portrait25D_TorosiCard"
    card.scale = (5.20, 2.925, 1.0)
    card.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0), "XYZ")

    mat = bpy.data.materials.new("Portrait25D_TorosiMat")
    if hasattr(mat, "use_nodes"):
        mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 1.05
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ti = nt.nodes.new("ShaderNodeTexImage")
    ti.image = _load_image(img_path, "sRGB")
    ti.extension = "EXTEND"
    nt.links.new(tc.outputs["UV"], ti.inputs["Vector"])
    nt.links.new(ti.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    card.data.materials.append(mat)
    card.visible_shadow = False
    return card


def build_cena06_world(scene):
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
            mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(175.0))  # Sol baixo atrás das comitivas (CONTRALUZ!)
            nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
            env = nt.nodes.new("ShaderNodeTexEnvironment")
            env.image = _load_image(hpath, colorspace="Linear Rec.709")
            nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
            nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    else:
        bg.inputs["Color"].default_value = (0.35, 0.28, 0.22, 1.0)
    bg.inputs["Strength"].default_value = 0.44
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Sol baixo rasante em CONTRALUZ forte (~14° elevação -> silhuetas nobres escuras com recorte dourado, ZERO boneco claro!)
    sun_ld = bpy.data.lights.new("FrontierBacklightSun", type="SUN")
    sun_ld.energy = 6.2
    sun_ld.color = (1.0, 0.74, 0.46)
    sun_ld.angle = math.radians(1.6)
    sun_obj = bpy.data.objects.new("FrontierBacklightSun", sun_ld)
    scene.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = Euler((math.radians(76.0), 0.0, math.radians(174.0)), "XYZ")

    # Neblina dourada de savana em caixa limitada (cobre as comitivas em atmosfera cinematográfica!)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 8.0, 9.0))
    fog = bpy.context.active_object
    fog.name = "FrontierDustHazeBox"
    fog.scale = (110.0, 110.0, 22.0)
    fmat = bpy.data.materials.new("FrontierDustHazeMat")
    if hasattr(fmat, "use_nodes"):
        fmat.use_nodes = True
    fnt = fmat.node_tree
    fnt.nodes.clear()
    fout = fnt.nodes.new("ShaderNodeOutputMaterial")
    vol = fnt.nodes.new("ShaderNodeVolumeScatter")
    vol.inputs["Color"].default_value = (0.82, 0.60, 0.42, 1.0)
    vol.inputs["Density"].default_value = 0.0042  # névoa/poeira rica que funde personagens e horizonte!
    vol.inputs["Anisotropy"].default_value = 0.74
    fnt.links.new(vol.outputs["Volume"], fout.inputs["Volume"])
    fog.data.materials.append(fmat)
    fog.visible_shadow = False

    # Terreno da fronteira do norte (terra vermelha laterítica 2K + planície ao longe)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=90, y_subdivisions=90, size=120.0, location=(0, 0, 0))
    ground = bpy.context.active_object
    ground.name = "NorthernFrontierGround"
    for v in ground.data.vertices:
        mask = 1.0 - 0.8 * math.exp(-((v.co.x / 12.0) ** 2 + (v.co.y / 12.0) ** 2))
        v.co.z = (math.sin(v.co.x * 0.06) * 0.45 + math.cos(v.co.y * 0.05) * 0.40) * mask
    for p in ground.data.polygons:
        p.use_smooth = True
    if polyhaven_ready():
        earth_mat = make_ph_pbr_material(
            "red_laterite_soil_stones", name="FrontierLaterite2K",
            uv_scale=(22.0, 22.0, 1.0), tint_rgb=(0.90, 0.60, 0.42),
            tint_fac=0.40, rough_add=0.06, normal_strength=1.2, disp_scale=0.03,
        )
    else:
        earth_mat = bpy.data.materials.new("FrontierFB")
    ground.data.materials.append(earth_mat)

    # Paisagem africana fotogramétrica 2K (árvores, capim e penhascos ao fundo)
    if polyhaven_ready():
        cliffs = load_ph_model_prototypes("namaqualand_cliff_01", name_filter=lambda n: n.endswith("_LOD2"))
        trees = load_ph_model_prototypes("searsia_burchellii", name_filter=lambda n: n.endswith("_LOD2") and ("medium" in n or "small" in n), dry_savannah_tint=(0.74, 0.56, 0.40))
        grass = load_ph_model_prototypes("grass_medium_01", name_filter=lambda n: ("tall_" in n or "med_" in n) and n.endswith("_LOD1") and "geonodes" not in n, dry_savannah_tint=(0.80, 0.62, 0.40))
        if cliffs:
            for ci, (cx, cy, sc, rz) in enumerate(((-30, 48, 3.2, 18), (32, 52, 3.5, -22), (0, 62, 3.8, 5))):
                spawn_instance(f"FrontierCliff_{ci}", cliffs[0], (cx, cy, 0.0), (0, 0, rz), sc, sink_z=2.5)
        if trees:
            for ti, (tx, ty, sc, rz) in enumerate(((-12, 8, 2.1, 25), (13, 9, 2.2, -40), (-16, 18, 2.4, 80), (16, 20, 2.3, -95))):
                spawn_instance(f"FrontierTree_{ti}", trees[ti % len(trees)], (tx, ty, 0.0), (0, 0, rz), sc, sink_z=0.14)
        if grass:
            rng_g = random.Random(602)
            for gi in range(200):
                gx = rng_g.uniform(-18.0, 18.0)
                gy = rng_g.uniform(-14.0, 18.0)
                if abs(gx) < 5.5 and -4.0 < gy < 6.0 and rng_g.random() < 0.75:
                    continue
                spawn_instance(f"FrontierGrass_{gi}", grass[gi % len(grass)], (gx, gy, 0.0), (0, 0, rng_g.uniform(0, 360)), rng_g.uniform(2.2, 3.2), sink_z=0.05)

    # AS DUAS COMITIVAS REAIS FRENTE A FRENTE EM CONTRALUZ (Ọ̀YỌ́ À ESQUERDA × NUPE À DIREITA!)
    # Ọ̀rànmíyàn (esq) + 2 guardas Ẹṣọ́ + estandartes carmesim
    load_oranmiyan(location=(-1.45, 1.2, 0.0), rot_z_deg=-68.0, tag="AllianceOranmiyan")
    load_soldado_eso(location=(-3.8, 2.4, 0.0), rot_z_deg=-52.0, tag="AllianceOyoG1", hide_fur_for_distant=True)
    load_soldado_eso(location=(-4.9, 0.8, 0.0), rot_z_deg=-42.0, tag="AllianceOyoG2", hide_fur_for_distant=True)

    # Rei Elempe + Princesa Torôsi (dir) + 2 guardas Nupe + estandartes anil
    load_rei_elempe(location=(1.85, 1.4, 0.0), rot_z_deg=68.0, tag="AllianceElempe")
    load_torosi(location=(0.55, 1.0, 0.0), rot_z_deg=48.0, tag="AllianceTorosi")
    load_soldado_eso(location=(4.2, 2.5, 0.0), rot_z_deg=54.0, tag="AllianceNupeG1", hide_fur_for_distant=True)
    load_soldado_eso(location=(5.2, 0.9, 0.0), rot_z_deg=44.0, tag="AllianceNupeG2", hide_fur_for_distant=True)

    flags = []
    for bi, (bx, by, rz, is_oyo) in enumerate((
        (-3.2, 3.5, 10.0, True), (-5.6, 2.6, 18.0, True),
        ( 3.4, 3.5, -10.0, False), ( 5.8, 2.6, -18.0, False),
    )):
        _, fl = build_nupe_banner(f"AllianceBanner_{bi}", location=(bx, by, 0.0), rot_z_deg=rz, is_oyo_crimson=is_oyo)
        flags.append(fl)

    # Palco 2.5D da Princesa Torôsi (Plano 3 — 100% tela cheia, limpo e fotográfico!)
    torosi_img = PROJECT_ROOT / "assets_3d" / "portraits_25d" / "portrait_torosi_nupe.jpg"
    _build_25d_portrait_stage(scene, torosi_img, stage_y=-100.0)

    return {"flags": flags}


def main():
    args = parse_args()
    cam_path = (PROJECT_ROOT / args.camera).resolve()
    cam_data = ensure_cena06_camera_json(cam_path)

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

    handles = build_cena06_world(scene)
    apply_estilo_md_compositor(scene)

    cam_d = bpy.data.cameras.new("Cena06Cam")
    cam_d.sensor_width = 36.0
    cam_d.clip_start = 0.1
    cam_d.clip_end = 300.0
    cam_obj = bpy.data.objects.new("Cena06Cam", cam_d)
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
    print(f"[Cena 06 Aliança Ọ̀yọ́–Nupe] Renderizando {len(selected)} frame(s) ({args.quality}, {scene.cycles.samples} smp)...", flush=True)

    for fr in selected:
        fnum = fr["frame"]
        t_sec = fr["t"]
        scene.frame_set(fnum)
        for i, fl in enumerate(handles["flags"]):
            fl.rotation_euler = Euler((math.radians(3.5 * math.sin(t_sec * 1.9 + i)), 0.0, 0.0), "XYZ")
        bpy.context.view_layer.update()

        # No retrato 2.5D (Plano 3), exposure neutro para preservar fielmente o grading da foto!
        scene.view_settings.exposure = 0.0 if fnum > 456 else -0.12
        cam_d.lens = float(fr["focal_mm"])
        aim_camera(cam_obj, Vector(fr["pos_blender"]), Vector(fr["target_blender"]))

        out_path = out_dir / f"frame_{fnum:06d}.png"
        scene.render.filepath = str(out_path)
        bpy.ops.render.render(write_still=True)
        print(f"  [OK] Frame {fnum:04d} ({fr['shot']}) -> {out_path.name}", flush=True)


if __name__ == "__main__":
    main()

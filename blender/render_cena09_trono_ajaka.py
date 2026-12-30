"""
Cena 09 Oficial — BLOCO 03: O Trono de Àjàká e o Tabuleiro de Reinos (33 s = 792 frames @ 24 fps).
Parágrafos 1 e 2 (76 palavras ÷ 2,4 pal/s = 31,7 s -> 33 s exatos!):
- Plano 1 (0–9 s • f1–216): Close macro 85 mm (dolly-in lento) na Coroa Ancestral de Ọ̀yọ́ (*Adé*)
  pousada sobre altar de barro/Iroko após a morte de Ọ̀rànmíyàn (Low-Key quente, ZERO livro).
- Plano 2 (9–19 s • f217–456): Retrato 2.5D hiper-realista ENVELHECIDO de Rei Àjàká (100% tela cheia,
  pátina ocre-âmbar `estilo.md`, ZERO poeira dourada artificial, push-in suave 3%/s).
- Plano 3 (19–33 s • f457–792): Voo rasante sobre o Tabuleiro Tático de Reinos em relevo de barro
  e madeira Iroko (Òkò/Ọ̀yọ́, Òwu, Nupe, Ilé-Ifẹ̀, rotas comerciais, búzios e pontas de ferro — ZERO papel!).
"""
import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bpy
from mathutils import Euler, Vector

from assets_bloco03 import build_royal_ade_crown_altar, build_tactical_clay_kingdom_map
from cycles_utils import aim_camera, configure_cycles, reset_scene
from polyhaven_oyo import (
    PH_ROOT,
    _load_image,
    apply_estilo_md_compositor,
    make_ph_pbr_material,
    polyhaven_ready,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--camera", default="scenes/cena09_trono_ajaka/camera.json")
    p.add_argument("--out-dir", default="output/cena09_ajaka")
    p.add_argument("--quality", choices=["still-low", "video-low", "final", "final-1080p"], default="final")
    p.add_argument("--samples", type=int, default=24)
    p.add_argument("--frames", default=None)
    p.add_argument("--start-frame", type=int, default=None)
    p.add_argument("--end-frame", type=int, default=None)
    return p.parse_args(argv)


def ensure_cena09_camera_json(cam_path: Path):
    if cam_path.exists():
        return json.loads(cam_path.read_text(encoding="utf-8"))
    cam_path.parent.mkdir(parents=True, exist_ok=True)
    fps = 24
    total_frames = 792  # 33,0 s
    frames = []
    for f in range(1, total_frames + 1):
        t = (f - 1) / float(fps)
        if f <= 216:
            # PLANO 1 (0–9 s): Macro 72 mm na Coroa Ancestral Adé pousada no altar de barro/Iroko
            shot = "shot_01_coroa_ancestral_oyo"
            u = (f - 1) / 215.0
            ease = u * u * (3.0 - 2.0 * u)
            pos = [0.42 - 0.14 * ease, -1.10 + 0.24 * ease, 1.26 - 0.04 * ease]
            tgt = [0.0, 0.0, 1.07]
            focal = 64.0
        elif f <= 456:
            # PLANO 2 (9–19 s): Retrato 2.5D envelhecido de Rei Àjàká (100% full-bleed, ZERO borda!)
            shot = "shot_02_retrato_25d_ajaka"
            u = (f - 217) / 239.0
            ease = u * u * (3.0 - 2.0 * u)
            pos = [-0.04 + 0.08 * ease, -104.25 + 0.52 * ease, 2.00 + 0.02 * ease]
            tgt = [0.0, -100.0, 2.00]
            focal = 52.0
        else:
            # PLANO 3 (19–33 s): Voo rasante sobre o Tabuleiro Tático em barro e madeira (x = 12.0!)
            shot = "shot_03_tabuleiro_tatico_reinos"
            u = (f - 457) / 335.0
            ease = u * u * (3.0 - 2.0 * u)
            pos = [10.85 + 1.45 * ease, -1.68 + 0.42 * ease, 1.96 - 0.30 * ease]
            tgt = [11.88 + 0.28 * ease, 0.04, 0.88]
            focal = 40.0

        frames.append({
            "frame": f, "t": round(t, 4), "shot": shot,
            "cut": f in (217, 457),
            "pos_blender": [round(x, 4) for x in pos],
            "target_blender": [round(x, 4) for x in tgt],
            "focal_mm": focal,
        })
    data = {"scene": "cena09_trono_ajaka", "fps": fps, "total_frames": total_frames, "duration_s": 33.0, "frames": frames}
    cam_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return data


def _build_portrait_card(scene, name, img_path: Path, stage_y=-100.0):
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, stage_y, 2.0))
    card = bpy.context.active_object
    card.name = name
    card.scale = (5.20, 2.925, 1.0)
    card.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0), "XYZ")
    mat = bpy.data.materials.new(f"{name}_Mat")
    if hasattr(mat, "use_nodes"):
        mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 1.02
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


def build_cena09_world(scene):
    world = scene.world
    if hasattr(world, "use_nodes"):
        world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.042, 0.036, 0.032, 1.0)
    bg.inputs["Strength"].default_value = 0.45
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Câmara real de barro laterítico (fundo desfocado rico para o altar da coroa e mesa tática!)
    mud_wall_mat = (
        make_ph_pbr_material(
            "red_plaster_weathered", name="ChamberMudWall2K",
            uv_scale=(6.0, 3.0, 1.0), tint_rgb=(0.62, 0.32, 0.18),
            tint_fac=0.52, rough_add=0.16, normal_strength=1.50, disp_scale=0.0,
        )
        if polyhaven_ready() else bpy.data.materials.new("MudFB")
    )
    soil_mat = (
        make_ph_pbr_material(
            "red_laterite_soil_stones", name="ChamberFloor2K",
            uv_scale=(12.0, 12.0, 1.0), tint_rgb=(0.74, 0.44, 0.26),
            tint_fac=0.45, rough_add=0.18, normal_strength=1.40, disp_scale=0.0,
        )
        if polyhaven_ready() else bpy.data.materials.new("SoilFB")
    )

    bpy.ops.mesh.primitive_plane_add(size=40.0, location=(6.0, 0.0, 0.0))
    fl = bpy.context.active_object
    fl.name = "ChamberFloor"
    fl.data.materials.append(soil_mat)

    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(6.0, 2.8, 2.6))
    wall = bpy.context.active_object
    wall.name = "ChamberBackWall"
    wall.scale = (28.0, 6.0, 1.0)
    wall.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0), "XYZ")
    wall.data.materials.append(mud_wall_mat)

    # Fresta de luz solar rasante quente (~4.076 K, elevação 20° — estilo.md!)
    sun_ld = bpy.data.lights.new("ChamberRakingSun", type="SUN")
    sun_ld.energy = 4.8
    sun_ld.color = (1.0, 0.78, 0.50)
    sun_ld.angle = math.radians(1.6)
    sun_o = bpy.data.objects.new("ChamberRakingSun", sun_ld)
    scene.collection.objects.link(sun_o)
    sun_o.rotation_euler = Euler((math.radians(70.0), 0.0, math.radians(52.0)), "XYZ")

    # Preenchimento frio ardósia (#4B627A) muito sutil para manter Low-Key 3.8:1
    fill_ld = bpy.data.lights.new("ChamberCoolFill", type="SUN")
    fill_ld.energy = 0.65
    fill_ld.color = (0.42, 0.58, 0.80)
    fill_ld.angle = math.radians(14.0)
    fill_o = bpy.data.objects.new("ChamberCoolFill", fill_ld)
    scene.collection.objects.link(fill_o)
    fill_o.rotation_euler = Euler((math.radians(48.0), 0.0, math.radians(-128.0)), "XYZ")

    # Luz de recorte suave quente atrás da coroa (sem lavar a cena)
    rim_ld = bpy.data.lights.new("CrownRimArea", type="AREA")
    rim_ld.energy = 55.0
    rim_ld.color = (1.0, 0.72, 0.42)
    rim_ld.size = 0.9
    rim_o = bpy.data.objects.new("CrownRimArea", rim_ld)
    scene.collection.objects.link(rim_o)
    rim_o.location = Vector((-0.65, 0.95, 1.85))
    rim_o.rotation_euler = (Vector((0.0, 0.0, 1.05)) - rim_o.location).to_track_quat("-Z", "Y").to_euler()

    # 1. Coroa Ancestral de Ọ̀yọ́ (x = 0)
    build_royal_ade_crown_altar(location=(0.0, 0.0, 0.0))

    # 2. Tabuleiro Tático de Reinos em barro/madeira (x = 12)
    build_tactical_clay_kingdom_map(location=(12.0, 0.0, 0.0))

    # 3. Retrato 2.5D envelhecido de Rei Àjàká (y = -100)
    _build_portrait_card(scene, "Portrait25D_AjakaCard", PROJECT_ROOT / "assets_3d" / "portraits_25d" / "portrait_ajaka.jpg", stage_y=-100.0)


def main():
    args = parse_args()
    cam_path = (PROJECT_ROOT / args.camera).resolve()
    cam_data = ensure_cena09_camera_json(cam_path)

    scene = reset_scene()
    configure_cycles(scene, quality=args.quality, samples=args.samples, exposure=-0.10)
    scene.cycles.max_bounces = 5
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.use_auto_tile = True
    scene.cycles.tile_size = 512

    build_cena09_world(scene)
    apply_estilo_md_compositor(scene, vignette_strength=0.19)

    cam_d = bpy.data.cameras.new("Cena09Cam")
    cam_d.sensor_width = 36.0
    cam_d.clip_start = 0.05
    cam_d.clip_end = 250.0
    cam_obj = bpy.data.objects.new("Cena09Cam", cam_d)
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
    print(f"[Cena 09 Trono Àjàká & Tabuleiro] Renderizando {len(selected)} frame(s) ({args.quality}, {scene.cycles.samples} smp)...", flush=True)

    for fr in selected:
        fnum = fr["frame"]
        scene.frame_set(fnum)
        scene.view_settings.exposure = 0.0 if (217 <= fnum <= 456) else -0.10
        cam_d.lens = float(fr["focal_mm"])
        pos = Vector(fr["pos_blender"])
        tgt = Vector(fr["target_blender"])
        aim_camera(cam_obj, location=pos, target=tgt, focal_mm=float(fr["focal_mm"]))
        if fnum <= 216:
            cam_d.dof.use_dof = True
            cam_d.dof.focus_distance = (tgt - pos).length
            cam_d.dof.aperture_fstop = 2.6
        elif fnum > 456:
            cam_d.dof.use_dof = True
            cam_d.dof.focus_distance = (tgt - pos).length
            cam_d.dof.aperture_fstop = 3.5
        else:
            cam_d.dof.use_dof = False
        scene.render.filepath = str(out_dir / f"frame_{fnum:06d}.png")
        bpy.ops.render.render(write_still=True)
        print(f"  [OK] Frame {fnum:04d} ({fr['shot']})", flush=True)


if __name__ == "__main__":
    main()

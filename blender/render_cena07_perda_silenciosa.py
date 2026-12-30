"""
Cena 07 Oficial — BLOCO 02: A Perda Silenciosa (13 s = 312 frames @ 24 fps).
Parágrafo 5 (~29 palavras ÷ 2,4 pal/s = 12,1 s -> 13 s exatos!):
  "Mas a infância do futuro rei começou marcada por uma perda silenciosa.
   Sua mãe morreu quando ele ainda era um bebê — cedo demais para que ele
   guardasse o rosto ou sequer o nome dela na memória."

Consulta estilo.md + Regras Permanentes (AGENTS.md):
- ZERO rosto artificial, ZERO objeto anacrônico, ZERO superfície lisa:
  * Câmara interior de barro batido com deslocamento físico real (Displace + Normal 2K
    `cracked_red_ground` / `red_plaster_weathered`).
  * Esteira artesanal trançada (ẹní), pano funerário branco Yorùbá com dobras orgânicas
    suaves, colar infantil de contas de coral e lamparina de azeite em barro (Fìtílà)
    tremulando a ~2.400 K contra a luz noturna azul-ardósia (#0F1B29 / #4B627A) entrando
    por uma fresta lateral!
- 2 Planos íntimos contemplativos com corte seco limpo (f=169), sem texto e sem fade brusco.
"""
import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bmesh
import bpy
from mathutils import Euler, Vector

from assets_bloco02 import build_silent_loss_memorial
from cycles_utils import aim_camera, configure_cycles, reset_scene
from polyhaven_oyo import apply_estilo_md_compositor, make_ph_pbr_material, polyhaven_ready

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--camera", default="scenes/cena07_perda_silenciosa/camera.json")
    p.add_argument("--out-dir", default="output/cena07_perda")
    p.add_argument("--quality", choices=["still-low", "video-low", "final", "final-1080p"], default="final")
    p.add_argument("--samples", type=int, default=24)
    p.add_argument("--frames", default=None)
    p.add_argument("--start-frame", type=int, default=None)
    p.add_argument("--end-frame", type=int, default=None)
    return p.parse_args(argv)


def ensure_cena07_camera_json(cam_path: Path):
    if cam_path.exists():
        return json.loads(cam_path.read_text(encoding="utf-8"))
    cam_path.parent.mkdir(parents=True, exist_ok=True)
    fps = 24
    total_frames = 312  # 13,0 s!
    frames = []
    for f in range(1, total_frames + 1):
        t = (f - 1) / float(fps)
        if f <= 168:
            # PLANO 1 (0–7 s): Dolly-in lento na câmara silenciosa de barro — pano branco + lamparina acesa!
            shot = "shot_01_camara_barro_lamparina"
            u = (f - 1) / 167.0
            ease = u * u * (3.0 - 2.0 * u)
            pos = [-0.55 + 0.25 * ease, -2.15 + 0.45 * ease, 0.72 - 0.08 * ease]
            tgt = [0.10, 0.0, 0.14]
            focal = 45.0
            fstop = 2.6
        else:
            # PLANO 2 (7–13 s): Close contemplativo 72 mm nas contas infantis de coral sobre o pano branco + chama!
            shot = "shot_02_close_contas_pano_branco"
            u = (f - 169) / 143.0
            ease = u * u * (3.0 - 2.0 * u)
            pos = [0.22 - 0.14 * ease, -1.05 + 0.18 * ease, 0.42 - 0.05 * ease]
            tgt = [-0.06, 0.0, 0.11]
            focal = 72.0
            fstop = 2.0

        frames.append({
            "frame": f,
            "t": round(t, 4),
            "shot": shot,
            "cut": f == 169,
            "pos_blender": [round(x, 4) for x in pos],
            "target_blender": [round(x, 4) for x in tgt],
            "focal_mm": focal,
            "fstop": fstop,
        })
    data = {
        "scene": "cena07_perda_silenciosa",
        "fps": fps,
        "total_frames": total_frames,
        "duration_s": round(total_frames / float(fps), 3),
        "frames": frames,
    }
    cam_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return data


def _add_displaced_mud_surface(name, loc, scale, rot_deg, mat, subdivs=28, disp_amp=0.025, seed=7):
    """Parede ou chão de barro batido com relevo físico real (ZERO parede lisa!)."""
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=subdivs, y_subdivisions=subdivs, size=1.0, location=(0, 0, 0))
    o = bpy.context.active_object
    o.name = name
    for v in o.data.vertices:
        n = (
            math.sin(v.co.x * 11.0 + seed) * math.cos(v.co.y * 9.0 - seed)
            + 0.45 * math.sin(v.co.x * 29.0 + v.co.y * 23.0)
        )
        v.co.z += n * disp_amp
    for p in o.data.polygons:
        p.use_smooth = True
    o.scale = Vector(scale)
    o.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
    o.location = Vector(loc)
    o.data.materials.append(mat)
    return o


def build_cena07_world(scene):
    # Noite profunda azul-ardósia (#0F1B29) fora da câmara
    world = scene.world
    if hasattr(world, "use_nodes"):
        world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.022, 0.038, 0.068, 1.0)
    bg.inputs["Strength"].default_value = 0.25
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    if polyhaven_ready():
        floor_mat = make_ph_pbr_material(
            "cracked_red_ground", name="ChamberMudFloor2K",
            uv_scale=(3.5, 3.5, 1.0), tint_rgb=(0.68, 0.42, 0.28),
            tint_fac=0.45, rough_add=0.10, normal_strength=1.35, disp_scale=0.02,
        )
        wall_mat = make_ph_pbr_material(
            "red_plaster_weathered", name="ChamberMudWall2K",
            uv_scale=(3.0, 2.2, 1.0), tint_rgb=(0.62, 0.38, 0.26),
            tint_fac=0.50, rough_add=0.12, normal_strength=1.45, disp_scale=0.025,
        )
    else:
        floor_mat = wall_mat = bpy.data.materials.new("MudFB")

    # Câmara interior real de barro batido com irregularidades físicas
    _add_displaced_mud_surface("ChamberFloor", (0.0, 0.0, 0.0), (8.0, 8.0, 1.0), (0, 0, 0), floor_mat, subdivs=36, disp_amp=0.012, seed=1)
    _add_displaced_mud_surface("ChamberBackWall", (0.0, 1.65, 1.8), (8.0, 3.8, 1.0), (90, 0, 0), wall_mat, subdivs=32, disp_amp=0.035, seed=2)
    _add_displaced_mud_surface("ChamberLeftWall", (-2.6, 0.0, 1.8), (6.0, 3.8, 1.0), (90, 0, 90), wall_mat, subdivs=26, disp_amp=0.035, seed=3)

    # Composição poética central (esteira ẹní, pano funerário branco, contas de coral, lamparina Fìtílà)
    mem_root, lamp_light, flame_obj = build_silent_loss_memorial(location=(0.0, 0.0, 0.0))

    # Feixe suave e dessaturado de luar azul-ardósia (#4B627A) entrando pela esquerda (mantém o pano branco natural!)
    moon_ld = bpy.data.lights.new("MoonlightSlateFill", type="AREA")
    moon_ld.energy = 7.5
    moon_ld.color = (0.62, 0.72, 0.86)
    moon_ld.shape = "RECTANGLE"
    moon_ld.size = 0.65
    moon_ld.size_y = 1.15
    moon_obj = bpy.data.objects.new("MoonlightSlateFill", moon_ld)
    scene.collection.objects.link(moon_obj)
    moon_obj.location = Vector((-1.95, -0.45, 1.35))
    moon_obj.rotation_euler = (Vector((0.0, 0.0, 0.12)) - moon_obj.location).to_track_quat("-Z", "Y").to_euler()
    moon_obj.visible_camera = False
    moon_obj.visible_glossy = False

    return {"lamp_light": lamp_light, "flame": flame_obj}


def main():
    args = parse_args()
    cam_path = (PROJECT_ROOT / args.camera).resolve()
    cam_data = ensure_cena07_camera_json(cam_path)

    scene = reset_scene()
    configure_cycles(scene, quality=args.quality, samples=args.samples, exposure=-0.12)
    scene.cycles.volume_bounces = 0
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.use_auto_tile = True
    scene.cycles.tile_size = 512

    handles = build_cena07_world(scene)
    apply_estilo_md_compositor(scene)

    cam_d = bpy.data.cameras.new("Cena07Cam")
    cam_d.sensor_width = 36.0
    cam_d.clip_start = 0.05
    cam_d.clip_end = 50.0
    cam_d.dof.use_dof = True
    cam_obj = bpy.data.objects.new("Cena07Cam", cam_d)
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
    print(f"[Cena 07 Perda Silenciosa] Renderizando {len(selected)} frame(s) ({args.quality}, {scene.cycles.samples} smp)...", flush=True)

    for fr in selected:
        fnum = fr["frame"]
        t_sec = fr["t"]
        scene.frame_set(fnum)
        # Tremulação viva e delicada da chama da lamparina de azeite
        flk = 0.90 + 0.12 * math.sin(t_sec * 8.5) + 0.06 * math.cos(t_sec * 15.3)
        handles["lamp_light"].data.energy = 24.0 * flk
        handles["flame"].scale = (0.55 * (0.95 + 0.08 * math.sin(t_sec * 11.0)), 0.55, 1.95 * flk)
        bpy.context.view_layer.update()

        cam_d.lens = float(fr["focal_mm"])
        cam_d.dof.aperture_fstop = float(fr.get("fstop", 2.4))
        pos = Vector(fr["pos_blender"])
        tgt = Vector(fr["target_blender"])
        cam_d.dof.focus_distance = max(0.3, (tgt - pos).length)
        aim_camera(cam_obj, pos, tgt)

        out_path = out_dir / f"frame_{fnum:06d}.png"
        scene.render.filepath = str(out_path)
        bpy.ops.render.render(write_still=True)
        print(f"  [OK] Frame {fnum:04d} ({fr['shot']}) -> {out_path.name}", flush=True)


if __name__ == "__main__":
    main()

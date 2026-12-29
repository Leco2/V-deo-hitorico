"""
Motor de Renderização de Cinema em Blender + Cycles lendo camera.json do Animatic Three.js.
Consulta o estilo.md antes de criar (sol rasante 21°, ~4076K, azul-ardósia #4B627A,
neblina volumétrica real, exposição Low/Mid-Key AgX, corte seco aos 18 s).

Suporta os 3 estágios do vídeo BARO:
  1) --quality still-low --frames 240         (1 foto parada em baixa para aprovar luz/escala/neblina)
  2) --quality video-low --start-frame 1 ...  (vídeo inteiro em baixa para aprovar ritmo)
  3) --quality final     --start-frame A --end-frame B (render distribuído na nuvem por partes!)

Uso:
  blender --factory-startup -b -P blender/render_scene_cycles.py -- \
    --camera scenes/cena_criatura_30s/camera.json \
    --out-dir output/cycles_test \
    --quality still-low \
    --frames 48,168,240,336,684
"""
import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bpy
from mathutils import Vector, Euler

from assets import (
    build_creature,
    build_hero_eye_rig,
    build_ocean,
    build_raft,
    build_water_curtains,
    eval_ocean_height,
)
from cycles_utils import aim_camera, apply_estilo_md_world, configure_cycles, reset_scene


def clamp01(x):
    return max(0.0, min(1.0, x))


def smoothstep(e0, e1, x):
    t = clamp01((x - e0) / (e1 - e0))
    return t * t * (3.0 - 2.0 * t)


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--camera", default="scenes/cena_criatura_30s/camera.json")
    p.add_argument("--out-dir", default="output/cycles_frames")
    p.add_argument("--quality", choices=["still-low", "video-low", "final", "final-1080p"], default="still-low")
    p.add_argument("--samples", type=int, default=None)
    p.add_argument("--frames", default=None, help="Lista de frames específicos 1-based separados por vírgula (ex: 48,240,684)")
    p.add_argument("--start-frame", type=int, default=None, help="Frame inicial 1-based inclusivo")
    p.add_argument("--end-frame", type=int, default=None, help="Frame final 1-based inclusivo")
    return p.parse_args(argv)


def render_ocean_frame(frame_data, quality, samples, out_file):
    scene = reset_scene()
    preset = configure_cycles(scene, quality=quality, samples=samples, exposure=-0.35)
    # Aplica iluminação exata de estilo.md (sol 21°, ~4076K, azul-ardósia + neblina volumétrica calibrada!)
    apply_estilo_md_world(scene, sun_elev_deg=21.0, sun_azim_deg=48.0, add_volumetric_fog=True)

    t = frame_data["t"]
    rise_m = frame_data["creature_rise_m"]
    rise_prog = rise_m / 13.0

    # 4 a 10 s: domo d'água sobe | 10 a 18 s: cortina d'água cai
    swell_rise = smoothstep(3.8, 7.6, t)
    swell_settle = 1.0 - 0.62 * smoothstep(9.6, 16.8, t)
    swell_amt = swell_rise * swell_settle

    curtain_in = smoothstep(8.8, 10.8, t)
    curtain_out = 1.0 - 0.45 * smoothstep(14.8, 18.0, t)
    curtain_amt = curtain_in * curtain_out

    # No sistema Blender Z-up (y_bl = -z_three):
    # Balsa em z_three = +14.5 -> y_bl = -14.5
    # Criatura em z_three = -19.0 -> y_bl = +19.0
    raft_y = -14.5
    creature_y = 19.0

    build_ocean(
        size=240.0,
        subdiv=preset["ocean_subdiv"],
        t=t,
        swell_amt=swell_amt,
        splash_amt=curtain_amt,
        creature_y_bl=creature_y,
        center_y=12.0,
    )

    # Balsa reagindo fisicamente às ondas
    rz = eval_ocean_height(0.0, raft_y, t=t, swell_amt=swell_amt, creature_y_bl=creature_y)
    rz_ahead = eval_ocean_height(0.0, raft_y + 1.4, t=t, swell_amt=swell_amt, creature_y_bl=creature_y)
    rz_side = eval_ocean_height(1.2, raft_y, t=t, swell_amt=swell_amt, creature_y_bl=creature_y)
    raft = build_raft(location=(0.0, raft_y, rz - 0.04), rot_z_deg=0.0)
    raft.rotation_euler = Euler(
        (math.atan2(rz_ahead - rz, 1.4) * 0.72, math.atan2(rz - rz_side, 1.2) * 0.65, 0.0),
        "XYZ",
    )

    # Criatura colossal (40 m de largura) erguendo EXATAMENTE 13,0 m entre 4 s e 10 s
    breath = math.sin((t - 10.0) * 1.1) * 0.16 if t > 10.0 else 0.0
    creature_z = -13.0 + rise_m + breath
    creature, _ = build_creature(
        wet=True,
        subdiv=preset["subdiv"],
        location=(0.0, creature_y, creature_z),
        rot_z_deg=-20.0,
    )
    creature.rotation_euler.y = math.sin(rise_prog * math.pi) * 0.032

    # Cortina d'água translúcida caindo (10-18 s)
    if curtain_amt > 0.02:
        build_water_curtains(t=t, curtain_amt=curtain_amt, rise_progress=rise_prog, creature_y_bl=creature_y)

    # Câmera lida DIRETAMENTE do camera.json exportado pelo Animatic Three.js!
    cam_data = bpy.data.cameras.new("SharedCamera")
    cam_obj = bpy.data.objects.new("SharedCamera", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    aim_camera(
        cam_obj,
        location=frame_data["pos_blender"],
        target=frame_data["target_blender"],
        focal_mm=frame_data["focal_mm"],
        sensor_width=36.0,
        roll_deg=frame_data.get("roll_deg", 0.0),
    )

    scene.render.filepath = str(out_file)
    bpy.ops.render.render(write_still=True)


def render_eye_frame(frame_data, quality, samples, out_file):
    scene = reset_scene()
    configure_cycles(scene, quality=quality, samples=samples, exposure=-0.35)
    # Mesma iluminação rasante de estilo.md (sol 21°, ~4076K) — SEM retângulos de estúdio refletindo no olho!
    apply_estilo_md_world(scene, sun_elev_deg=21.0, sun_azim_deg=52.0, add_volumetric_fog=False)

    # Preenchimento frio suave (#4B627A) invisível a reflexos especulares (não gera quadrado branco na córnea!)
    rim = bpy.data.lights.new("EyeRimCool", type="AREA")
    rim.energy = 650.0
    rim.color = (0.48, 0.65, 0.84)
    rim.size = 7.0
    rim_obj = bpy.data.objects.new("EyeRimCool", rim)
    scene.collection.objects.link(rim_obj)
    rim_obj.visible_glossy = False
    rim_obj.location = Vector((-9.0, -4.5, 4.5))
    rim_obj.rotation_euler = (Vector((0, 0, 0)) - rim_obj.location).to_track_quat("-Z", "Y").to_euler()

    # Key rasante quente (4076K) modelando dobras, rugas e poros (sem reflexo retangular artificial na córnea!)
    key = bpy.data.lights.new("EyeKeyRaking4076K", type="AREA")
    key.energy = 1650.0
    key.color = (1.0, 0.82, 0.64)
    key.size = 5.0
    key_obj = bpy.data.objects.new("EyeKeyRaking4076K", key)
    scene.collection.objects.link(key_obj)
    key_obj.visible_glossy = False
    key_obj.location = Vector((10.5, -6.2, 4.2))
    key_obj.rotation_euler = (Vector((0, 0, 0)) - key_obj.location).to_track_quat("-Z", "Y").to_euler()

    build_hero_eye_rig(
        wet=True,
        open_amount=frame_data["eye_open"],
        yaw_deg=frame_data["eye_yaw_deg"],
        pitch_deg=frame_data["eye_pitch_deg"],
        pupil_scale=frame_data["pupil_scale"],
        place_raft_reflection=True,
    )

    cam_data = bpy.data.cameras.new("SharedCameraEye")
    cam_obj = bpy.data.objects.new("SharedCameraEye", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    aim_camera(
        cam_obj,
        location=frame_data["pos_blender"],
        target=frame_data["target_blender"],
        focal_mm=frame_data["focal_mm"],
        sensor_width=36.0,
        roll_deg=frame_data.get("roll_deg", 0.0),
    )

    scene.render.filepath = str(out_file)
    bpy.ops.render.render(write_still=True)


def main():
    args = parse_args()
    cam_path = Path(args.camera).resolve()
    cam_json = json.loads(cam_path.read_text(encoding="utf-8"))
    frames_by_num = {f["frame"]: f for f in cam_json["frames"]}

    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.frames:
        target_frames = [int(x.strip()) for x in args.frames.split(",") if x.strip()]
    elif args.start_frame is not None and args.end_frame is not None:
        target_frames = list(range(args.start_frame, args.end_frame + 1))
    else:
        target_frames = [240]  # padrão seguro: apenas 1 foto parada (10 s)

    for fnum in target_frames:
        if fnum not in frames_by_num:
            raise ValueError(f"Frame {fnum} não existe em {cam_path}")
        fdata = frames_by_num[fnum]
        out_file = out_dir / f"frame_{fnum:06d}.png"
        print(f"[Cycles:{args.quality}] Renderizando frame {fnum} (t={fdata['t']:.2f}s, {fdata['shot']}) -> {out_file}", flush=True)
        if fdata["shot"] == "shot_04_eye_closeup":
            render_eye_frame(fdata, args.quality, args.samples, out_file)
        else:
            render_ocean_frame(fdata, args.quality, args.samples, out_file)
        print(f"[Cycles] OK frame {fnum}", flush=True)


if __name__ == "__main__":
    main()

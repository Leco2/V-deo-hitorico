"""
Cena 14 Oficial — BLOCO 04: O Veneno da Vitória e o Aláàfin Desconfiado (26 s = 624 frames @ 24 fps).
Parágrafos 1 e 2 (59 palavras ÷ 2,4 = 24,6 s -> 26 s exatos!):
- 100% Blender 3D Cycles (ZERO livro de Samuel Johnson, ZERO poeira dourada, ZERO cone de fogo!).
- Plano 1 (0–14 s • f1–336): Órbita cinematográfica 125° no Salão Real (*Ààfin*) cercado pelos muros
  sagrados pintados em branco *efun* e marrom de guerreiros: Ṣàngó sozinho DE COSTAS E NAS SOMBRAS
  diante do trono real de Iroko e do *Oṣé Ṣàngó*, iluminado por braseiro físico Mantaflow OpenVDB!
- Plano 2 (14–26 s • f337–624): Travelling baixo 3D pelo corredor escuro de pilares entalhados de Iroko
  e muros pintados de guerreiros, com 4 guardas *Ẹṣọ́* DE COSTAS E NAS SOMBRAS em silêncio tenso!
"""
import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bpy
from mathutils import Euler, Vector

from assets_bloco04 import (
    build_oyo_royal_throne_dais,
    build_painted_palace_wall_segment,
    make_charred_ember_coal_mat,
)
from assets_oyo import build_carved_opon_pillar
from cycles_utils import aim_camera, configure_cycles, find_node, reset_scene, set_input
from load_character_blend import load_alaafin_sango, load_soldado_eso
from mantaflow_fire_utils import (
    find_vdb_sequence,
    make_mantaflow_blackbody_material,
    spawn_vdb_fire_instance,
    update_vdb_fire_frame,
)
from polyhaven_oyo import (
    apply_estilo_md_compositor,
    make_oyo_palace_mural_wall_material,
    make_ph_pbr_material,
    make_scratched_metal_ph_material,
    make_weathered_wood_ph_material,
    polyhaven_ready,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--camera", default="scenes/cena14_veneno_vitoria/camera.json")
    p.add_argument("--out-dir", default="output/cena14_veneno")
    p.add_argument("--quality", choices=["still-low", "video-low", "final", "final-1080p"], default="final")
    p.add_argument("--samples", type=int, default=22)
    p.add_argument("--frames", default=None)
    p.add_argument("--start-frame", type=int, default=None)
    p.add_argument("--end-frame", type=int, default=None)
    return p.parse_args(argv)


def ensure_cena14_camera_json(cam_path: Path):
    if cam_path.exists():
        data = json.loads(cam_path.read_text(encoding="utf-8"))
        if data.get("version") == "v2_b04_subtle_arc_36deg":
            return data
    cam_path.parent.mkdir(parents=True, exist_ok=True)
    fps = 24
    total_frames = 624  # 26,0 s
    frames = []
    for f in range(1, total_frames + 1):
        t = (f - 1) / float(fps)
        if f <= 336:
            # PLANO 1 (0–14 s): Arco suave e majestoso de apenas 36° + dolly-in lento unidirecional (SEM girar em volta!)
            shot = "shot_01_arco_suave_trono_sango"
            u = (f - 1) / 335.0
            ease = u * u * (3.0 - 2.0 * u)
            ang = math.radians(-18.0 + 36.0 * ease)
            rad = 7.8 - 1.3 * ease
            px = math.sin(ang) * rad
            py = -1.2 - math.cos(ang) * rad
            pz = 2.05 - 0.25 * ease
            pos = [px, py, pz]
            tgt = [0.0, 2.8, 1.55]
            focal = 38.0
        else:
            # PLANO 2 (14–26 s): Travelling 3D lento unidirecional pelo corredor sombrio de pilares Iroko e guardas DE COSTAS!
            shot = "shot_02_corredor_pilares_desconfianca"
            u = (f - 337) / 287.0
            ease = u * u * (3.0 - 2.0 * u)
            pos = [32.0 - 0.5 + 1.0 * ease, -9.5 + 5.2 * ease, 1.65 + 0.12 * ease]
            tgt = [32.0, 8.5, 1.55]
            focal = 40.0

        frames.append({
            "frame": f, "t": round(t, 4), "shot": shot,
            "cut": f == 337,
            "pos_blender": [round(x, 4) for x in pos],
            "target_blender": [round(x, 4) for x in tgt],
            "focal_mm": focal,
        })
    data = {"scene": "cena14_veneno_vitoria", "version": "v2_b04_subtle_arc_36deg", "fps": fps, "total_frames": total_frames, "duration_s": 26.0, "frames": frames}
    cam_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return data


def build_cena14_world(scene):
    world = scene.world
    if hasattr(world, "use_nodes"):
        world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.015, 0.022, 0.036, 1.0)  # Noite / interior escuro azul-ardósia (#0F1B29)
    bg.inputs["Strength"].default_value = 0.22
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Piso de terra batida escura cobrindo Salão do Trono (X=0) e Corredor Real (X=32)
    bpy.ops.mesh.primitive_plane_add(size=120.0, location=(16.0, 4.0, 0.0))
    floor = bpy.context.active_object
    if polyhaven_ready():
        fmat = make_ph_pbr_material(
            "red_laterite_soil_stones", name="PalaceFloor14_2K",
            uv_scale=(24.0, 24.0, 1.0), tint_rgb=(0.55, 0.32, 0.20),
            tint_fac=0.58, rough_add=0.20, normal_strength=1.45, disp_scale=0.0,
        )
        bsdf_f = find_node(fmat.node_tree.nodes, "BSDF_PRINCIPLED")
        if bsdf_f:
            set_input(bsdf_f, "Specular IOR Level", 0.08)
        floor.data.materials.append(fmat)

    mural_mat = make_oyo_palace_mural_wall_material("Palace14WarriorMural2K", uv_scale=(1.0, 1.0, 1.0), darken=0.84)
    iron_mat = make_scratched_metal_ph_material("Palace14BrazierIron2K", brass=False) if polyhaven_ready() else bpy.data.materials.new("IFB")
    wood_mat = make_weathered_wood_ph_material("Palace14CorridorWood2K") if polyhaven_ready() else bpy.data.materials.new("WFB")
    coal_mat = make_charred_ember_coal_mat("Palace14Coals")
    vdb_files = find_vdb_sequence()
    vdb_mat = make_mantaflow_blackbody_material("Palace14MantaflowFire", smoke_density=2.6, blackbody_intensity=12.5, temperature_k=1950.0)

    vdb_handles = []
    fire_lights = []

    def _add_brazier(name, bx, by, off):
        bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.14, depth=0.92, location=(bx, by, 0.46))
        bpy.context.active_object.data.materials.append(iron_mat)
        bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=0.20, radius2=0.44, depth=0.28, location=(bx, by, 1.00))
        bpy.context.active_object.data.materials.append(iron_mat)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.35, location=(bx, by, 1.06))
        co = bpy.context.active_object
        co.scale = (1.0, 1.0, 0.25)
        co.data.materials.append(coal_mat)
        vh = spawn_vdb_fire_instance(scene, f"{name}_VDB", (bx, by, 1.02), vdb_files, vdb_mat, scale=0.46, rot_z_deg=off * 11.0, frame_offset=off)
        vdb_handles.append(vh)
        ld = bpy.data.lights.new(f"{name}_Light", type="POINT")
        ld.energy = 260.0
        ld.color = (1.0, 0.42, 0.10)
        ld.shadow_soft_size = 0.26
        lo = bpy.data.objects.new(f"{name}_Light", ld)
        scene.collection.objects.link(lo)
        lo.location = Vector((bx, by, 1.62))
        fire_lights.append(lo)

    # === PALCO 1 (X = 0): SALÃO DO TRONO DE Ọ̀YỌ́ ===
    build_painted_palace_wall_segment(scene, "ThroneBackWall", (0.0, 6.4, 0.0), length=16.0, height=4.8, rot_z_deg=0.0, mat=mural_mat, seed=1401)
    build_painted_palace_wall_segment(scene, "ThroneLeftWall", (-7.6, 1.0, 0.0), length=13.0, height=4.8, rot_z_deg=90.0, mat=mural_mat, seed=1402)
    build_painted_palace_wall_segment(scene, "ThroneRightWall", (7.6, 1.0, 0.0), length=13.0, height=4.8, rot_z_deg=-90.0, mat=mural_mat, seed=1403)
    build_oyo_royal_throne_dais(scene, location=(0.0, 3.4, 0.0))

    # Ṣàngó sozinho DE COSTAS E NAS SOMBRAS (olhando para o trono e o muro de guerreiros!)
    load_alaafin_sango(location=(0.0, -0.35, 0.0), rot_z_deg=180.0, tag="SangoSolitaryBack")
    _add_brazier("ThroneBrazierL", -2.8, 2.8, 8)
    _add_brazier("ThroneBrazierR",  2.8, 2.8, 26)

    # Fresta azul-fria lunar sutil vindo de cima (estilo.md contraste bipolar quente x azul-ardósia!)
    moon_ld = bpy.data.lights.new("PalaceMoonSlit", type="AREA")
    moon_ld.energy = 85.0
    moon_ld.color = (0.42, 0.60, 0.88)
    moon_ld.size = 2.4
    moon_o = bpy.data.objects.new("PalaceMoonSlit", moon_ld)
    scene.collection.objects.link(moon_o)
    moon_o.location = Vector((-1.5, -3.5, 5.2))
    moon_o.rotation_euler = (Vector((0.0, 2.5, 1.2)) - moon_o.location).to_track_quat("-Z", "Y").to_euler()

    # === PALCO 2 (X = 32): CORREDOR DE PILARES ENTALHADOS DE IROKO + GUARDAS DE COSTAS ===
    cx2 = 32.0
    build_painted_palace_wall_segment(scene, "CorridorWallL", (cx2 - 4.4, 2.0, 0.0), length=24.0, height=4.6, rot_z_deg=90.0, mat=mural_mat, seed=1410)
    build_painted_palace_wall_segment(scene, "CorridorWallR", (cx2 + 4.4, 2.0, 0.0), length=24.0, height=4.6, rot_z_deg=-90.0, mat=mural_mat, seed=1411)
    build_painted_palace_wall_segment(scene, "CorridorWallEnd", (cx2, 13.5, 0.0), length=10.5, height=4.8, rot_z_deg=0.0, mat=mural_mat, seed=1412)
    for yi in range(-4, 12, 4):
        for sx in (-2.6, 2.6):
            build_carved_opon_pillar(name=f"CorrPillar_{sx:+.1f}_{yi}", height=4.2, mat=wood_mat, loc=(cx2 + sx, float(yi), 0.0))
    # 4 guardas Ẹṣọ́ TODOS DE COSTAS E NAS SOMBRAS flanqueando o corredor real
    for gi, (gx, gy, rz) in enumerate(((cx2 - 1.6, -2.0, 170.0), (cx2 + 1.6, -0.5, -170.0), (cx2 - 1.8, 5.2, 175.0), (cx2 + 1.8, 6.2, -175.0))):
        load_soldado_eso(location=(gx, gy, 0.0), rot_z_deg=rz, tag=f"CorridorGuard_{gi}", hide_fur_for_distant=True, variant=gi % 2)
    _add_brazier("CorridorBrazierFar", cx2, 10.2, 16)

    return {"vdb_handles": vdb_handles, "fire_lights": fire_lights}


def main():
    args = parse_args()
    cam_path = (PROJECT_ROOT / args.camera).resolve()
    cam_data = ensure_cena14_camera_json(cam_path)

    scene = reset_scene()
    configure_cycles(scene, quality=args.quality, samples=args.samples, exposure=-0.12)
    scene.cycles.volume_bounces = 0
    scene.cycles.volume_step_rate = 2.6
    scene.cycles.volume_max_steps = 32
    scene.cycles.max_bounces = 5
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.use_auto_tile = True
    scene.cycles.tile_size = 512

    h = build_cena14_world(scene)
    apply_estilo_md_compositor(scene, vignette_strength=0.19)

    cam_d = bpy.data.cameras.new("Cena14Cam")
    cam_d.sensor_width = 36.0
    cam_d.clip_start = 0.1
    cam_d.clip_end = 250.0
    cam_obj = bpy.data.objects.new("Cena14Cam", cam_d)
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
    print(f"[Cena 14 O Veneno da Vitória] Renderizando {len(selected)} frame(s) ({args.quality}, {scene.cycles.samples} smp)...", flush=True)

    for fr in selected:
        fnum = fr["frame"]
        t_sec = fr["t"]
        scene.frame_set(fnum)
        is_p1 = (fnum <= 336)
        for vi, vh in enumerate(h["vdb_handles"]):
            active = (vi < 2) if is_p1 else (vi >= 2)
            vh["obj"].hide_render = not active
            if active:
                update_vdb_fire_frame(vh, fnum)
        flicker = 0.88 + 0.15 * math.sin(t_sec * 12.0) + 0.06 * math.cos(t_sec * 19.0)
        for fl in h["fire_lights"]:
            fl.data.energy = 265.0 * flicker
        bpy.context.view_layer.update()
        cam_d.lens = float(fr["focal_mm"])
        aim_camera(cam_obj, location=Vector(fr["pos_blender"]), target=Vector(fr["target_blender"]), focal_mm=float(fr["focal_mm"]))
        scene.render.filepath = str(out_dir / f"frame_{fnum:06d}.png")
        bpy.ops.render.render(write_still=True)
        print(f"  [OK] Frame {fnum:04d} ({fr['shot']})", flush=True)


if __name__ == "__main__":
    main()

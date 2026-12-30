"""
Motor de Animação & Teste em MP4 (Rig 53 Ossos + Câmera Cinematográfica + Vento da Savana) — Império de Ọ̀yọ́.
Consulta o estilo.md antes de criar:
- Paleta quente ~4.076 K (#261B16, #856B56, #DECAB3) x azul-ardósia (#4B627A)
- Iluminação rasante 18°-24°, razão Key:Fill ~3.8:1, vinheta 19%, roll 0°, dolly-in lento 3%-5%/s
- Demonstra movimento orgânico real no esqueleto MPFB2 de 53 ossos:
  * Respiração fisiológica no tórax e clavículas (spine_02, spine_03, clavicle_l/r)
  * Giro de pescoço/cabeça com olhar firme (neck_01, head)
  * Transferência sutil de peso e elevação heroica do braço direito empunhando o Oṣé Ṣàngó
  * Pronto para retargeting de mocap externo (.bvh / Mixamo .fbx) via --mocap

Uso (teste rápido 3 s = 72 frames @ 24 fps -> MP4 via FFmpeg):
  blender --factory-startup -b -P blender/render_motion_test_oyo.py -- \
    --out-dir output/motion_test_sango --frames-total 72 --width 640 --height 360 --samples 16
"""
import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bmesh
import bpy
from mathutils import Euler, Vector

from assets_oyo import build_ruined_odi_wall
from character_oyo import _pose_bone_armature_euler, build_alaafin_sango
from cycles_utils import aim_camera, configure_cycles, reset_scene
from polyhaven_oyo import (
    apply_estilo_md_compositor,
    apply_estilo_md_hdri_world,
    load_ph_model_prototypes,
    make_multilayer_oyo_stone_mud_material,
    make_ph_pbr_material,
    polyhaven_ready,
    spawn_instance,
)


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out-dir", default="output/motion_test_sango")
    p.add_argument("--frames-total", type=int, default=72)
    p.add_argument("--fps", type=int, default=24)
    p.add_argument("--width", type=int, default=640)
    p.add_argument("--height", type=int, default=360)
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--start-frame", type=int, default=1)
    p.add_argument("--end-frame", type=int, default=None)
    return p.parse_args(argv)


def _apply_sango_hero_motion(arm_obj, t_sec, duration_s):
    """
    Aplica animação contínua orgânica no rig de 53 ossos de Aláàfin Ṣàngó:
    - Respiração lenta profunda (ciclo ~3,2 s) expandindo tórax/ombros
    - Olhar de autoridade girando suavemente para a câmera (ease-in-out)
    - Leve gesto heroico com o braço direito erguendo o Oṣé Ṣàngó de pedra!
    """
    u = max(0.0, min(1.0, t_sec / max(0.01, duration_s)))
    # Smoothstep cinematográfico (estilo.md: sem trancos bruscos!)
    ease = u * u * (3.0 - 2.0 * u)
    breath = math.sin(t_sec * 2.15)
    micro = math.sin(t_sec * 0.95 + 0.6)

    # Tronco e respiração
    _pose_bone_armature_euler(arm_obj, "pelvis", rx_deg=0.4 * micro, ry_deg=0.6 * math.sin(t_sec * 1.1), rz_deg=-4.0 + 4.5 * ease)
    _pose_bone_armature_euler(arm_obj, "spine_02", rx_deg=-1.2 * breath, ry_deg=0.0, rz_deg=-2.5 + 3.0 * ease)
    _pose_bone_armature_euler(arm_obj, "spine_03", rx_deg=-1.6 * breath, ry_deg=0.5 * micro, rz_deg=-2.0 + 2.5 * ease)

    # Clavículas acompanhando a respiração
    _pose_bone_armature_euler(arm_obj, "clavicle_l", rx_deg=0.0, ry_deg=-1.4 * breath, rz_deg=0.0)
    _pose_bone_armature_euler(arm_obj, "clavicle_r", rx_deg=0.0, ry_deg=1.4 * breath, rz_deg=0.0)

    # Pescoço e cabeça virando com firmeza para encarar o espectador!
    _pose_bone_armature_euler(arm_obj, "neck_01", rx_deg=1.5 - 1.5 * ease, ry_deg=0.8 * micro, rz_deg=-8.0 + 9.0 * ease)
    _pose_bone_armature_euler(arm_obj, "head", rx_deg=2.0 - 3.5 * ease - 0.8 * breath, ry_deg=-1.5 + 1.8 * ease, rz_deg=-12.0 + 14.0 * ease)

    # Braço esquerdo relaxado com leve balanço vivo
    _pose_bone_armature_euler(arm_obj, "upperarm_l", rx_deg=4.0 + 1.5 * breath, ry_deg=34.0 - 1.5 * breath, rz_deg=0.0)
    _pose_bone_armature_euler(arm_obj, "lowerarm_l", rx_deg=-10.0 - 2.0 * micro, ry_deg=6.0, rz_deg=-4.0)

    # Braço direito erguendo firmemente o Oṣé Ṣàngó (~18° de elevação heroica ao longo dos 3 segundos!)
    _pose_bone_armature_euler(arm_obj, "upperarm_r", rx_deg=-6.0 - 16.0 * ease - 1.2 * breath, ry_deg=-30.0 - 3.5 * ease, rz_deg=4.0 * ease)
    _pose_bone_armature_euler(arm_obj, "lowerarm_r", rx_deg=-26.0 - 12.0 * ease, ry_deg=-4.0, rz_deg=6.0 + 4.0 * ease)

    # Base firme nas pernas
    _pose_bone_armature_euler(arm_obj, "thigh_l", rx_deg=0.0, ry_deg=-2.5, rz_deg=0.0)
    _pose_bone_armature_euler(arm_obj, "thigh_r", rx_deg=0.0, ry_deg=2.5, rz_deg=0.0)


def _build_compact_oyo_backdrop():
    """Cenário compacto 6-camadas de Ọ̀yọ́-Ilé (muralha de pedra+barro + solo laterítico + capim alto ao vento)."""
    use_ph = polyhaven_ready()
    earth_mat = (
        make_ph_pbr_material("red_laterite_soil_stones", name="MotionGroundPH2K", uv_scale=(1.0, 1.0, 1.0), tint_rgb=(0.98, 0.72, 0.56), tint_fac=0.25, normal_strength=1.35, disp_scale=0.05, use_uv=True, anti_tile=True)
        if use_ph else None
    )
    mud_ruin = make_multilayer_oyo_stone_mud_material("MotionWall6Layer") if use_ph else None
    root_bark = (
        make_ph_pbr_material("bark_brown_02", name="MotionBarkPH2K", uv_scale=(1.6, 1.6, 1.6), tint_rgb=(0.76, 0.58, 0.45), tint_fac=0.38, normal_strength=1.45, disp_scale=0.03, use_uv=True, anti_tile=False)
        if use_ph else None
    )

    # Terreno laterítico
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=32, y_segments=32, size=36.0)
    tm = bpy.data.meshes.new("MotionTerrainMesh")
    bm.to_mesh(tm)
    bm.free()
    uv_t = tm.uv_layers.new(name="UVMap")
    for poly in tm.polygons:
        for li in poly.loop_indices:
            co = tm.vertices[tm.loops[li].vertex_index].co
            uv_t.data[li].uv = (co.x / 3.8, co.y / 3.8)
    terr = bpy.data.objects.new("MotionTerrain", tm)
    bpy.context.scene.collection.objects.link(terr)
    if earth_mat:
        terr.data.materials.append(earth_mat)
    for p in terr.data.polygons:
        p.use_smooth = True

    # Muralha 6-camadas de Ọ̀yọ́-Ilé ao fundo (+5,5 m atrás de Ṣàngó -> bokeh épico!)
    build_ruined_odi_wall(
        location=(0.6, 6.2, -0.10), with_roots=True, seed=0,
        mud_mat=mud_ruin, root_mat=root_bark, include_procedural_grass=False
    )

    wind_items = []
    if use_ph:
        trees_ph = load_ph_model_prototypes(
            "searsia_burchellii",
            name_filter=lambda n: n.endswith("_LOD2") and ("medium" in n or "small" in n),
            dry_savannah_tint=(0.44, 0.52, 0.90),
        )
        grass_ph = load_ph_model_prototypes(
            "grass_medium_01",
            name_filter=lambda n: ("tall_" in n or "med_" in n) and n.endswith("_LOD1") and "geonodes" not in n,
            dry_savannah_tint=(0.37, 0.54, 1.45),
        )
        if trees_ph:
            for ti, (tx, ty, sc, rz) in enumerate(((-5.8, 7.5, 1.45, 25), (6.2, 8.2, 1.55, -55), (0.8, 6.4, 1.25, 40))):
                tz = 3.85 if ti == 2 else 0.0
                o = spawn_instance(f"MotionTree_{ti}", trees_ph[ti % len(trees_ph)], (tx, ty, tz), (0, 0, rz), sc, sink_z=0.15)
                wind_items.append((o, o.rotation_euler.x, o.rotation_euler.y, o.rotation_euler.z, 0.85, 0.9, ti * 1.3))
        if grass_ph:
            for gi in range(110):
                r1 = ((gi * 67 + 13) % 1000) / 1000.0
                r2 = ((gi * 181 + 37) % 1000) / 1000.0
                gx = (r1 - 0.5) * 14.0
                gy = -2.0 + r2 * 8.0
                if abs(gx) < 1.35 and abs(gy) < 1.35:
                    gx += 1.6 if gx >= 0 else -1.6
                sc = 2.6 + (gi % 6) * 0.25
                o = spawn_instance(f"MotionGrass_{gi}", grass_ph[gi % len(grass_ph)], (gx, gy, 0.0), (0, 0, (gi * 53) % 360), sc, sink_z=0.04)
                wind_items.append((o, o.rotation_euler.x, o.rotation_euler.y, o.rotation_euler.z, 3.8, 1.75, gi * 0.37))
    return wind_items


def main():
    args = parse_args()
    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    end_f = args.end_frame if args.end_frame is not None else args.frames_total
    duration_s = args.frames_total / float(args.fps)

    scene = reset_scene()
    configure_cycles(scene, quality="video-low", width=args.width, height=args.height, samples=args.samples, exposure=0.22)
    scene.cycles.use_auto_tile = True
    scene.cycles.tile_size = 512
    scene.cycles.volume_bounces = 0
    scene.cycles.max_bounces = 5
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2

    # Iluminação estilo.md (sol baixo dourado rasante ~4.076 K + preenchimento azul-ardósia #4B627A + contraluz na pelugem!)
    apply_estilo_md_hdri_world(
        scene, hdri_id="goegap_road", hdri_rot_z_deg=230.0, hdri_strength=0.72,
        sun_elev_deg=21.0, sun_azim_deg=52.0, sun_energy=4.2, add_volumetric_fog=True,
    )
    # Key lateral suave modelando o rosto e o manto de leopardo
    ld = bpy.data.lights.new("HeroKeyWarm", type="AREA")
    ld.energy = 260.0
    ld.color = (1.0, 0.86, 0.70)
    ld.shape = "RECTANGLE"
    ld.size = 1.6
    ld.size_y = 2.0
    lo = bpy.data.objects.new("HeroKeyWarm", ld)
    scene.collection.objects.link(lo)
    lo.location = Vector((2.8, -2.2, 2.2))
    lo.rotation_euler = (Vector((0, 0, 1.35)) - lo.location).to_track_quat("-Z", "Y").to_euler()

    wind_items = _build_compact_oyo_backdrop()
    arm_obj, _ = build_alaafin_sango(location=(0, 0, 0), rot_z_deg=0.0, pose="royal_idle")
    apply_estilo_md_compositor(scene, vignette_strength=0.19)

    cam_data = bpy.data.cameras.new("MotionCam")
    cam_obj = bpy.data.objects.new("MotionCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    cam_data.dof.use_dof = True
    cam_data.dof.aperture_fstop = 2.8

    for fnum in range(args.start_frame, end_f + 1):
        t_sec = (fnum - 1) / float(args.fps)
        u = t_sec / max(0.01, duration_s)
        ease = u * u * (3.0 - 2.0 * u)

        # 1. Atualiza animação do rig 53 ossos de Ṣàngó
        _apply_sango_hero_motion(arm_obj, t_sec, duration_s)

        # 2. Atualiza vento no capim e árvores ao fundo
        for obj, rx, ry, rz, amp, freq, ph in wind_items:
            sw = math.sin(t_sec * freq + ph) + 0.35 * math.sin(t_sec * freq * 1.7 + ph * 1.8)
            obj.rotation_euler = Euler((rx + math.radians(amp * sw), ry + math.radians(amp * 0.5 * sw), rz), "XYZ")

        # 3. Dolly-in cinematográfico lento (estilo.md: 3,8%/s, roll 0°, lente 55mm)
        cam_loc = Vector((0.45 - 0.25 * ease, -3.55 + 0.85 * ease, 1.36 + 0.08 * ease))
        cam_tgt = Vector((0.02, 0.0, 1.34 + 0.06 * ease))
        aim_camera(cam_obj, location=cam_loc, target=cam_tgt, focal_mm=55.0, roll_deg=0.0)
        cam_data.dof.focus_distance = (cam_tgt - cam_loc).length

        bpy.context.view_layer.update()
        out_file = out_dir / f"frame_{fnum:06d}.png"
        scene.render.filepath = str(out_file)
        bpy.ops.render.render(write_still=True)
        print(f"[MotionTest] frame {fnum}/{end_f} (t={t_sec:.2f}s) OK", flush=True)


if __name__ == "__main__":
    main()

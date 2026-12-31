"""
Cena 18 Oficial (CLÍMAX DO BLOCO 04!) — A Prova de Fogo de Gbonka e a Rejeição Silenciosa (38 s = 912 frames @ 24 fps).
Parágrafos 7 e 8 (89 palavras ÷ 2,4 = 37,1 s -> 38 s exatos!):
- 100% Blender 3D Cycles + FOGO FÍSICO REAL MANTAFLOW OPENVDB BLACKBODY!
- Plano 1 (0–22 s • f1–528 — CLÍMAX): Mercado Noturno de Ọ̀yọ́ (*Ọjà Ọba*) cercado por muros sagrados pintados
  em branco *efun* e marrom e multidão em silhueta escura — grande pira de 16 toras com 3 volumes físicos
  Mantaflow OpenVDB Blackbody rugindo no centro, enquanto a silhueta sombria de GBONKA caminha firme e
  SAI VIVO DE DENTRO DAS CHAMAS (travelling circular baixo de 44°)!
- Plano 2 (22–38 s • f529–912 — ENCERRAMENTO): Corte seco para o alto da muralha pintada de Ọ̀yọ́ ao entardecer
  azul-ardósia/âmbar — grua lenta recuando atrás de ṢÀNGÓ DE COSTAS E LONGE olhando a capital silenciosa
  enquanto as silhuetas dos súditos se afastam nas sombras abaixo!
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
    build_oyo_market_arena,
    build_painted_palace_wall_segment,
    build_trial_by_fire_pyre,
    make_charred_ember_coal_mat,
)
from cycles_utils import aim_camera, configure_cycles, find_node, reset_scene, set_input
from load_character_blend import load_alaafin_sango, load_soldado_eso
from mantaflow_fire_utils import (
    find_vdb_sequence,
    make_mantaflow_blackbody_material,
    update_vdb_fire_frame,
)
from polyhaven_oyo import (
    PH_ROOT,
    _load_image,
    apply_estilo_md_compositor,
    make_oyo_palace_mural_wall_material,
    make_ph_pbr_material,
    polyhaven_ready,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--camera", default="scenes/cena18_prova_fogo/camera.json")
    p.add_argument("--out-dir", default="output/cena18_prova_fogo")
    p.add_argument("--quality", choices=["still-low", "video-low", "final", "final-1080p"], default="final")
    p.add_argument("--samples", type=int, default=22)
    p.add_argument("--frames", default=None)
    p.add_argument("--start-frame", type=int, default=None)
    p.add_argument("--end-frame", type=int, default=None)
    return p.parse_args(argv)


def ensure_cena18_camera_json(cam_path: Path):
    if cam_path.exists():
        data = json.loads(cam_path.read_text(encoding="utf-8"))
        if data.get("version") == "v2_b04_rampart_overlook":
            return data
    cam_path.parent.mkdir(parents=True, exist_ok=True)
    fps = 24
    total_frames = 912  # 38,0 s
    frames = []
    for f in range(1, total_frames + 1):
        t = (f - 1) / float(fps)
        if f <= 528:
            # PLANO 1 (0–22 s): Travelling circular baixo de 44° diante da pira Mantaflow com Gbonka saindo vivo do fogo!
            shot = "shot_01_gbonka_prova_de_fogo_mantaflow"
            u = (f - 1) / 527.0
            ease = u * u * (3.0 - 2.0 * u)
            ang = math.radians(-22.0 + 44.0 * ease)
            rad = 11.8 - 1.8 * ease
            px = math.sin(ang) * rad
            py = 4.2 - math.cos(ang) * rad
            pz = 1.48 + 0.45 * ease
            pos = [px, py, pz]
            tgt = [0.0, 4.5, 1.55]
            focal = 36.0
        else:
            # PLANO 2 (22–38 s): Grua alta atrás de Ṣàngó DE COSTAS na muralha olhando os súditos se afastando abaixo!
            shot = "shot_02_sango_muralha_rejeicao_silenciosa"
            u = (f - 529) / 383.0
            ease = u * u * (3.0 - 2.0 * u)
            pos = [64.0 - 0.8 + 1.6 * ease, -4.8 - 2.4 * ease, 7.2 + 1.1 * ease]
            tgt = [64.0, 16.5, 2.2 - 0.4 * ease]
            focal = 36.0

        frames.append({
            "frame": f, "t": round(t, 4), "shot": shot,
            "cut": f == 529,
            "pos_blender": [round(x, 4) for x in pos],
            "target_blender": [round(x, 4) for x in tgt],
            "focal_mm": focal,
        })
    data = {"scene": "cena18_prova_fogo", "version": "v2_b04_rampart_overlook", "fps": fps, "total_frames": total_frames, "duration_s": 38.0, "frames": frames}
    cam_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return data


def build_cena18_world(scene):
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
    sky_mix.inputs[7].default_value = (0.015, 0.028, 0.052, 1.0)  # Noite azul-ardósia (#0F1B29) na Prova de Fogo!
    if sky_src is not None:
        nt.links.new(sky_src, sky_mix.inputs[6])
    else:
        sky_mix.inputs[6].default_value = (0.28, 0.24, 0.22, 1.0)
    nt.links.new(sky_mix.outputs[2], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.35
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Sol crepuscular frio/âmbar para Plano 2 (entardecer silencioso sobre a capital!)
    dusk_ld = bpy.data.lights.new("CapitalDuskSun", type="SUN")
    dusk_ld.energy = 4.6
    dusk_ld.color = (1.0, 0.68, 0.38)
    dusk_ld.angle = math.radians(2.0)
    dusk_o = bpy.data.objects.new("CapitalDuskSun", dusk_ld)
    scene.collection.objects.link(dusk_o)
    dusk_o.rotation_euler = Euler((math.radians(78.0), 0.0, math.radians(170.0)), "XYZ")

    bpy.ops.mesh.primitive_grid_add(x_subdivisions=90, y_subdivisions=90, size=180.0, location=(32.0, 8.0, 0.0))
    ground = bpy.context.active_object
    if polyhaven_ready():
        gmat = make_ph_pbr_material(
            "red_laterite_soil_stones", name="TrialFireSoil2K",
            uv_scale=(30.0, 30.0, 1.0), tint_rgb=(0.70, 0.40, 0.24),
            tint_fac=0.50, rough_add=0.22, normal_strength=1.50, disp_scale=0.0,
        )
        bsdf_g = find_node(gmat.node_tree.nodes, "BSDF_PRINCIPLED")
        if bsdf_g:
            set_input(bsdf_g, "Specular IOR Level", 0.08)
        ground.data.materials.append(gmat)

    char_wood_mat = (
        make_ph_pbr_material("bark_brown_02", name="PyreCharredLogs2K", uv_scale=(3.0, 3.0, 3.0), tint_rgb=(0.055, 0.042, 0.036), tint_fac=0.88, rough_add=0.22, normal_strength=1.5, disp_scale=0.0)
        if polyhaven_ready() else bpy.data.materials.new("CharFB")
    )
    coal_mat = make_charred_ember_coal_mat("Pyre18EmberCoals")
    vdb_files = find_vdb_sequence()
    vdb_mat = make_mantaflow_blackbody_material("Pyre18MantaflowBlackbody", smoke_density=3.2, blackbody_intensity=14.5, temperature_k=2000.0)

    # === PALCO 1 (X = 0): MERCADO NOTURNO + PIRA MANTAFLOW OPENVDB + GBONKA SAINDO VIVO DAS CHAMAS! ===
    build_oyo_market_arena(scene, center=(0.0, 0.0, 0.0), with_crowd=True, seed=1801)
    _, pyre_light, pyre_vdbs = build_trial_by_fire_pyre(
        scene, "GbonkaTrialPyre", (0.0, 4.8, 0.0),
        vdb_files, vdb_mat, char_wood_mat, coal_mat, scale=1.30, seed=1811,
    )
    # Gbonka em silhueta escura firme caminhando em direção ao primeiro plano (saindo ileso por entre as chamas!)
    gbonka_fire, _ = load_soldado_eso(location=(0.0, 4.6, 0.0), rot_z_deg=180.0, tag="GbonkaUnscathedFire", hide_fur_for_distant=True, variant=0)

    # === PALCO 2 (X = 64): ALTO DA MURALHA PINTADA DE Ọ̀YỌ́ — ṢÀNGÓ SOZINHO DE COSTAS VENDO A REJEIÇÃO SILENCIOSA! ===
    cx2 = 64.0
    mural_mat = make_oyo_palace_mural_wall_material("Cena18RampartMural2K", uv_scale=(1.0, 1.0, 1.0), darken=0.82)
    # Plataforma/muralha alta (z = 4.2 m) onde Ṣàngó fica sozinho DE COSTAS observando a praça abaixo!
    build_painted_palace_wall_segment(scene, "SangoRampartWall", (cx2, 0.0, 0.0), length=24.0, height=4.4, thickness=4.8, rot_z_deg=0.0, mat=mural_mat, seed=1850)
    # Parapeito baixo na borda frontal (+Y = 2.1)
    build_painted_palace_wall_segment(scene, "SangoRampartParapet", (cx2, 2.1, 4.4), length=24.0, height=0.85, thickness=0.55, rot_z_deg=0.0, mat=mural_mat, seed=1851)
    # Praça/cidade ao fundo (y = 18..36) com muros pintados e súditos se afastando nas sombras!
    build_oyo_market_arena(scene, center=(cx2, 16.0, 0.0), with_crowd=False, seed=1860)

    # Ṣàngó sozinho DE COSTAS E LONGE no topo da muralha (z = 4.4 m)
    load_alaafin_sango(location=(cx2, 0.6, 4.4), rot_z_deg=180.0, tag="SangoRampartAlone")

    # 8 súditos/soldados lá embaixo na praça caminhando DE COSTAS se afastando em silêncio!
    departing = []
    for di, (dx, dy) in enumerate((
        (-7.0, 12.0), (-3.5, 14.5), (-1.2, 11.0), (2.4, 13.5),
        (5.8, 12.5), (-5.2, 18.0), (1.0, 19.5), (6.5, 17.5),
    )):
        da, _ = load_soldado_eso(location=(cx2 + dx, dy, 0.0), rot_z_deg=180.0, tag=f"DepartingCitizen_{di}", hide_fur_for_distant=True, variant=di % 2)
        departing.append((da, dy))

    return {
        "sky_mix": sky_mix, "bg": bg, "dusk_sun": dusk_o,
        "pyre_light": pyre_light, "pyre_vdbs": pyre_vdbs,
        "gbonka_fire": gbonka_fire, "departing": departing,
    }


def main():
    args = parse_args()
    cam_path = (PROJECT_ROOT / args.camera).resolve()
    cam_data = ensure_cena18_camera_json(cam_path)

    scene = reset_scene()
    configure_cycles(scene, quality=args.quality, samples=args.samples, exposure=-0.14)
    scene.cycles.volume_bounces = 0
    scene.cycles.volume_step_rate = 2.6
    scene.cycles.volume_max_steps = 32
    scene.cycles.max_bounces = 5
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.use_auto_tile = True
    scene.cycles.tile_size = 512

    h = build_cena18_world(scene)
    apply_estilo_md_compositor(scene, vignette_strength=0.19)

    cam_d = bpy.data.cameras.new("Cena18Cam")
    cam_d.sensor_width = 36.0
    cam_d.clip_start = 0.1
    cam_d.clip_end = 300.0
    cam_obj = bpy.data.objects.new("Cena18Cam", cam_d)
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
    print(f"[Cena 18 Prova de Fogo & Rejeição Silenciosa] Renderizando {len(selected)} frame(s) ({args.quality}, {scene.cycles.samples} smp)...", flush=True)

    for fr in selected:
        fnum = fr["frame"]
        t_sec = fr["t"]
        scene.frame_set(fnum)
        flicker = 0.85 + 0.18 * math.sin(t_sec * 12.5) + 0.08 * math.cos(t_sec * 19.5)

        if fnum <= 528:
            # PLANO 1: Gbonka sai andando firme do centro da pira em chamas Mantaflow OpenVDB!
            u_g = (fnum - 1) / 527.0
            h["gbonka_fire"].location.y = 4.6 - 2.9 * u_g
            h["gbonka_fire"].location.z = 0.028 * abs(math.sin(t_sec * 4.2))
            for vh in h["pyre_vdbs"]:
                vh["obj"].hide_render = False
                update_vdb_fire_frame(vh, fnum)
            h["pyre_light"].data.energy = 1280.0 * flicker
            h["sky_mix"].inputs["Factor"].default_value = 0.92
            h["bg"].inputs["Strength"].default_value = 0.24
            h["dusk_sun"].data.energy = 0.0
        else:
            t_d = (fnum - 529) / 24.0
            for vh in h["pyre_vdbs"]:
                vh["obj"].hide_render = True
            h["pyre_light"].data.energy = 0.0
            h["sky_mix"].inputs["Factor"].default_value = 0.28
            h["bg"].inputs["Strength"].default_value = 0.44
            h["dusk_sun"].data.energy = 4.6
            for da, y0 in h["departing"]:
                da.location.y = y0 + t_d * 0.55
                da.location.z = 0.024 * abs(math.sin(t_d * 3.8 + y0))

        bpy.context.view_layer.update()
        cam_d.lens = float(fr["focal_mm"])
        aim_camera(cam_obj, location=Vector(fr["pos_blender"]), target=Vector(fr["target_blender"]), focal_mm=float(fr["focal_mm"]))
        scene.render.filepath = str(out_dir / f"frame_{fnum:06d}.png")
        bpy.ops.render.render(write_still=True)
        print(f"  [OK] Frame {fnum:04d} ({fr['shot']})", flush=True)


if __name__ == "__main__":
    main()

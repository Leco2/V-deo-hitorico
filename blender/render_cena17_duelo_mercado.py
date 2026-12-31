"""
Cena 17 Oficial — BLOCO 04: O Prisioneiro e o Segundo Duelo no Mercado de Ọ̀yọ́ (18 s = 432 frames @ 24 fps).
Parágrafo 6 (41 palavras ÷ 2,4 = 17,1 s -> 18 s exatos!):
- 100% Blender 3D Cycles (ZERO livro, ZERO poeira dourada, personagens 3D sempre distantes/de costas/nas sombras!).
- Plano 1 (0–8 s • f1–192): Travelling 3D baixo pelos portões murados e pintados de Ọ̀yọ́ com escolta de
  guerreiros DE COSTAS nas sombras conduzindo Timi prisioneiro para a capital!
- Plano 2 (8–18 s • f193–432): Grua 3D descendo em arco sobre a Praça do Mercado Público de Ọ̀yọ́ (*Ọjà Ọba*)
  cercada por muros sagrados pintados em branco *efun* e marrom, tendas de palha e multidão em silhueta nas sombras:
  no centro da arena de terra vermelha, Gbonka e Timi (100% 3D distantes/nas sombras em pose dinâmica de duelo!),
  flechas cravadas na terra, arco/escudo caídos no chão sob sol rasante dourado (~4.076 K)!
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

from assets_bloco04 import build_oyo_market_arena, build_painted_palace_wall_segment
from cycles_utils import aim_camera, configure_cycles, find_node, reset_scene, set_input
from load_character_blend import load_ajaka, load_soldado_eso, pose_bone_euler
from polyhaven_oyo import (
    PH_ROOT,
    _load_image,
    apply_estilo_md_compositor,
    make_oyo_palace_mural_wall_material,
    make_ph_pbr_material,
    make_weathered_wood_ph_material,
    polyhaven_ready,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--camera", default="scenes/cena17_duelo_mercado/camera.json")
    p.add_argument("--out-dir", default="output/cena17_duelo")
    p.add_argument("--quality", choices=["still-low", "video-low", "final", "final-1080p"], default="final")
    p.add_argument("--samples", type=int, default=22)
    p.add_argument("--frames", default=None)
    p.add_argument("--start-frame", type=int, default=None)
    p.add_argument("--end-frame", type=int, default=None)
    return p.parse_args(argv)


def ensure_cena17_camera_json(cam_path: Path):
    if cam_path.exists():
        data = json.loads(cam_path.read_text(encoding="utf-8"))
        if data.get("version") == "v1_b04_market_duel":
            return data
    cam_path.parent.mkdir(parents=True, exist_ok=True)
    fps = 24
    total_frames = 432  # 18,0 s
    frames = []
    for f in range(1, total_frames + 1):
        t = (f - 1) / float(fps)
        if f <= 192:
            # PLANO 1 (0–8 s): Travelling baixo atrás da escolta DE COSTAS entrando pelos portões pintados de Ọ̀yọ́!
            shot = "shot_01_escolta_prisioneiro_portoes_oyo"
            u = (f - 1) / 191.0
            ease = u * u * (3.0 - 2.0 * u)
            pos = [-1.4 + 2.8 * ease, -14.0 + 4.0 * ease, 1.85]
            tgt = [0.0, 4.0, 1.85]
            focal = 40.0
        else:
            # PLANO 2 (8–18 s): Grua 3D descendo em arco na Praça do Mercado (*Ọjà Ọba*, X = 56) no duelo Gbonka × Timi!
            shot = "shot_02_grua_duelo_mercado_oyo"
            u = (f - 193) / 239.0
            ease = u * u * (3.0 - 2.0 * u)
            ang = math.radians(-26.0 + 52.0 * ease)
            rad = 15.5 - 3.2 * ease
            px = 56.0 + math.sin(ang) * rad
            py = 2.0 - math.cos(ang) * rad
            pz = 5.8 - 3.1 * ease
            pos = [px, py, pz]
            tgt = [56.0, 4.5, 1.35]
            focal = 36.0

        frames.append({
            "frame": f, "t": round(t, 4), "shot": shot,
            "cut": f == 193,
            "pos_blender": [round(x, 4) for x in pos],
            "target_blender": [round(x, 4) for x in tgt],
            "focal_mm": focal,
        })
    data = {"scene": "cena17_duelo_mercado", "version": "v1_b04_market_duel", "fps": fps, "total_frames": total_frames, "duration_s": 18.0, "frames": frames}
    cam_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return data


def _pose_duel_shield_charge(arm_obj):
    """Gbonka em base baixa de combate avançando inclinado atrás do escudo erguido contra as flechas de Timi!"""
    arm_obj.location.z -= 0.32
    pose_bone_euler(arm_obj, "thigh_l", rx_deg=-56, ry_deg=-8, rz_deg=0)
    pose_bone_euler(arm_obj, "calf_l",  rx_deg=64,  ry_deg=0,  rz_deg=0)
    pose_bone_euler(arm_obj, "thigh_r", rx_deg=26,  ry_deg=8,  rz_deg=0)
    pose_bone_euler(arm_obj, "calf_r",  rx_deg=22,  ry_deg=0,  rz_deg=0)
    pose_bone_euler(arm_obj, "spine_01", rx_deg=26, ry_deg=0,  rz_deg=0)
    pose_bone_euler(arm_obj, "spine_02", rx_deg=14, ry_deg=0,  rz_deg=0)
    pose_bone_euler(arm_obj, "upperarm_l", rx_deg=-68, ry_deg=-22, rz_deg=-16)
    pose_bone_euler(arm_obj, "lowerarm_l", rx_deg=-48, ry_deg=14,  rz_deg=-20)
    pose_bone_euler(arm_obj, "upperarm_r", rx_deg=-62, ry_deg=-20, rz_deg=14)


def _pose_crouched_archer_draw(arm_obj):
    """Timi agachado/inclinado em base tensa de arqueiro puxando o arco de guerra contra Gbonka!"""
    arm_obj.location.z -= 0.44
    pose_bone_euler(arm_obj, "thigh_l", rx_deg=-72, ry_deg=-10, rz_deg=0)
    pose_bone_euler(arm_obj, "calf_l",  rx_deg=82,  ry_deg=0,   rz_deg=0)
    pose_bone_euler(arm_obj, "thigh_r", rx_deg=-48, ry_deg=10,  rz_deg=0)
    pose_bone_euler(arm_obj, "calf_r",  rx_deg=64,  ry_deg=0,   rz_deg=0)
    pose_bone_euler(arm_obj, "spine_01", rx_deg=24, ry_deg=-16, rz_deg=0)
    # Braço esquerdo estendido segurando o arco, braço direito puxando a corda da flecha!
    pose_bone_euler(arm_obj, "upperarm_l", rx_deg=-78, ry_deg=18,  rz_deg=-10)
    pose_bone_euler(arm_obj, "lowerarm_l", rx_deg=-10, ry_deg=0,   rz_deg=0)
    pose_bone_euler(arm_obj, "upperarm_r", rx_deg=-74, ry_deg=-38, rz_deg=22)
    pose_bone_euler(arm_obj, "lowerarm_r", rx_deg=-82, ry_deg=12,  rz_deg=-14)


def _build_african_war_bow_3d(scene, location, rot_z_deg, wood_mat):
    """Esculpe arco africano curvo de madeira com corda esticada e flecha encaixada nas mãos de Timi!"""
    bm = bmesh.new()
    prev = None
    for i in range(13):
        u = i / 12.0 - 0.5
        z = u * 1.38
        y = -0.26 * (1.0 - (u * 2.0) ** 2)
        v = bm.verts.new((0.0, y, z))
        if prev is not None:
            bm.edges.new((prev, v))
        prev = v
    bmesh.ops.solidify(bm, geom=bm.edges[:]) if False else None
    bm.free()
    # Arco físico em segmentos de cilindro curvo + corda
    root = bpy.data.objects.new("TimiWarBow3D", None)
    scene.collection.objects.link(root)
    root.location = Vector(location)
    root.rotation_euler = Euler((0.0, 0.0, math.radians(rot_z_deg)), "XYZ")
    for i in range(10):
        u0 = i / 10.0 - 0.5
        u1 = (i + 1) / 10.0 - 0.5
        p0 = Vector((0.0, -0.24 * (1.0 - (u0 * 2.0) ** 2), u0 * 1.36))
        p1 = Vector((0.0, -0.24 * (1.0 - (u1 * 2.0) ** 2), u1 * 1.36))
        mid = (p0 + p1) * 0.5
        dv = p1 - p0
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.016, depth=dv.length * 1.06, location=mid)
        seg = bpy.context.active_object
        seg.rotation_euler = dv.normalized().to_track_quat("Z", "Y").to_euler()
        seg.parent = root
        seg.data.materials.append(wood_mat)
    # Corda puxada + flecha armada pronta para disparar!
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.008, depth=0.98, location=(0.0, 0.02, 0.0))
    ar = bpy.context.active_object
    ar.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0), "XYZ")
    ar.parent = root
    ar.data.materials.append(wood_mat)
    return root


def build_cena17_world(scene):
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
            mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(172.0))
            nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
            env = nt.nodes.new("ShaderNodeTexEnvironment")
            env.image = _load_image(hpath, colorspace="Linear Rec.709")
            nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
            nt.links.new(env.outputs["Color"], bg.inputs["Color"])
        else:
            bg.inputs["Color"].default_value = (0.42, 0.30, 0.20, 1.0)
    bg.inputs["Strength"].default_value = 0.44
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Sol rasante dourado em CONTRALUZ DRAMÁTICO (18° elevação) -> duelistas e multidão sempre nas sombras com sombras longas!
    sun_ld = bpy.data.lights.new("MarketDuelBacklightSun", type="SUN")
    sun_ld.energy = 6.4
    sun_ld.color = (1.0, 0.72, 0.40)
    sun_ld.angle = math.radians(1.5)
    sun_o = bpy.data.objects.new("MarketDuelBacklightSun", sun_ld)
    scene.collection.objects.link(sun_o)
    sun_o.rotation_euler = Euler((math.radians(72.0), 0.0, math.radians(168.0)), "XYZ")

    bpy.ops.mesh.primitive_grid_add(x_subdivisions=90, y_subdivisions=90, size=180.0, location=(28.0, 6.0, 0.0))
    ground = bpy.context.active_object
    if polyhaven_ready():
        gmat = make_ph_pbr_material(
            "red_laterite_soil_stones", name="MarketArenaSoil2K",
            uv_scale=(30.0, 30.0, 1.0), tint_rgb=(0.78, 0.46, 0.28),
            tint_fac=0.45, rough_add=0.22, normal_strength=1.55, disp_scale=0.0,
        )
        bsdf_g = find_node(gmat.node_tree.nodes, "BSDF_PRINCIPLED")
        if bsdf_g:
            set_input(bsdf_g, "Specular IOR Level", 0.08)
        ground.data.materials.append(gmat)

    mural_mat = make_oyo_palace_mural_wall_material("Cena17GateMural2K", uv_scale=(1.0, 1.0, 1.0), darken=0.86)
    wood_mat = make_weathered_wood_ph_material("Cena17ArrowsWood2K") if polyhaven_ready() else bpy.data.materials.new("WFB")

    # === PALCO 1 (X = 0): PORTÕES PINTADOS DE Ọ̀YỌ́ + ESCOLTA CONDUZINDO TIMI PRISIONEIRO ===
    build_painted_palace_wall_segment(scene, "OyoGateLeft", (-9.5, 5.0, 0.0), length=12.0, height=4.8, rot_z_deg=6.0, mat=mural_mat, seed=1701)
    build_painted_palace_wall_segment(scene, "OyoGateRight", (9.5, 5.0, 0.0), length=12.0, height=4.8, rot_z_deg=-6.0, mat=mural_mat, seed=1702)
    escort = []
    for ei, (ex, ey, rz) in enumerate(((0.0, -3.5, 180.0), (-1.9, -4.4, 174.0), (1.9, -4.4, -174.0), (-1.6, -1.6, 178.0), (1.6, -1.6, -178.0))):
        if ei == 0:
            # Prisioneiro Timi no centro: 100% desarmado (sem lança/escudo/aro) e cabeça curvada entre os 4 guardas!
            ea, _ = load_ajaka(location=(ex, ey, 0.0), rot_z_deg=rz, tag="EscortPrisonerTimi")
            for ch in list(ea.children_recursive):
                if any(k in ch.name.lower() for k in ("staff", "cajado", "cane", "stick", "weapon")):
                    ch.hide_render = True
                    ch.hide_viewport = True
            pose_bone_euler(ea, "spine_02", rx_deg=14, ry_deg=0, rz_deg=0)
            pose_bone_euler(ea, "head", rx_deg=22, ry_deg=0, rz_deg=0)
        else:
            ea, _ = load_soldado_eso(location=(ex, ey, 0.0), rot_z_deg=rz, tag=f"EscortUnit_{ei}", hide_fur_for_distant=True, variant=ei % 2)
        escort.append((ea, ey))

    # === PALCO 2 (X = 56): PRAÇA DO MERCADO PÚBLICO DE Ọ̀YỌ́ (*ỌJÀ ỌBA*) + DUELO GBONKA × TIMI ===
    cx2 = 56.0
    build_oyo_market_arena(scene, center=(cx2, 0.0, 0.0), with_crowd=True, seed=1720)

    # Gbonka (avançando agachado atrás do escudo!) vs Timi (agachado puxando o arco de guerra em combate real!)
    gbonka_a, _ = load_soldado_eso(location=(cx2 - 2.3, 2.8, 0.0), rot_z_deg=118.0, tag="ArenaGbonkaCharge", hide_fur_for_distant=True, variant=0)
    _pose_duel_shield_charge(gbonka_a)
    timi_a, _ = load_soldado_eso(location=(cx2 + 2.6, 5.2, 0.0), rot_z_deg=-62.0, tag="ArenaTimiArcherCrouch", hide_fur_for_distant=True, variant=1)
    _pose_crouched_archer_draw(timi_a)
    _build_african_war_bow_3d(scene, location=(cx2 + 2.15, 4.95, 1.02), rot_z_deg=-62.0, wood_mat=wood_mat)

    # 44 flechas cravadas inclinadas na terra vermelha + 14 flechas cortando o ar entre Timi e Gbonka!
    bm_a = bmesh.new()
    rng_a = random.Random(1744)
    for i in range(44):
        ax = cx2 + rng_a.uniform(-7.0, 7.0)
        ay = rng_a.uniform(-1.5, 9.0)
        ret = bmesh.ops.create_cone(bm_a, cap_ends=True, segments=5, radius1=0.008, radius2=0.006, depth=0.92)
        bmesh.ops.rotate(bm_a, verts=ret["verts"], cent=(0, 0, 0), matrix=Euler((math.radians(rng_a.uniform(-52, -26)), math.radians(rng_a.uniform(-18, 18)), rng_a.uniform(0, 6.28)), "XYZ").to_matrix())
        bmesh.ops.translate(bm_a, vec=(ax, ay, 0.34), verts=ret["verts"])
    m_a = bpy.data.meshes.new("MarketDuelArrowsMesh")
    bm_a.to_mesh(m_a)
    bm_a.free()
    a_obj = bpy.data.objects.new("MarketDuelArrows", m_a)
    scene.collection.objects.link(a_obj)
    a_obj.data.materials.append(wood_mat)

    # 6 flechas finas voando em arco rasante na arena (leitura limpa, sem aglomerado escuro!)
    bm_fa = bmesh.new()
    rfa = bmesh.ops.create_cone(bm_fa, cap_ends=True, segments=6, radius1=0.006, radius2=0.004, depth=0.88)
    bmesh.ops.rotate(bm_fa, verts=rfa["verts"], cent=(0, 0, 0), matrix=Euler((math.radians(90.0), 0, 0), "XYZ").to_matrix())
    m_fa = bpy.data.meshes.new("ArenaFlyingArrowMesh")
    bm_fa.to_mesh(m_fa)
    bm_fa.free()
    flying_duel = []
    for fi in range(6):
        fo = bpy.data.objects.new(f"ArenaFlyingArrow_{fi}", m_fa)
        scene.collection.objects.link(fo)
        fo.data.materials.append(wood_mat)
        p0 = Vector((cx2 + 2.4 + rng_a.uniform(-0.5, 0.5), 5.0 + rng_a.uniform(-0.4, 0.4), rng_a.uniform(1.1, 1.4)))
        p1 = Vector((cx2 - 3.2 + rng_a.uniform(-1.6, 1.6), 2.4 + rng_a.uniform(-1.4, 1.4), rng_a.uniform(0.2, 1.3)))
        flying_duel.append((fo, p0, p1, rng_a.uniform(0.5, 1.4), rng_a.uniform(0.0, 1.0), rng_a.uniform(0.65, 0.95)))

    # Nuvem baixa de poeira com queda suave (gradiente Z -> 0 no topo, ZERO borda quadrada visível!)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(cx2, 4.0, 1.8))
    dust = bpy.context.active_object
    dust.name = "ArenaCombatDust"
    dust.scale = (26.0, 22.0, 3.8)
    dmat = bpy.data.materials.new("ArenaCombatDustMat")
    if hasattr(dmat, "use_nodes"):
        dmat.use_nodes = True
    dnt = dmat.node_tree; dnt.nodes.clear()
    dout = dnt.nodes.new("ShaderNodeOutputMaterial")
    dtc = dnt.nodes.new("ShaderNodeTexCoord")
    dsep = dnt.nodes.new("ShaderNodeSeparateXYZ")
    dnt.links.new(dtc.outputs["Generated"], dsep.inputs["Vector"])
    dz = dnt.nodes.new("ShaderNodeMapRange"); dz.clamp = True
    dz.inputs["From Min"].default_value = 0.0; dz.inputs["From Max"].default_value = 0.85
    dz.inputs["To Min"].default_value = 0.014; dz.inputs["To Max"].default_value = 0.0
    dnt.links.new(dsep.outputs["Z"], dz.inputs["Value"])
    dvol = dnt.nodes.new("ShaderNodeVolumeScatter")
    dvol.inputs["Color"].default_value = (0.76, 0.54, 0.36, 1.0)
    dvol.inputs["Anisotropy"].default_value = 0.62
    dnt.links.new(dz.outputs["Result"], dvol.inputs["Density"])
    dnt.links.new(dvol.outputs["Volume"], dout.inputs["Volume"])
    dust.data.materials.append(dmat)
    dust.visible_shadow = False

    # Poeira dourada/neblina leve de fundo atrás dos muros do mercado
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(28.0, 28.0, 9.0))
    fog = bpy.context.active_object
    fog.scale = (110.0, 36.0, 18.0)
    fmat = bpy.data.materials.new("MarketBackHaze")
    if hasattr(fmat, "use_nodes"):
        fmat.use_nodes = True
    fnt = fmat.node_tree; fnt.nodes.clear()
    fout = fnt.nodes.new("ShaderNodeOutputMaterial")
    vol = fnt.nodes.new("ShaderNodeVolumeScatter")
    vol.inputs["Color"].default_value = (0.86, 0.64, 0.42, 1.0)
    vol.inputs["Density"].default_value = 0.0038
    vol.inputs["Anisotropy"].default_value = 0.72
    fnt.links.new(vol.outputs["Volume"], fout.inputs["Volume"])
    fog.data.materials.append(fmat)
    fog.visible_shadow = False

    return {"escort": escort, "gbonka": gbonka_a, "flying_duel": flying_duel}


def main():
    args = parse_args()
    cam_path = (PROJECT_ROOT / args.camera).resolve()
    cam_data = ensure_cena17_camera_json(cam_path)

    scene = reset_scene()
    configure_cycles(scene, quality=args.quality, samples=args.samples, exposure=-0.14)
    scene.cycles.volume_bounces = 0
    scene.cycles.volume_step_rate = 4.0
    scene.cycles.volume_max_steps = 18
    scene.cycles.max_bounces = 5
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.use_auto_tile = True
    scene.cycles.tile_size = 512

    h = build_cena17_world(scene)
    apply_estilo_md_compositor(scene, vignette_strength=0.19)

    cam_d = bpy.data.cameras.new("Cena17Cam")
    cam_d.sensor_width = 36.0
    cam_d.clip_start = 0.1
    cam_d.clip_end = 300.0
    cam_obj = bpy.data.objects.new("Cena17Cam", cam_d)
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
    print(f"[Cena 17 Prisioneiro & Duelo no Mercado] Renderizando {len(selected)} frame(s) ({args.quality}, {scene.cycles.samples} smp)...", flush=True)

    for fr in selected:
        fnum = fr["frame"]
        t_sec = fr["t"]
        scene.frame_set(fnum)
        if fnum <= 192:
            for ea, y0 in h["escort"]:
                ea.location.y = y0 + t_sec * 0.65
                ea.location.z = 0.028 * abs(math.sin(t_sec * 4.5 + y0))
        else:
            for fo, p0, p1, apex, ph, spd in h["flying_duel"]:
                u = (ph + t_sec * spd) % 1.0
                u2 = min(0.999, u + 0.03)
                pos_now = p0.lerp(p1, u) + Vector((0.0, 0.0, 4.0 * apex * u * (1.0 - u)))
                pos_nxt = p0.lerp(p1, u2) + Vector((0.0, 0.0, 4.0 * apex * u2 * (1.0 - u2)))
                fo.location = pos_now
                d = (pos_nxt - pos_now).normalized()
                if d.length > 1e-4:
                    fo.rotation_euler = d.to_track_quat("Y", "Z").to_euler()
        bpy.context.view_layer.update()
        cam_d.lens = float(fr["focal_mm"])
        aim_camera(cam_obj, location=Vector(fr["pos_blender"]), target=Vector(fr["target_blender"]), focal_mm=float(fr["focal_mm"]))
        scene.render.filepath = str(out_dir / f"frame_{fnum:06d}.png")
        bpy.ops.render.render(write_still=True)
        print(f"  [OK] Frame {fnum:04d} ({fr['shot']})", flush=True)


if __name__ == "__main__":
    main()

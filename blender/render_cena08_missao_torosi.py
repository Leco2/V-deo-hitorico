"""
Cena 08 Oficial — BLOCO 02: A Missão à Terra Nupe e o Nome "Torôsi" (34 s = 816 frames @ 24 fps).
Parágrafos 6 e 7 (~82 palavras ÷ 2,4 pal/s = 34,1 s -> 34 s exatos!):
- REGRA 1: ZERO livro/anacronismo.
- REGRA 2: Duração real de 34 s (4 planos com cortes secos estilo.md).
- REGRA 3 (Realismo máximo):
  * Plano 1 (0–8 s • f1–192): Amanhecer dourado em CONTRALUZ/SILHUETA com poeira vermelha —
    os 2 emissários de Ṣàngó partem levando os presentes reais (o cavalo e a vaca anatômica real!)
    em plano amplo atmosférico (ZERO close em malha low-poly!).
  * Plano 2 (8–16 s • f193–384): Chegada à terra Nupe — estandartes anil e colinas ao fundo
    sob neblina dourada de fim de tarde.
  * Plano 3 (16–23 s • f385–552): Cerimônia solene no túmulo memorial de Torôsi — estela de
    granito, cabaças de oferenda, fumaça irregular de incenso cortada por feixes solares e o
    sacerdote ancião Nupe em contraluz/perfil erguendo a voz!
  * Plano 4 (23–34 s • f553–816): RETRATO HIPER-REALISTA 2.5D DE ALÁÀFIN ṢÀNGÓ ouvindo pela
    primeira vez o nome "Torôsi" (`portrait_sango_torosi_moment.jpg`), com paralaxe lenta
    estilo.md (3,2%/s) + faíscas ultra-finas e fumaça 3D passando na frente da lente!
- REGRA 4: SEM texto grande na tela e SEM fade-out brusco — pronto para entrada do apresentador!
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

from assets_bloco02 import build_nupe_ancestral_tomb, build_nupe_banner, build_west_african_cow
from cycles_utils import aim_camera, configure_cycles, reset_scene, set_input
from load_character_blend import load_sacerdote_nupe, load_soldado_eso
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
    p.add_argument("--camera", default="scenes/cena08_missao_torosi/camera.json")
    p.add_argument("--out-dir", default="output/cena08_torosi")
    p.add_argument("--quality", choices=["still-low", "video-low", "final", "final-1080p"], default="final")
    p.add_argument("--samples", type=int, default=22)
    p.add_argument("--frames", default=None)
    p.add_argument("--start-frame", type=int, default=None)
    p.add_argument("--end-frame", type=int, default=None)
    return p.parse_args(argv)


def ensure_cena08_camera_json(cam_path: Path, force_rebuild=False):
    if cam_path.exists() and not force_rebuild:
        return json.loads(cam_path.read_text(encoding="utf-8"))
    cam_path.parent.mkdir(parents=True, exist_ok=True)
    fps = 24
    total_frames = 816  # 34,0 s!
    frames = []
    for f in range(1, total_frames + 1):
        t = (f - 1) / float(fps)
        if f <= 192:
            # PLANO 1 (0–8 s): Caravana marchando EM PERFIL para a direita (+X) em contraluz dourado —
            # travessia lateral firme estilo.md (54 mm, ZERO giro em volta de cavalo parado!)
            shot = "shot_01_emissarios_cavalo_vaca_perfil_contraluz"
            u = (f - 1) / 191.0
            ease = u * u * (3.0 - 2.0 * u)
            pos = [-1.6 + 1.8 * ease, -21.5 + 1.6 * ease, 1.75]
            tgt = [-0.8 + 2.4 * ease, 1.6, 1.35]
            focal = 54.0
        elif f <= 384:
            # PLANO 2 (8–16 s): Chegada à terra Nupe — estandartes anil ao vento em plano épico limpo
            # (push-in lento estilo.md olhando para os estandartes e colinas, ZERO cavalo de frente!)
            shot = "shot_02_chegada_terra_nupe_estandartes"
            u = (f - 193) / 191.0
            ease = u * u * (3.0 - 2.0 * u)
            pos = [0.0, 2.2 + 2.4 * ease, 1.55 + 0.15 * ease]
            tgt = [0.0, 12.5, 2.65 + 0.20 * ease]
            focal = 40.0
        elif f <= 552:
            # PLANO 3 (16–23 s): FOCO TOTAL NO TÚMULO DE GRANITO, OFERENDAS E INCENSO (f/2.2 raso -> sacerdote fica em silhueta desfocada ao fundo, ZERO boneco na TV!)
            shot = "shot_03_cerimonia_tumulo_sacerdote"
            u = (f - 385) / 167.0
            ease = u * u * (3.0 - 2.0 * u)
            pos = [-1.55 + 0.65 * ease, 14.35 + 0.95 * ease, 1.05 + 0.10 * ease]
            tgt = [0.05, 18.0, 0.78]
            focal = 58.0
        else:
            # PLANO 4 (23–34 s): Retrato hiper-realista 2.5D de Aláàfin Ṣàngó (color graded envelhecido estilo.md!)
            shot = "shot_04_retrato_25d_sango_torosi"
            u = (f - 553) / 263.0
            ease = u * u * (3.0 - 2.0 * u)
            pos = [0.04 - 0.08 * ease, -104.25 + 0.55 * ease, 2.00 + 0.02 * ease]
            tgt = [0.0, -100.0, 2.00]
            focal = 52.0

        frames.append({
            "frame": f,
            "t": round(t, 4),
            "shot": shot,
            "cut": f in (193, 385, 553),
            "pos_blender": [round(x, 4) for x in pos],
            "target_blender": [round(x, 4) for x in tgt],
            "focal_mm": focal,
        })
    data = {
        "scene": "cena08_missao_torosi",
        "fps": fps,
        "total_frames": total_frames,
        "duration_s": round(total_frames / float(fps), 3),
        "frames": frames,
    }
    cam_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return data


def _build_sango_25d_stage(scene, img_path: Path, stage_y=-100.0):
    """Palco 100% full-bleed para o retrato hiper-realista 2.5D de Aláàfin Ṣàngó (ZERO borda, ZERO brilhos artificiais!)."""
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, stage_y, 2.0))
    card = bpy.context.active_object
    card.name = "Portrait25D_SangoCard"
    card.scale = (5.20, 2.925, 1.0)
    card.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0), "XYZ")

    mat = bpy.data.materials.new("Portrait25D_SangoMat")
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


def _load_gift_horse(scene, location=(0.0, 0.0, 0.0), rot_z_deg=-80.0):
    """Carrega o cavalo anatômico CC0 (`Horse_animated.glb`) soldado (WELD + SUBSURF 2) com pelagem fosca!"""
    glb = PROJECT_ROOT / "assets_3d" / "horse" / "Horse_animated.glb"
    existing = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(glb))
    imported = [o for o in bpy.data.objects if o not in existing]
    h_obj = next(o for o in imported if o.type == "MESH")
    for o in imported:
        if o is not h_obj:
            bpy.data.objects.remove(o, do_unlink=True)
    if h_obj.data.shape_keys and h_obj.data.shape_keys.animation_data:
        h_obj.data.shape_keys.animation_data_clear()
    h_obj.name = "GiftHorseToElempe"
    h_obj.scale = Vector((0.0108, 0.0108, 0.0108))
    h_obj.location = Vector(location)
    # IMPORTANTE: glTF importa em QUATERNION; forçar XYZ garante que o cavalo gire em PERFIL (+X), nunca de frente!
    h_obj.rotation_mode = "XYZ"
    h_obj.rotation_euler = Euler((0.0, 0.0, math.radians(rot_z_deg)), "XYZ")

    # Gera UV cúbico métrico real no cavalo antes do shader para o Normal/Diffuse 2K funcionarem 100%!
    mesh_h = h_obj.data
    uv_l = mesh_h.uv_layers.active or mesh_h.uv_layers.new(name="UVMap")
    for poly in mesh_h.polygons:
        nx, ny, nz = abs(poly.normal.x), abs(poly.normal.y), abs(poly.normal.z)
        for li in poly.loop_indices:
            co = mesh_h.vertices[mesh_h.loops[li].vertex_index].co
            if nx >= ny and nx >= nz:
                uv_l.data[li].uv = (co.y / 55.0, co.z / 55.0)
            elif ny >= nx and ny >= nz:
                uv_l.data[li].uv = (co.x / 55.0, co.z / 55.0)
            else:
                uv_l.data[li].uv = (co.x / 55.0, co.y / 55.0)

    # Pelagem fotográfica 3-escalas (UV cúbico métrico + foto 2K hide/leather + AO + pelo direcional + ZERO Sheen!)
    mat = bpy.data.materials.new("GiftHorseCoat3Scale")
    if hasattr(mat, "use_nodes"):
        mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    n1 = nt.nodes.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 3.5; n1.inputs["Detail"].default_value = 7.0
    nt.links.new(tc.outputs["Generated"], n1.inputs["Vector"])

    mp_h = nt.nodes.new("ShaderNodeMapping"); mp_h.inputs["Scale"].default_value = (40.0, 8.0, 24.0)
    nt.links.new(tc.outputs["Generated"], mp_h.inputs["Vector"])
    n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 7.0; n2.inputs["Detail"].default_value = 10.0
    nt.links.new(mp_h.outputs["Vector"], n2.inputs["Vector"])

    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
    mx.inputs[6].default_value = (0.095, 0.038, 0.016, 1.0)
    mx.inputs[7].default_value = (0.29, 0.12, 0.048, 1.0)
    nt.links.new(n1.outputs["Fac"], mx.inputs["Factor"])
    cur_c = mx.outputs[2]

    hide_p = PROJECT_ROOT / "assets_3d" / "textures_custom" / "savannah_hide_fur.png"
    if hide_p.exists():
        mp_b = nt.nodes.new("ShaderNodeMapping"); mp_b.inputs["Scale"].default_value = (1.6, 1.6, 1.6)
        nt.links.new(tc.outputs["UV"], mp_b.inputs["Vector"])
        th = nt.nodes.new("ShaderNodeTexImage")
        th.image = _load_image(hide_p, "sRGB")
        nt.links.new(mp_b.outputs["Vector"], th.inputs["Vector"])
        hsv_h = nt.nodes.new("ShaderNodeHueSaturation")
        hsv_h.inputs["Saturation"].default_value = 0.55; hsv_h.inputs["Value"].default_value = 1.60
        nt.links.new(th.outputs["Color"], hsv_h.inputs["Color"])
        mxp = nt.nodes.new("ShaderNodeMix"); mxp.data_type = "RGBA"; mxp.blend_type = "MULTIPLY"
        mxp.inputs["Factor"].default_value = 0.80
        nt.links.new(cur_c, mxp.inputs[6]); nt.links.new(hsv_h.outputs["Color"], mxp.inputs[7])
        cur_c = mxp.outputs[2]

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples = 8; ao.inputs["Distance"].default_value = 0.32
    mxa = nt.nodes.new("ShaderNodeMix"); mxa.data_type = "RGBA"; mxa.blend_type = "MULTIPLY"; mxa.inputs["Factor"].default_value = 0.65
    nt.links.new(cur_c, mxa.inputs[6]); nt.links.new(ao.outputs["AO"], mxa.inputs[7])
    nt.links.new(mxa.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = 0.68
    bsdf.inputs["Coat Weight"].default_value = 0.0
    set_input(bsdf, "Sheen Weight", 0.0)
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.82; bump.inputs["Distance"].default_value = 0.014
    nt.links.new(n2.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    h_obj.data.materials.clear()
    h_obj.data.materials.append(mat)
    for p in h_obj.data.polygons:
        p.use_smooth = True
    weld = h_obj.modifiers.new("WeldSeams", type="WELD"); weld.merge_threshold = 0.5
    sub = h_obj.modifiers.new("Subsurf", type="SUBSURF"); sub.levels = 2; sub.render_levels = 2
    return h_obj


def build_cena08_world(scene):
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
            mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(180.0))
            nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
            env = nt.nodes.new("ShaderNodeTexEnvironment")
            env.image = _load_image(hpath, colorspace="Linear Rec.709")
            nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
            nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    else:
        bg.inputs["Color"].default_value = (0.34, 0.28, 0.22, 1.0)
    bg.inputs["Strength"].default_value = 0.44
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Sol baixo em contraluz dramática (~15° elevação -> silhuetas nobres escuras + incenso aceso, ZERO boneco claro!)
    sun_ld = bpy.data.lights.new("NupeMissionSun", type="SUN")
    sun_ld.energy = 5.8
    sun_ld.color = (1.0, 0.74, 0.48)
    sun_ld.angle = math.radians(1.5)
    sun_obj = bpy.data.objects.new("NupeMissionSun", sun_ld)
    scene.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = Euler((math.radians(75.0), 0.0, math.radians(172.0)), "XYZ")

    # Neblina dourada de savana em caixa limitada (funde distância e cria atmosfera real!)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 10.0, 8.0))
    fog = bpy.context.active_object
    fog.name = "MissionHazeBox"
    fog.scale = (110.0, 110.0, 20.0)
    fmat = bpy.data.materials.new("MissionHazeMat")
    if hasattr(fmat, "use_nodes"):
        fmat.use_nodes = True
    fnt = fmat.node_tree
    fnt.nodes.clear()
    fout = fnt.nodes.new("ShaderNodeOutputMaterial")
    vol = fnt.nodes.new("ShaderNodeVolumeScatter")
    vol.inputs["Color"].default_value = (0.80, 0.62, 0.44, 1.0)
    vol.inputs["Density"].default_value = 0.0038
    vol.inputs["Anisotropy"].default_value = 0.72
    fnt.links.new(vol.outputs["Volume"], fout.inputs["Volume"])
    fog.data.materials.append(fmat)
    fog.visible_shadow = False

    # Terreno amplo da savana até o horizonte (240 m — ZERO borda reta visível atrás do túmulo!)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=96, y_subdivisions=96, size=240.0, location=(0, 35, 0))
    ground = bpy.context.active_object
    ground.name = "MissionSavannahGround"
    for v in ground.data.vertices:
        v.co.z = math.sin(v.co.x * 0.07) * 0.25 + math.cos(v.co.y * 0.06) * 0.22
        if abs(v.co.x) < 6.0 and -5.0 < v.co.y < 24.0:
            v.co.z *= 0.20
    for p in ground.data.polygons:
        p.use_smooth = True
    if polyhaven_ready():
        earth_mat = make_ph_pbr_material(
            "red_laterite_soil_stones", name="MissionLaterite2K",
            uv_scale=(32.0, 32.0, 1.0), tint_rgb=(0.82, 0.52, 0.34),
            tint_fac=0.45, rough_add=0.22, normal_strength=1.35, disp_scale=0.03,
        )
        bsdf_e = next((n for n in earth_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf_e and "Specular IOR Level" in bsdf_e.inputs:
            bsdf_e.inputs["Specular IOR Level"].default_value = 0.10  # ZERO brilho cinza parecendo água!
    else:
        earth_mat = bpy.data.materials.new("MissionFB")
    ground.data.materials.append(earth_mat)

    if polyhaven_ready():
        cliffs = load_ph_model_prototypes("namaqualand_cliff_01", name_filter=lambda n: n.endswith("_LOD2"))
        trees = load_ph_model_prototypes("searsia_burchellii", name_filter=lambda n: n.endswith("_LOD2") and ("medium" in n or "small" in n), dry_savannah_tint=(0.70, 0.54, 0.38))
        grass = load_ph_model_prototypes("grass_medium_01", name_filter=lambda n: ("tall_" in n or "med_" in n) and n.endswith("_LOD1") and "geonodes" not in n, dry_savannah_tint=(0.78, 0.60, 0.38))
        if cliffs:
            for ci, (cx, cy, sc, rz) in enumerate(((-28, 52, 3.2, 14), (30, 56, 3.5, -20))):
                spawn_instance(f"NupeCliff_{ci}", cliffs[0], (cx, cy, 0.0), (0, 0, rz), sc, sink_z=2.4)
        if trees:
            # Árvore ancestral sagrada sombreando o túmulo de Torôsi (em y = 18.0!)
            for ti, (tx, ty, sc, rz) in enumerate((
                (-3.8, 21.2, 2.5, 25), (4.5, 21.8, 2.3, -45),
                (-11.0, 6.0, 2.0, 75), (12.0, 7.5, 2.1, -110),
            )):
                spawn_instance(f"NupeTree_{ti}", trees[ti % len(trees)], (tx, ty, 0.0), (0, 0, rz), sc, sink_z=0.14)
        if grass:
            rng_g = random.Random(802)
            for gi in range(320):
                gx = rng_g.uniform(-22.0, 22.0)
                gy = rng_g.uniform(-14.0, 42.0)
                if abs(gx) < 2.2 and 16.0 < gy < 19.6:
                    continue
                spawn_instance(f"NupeGrass_{gi}", grass[gi % len(grass)], (gx, gy, 0.0), (0, 0, rng_g.uniform(0, 360)), rng_g.uniform(2.2, 3.4), sink_z=0.04)

    # 1. PLANO 1: EMISSÁRIOS DE ṢÀNGÓ MARCHANDO EM PERFIL PARA A DIREITA (+X) COM CAVALO E VACA!
    emissary_root = bpy.data.objects.new("EmissaryCaravanRoot", None)
    scene.collection.objects.link(emissary_root)

    # Local -Y rotacionado +90° em Z aponta EXATAMENTE para +X (perfil esquerdo -> direita da tela!)
    e1, _ = load_soldado_eso(location=(-2.2, 1.4, 0.0), rot_z_deg=86.0, tag="Emissary1", hide_fur_for_distant=True, variant=0)
    e2, _ = load_soldado_eso(location=( 1.6, 1.8, 0.0), rot_z_deg=84.0, tag="Emissary2", hide_fur_for_distant=True, variant=1)
    e1.parent = emissary_root
    e2.parent = emissary_root

    gift_horse = _load_gift_horse(scene, location=(-0.3, 1.6, 0.0), rot_z_deg=88.0)
    gift_horse.parent = emissary_root
    gift_cow = build_west_african_cow("GiftCowToElempe", location=(3.2, 2.0, 0.0), rot_z_deg=86.0)
    gift_cow.parent = emissary_root

    # Estandartes anil na chegada da terra Nupe (y = 10..12, destaque monumental no Plano 2!)
    b_l, flag_l = build_nupe_banner("NupeWelcomeBanner_L", location=(-2.8, 10.5, 0.0), rot_z_deg=18.0, is_oyo_crimson=False)
    b_r, flag_r = build_nupe_banner("NupeWelcomeBanner_R", location=( 2.8, 10.5, 0.0), rot_z_deg=-18.0, is_oyo_crimson=False)
    b_c, flag_c = build_nupe_banner("NupeWelcomeBanner_C", location=( 0.0, 12.6, 0.0), rot_z_deg=4.0, is_oyo_crimson=False)

    # 2. PLANO 3: TÚMULO ANCESTRAL DE TORÔSI (y = 18.0) — oculto durante Planos 1 e 2 para nunca vazar atrás da caravana!
    tomb_root, incense_smoke = build_nupe_ancestral_tomb(location=(0.0, 18.0, 0.0))
    # Posicionado 4,2 m atrás do túmulo na sombra da árvore e desfocado em f/2.2 -> ZERO cara de boneco na TV 4K!
    priest_arm, _ = load_sacerdote_nupe(location=(1.85, 22.4, 0.0), rot_z_deg=-25.0, tag="TombPriest")
    listener_arm, _ = load_soldado_eso(location=(-3.40, 23.2, 0.0), rot_z_deg=20.0, tag="TombListener", hide_fur_for_distant=True, variant=1)

    # 3. PLANO 4: PALCO 2.5D HIPER-REALISTA DE ALÁÀFIN ṢÀNGÓ OUVINDO "TORÔSI" (color graded envelhecido estilo.md!)
    sango_img = PROJECT_ROOT / "assets_3d" / "portraits_25d" / "portrait_sango_torosi_moment.jpg"
    _build_sango_25d_stage(scene, sango_img, stage_y=-100.0)

    return {
        "caravan": emissary_root,
        "gift_horse": gift_horse,
        "incense": incense_smoke,
        "tomb_objs": [tomb_root, priest_arm, listener_arm],
        "banners": [b_l, b_r, b_c],
        "flags": [flag_l, flag_r, flag_c],
    }


def main():
    args = parse_args()
    cam_path = (PROJECT_ROOT / args.camera).resolve()
    cam_data = ensure_cena08_camera_json(cam_path)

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

    handles = build_cena08_world(scene)
    apply_estilo_md_compositor(scene)

    cam_d = bpy.data.cameras.new("Cena08Cam")
    cam_d.sensor_width = 36.0
    cam_d.clip_start = 0.1
    cam_d.clip_end = 300.0
    cam_obj = bpy.data.objects.new("Cena08Cam", cam_d)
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
    print(f"[Cena 08 Missão Nupe & Torôsi] Renderizando {len(selected)} frame(s) ({args.quality}, {scene.cycles.samples} smp)...", flush=True)

    def _set_tree_hidden(obj, hidden):
        obj.hide_render = hidden
        obj.hide_viewport = hidden
        for ch in obj.children:
            _set_tree_hidden(ch, hidden)

    for fr in selected:
        fnum = fr["frame"]
        t_sec = fr["t"]
        scene.frame_set(fnum)
        # Visibilidade limpa por plano (túmulo nunca vaza atrás da caravana; estandartes só no Plano 2!)
        _set_tree_hidden(handles["caravan"], fnum > 192)
        for tobj in handles["tomb_objs"]:
            _set_tree_hidden(tobj, fnum <= 384 or fnum > 552)
        for bobj in handles["banners"]:
            _set_tree_hidden(bobj, fnum <= 192 or fnum > 384)

        # Movimento suave da caravana avançando em perfil (+X) + passo calmo animado do cavalo no Plano 1
        if fnum <= 192:
            handles["caravan"].location.x = -1.8 + t_sec * 0.48
            sk = handles["gift_horse"].data.shape_keys
            if sk and len(sk.key_blocks) > 1:
                blocks = [kb for kb in sk.key_blocks if kb.name != "Basis"]
                n_b = len(blocks)
                phase = (t_sec * 1.15) % 1.0  # passo cadenciado calmo (não galope frenético parado!)
                pos_f = phase * n_b
                i0 = int(pos_f) % n_b
                i1 = (i0 + 1) % n_b
                frac = pos_f - int(pos_f)
                for idx_b, kb in enumerate(blocks):
                    kb.value = 0.45 * (1.0 - frac) if idx_b == i0 else (0.45 * frac if idx_b == i1 else 0.0)

        # Ondulação natural dos estandartes anil ao vento (eixo X = balança pendurado na travessa sem entortar!)
        for fi_f, fl_obj in enumerate(handles["flags"]):
            fl_obj.rotation_euler = Euler((math.radians(4.5 * math.sin(t_sec * 2.2 + fi_f * 1.4)), 0.0, 0.0), "XYZ")

        # Fumaça de incenso subindo lentamente no túmulo (Plano 3)
        handles["incense"].location.z = 1.35 + 0.14 * math.sin(t_sec * 0.7)
        handles["incense"].rotation_euler = Euler((0.0, math.radians(6.0 * math.sin(t_sec * 0.5)), 0.0), "XYZ")
        bpy.context.view_layer.update()

        scene.view_settings.exposure = 0.0 if fnum > 552 else -0.14
        cam_d.lens = float(fr["focal_mm"])
        pos = Vector(fr["pos_blender"])
        tgt = Vector(fr["target_blender"])
        cam_d.dof.use_dof = (385 <= fnum <= 552)
        if cam_d.dof.use_dof:
            cam_d.dof.focus_distance = max(1.0, (tgt - pos).length)
            cam_d.dof.aperture_fstop = 2.0  # Fundo com sacerdote em bokeh suave e túmulo de granito 100% nítido!
        aim_camera(cam_obj, pos, tgt)

        out_path = out_dir / f"frame_{fnum:06d}.png"
        scene.render.filepath = str(out_path)
        bpy.ops.render.render(write_still=True)
        print(f"  [OK] Frame {fnum:04d} ({fr['shot']}) -> {out_path.name}", flush=True)


if __name__ == "__main__":
    main()

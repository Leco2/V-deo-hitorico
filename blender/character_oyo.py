"""
Gerador 3D real de personagens africanos históricos do Império de Ọ̀yọ́ no Blender Cycles
usando a malha anatômica CC0 e os alvos africanos do MPFB2 (MakeHuman v2.0.18).
Consulta o estilo.md antes de criar: paleta terracota/ocre (#6E2A1E, #856B56, #A67C46)
x azul-ardósia/índigo (#2F3E4E, #324457) + pele negra retinta calibrada para Cycles.

v2 (Refinada pós-inspeção visual):
- Pose precisa em eixos mundiais/armature (sem eixo local invertido de braço!)
- Trajes esculpidos com drapeado real e mapeamento UV cilíndrico (sem toros/boias nem cortes serrilhados!)
- Colares Ìlẹ̀kẹ̀ vermelho-coral + marfim ajustados à superfície real do tórax
- Tranças reais Ṣùkú aderidas ao crânio + turbante Ẹṣọ́ enrolado anatomicamente
- Armadura Lifidi com canais verticais acolchoados autênticos, cinto de couro e amuletos tírà
- Armas (Oṣé Ṣàngó, lança Ọ̀kọ̀ 3,1 m e escudo 0,72 m) acopladas na matriz pós-pose exatamente nas mãos!
"""
import gzip
import json
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

from assets_oyo import build_ose_sango
from cycles_utils import find_node, set_input
from materials_oyo import (
    make_african_skin_material,
    make_carved_iroko_wood_material,
    make_forged_iron_material,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MPFB_DATA = PROJECT_ROOT / "assets_3d" / "mpfb2" / "mpfb2-2.0.18" / "src" / "mpfb" / "data"


# =============================================================================
# MATERIAIS DE TRAJES E EQUIPAMENTOS HISTÓRICOS YORÙBÁ / Ọ̀YỌ́ (UV-MAPPED!)
# =============================================================================
def _new_mat(name):
    mat = bpy.data.materials.new(name)
    if hasattr(mat, "use_nodes"):
        mat.use_nodes = True
    nt = mat.node_tree
    return mat, nt, find_node(nt.nodes, "BSDF_PRINCIPLED"), find_node(nt.nodes, "OUTPUT_MATERIAL")


def make_aso_oke_material(name="AsoOkeRoyalCycles"):
    """Tecido Aṣọ Òkè tecido em tear manual usando UV (listras verticais limpas em 360°!)."""
    mat, nt, bsdf, _ = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")

    # Listras tecidas verticais seguindo UV.X (envoltório cilíndrico contínuo!)
    stripes = nt.nodes.new("ShaderNodeTexWave")
    stripes.wave_type = "BANDS"
    stripes.bands_direction = "X"
    stripes.inputs["Scale"].default_value = 18.0
    stripes.inputs["Distortion"].default_value = 0.25
    stripes.inputs["Detail"].default_value = 2.0
    nt.links.new(tc.outputs["UV"], stripes.inputs["Vector"])

    # Trama fina de algodão grosso (warp & weft em UV)
    weave_x = nt.nodes.new("ShaderNodeTexWave")
    weave_x.wave_type = "BANDS"
    weave_x.bands_direction = "X"
    weave_x.inputs["Scale"].default_value = 160.0
    nt.links.new(tc.outputs["UV"], weave_x.inputs["Vector"])

    weave_y = nt.nodes.new("ShaderNodeTexWave")
    weave_y.wave_type = "BANDS"
    weave_y.bands_direction = "Y"
    weave_y.inputs["Scale"].default_value = 160.0
    nt.links.new(tc.outputs["UV"], weave_y.inputs["Vector"])

    weave = nt.nodes.new("ShaderNodeMath")
    weave.operation = "MULTIPLY"
    nt.links.new(weave_x.outputs["Fac"], weave.inputs[0])
    nt.links.new(weave_y.outputs["Fac"], weave.inputs[1])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.24
    ramp.color_ramp.elements[0].color = (0.145, 0.022, 0.014, 1.0)  # carmesim-terracota real (#6E2A1E)
    e1 = ramp.color_ramp.elements.new(0.62)
    e1.color = (0.042, 0.056, 0.080, 1.0)  # faixa índigo-ardósia (#2F3E4E)
    ramp.color_ramp.elements[2].position = 0.80
    ramp.color_ramp.elements[2].color = (0.34, 0.195, 0.068, 1.0)   # listra ocre-ouro (#A67C46)
    nt.links.new(stripes.outputs["Fac"], ramp.inputs["Fac"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.22
    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.65
    nt.links.new(ramp.outputs["Color"], mix_ao.inputs[6])
    nt.links.new(ao.outputs["AO"], mix_ao.inputs[7])
    nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])

    set_input(bsdf, "Roughness", 0.90)
    set_input(bsdf, "Sheen Weight", 0.48)
    set_input(bsdf, "Sheen Roughness", 0.58)

    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = 0.35
    b.inputs["Distance"].default_value = 0.002
    nt.links.new(weave.outputs["Value"], b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_quilted_lifidi_material(name="LifidiArmorCycles"):
    """Armadura acolchoada Lifidi autêntica: canais verticais costurados + algodão rústico + poeira."""
    mat, nt, bsdf, _ = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")

    # Canais acolchoados verticais de Lifidi (em UV.X — contínuo ao redor do corpo!)
    channels = nt.nodes.new("ShaderNodeTexWave")
    channels.wave_type = "BANDS"
    channels.bands_direction = "X"
    channels.wave_profile = "SIN"
    channels.inputs["Scale"].default_value = 14.0
    channels.inputs["Distortion"].default_value = 0.45
    channels.inputs["Detail"].default_value = 2.0
    nt.links.new(tc.outputs["UV"], channels.inputs["Vector"])

    # Costura horizontal sutil (reforço transversal)
    stitch_h = nt.nodes.new("ShaderNodeTexWave")
    stitch_h.wave_type = "BANDS"
    stitch_h.bands_direction = "Y"
    stitch_h.inputs["Scale"].default_value = 7.0
    stitch_h.inputs["Distortion"].default_value = 0.35
    nt.links.new(tc.outputs["UV"], stitch_h.inputs["Vector"])

    # Trama grossa de algodão cru
    fabric_n = nt.nodes.new("ShaderNodeTexNoise")
    fabric_n.inputs["Scale"].default_value = 120.0
    fabric_n.inputs["Detail"].default_value = 8.0
    fabric_n.inputs["Roughness"].default_value = 0.80
    nt.links.new(tc.outputs["Object"], fabric_n.inputs["Vector"])

    dirt = nt.nodes.new("ShaderNodeTexNoise")
    dirt.inputs["Scale"].default_value = 4.5
    dirt.inputs["Detail"].default_value = 8.0
    nt.links.new(tc.outputs["Object"], dirt.inputs["Vector"])

    # Cor: algodão ocre-areia encardido de poeira laterítica (#624F40 -> #856B56)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.145, 0.098, 0.056, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.285, 0.205, 0.125, 1.0)
    nt.links.new(dirt.outputs["Fac"], ramp.inputs["Fac"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.25

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.70
    nt.links.new(ramp.outputs["Color"], mix_ao.inputs[6])
    nt.links.new(ao.outputs["AO"], mix_ao.inputs[7])
    nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])

    set_input(bsdf, "Roughness", 0.92)
    set_input(bsdf, "Sheen Weight", 0.38)

    # Bump suave em 2 camadas: trama têxtil + canais acolchoados (zero waffle!)
    b_fab = nt.nodes.new("ShaderNodeBump")
    b_fab.inputs["Strength"].default_value = 0.28
    b_fab.inputs["Distance"].default_value = 0.0025
    nt.links.new(fabric_n.outputs["Fac"], b_fab.inputs["Height"])

    quilt_mix = nt.nodes.new("ShaderNodeMath")
    quilt_mix.operation = "MULTIPLY_ADD"
    quilt_mix.inputs[1].default_value = 0.78
    nt.links.new(channels.outputs["Fac"], quilt_mix.inputs[0])
    nt.links.new(stitch_h.outputs["Fac"], quilt_mix.inputs[2])

    b_quilt = nt.nodes.new("ShaderNodeBump")
    b_quilt.inputs["Strength"].default_value = 0.42
    b_quilt.inputs["Distance"].default_value = 0.0065
    nt.links.new(quilt_mix.outputs["Value"], b_quilt.inputs["Height"])
    nt.links.new(b_fab.outputs["Normal"], b_quilt.inputs["Normal"])
    nt.links.new(b_quilt.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_leather_material(name="WeatheredLeatherCycles", dark=True):
    mat, nt, bsdf, _ = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 22.0
    n.inputs["Detail"].default_value = 10.0
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    if dark:
        ramp.color_ramp.elements[0].color = (0.040, 0.019, 0.010, 1.0)
        ramp.color_ramp.elements[1].color = (0.105, 0.052, 0.025, 1.0)
    else:
        ramp.color_ramp.elements[0].color = (0.135, 0.062, 0.030, 1.0)
        ramp.color_ramp.elements[1].color = (0.265, 0.138, 0.068, 1.0)
    nt.links.new(n.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    set_input(bsdf, "Roughness", 0.58)
    set_input(bsdf, "Coat Weight", 0.10)
    set_input(bsdf, "Coat Roughness", 0.36)

    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = 0.40
    b.inputs["Distance"].default_value = 0.005
    nt.links.new(n.outputs["Fac"], b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_indigo_cloth_material(name="IndigoSlateSashCycles"):
    mat, nt, bsdf, _ = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 110.0
    n.inputs["Detail"].default_value = 8.0
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.30
    ramp.color_ramp.elements[0].color = (0.032, 0.052, 0.082, 1.0)  # índigo profundo
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.068, 0.102, 0.148, 1.0)  # azul-ardósia (#324457)
    nt.links.new(n.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    set_input(bsdf, "Roughness", 0.90)
    set_input(bsdf, "Sheen Weight", 0.42)
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = 0.32
    b.inputs["Distance"].default_value = 0.0025
    nt.links.new(n.outputs["Fac"], b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_coral_beads_material(name="IlekeCoralBeads", white=False):
    mat, _, bsdf, _ = _new_mat(name)
    if white:
        set_input(bsdf, "Base Color", (0.64, 0.56, 0.44, 1.0))  # marfim/búzio envelhecido
    else:
        set_input(bsdf, "Base Color", (0.36, 0.038, 0.018, 1.0))  # coral vermelho real Ṣàngó
    set_input(bsdf, "Roughness", 0.28)
    set_input(bsdf, "Coat Weight", 0.45)
    set_input(bsdf, "Coat Roughness", 0.16)
    set_input(bsdf, "Subsurface Weight", 0.08)
    return mat


def make_brass_material(name="AgedBrassCycles"):
    mat, _, bsdf, _ = _new_mat(name)
    set_input(bsdf, "Base Color", (0.44, 0.29, 0.11, 1.0))
    set_input(bsdf, "Metallic", 0.88)
    set_input(bsdf, "Roughness", 0.40)
    return mat


def make_dark_hair_material(name="AfricanBraidHairCycles"):
    mat, nt, bsdf, _ = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    w = nt.nodes.new("ShaderNodeTexWave")
    w.inputs["Scale"].default_value = 45.0
    w.inputs["Distortion"].default_value = 4.0
    nt.links.new(tc.outputs["Object"], w.inputs["Vector"])
    set_input(bsdf, "Base Color", (0.012, 0.010, 0.008, 1.0))
    set_input(bsdf, "Roughness", 0.68)
    set_input(bsdf, "Specular IOR Level", 0.32)
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = 0.55
    b.inputs["Distance"].default_value = 0.0025
    nt.links.new(w.outputs["Fac"], b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_human_eye_material(name="AfricanHumanEyeCycles"):
    mat, nt, bsdf, _ = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(sep.outputs["X"], comb.inputs["X"])
    nt.links.new(sep.outputs["Z"], comb.inputs["Y"])
    dist = nt.nodes.new("ShaderNodeVectorMath")
    dist.operation = "LENGTH"
    nt.links.new(comb.outputs["Vector"], dist.inputs[0])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0026
    ramp.color_ramp.elements[0].color = (0.004, 0.003, 0.003, 1.0)  # pupila profunda
    e1 = ramp.color_ramp.elements.new(0.0064)
    e1.color = (0.032, 0.014, 0.006, 1.0)  # íris castanho escuro africano
    ramp.color_ramp.elements[2].position = 0.0074
    ramp.color_ramp.elements[2].color = (0.48, 0.43, 0.38, 1.0)     # esclera suave natural
    nt.links.new(dist.outputs["Value"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    set_input(bsdf, "Roughness", 0.08)
    set_input(bsdf, "Coat Weight", 0.85)
    set_input(bsdf, "Coat Roughness", 0.03)
    return mat


# =============================================================================
# CARREGADOR MPFB2 (BASE.OBJ + TARGETS AFRICANOS + RIG COMPLETO 53 OSSOS)
# =============================================================================
def _load_mpfb_base_and_morph(target_specs, target_height_m=1.84):
    obj_path = MPFB_DATA / "3dobjs" / "base.obj"
    verts = []
    uvs = []
    body_faces = []
    body_face_uvs = []
    in_body = False

    with open(obj_path, "r", encoding="utf-8") as f:
        for line in f:
            if line.startswith("v "):
                p = line.split()
                verts.append([float(p[1]), float(p[2]), float(p[3])])
            elif line.startswith("vt "):
                p = line.split()
                uvs.append((float(p[1]), float(p[2])))
            elif line.startswith("g "):
                in_body = line.strip() == "g body"
            elif line.startswith("f ") and in_body:
                tokens = line.split()[1:]
                fv, fvt = [], []
                for tok in tokens:
                    parts = tok.split("/")
                    vi = int(parts[0]) - 1
                    fv.append(vi)
                    fvt.append(int(parts[1]) - 1 if len(parts) > 1 and parts[1] else 0)
                if all(vi <= 13379 for vi in fv):
                    body_faces.append(tuple(fv))
                    body_face_uvs.append(tuple(fvt))

    for rel_path, weight in target_specs:
        tpath = MPFB_DATA / "targets" / rel_path
        if not tpath.exists():
            continue
        with gzip.open(tpath, "rt", encoding="utf-8", errors="ignore") as gz:
            for line in gz:
                s = line.strip()
                if not s or s.startswith("#"):
                    continue
                p = s.split()
                if len(p) >= 4:
                    idx = int(p[0])
                    if 0 <= idx < len(verts):
                        verts[idx][0] += float(p[1]) * weight
                        verts[idx][1] += float(p[2]) * weight
                        verts[idx][2] += float(p[3]) * weight

    body_ys = [verts[i][1] for i in range(13380)]
    min_y = min(body_ys)
    max_y = max(body_ys)
    raw_h_m = (max_y - min_y) * 0.1
    scale_h = target_height_m / max(raw_h_m, 0.1)

    # Blender Z-up metros: +X esquerda do personagem, -Y frente (olhando câmera), +Z altura (solas em Z=0)
    bl_verts = [
        Vector((v[0] * 0.1 * scale_h, -v[2] * 0.1 * scale_h, (v[1] - min_y) * 0.1 * scale_h))
        for v in verts
    ]
    return bl_verts, uvs, body_faces, body_face_uvs


def _joint_center(bl_verts, vg_map, name):
    ranges = vg_map.get(name)
    if not ranges:
        return None
    pts = []
    for a, b in ranges:
        for i in range(a, min(b + 1, len(bl_verts))):
            pts.append(bl_verts[i])
    if not pts:
        return None
    c = Vector((0.0, 0.0, 0.0))
    for p in pts:
        c += p
    return c / len(pts)


def _slice_body_envelope(bl_verts, z_target, z_band=0.03, x_limit=0.30):
    """Mede exatamente os raios reais (rx, ry_front, ry_back, cy) do corpo em uma altura Z."""
    pts = [v for v in bl_verts[:13380] if abs(v.z - z_target) <= z_band and abs(v.x) <= x_limit]
    if not pts:
        return 0.17, 0.13, 0.0
    xs = [p.x for p in pts]
    ys = [p.y for p in pts]
    rx = 0.5 * (max(xs) - min(xs))
    ry = 0.5 * (max(ys) - min(ys))
    cy = 0.5 * (max(ys) + min(ys))
    return rx, ry, cy


def _create_body_and_rig(name_prefix, bl_verts, uvs, body_faces, body_face_uvs, skin_mat):
    vg_map = json.loads((MPFB_DATA / "mesh_metadata" / "basemesh_vertex_groups.json").read_text(encoding="utf-8"))
    rig_def = json.loads((MPFB_DATA / "rigs" / "standard" / "rig.game_engine.json").read_text(encoding="utf-8"))
    weights_def = json.loads((MPFB_DATA / "rigs" / "standard" / "weights.game_engine.json").read_text(encoding="utf-8"))["weights"]

    mesh = bpy.data.meshes.new(f"{name_prefix}_BodyMesh")
    mesh.from_pydata([tuple(v) for v in bl_verts[:13380]], [], body_faces)
    uv_layer = mesh.uv_layers.new(name="UVMap")
    for poly, fuv in zip(mesh.polygons, body_face_uvs):
        for loop_idx, uv_idx in zip(poly.loop_indices, fuv):
            if 0 <= uv_idx < len(uvs):
                uv_layer.data[loop_idx].uv = uvs[uv_idx]
    mesh.update()
    for p in mesh.polygons:
        p.use_smooth = True

    body_obj = bpy.data.objects.new(f"{name_prefix}_Body", mesh)
    bpy.context.scene.collection.objects.link(body_obj)
    body_obj.data.materials.append(skin_mat)

    arm_data = bpy.data.armatures.new(f"{name_prefix}_RigData")
    arm_obj = bpy.data.objects.new(f"{name_prefix}_Rig", arm_data)
    bpy.context.scene.collection.objects.link(arm_obj)

    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    ebones = arm_data.edit_bones

    def resolve_pt(spec):
        st = spec.get("strategy")
        if st == "CUBE" and spec.get("cube_name"):
            c = _joint_center(bl_verts, vg_map, spec["cube_name"])
            if c is not None:
                return c
        if st == "MEAN" and spec.get("vertex_indices"):
            idxs = [i for i in spec["vertex_indices"] if 0 <= i < len(bl_verts)]
            if idxs:
                c = Vector((0, 0, 0))
                for i in idxs:
                    c += bl_verts[i]
                return c / len(idxs)
        dp = spec.get("default_position", [0, 0, 0])
        return Vector((dp[0], -dp[2], dp[1]))

    created = {}
    for bname, binfo in rig_def.items():
        eb = ebones.new(bname)
        h = resolve_pt(binfo["head"])
        t = resolve_pt(binfo["tail"])
        if (t - h).length < 0.005:
            t = h + Vector((0.0, 0.0, 0.05))
        eb.head = h
        eb.tail = t
        eb.roll = float(binfo.get("roll", 0.0))
        created[bname] = eb

    for bname, binfo in rig_def.items():
        pname = binfo.get("parent", "")
        if pname and pname in created:
            created[bname].parent = created[pname]
            created[bname].use_connect = False

    bpy.ops.object.mode_set(mode="OBJECT")

    body_obj.parent = arm_obj
    arm_mod = body_obj.modifiers.new("Armature", "ARMATURE")
    arm_mod.object = arm_obj

    for bname, vw_list in weights_def.items():
        if not vw_list:
            continue
        vg = body_obj.vertex_groups.new(name=bname)
        for v_idx, w in vw_list:
            if 0 <= v_idx < 13380 and w > 0.001:
                vg.add([v_idx], float(w), "REPLACE")

    sub = body_obj.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 1

    # Olhos anatômicos em joint-l-eye e joint-r-eye
    eye_mat = make_human_eye_material(f"{name_prefix}_EyeMat")
    for jname, ename in (("joint-l-eye", "Eye_L"), ("joint-r-eye", "Eye_R")):
        ec = _joint_center(bl_verts, vg_map, jname)
        if ec is None:
            continue
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=0.0128)
        em = bpy.data.meshes.new(f"{name_prefix}_{ename}")
        bm.to_mesh(em)
        bm.free()
        eobj = bpy.data.objects.new(f"{name_prefix}_{ename}", em)
        bpy.context.scene.collection.objects.link(eobj)
        eobj.data.materials.append(eye_mat)
        for p in eobj.data.polygons:
            p.use_smooth = True
        _attach_to_bone_rest(eobj, arm_obj, "head", ec)

    return arm_obj, body_obj, vg_map


def _pose_bone_armature_euler(arm_obj, bone_name, rx_deg=0.0, ry_deg=0.0, rz_deg=0.0):
    """
    Rotaciona um osso especificando ângulos diretamente nos eixos intuitivos da Armature (mundo):
    - rx_deg: inclinar para frente/trás (em torno de +X)
    - ry_deg: abaixar/levantar braço lateralmente (+ry abaixa braço esquerdo +X; -ry abaixa braço direito -X!)
    - rz_deg: girar horizontalmente (em torno de +Z)
    Converte exatamente via R_local = R_rest^T @ R_arm @ R_rest, eliminando qualquer erro de roll do MakeHuman!
    """
    pb = arm_obj.pose.bones.get(bone_name)
    if pb is None:
        return
    r_rest = pb.bone.matrix_local.to_3x3()
    r_arm = Euler((math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)), "XYZ").to_matrix()
    r_local = r_rest.transposed() @ r_arm @ r_rest
    pb.rotation_mode = "QUATERNION"
    pb.rotation_quaternion = r_local.to_quaternion()


def _attach_to_bone_rest(obj, arm_obj, bone_name, rest_world_pos, rest_world_rot_deg=(0, 0, 0)):
    """Anexa objeto a um osso usando sua posição em rest-pose (antes de posar o rig)."""
    obj.parent = arm_obj
    obj.parent_type = "BONE"
    obj.parent_bone = bone_name
    b = arm_obj.data.bones.get(bone_name)
    if b:
        obj.matrix_parent_inverse = (arm_obj.matrix_world @ b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted()
    obj.location = Vector(rest_world_pos)
    obj.rotation_euler = Euler([math.radians(a) for a in rest_world_rot_deg], "XYZ")


def _attach_to_posed_bone(obj, arm_obj, bone_name, posed_world_pos, posed_world_rot_deg=(0, 0, 0)):
    """Anexa armas/escudos na matriz PÓS-POSE do osso — posicionamento exato na palma da mão!"""
    bpy.context.view_layer.update()
    pb = arm_obj.pose.bones.get(bone_name)
    if pb is None:
        obj.location = Vector(posed_world_pos)
        obj.rotation_euler = Euler([math.radians(a) for a in posed_world_rot_deg], "XYZ")
        return
    parent_mat = arm_obj.matrix_world @ pb.matrix @ Matrix.Translation((0.0, pb.length, 0.0))
    target_mat = Matrix.Translation(Vector(posed_world_pos)) @ Euler(
        [math.radians(a) for a in posed_world_rot_deg], "XYZ"
    ).to_matrix().to_4x4()
    obj.parent = arm_obj
    obj.parent_type = "BONE"
    obj.parent_bone = bone_name
    obj.matrix_parent_inverse = parent_mat.inverted()
    obj.matrix_world = target_mat


def _bind_mesh_to_body_rig(obj, body_obj, thickness=0.008, subdivide=1):
    """Transfere pesos do esqueleto MPFB2 para qualquer peça esculpida de roupa."""
    arm_obj = body_obj.parent
    obj.parent = arm_obj
    for vg in body_obj.vertex_groups:
        obj.vertex_groups.new(name=vg.name)

    dt = obj.modifiers.new("TransferWeights", "DATA_TRANSFER")
    dt.object = body_obj
    dt.use_vert_data = True
    dt.data_types_verts = {"VGROUP_WEIGHTS"}
    dt.vert_mapping = "NEAREST"

    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier="TransferWeights")

    am = obj.modifiers.new("Armature", "ARMATURE")
    am.object = arm_obj

    if thickness > 0.0:
        sol = obj.modifiers.new("ClothThick", "SOLIDIFY")
        sol.thickness = thickness
        sol.offset = 1.0

    if subdivide > 0:
        sub = obj.modifiers.new("Subsurf", "SUBSURF")
        sub.levels = subdivide
        sub.render_levels = subdivide


def _build_draped_tube_garment(
    name,
    bl_verts,
    body_obj,
    z_levels,
    mat,
    segs=48,
    pad_x=0.025,
    pad_y=0.025,
    flare_fn=None,
    pleat_amp=0.008,
    pleat_freq=10,
    x_limit=0.30,
    thickness=0.009,
    subdivide=1,
):
    """
    Constrói uma saia/túnica/faixa contínua esculpida ao redor do envelope real do corpo,
    com dobras verticais reais e UV cilíndrico limpo (zero costura quebrada nem cara de boia!).
    """
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    rings = []
    n_rows = len(z_levels)
    for ri, z in enumerate(z_levels):
        v_frac = ri / max(1, n_rows - 1)
        rx0, ry0, cy = _slice_body_envelope(bl_verts, z, z_band=0.035, x_limit=x_limit)
        extra = flare_fn(v_frac, z) if flare_fn else 0.0
        rx = rx0 + pad_x + extra
        ry = ry0 + pad_y + extra * 0.92
        ring = []
        for si in range(segs):
            ang = (si / segs) * math.pi * 2.0
            # Dobras orgânicas maiores embaixo, justas na cintura
            pleat = (
                math.sin(ang * pleat_freq + v_frac * 1.4) * pleat_amp
                + math.cos(ang * (pleat_freq // 2 + 1) - 0.6) * (pleat_amp * 0.5)
            ) * (0.35 + 0.65 * (1.0 - v_frac))
            x = math.sin(ang) * (rx + pleat)
            y = cy - math.cos(ang) * (ry + pleat)
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)

    for ri in range(n_rows - 1):
        v0 = ri / max(1, n_rows - 1)
        v1 = (ri + 1) / max(1, n_rows - 1)
        for si in range(segs):
            sn = (si + 1) % segs
            u0 = si / segs
            u1 = (si + 1) / segs
            f = bm.faces.new((rings[ri][si], rings[ri][sn], rings[ri + 1][sn], rings[ri + 1][si]))
            for lp, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                lp[uv_layer].uv = uv

    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    _bind_mesh_to_body_rig(obj, body_obj, thickness=thickness, subdivide=subdivide)
    return obj


def _build_diagonal_shoulder_sash(name, bl_verts, body_obj, mat):
    """
    Constrói o manto diagonal Yorùbá (Ìborùn em Aṣọ Òkè) cruzando suavemente sobre o ombro
    esquerdo (+X) até a cintura direita (-X), com bordas lisas e UV alinhado ao comprimento!
    """
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # Caminho contínuo fechado: cintura direita -> frente peito -> ombro esquerdo -> costas -> cintura direita
    n_u = 44
    n_w = 8
    half_w = 0.088
    grid = []
    for iu in range(n_u):
        t = iu / n_u  # 0..1 volta completa
        ang = t * math.pi * 2.0  # 0 = frente-cintura, pi/2 = ombro esq, pi = costas-meio, 3pi/2 = quadril dir
        # Mapeia altura Z e deslocamento X ao longo do torso
        # t=0.00 (frente barriga dir), t=0.25 (ombro esq), t=0.50 (costas centro-dir), t=0.75 (quadril dir)
        s = math.sin(ang)  # +1 no ombro esq, -1 no quadril dir
        c = math.cos(ang)  # +1 frente (-Y), -1 costas (+Y)
        z_c = 1.29 + 0.255 * s
        x_c = 0.02 + 0.145 * s
        rx0, ry0, cy = _slice_body_envelope(bl_verts, min(1.50, max(1.02, z_c)), z_band=0.04, x_limit=0.24)
        # Normal aproximada do torso no ponto
        y_surf = cy - c * (ry0 + 0.036)
        # No topo do ombro (s próximo de 1), eleva ligeiramente sobre a clavícula
        z_bump = max(0.0, s - 0.72) * 0.085
        center = Vector((x_c, y_surf, z_c + z_bump))

        # Vetor largura perpendicular à faixa (acompanhando a superfície do torso)
        row = []
        for iw in range(n_w):
            wf = (iw / (n_w - 1) - 0.5) * 2.0  # -1..+1
            fold = math.sin(wf * math.pi * 2.5) * 0.004
            # Largura vai mais na direção horizontal X/Z perpendicular ao ângulo diagonal
            dx = wf * half_w * 0.62 * (1.0 - 0.35 * abs(s))
            dz = -wf * half_w * 0.75 * (1.0 - 0.45 * abs(s))
            dy = -c * (0.005 + fold) + (abs(wf) ** 2) * c * 0.006
            p = center + Vector((dx, dy, dz))
            row.append(bm.verts.new(p))
        grid.append(row)

    for iu in range(n_u):
        inext = (iu + 1) % n_u
        v0 = iu / n_u
        v1 = (iu + 1) / n_u
        for iw in range(n_w - 1):
            # Escala UV.X em 0..0.32 para exibir listras Aṣọ Òkè proporcionais às da saia!
            u0 = (iw / (n_w - 1)) * 0.32
            u1 = ((iw + 1) / (n_w - 1)) * 0.32
            f = bm.faces.new((grid[iu][iw], grid[iu][iw + 1], grid[inext][iw + 1], grid[inext][iw]))
            for lp, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                lp[uv_layer].uv = uv

    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    _bind_mesh_to_body_rig(obj, body_obj, thickness=0.007, subdivide=1)
    return obj


def _build_waist_flap(name, bl_verts, body_obj, mat, z_top=1.06, z_bot=0.60, side_x=0.09):
    """Pano frontal dobrado pendendo do cinturão Aṣọ Òkè (assinatura real Yorùbá!)."""
    rx0, ry0, cy = _slice_body_envelope(bl_verts, z_top, z_band=0.03, x_limit=0.25)
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    n_z, n_x = 12, 8
    grid = []
    for iz in range(n_z):
        vz = iz / (n_z - 1)  # 0=topo, 1=base
        z = z_top + (z_bot - z_top) * vz
        w = 0.085 + 0.032 * vz
        y_base = cy - ry0 - 0.042 - 0.015 * vz
        row = []
        for ix in range(n_x):
            ux = ix / (n_x - 1)
            x = side_x + (ux - 0.5) * 2.0 * w
            pleat = math.sin(ux * math.pi * 3.0) * 0.008 * vz
            row.append(bm.verts.new((x, y_base - pleat, z)))
        grid.append(row)

    for iz in range(n_z - 1):
        for ix in range(n_x - 1):
            f = bm.faces.new((grid[iz][ix], grid[iz][ix + 1], grid[iz + 1][ix + 1], grid[iz + 1][ix]))
            for lp, uv in zip(
                f.loops,
                (
                    ((ix / (n_x - 1)) * 0.28, iz / (n_z - 1)),
                    (((ix + 1) / (n_x - 1)) * 0.28, iz / (n_z - 1)),
                    (((ix + 1) / (n_x - 1)) * 0.28, (iz + 1) / (n_z - 1)),
                    ((ix / (n_x - 1)) * 0.28, (iz + 1) / (n_z - 1)),
                ),
            ):
                lp[uv_layer].uv = uv

    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    _bind_mesh_to_body_rig(obj, body_obj, thickness=0.007, subdivide=1)
    return obj


def _build_fitted_sleeve_or_pants(name, body_obj, z_min, z_max, inflate_m, mat, mask_fn=None, subdivide=1):
    """Peça ajustada diretamente à malha (para mangas curtas/calças sob a túnica)."""
    bpy.context.view_layer.update()
    new_mesh = body_obj.data.copy()
    new_mesh.name = f"{name}_Mesh"

    bm = bmesh.new()
    bm.from_mesh(new_mesh)
    del_faces = []
    for f in bm.faces:
        c = f.calc_center_median()
        if not (z_min <= c.z <= z_max) or (mask_fn and not mask_fn(c)):
            del_faces.append(f)
    bmesh.ops.delete(bm, geom=del_faces, context="FACES")
    loose = [v for v in bm.verts if len(v.link_faces) == 0]
    bmesh.ops.delete(bm, geom=loose, context="VERTS")
    bm.normal_update()
    for v in bm.verts:
        v.co += v.normal * inflate_m
    # Reprojeta UV cilíndrico limpo para texturas têxteis
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for lp in f.loops:
            co = lp.vert.co
            u = (math.atan2(co.x, -co.y) / (2.0 * math.pi)) + 0.5
            v = (co.z - z_min) / max(0.01, z_max - z_min)
            lp[uv_layer].uv = (u, v)

    bm.to_mesh(new_mesh)
    bm.free()

    gobj = bpy.data.objects.new(name, new_mesh)
    bpy.context.scene.collection.objects.link(gobj)
    gobj.data.materials.clear()
    gobj.data.materials.append(mat)
    for p in gobj.data.polygons:
        p.use_smooth = True
    _bind_mesh_to_body_rig(gobj, body_obj, thickness=0.008, subdivide=subdivide)
    return gobj


def _build_skull_braids(name_prefix, bl_verts, arm_obj, hair_mat):
    """Constrói tranças reais Yorùbá (Ṣùkú) ajustadas exatamente à calota craniana da malha."""
    head_verts = [v for v in bl_verts[:13380] if v.z > max(p.z for p in bl_verts[:13380]) - 0.16]
    cx = sum(v.x for v in head_verts) / len(head_verts)
    cy = sum(v.y for v in head_verts) / len(head_verts)
    max_z = max(v.z for v in head_verts)
    cz = max_z - 0.088
    rx = max(abs(v.x - cx) for v in head_verts)
    ry = max(abs(v.y - cy) for v in head_verts)

    # Calota base escura rente ao couro cabeludo (evita buracos entre tranças)
    bm_cap = bmesh.new()
    bmesh.ops.create_uvsphere(bm_cap, u_segments=24, v_segments=16, radius=1.0)
    del_v = []
    for v in bm_cap.verts:
        if v.co.z < -0.10 or (v.co.y < -0.58 and v.co.z < 0.38):
            del_v.append(v)
        else:
            v.co = Vector((cx + v.co.x * (rx * 1.01), cy + v.co.y * (ry * 1.01) + 0.012, cz + v.co.z * 0.094))
    bmesh.ops.delete(bm_cap, geom=del_v, context="VERTS")
    cm = bpy.data.meshes.new(f"{name_prefix}_HairCap")
    bm_cap.to_mesh(cm)
    bm_cap.free()
    cobj = bpy.data.objects.new(f"{name_prefix}_HairCap", cm)
    bpy.context.scene.collection.objects.link(cobj)
    cobj.data.materials.append(hair_mat)
    for p in cobj.data.polygons:
        p.use_smooth = True
    _attach_to_bone_rest(cobj, arm_obj, "head", (0, 0, 0))

    # 13 fileiras densas de tranças começando na linha natural da testa e descendo até a nuca (Ṣùkú real!)
    for row in range(-6, 7):
        curve = bpy.data.curves.new(f"{name_prefix}_Braid_{row}", type="CURVE")
        curve.dimensions = "3D"
        curve.bevel_depth = 0.0078
        curve.bevel_resolution = 4
        curve.use_fill_caps = True
        sp = curve.splines.new("NURBS")
        sp.points.add(8)
        lat = row * 0.19
        for pi in range(9):
            ft = pi / 8.0
            # Começa acima da testa (theta = 0.52 rad ~ 30° acima da horizontal frontal) até a nuca (2.95 rad)!
            theta = 0.52 + ft * 2.42
            conv = max(0.0, (ft - 0.55) / 0.45)
            ang_x = lat * (1.0 - 0.68 * conv)
            # Aderência elíptica exata ao crânio (sem franja projetada para frente!)
            sx = math.sin(ang_x) * (rx * 1.01) * math.sin(theta * 0.85 + 0.25)
            sy = cy + 0.008 - math.cos(theta) * (ry * 1.02) * math.cos(ang_x * 0.55)
            sz = cz + math.sin(theta) * 0.095 + (0.014 * (1.0 - abs(row) / 6.0) * math.sin(ft * math.pi))
            sp.points[pi].co = (cx + sx, sy, sz, 1.0)
            sp.points[pi].radius = 0.72 if pi in (0, 8) else 1.02
        sp.use_endpoint_u = True
        bobj = bpy.data.objects.new(f"{name_prefix}_Braid_{row}", curve)
        bpy.context.scene.collection.objects.link(bobj)
        bobj.data.materials.append(hair_mat)
        _attach_to_bone_rest(bobj, arm_obj, "head", (0, 0, 0))


def _build_warrior_turban(name_prefix, bl_verts, arm_obj, cloth_mat, indigo_mat):
    """Constrói turbante/touca guerreira Ẹṣọ́ bem assentada na cabeça (sem 'orelhas' flutuantes!)."""
    head_verts = [v for v in bl_verts[:13380] if v.z > max(p.z for p in bl_verts[:13380]) - 0.16]
    cx = sum(v.x for v in head_verts) / len(head_verts)
    cy = sum(v.y for v in head_verts) / len(head_verts)
    max_z = max(v.z for v in head_verts)
    cz = max_z - 0.085
    rx = max(abs(v.x - cx) for v in head_verts)
    ry = max(abs(v.y - cy) for v in head_verts)

    # Calota índigo cobrindo topo e nuca
    bm_cap = bmesh.new()
    bmesh.ops.create_uvsphere(bm_cap, u_segments=28, v_segments=16, radius=1.0)
    del_v = []
    for v in bm_cap.verts:
        if v.co.z < -0.05:
            del_v.append(v)
        else:
            v.co = Vector((cx + v.co.x * (rx * 1.12), cy + v.co.y * (ry * 1.10) + 0.008, cz + 0.015 + v.co.z * 0.095))
    bmesh.ops.delete(bm_cap, geom=del_v, context="VERTS")
    cm = bpy.data.meshes.new(f"{name_prefix}_TurbanCap")
    bm_cap.to_mesh(cm)
    bm_cap.free()
    cobj = bpy.data.objects.new(f"{name_prefix}_TurbanCap", cm)
    bpy.context.scene.collection.objects.link(cobj)
    cobj.data.materials.append(indigo_mat)
    for p in cobj.data.polygons:
        p.use_smooth = True
    _attach_to_bone_rest(cobj, arm_obj, "head", (0, 0, 0))

    # 3 voltas enroladas de pano de turbante abraçando a testa e o crânio (curvas 3D fechadas)
    for wi, (z_off, r_mult, tilt_y, mat_w) in enumerate((
        (0.018, 1.15, 0.016, cloth_mat),
        (0.044, 1.12, -0.012, indigo_mat),
        (0.068, 1.02, 0.010, cloth_mat),
    )):
        c = bpy.data.curves.new(f"{name_prefix}_TurbanWrap_{wi}", type="CURVE")
        c.dimensions = "3D"
        c.bevel_depth = 0.022
        c.bevel_resolution = 5
        sp = c.splines.new("NURBS")
        n_pts = 16
        sp.points.add(n_pts - 1)
        for pi in range(n_pts):
            a = (pi / n_pts) * math.pi * 2.0
            px = cx + math.sin(a) * (rx * r_mult)
            py = cy + 0.008 - math.cos(a) * (ry * r_mult)
            pz = cz + z_off + math.cos(a) * tilt_y + math.sin(a * 2.0) * 0.005
            sp.points[pi].co = (px, py, pz, 1.0)
            sp.points[pi].radius = 0.92 + 0.16 * math.cos(a)
        sp.use_cyclic_u = True
        wobj = bpy.data.objects.new(f"{name_prefix}_TurbanWrap_{wi}", c)
        bpy.context.scene.collection.objects.link(wobj)
        wobj.data.materials.append(mat_w)
        _attach_to_bone_rest(wobj, arm_obj, "head", (0, 0, 0))


def _build_ileke_necklaces(name_prefix, bl_verts, arm_obj, coral_mat, white_mat):
    """
    Constrói 4 voltas reais de contas Ìlẹ̀kẹ̀ (coral vermelho + marfim) apoiadas EXATAMENTE
    sobre a superfície frontal do peito e das clavículas (sem entrar na pele!).
    """
    neck_z = max(v.z for v in bl_verts[:13380]) - 0.285  # base do pescoço (~1.555 m)
    bm_red = bmesh.new()
    bm_wht = bmesh.new()

    strands = [
        (0.086, 0.048, 36, 0.0064),
        (0.106, 0.092, 44, 0.0068),
        (0.124, 0.142, 52, 0.0072),
        (0.140, 0.194, 60, 0.0076),
    ]
    for s_idx, (rad_x, drop, count, b_rad) in enumerate(strands):
        for i in range(count):
            a = (i / count) * math.pi * 2.0
            front_w = 0.5 + 0.5 * math.cos(a)  # 1 na frente (-Y), 0 atrás (+Y)
            bz = neck_z + 0.015 - drop * (front_w ** 1.25)
            rx_b, ry_b, cy_b = _slice_body_envelope(bl_verts, bz, z_band=0.03, x_limit=0.22)
            # Mantém cada conta 1,2 cm PARA FORA da pele, mas abaixo do manto diagonal (+3,6 cm)!
            bx = math.sin(a) * min(rad_x, rx_b + 0.012)
            u_norm = min(0.95, abs(bx) / max(0.04, rx_b + 0.012))
            depth_here = (ry_b + 0.014) * math.sqrt(max(0.05, 1.0 - u_norm * u_norm))
            by = cy_b - depth_here if math.cos(a) >= 0 else cy_b + depth_here * 0.92
            target_bm = bm_wht if ((i + s_idx) % 4 == 0) else bm_red
            ret = bmesh.ops.create_icosphere(target_bm, subdivisions=2, radius=b_rad)
            bmesh.ops.translate(target_bm, vec=(bx, by, bz), verts=ret["verts"])

    for suffix, bm_cur, mat_cur in (("Red", bm_red, coral_mat), ("White", bm_wht, white_mat)):
        m = bpy.data.meshes.new(f"{name_prefix}_Ileke{suffix}Mesh")
        bm_cur.to_mesh(m)
        bm_cur.free()
        o = bpy.data.objects.new(f"{name_prefix}_Ileke{suffix}", m)
        bpy.context.scene.collection.objects.link(o)
        o.data.materials.append(mat_cur)
        for p in o.data.polygons:
            p.use_smooth = True
        _attach_to_bone_rest(o, arm_obj, "spine_03", (0, 0, 0))


# =============================================================================
# PERSONAGEM 1: ALÁÀFIN ṢÀNGÓ (OLÚFÌRÀN — 1,84 m)
# =============================================================================
def build_alaafin_sango(location=(0, 0, 0), rot_z_deg=0.0, pose="royal_idle"):
    targets = [
        ("macrodetails/african-male-young.target.gz", 1.0),
        ("macrodetails/universal-male-young-maxmuscle-averageweight.target.gz", 0.72),
        ("macrodetails/height/male-young-maxmuscle-averageweight-maxheight.target.gz", 0.45),
        ("macrodetails/proportions/male-young-maxmuscle-averageweight-idealproportions.target.gz", 0.55),
    ]
    bl_verts, uvs, body_faces, body_face_uvs = _load_mpfb_base_and_morph(targets, target_height_m=1.84)
    skin_mat = make_african_skin_material("SangoAfricanSkinCycles", sweat_level=0.35, dust_level=0.10)
    arm_obj, body_obj, vg_map = _create_body_and_rig("Sango", bl_verts, uvs, body_faces, body_face_uvs, skin_mat)

    aso_mat = make_aso_oke_material("SangoAsoOke")
    indigo_mat = make_indigo_cloth_material("SangoIndigoTrim")
    coral_mat = make_coral_beads_material("SangoIlekeRed", white=False)
    white_mat = make_coral_beads_material("SangoIlekeWhite", white=True)
    brass_mat = make_brass_material("SangoBrassCuffs")
    leather_mat = make_leather_material("SangoSandalsLeather", dark=True)
    hair_mat = make_dark_hair_material("SangoBraidsHair")

    # 1. Saia real drapeada Aṣọ Òkè (envoltório contínuo de cintura até abaixo dos joelhos — ZERO leggings!)
    skirt_zs = [0.36 + i * (1.04 - 0.36) / 14.0 for i in range(15)]
    _build_draped_tube_garment(
        "SangoRoyalWrapper", bl_verts, body_obj, skirt_zs, aso_mat,
        segs=52, pad_x=0.024, pad_y=0.026,
        flare_fn=lambda vf, z: 0.055 * (1.0 - vf),  # alarga suavemente na barra!
        pleat_amp=0.011, pleat_freq=10, x_limit=0.25, thickness=0.008, subdivide=1
    )

    # 2. Cinturão plano de tecido dobrado (Aṣọ Òkè + índigo — ZERO boia inflável!) + dobra frontal
    sash_zs = [0.95 + i * (1.10 - 0.95) / 6.0 for i in range(7)]
    _build_draped_tube_garment(
        "SangoWaistSash", bl_verts, body_obj, sash_zs, indigo_mat,
        segs=48, pad_x=0.032, pad_y=0.034,
        flare_fn=lambda vf, z: 0.004 * math.sin(vf * math.pi),
        pleat_amp=0.003, pleat_freq=14, x_limit=0.23, thickness=0.008, subdivide=1
    )
    _build_waist_flap("SangoWaistFlap", bl_verts, body_obj, aso_mat, z_top=1.06, z_bot=0.58, side_x=0.085)

    # 3. Manto diagonal Aṣọ Òkè sobre o ombro esquerdo (deixando o ombro direito atlético descoberto!)
    _build_diagonal_shoulder_sash("SangoShoulderSash", bl_verts, body_obj, aso_mat)

    # 4. Colares reais de contas Ìlẹ̀kẹ̀ (4 voltas vermelho coral + marfim sobre o peito!)
    _build_ileke_necklaces("Sango", bl_verts, arm_obj, coral_mat, white_mat)

    # 5. Tranças reais Yorùbá (Ṣùkú) bem rentes ao crânio
    _build_skull_braids("Sango", bl_verts, arm_obj, hair_mat)

    # 6. Sandálias de couro real
    for side, fname in (("l", "foot_l"), ("r", "foot_r")):
        fb = arm_obj.data.bones.get(fname)
        if fb:
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(fb.head_local.x, fb.head_local.y - 0.05, 0.012))
            sole = bpy.context.active_object
            sole.name = f"SangoSandal_{side}"
            sole.scale = (0.105, 0.255, 0.020)
            sole.data.materials.append(leather_mat)
            _attach_to_bone_rest(sole, arm_obj, fname, sole.location)

    # 7. POSE NATURAL REAL (eixos de mundo exatos: +ry abaixa braço esq, -ry abaixa braço dir!)
    if pose == "royal_idle":
        _pose_bone_armature_euler(arm_obj, "upperarm_l", rx_deg=4, ry_deg=34, rz_deg=0)
        _pose_bone_armature_euler(arm_obj, "lowerarm_l", rx_deg=-10, ry_deg=6, rz_deg=-4)
        _pose_bone_armature_euler(arm_obj, "upperarm_r", rx_deg=-6, ry_deg=-30, rz_deg=0)
        _pose_bone_armature_euler(arm_obj, "lowerarm_r", rx_deg=-26, ry_deg=-4, rz_deg=6)
        _pose_bone_armature_euler(arm_obj, "thigh_l", rx_deg=0, ry_deg=-2, rz_deg=0)
        _pose_bone_armature_euler(arm_obj, "thigh_r", rx_deg=0, ry_deg=2, rz_deg=0)

    bpy.context.view_layer.update()

    # 8. Braçadeiras de latão alinhadas ao eixo real dos antebraços pós-pose!
    for side, bname in (("l", "lowerarm_l"), ("r", "lowerarm_r")):
        pb = arm_obj.pose.bones.get(bname)
        if pb:
            p0 = arm_obj.matrix_world @ pb.head
            p1 = arm_obj.matrix_world @ pb.tail
            cuff_pos = p0.lerp(p1, 0.80)
            axis_dir = (p1 - p0).normalized()
            rot_eul = axis_dir.to_track_quat("Z", "Y").to_euler()
            bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.040, depth=0.068, location=(0, 0, 0))
            cuff = bpy.context.active_object
            cuff.name = f"SangoCuff_{side}"
            cuff.data.materials.append(brass_mat)
            _attach_to_posed_bone(
                cuff, arm_obj, bname, cuff_pos,
                (math.degrees(rot_eul.x), math.degrees(rot_eul.y), math.degrees(rot_eul.z))
            )

    # 9. Oṣé Ṣàngó (machado duplo sagrado, ~0,50 m) empunhado com firmeza na mão direita!
    pb_hr = arm_obj.pose.bones.get("hand_r")
    if pb_hr:
        hand_pos = arm_obj.matrix_world @ pb_hr.head.lerp(pb_hr.tail, 0.55)
        ose = build_ose_sango(location=(0, 0, 0), scale=0.82)
        # Cabo centralizado exatamente na palma da mão, lâmina dupla erguida verticalmente à frente!
        _attach_to_posed_bone(ose, arm_obj, "hand_r", hand_pos + Vector((0.0, -0.02, -0.14)), (14, -10, -18))

    arm_obj.location = Vector(location)
    arm_obj.rotation_euler = Euler((0, 0, math.radians(rot_z_deg)), "XYZ")
    return arm_obj, body_obj


# =============================================================================
# PERSONAGEM 2: SOLDADO / GUERREIRO ẸṢỌ́ DE Ọ̀YỌ́ (PARAMETRIZÁVEL PARA TROPAS!)
# =============================================================================
def build_eso_soldier(location=(0, 0, 0), rot_z_deg=0.0, variant=0, pose="warrior_stand"):
    heights = [1.80, 1.76, 1.84, 1.79, 1.82]
    muscles = [0.68, 0.58, 0.78, 0.64, 0.72]
    h_m = heights[variant % len(heights)]
    mus = muscles[variant % len(muscles)]

    targets = [
        ("macrodetails/african-male-young.target.gz", 1.0),
        ("macrodetails/universal-male-young-maxmuscle-averageweight.target.gz", mus),
        ("macrodetails/height/male-young-maxmuscle-averageweight-maxheight.target.gz", 0.30 + (variant % 3) * 0.15),
    ]
    bl_verts, uvs, body_faces, body_face_uvs = _load_mpfb_base_and_morph(targets, target_height_m=h_m)
    skin_mat = make_african_skin_material(f"EsoSkin_{variant}", sweat_level=0.45, dust_level=0.22)
    arm_obj, body_obj, vg_map = _create_body_and_rig(f"EsoWarrior_{variant}", bl_verts, uvs, body_faces, body_face_uvs, skin_mat)

    lifidi_mat = make_quilted_lifidi_material(f"EsoLifidi_{variant}")
    leather_dark = make_leather_material(f"EsoLeather_{variant}", dark=True)
    leather_shield = make_leather_material(f"EsoShieldHide_{variant}", dark=False)
    indigo_mat = make_indigo_cloth_material(f"EsoIndigo_{variant}")
    wood_mat = make_carved_iroko_wood_material(f"EsoSpearWood_{variant}", polished_patina=False)
    iron_mat = make_forged_iron_material(f"EsoIron_{variant}")
    brass_mat = make_brass_material(f"EsoBrass_{variant}")

    # 1. Túnica acolchoada Lifidi contínua fechando suavemente até o pescoço (sem vão nem corte serrilhado!)
    tunic_zs = [0.56 + i * (1.525 - 0.56) / 18.0 for i in range(19)]
    _build_draped_tube_garment(
        f"EsoLifidiTunic_{variant}", bl_verts, body_obj, tunic_zs, lifidi_mat,
        segs=52, pad_x=0.024, pad_y=0.026,
        flare_fn=lambda vf, z: 0.065 * max(0.0, 0.55 - vf) - (0.045 * max(0.0, (vf - 0.88) / 0.12)),
        pleat_amp=0.005, pleat_freq=8, x_limit=0.22, thickness=0.014, subdivide=1
    )
    # Ombreira/gola reforçada em couro escuro cobrindo perfeitamente a transição pescoço-ombros!
    collar_zs = [1.46, 1.495, 1.535, 1.565]
    _build_draped_tube_garment(
        f"EsoLeatherCollar_{variant}", bl_verts, body_obj, collar_zs, leather_dark,
        segs=40, pad_x=0.028, pad_y=0.026,
        flare_fn=lambda vf, z: 0.045 * (1.0 - vf),
        pleat_amp=0.0, pleat_freq=4, x_limit=0.17, thickness=0.012, subdivide=1
    )
    # Mangas curtas acolchoadas Lifidi (apenas na porção do braço abaixo do ombro — sem borda serrilhada no topo!)
    _build_fitted_sleeve_or_pants(
        f"EsoSleeves_{variant}", body_obj, z_min=1.22, z_max=1.48, inflate_m=0.022, mat=lifidi_mat,
        mask_fn=lambda c: abs(c.x) >= 0.175 and abs(c.x) <= 0.36, subdivide=1
    )
    # Calças guerreiras índigo (Ṣòkòtò) da cintura até o tornozelo (sem buraco no joelho!)
    _build_fitted_sleeve_or_pants(
        f"EsoTrousers_{variant}", body_obj, z_min=0.12, z_max=0.92, inflate_m=0.016, mat=indigo_mat,
        mask_fn=lambda c: abs(c.x) < 0.24, subdivide=1
    )

    # 2. Faixa abdominal plana índigo + cinto largo de couro + bandoleira diagonal de couro com amuletos Tírà!
    sash_zs = [0.94 + i * (1.08 - 0.94) / 6.0 for i in range(7)]
    _build_draped_tube_garment(
        f"EsoIndigoSash_{variant}", bl_verts, body_obj, sash_zs, indigo_mat,
        segs=48, pad_x=0.036, pad_y=0.038,
        pleat_amp=0.002, pleat_freq=10, x_limit=0.24, thickness=0.008, subdivide=1
    )
    belt_zs = [0.985, 1.015, 1.045]
    _build_draped_tube_garment(
        f"EsoLeatherBelt_{variant}", bl_verts, body_obj, belt_zs, leather_dark,
        segs=48, pad_x=0.044, pad_y=0.046,
        pleat_amp=0.0, pleat_freq=4, x_limit=0.24, thickness=0.009, subdivide=0
    )
    # Amuletos de couro (Tírà) no peito — detalhe histórico inconfundível da cavalaria de Ọ̀yọ́!
    rx_ch, ry_ch, cy_ch = _slice_body_envelope(bl_verts, 1.28, z_band=0.04, x_limit=0.24)
    for ti, (tx, tz) in enumerate(((-0.075, 1.32), (0.0, 1.27), (0.075, 1.32))):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(tx, cy_ch - ry_ch - 0.044, tz))
        amulet = bpy.context.active_object
        amulet.name = f"EsoTiraAmulet_{variant}_{ti}"
        amulet.scale = (0.044, 0.018, 0.058)
        amulet.data.materials.append(leather_dark)
        _attach_to_bone_rest(amulet, arm_obj, "spine_03", amulet.location)

    # 3. Turbante / touca guerreira Ẹṣọ́ ajustada ao crânio
    _build_warrior_turban(f"Eso_{variant}", bl_verts, arm_obj, lifidi_mat, indigo_mat)

    # 4. Sandálias de couro
    for side, fname in (("l", "foot_l"), ("r", "foot_r")):
        fb = arm_obj.data.bones.get(fname)
        if fb:
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(fb.head_local.x, fb.head_local.y - 0.05, 0.012))
            sole = bpy.context.active_object
            sole.name = f"EsoSandal_{variant}_{side}"
            sole.scale = (0.105, 0.255, 0.020)
            sole.data.materials.append(leather_dark)
            _attach_to_bone_rest(sole, arm_obj, fname, sole.location)

    # 5. POSE FIRME DE GUERREIRO EM PRONTIDÃO (braços abaixados corretamente em eixos de mundo!)
    if pose == "warrior_stand":
        # Braço esquerdo (+X) abaixado com antebraço levemente à frente segurando o escudo vertical!
        _pose_bone_armature_euler(arm_obj, "upperarm_l", rx_deg=-6, ry_deg=32, rz_deg=0)
        _pose_bone_armature_euler(arm_obj, "lowerarm_l", rx_deg=-26, ry_deg=6, rz_deg=-10)
        # Braço direito (-X) segurando a lança Ọ̀kọ̀ apoiada no chão à frente/lado!
        _pose_bone_armature_euler(arm_obj, "upperarm_r", rx_deg=-12, ry_deg=-28, rz_deg=0)
        _pose_bone_armature_euler(arm_obj, "lowerarm_r", rx_deg=-38, ry_deg=-4, rz_deg=8)
        _pose_bone_armature_euler(arm_obj, "thigh_l", rx_deg=0, ry_deg=-3, rz_deg=0)
        _pose_bone_armature_euler(arm_obj, "thigh_r", rx_deg=0, ry_deg=3, rz_deg=0)

    bpy.context.view_layer.update()

    # 6. Lança longa de carga Ọ̀kọ̀ (3,10 m) apoiada no solo (Z=0) e passando EXATAMENTE na palma direita!
    spear_root = bpy.data.objects.new(f"EsoLance_{variant}", None)
    bpy.context.scene.collection.objects.link(spear_root)

    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.015, depth=2.66, location=(0, 0, 1.33))
    shaft = bpy.context.active_object
    shaft.parent = spear_root
    shaft.data.materials.append(wood_mat)

    # Anéis de latão prendendo a ponta
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.020, depth=0.08, location=(0, 0, 2.66))
    ferrule = bpy.context.active_object
    ferrule.parent = spear_root
    ferrule.data.materials.append(brass_mat)

    # Ponta em folha longa de ferro forjado (0,44 m -> total 3,10 m!)
    bm_sp = bmesh.new()
    bmesh.ops.create_cone(bm_sp, cap_ends=True, segments=8, radius1=0.044, radius2=0.002, depth=0.44)
    for v in bm_sp.verts:
        v.co = Vector((v.co.x * 1.10, v.co.y * 0.24, v.co.z + 2.88))
    spm = bpy.data.meshes.new(f"SpearTip_{variant}")
    bm_sp.to_mesh(spm)
    bm_sp.free()
    tip = bpy.data.objects.new(f"SpearTip_{variant}", spm)
    bpy.context.scene.collection.objects.link(tip)
    tip.parent = spear_root
    tip.data.materials.append(iron_mat)

    pb_hr = arm_obj.pose.bones.get("hand_r")
    if pb_hr:
        hr_pos = arm_obj.matrix_world @ pb_hr.head.lerp(pb_hr.tail, 0.50)
        # Base da lança toca Z=0 e o cabo passa exatamente na mão direita (inclinação leve 5°)!
        spear_base = Vector((hr_pos.x - 0.04, hr_pos.y - 0.02, 0.0))
        _attach_to_posed_bone(spear_root, arm_obj, "hand_r", spear_base, (4, 3, 0))

    # 7. Escudo circular de couro cru (0,72 m) VERTICAL na face externa do antebraço esquerdo!
    shield_root = bpy.data.objects.new(f"EsoShield_{variant}", None)
    bpy.context.scene.collection.objects.link(shield_root)
    bm_sh = bmesh.new()
    bmesh.ops.create_uvsphere(bm_sh, u_segments=36, v_segments=16, radius=0.36)
    for v in bm_sh.verts:
        if v.co.z < 0:
            v.co.z *= 0.10
        else:
            v.co.z *= 0.22
    shm = bpy.data.meshes.new(f"ShieldBody_{variant}")
    bm_sh.to_mesh(shm)
    bm_sh.free()
    sh_obj = bpy.data.objects.new(f"ShieldBody_{variant}", shm)
    bpy.context.scene.collection.objects.link(sh_obj)
    sh_obj.parent = shield_root
    sh_obj.data.materials.append(leather_shield)
    for p in sh_obj.data.polygons:
        p.use_smooth = True

    # Borda costurada de couro escuro ao redor do escudo
    bpy.ops.mesh.primitive_torus_add(major_radius=0.355, minor_radius=0.016, major_segments=36, minor_segments=10, location=(0, 0, 0.01))
    rim = bpy.context.active_object
    rim.parent = shield_root
    rim.data.materials.append(leather_dark)

    # Bossa central de ferro forjado
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=0.072, location=(0, 0, 0.075))
    boss = bpy.context.active_object
    boss.scale = (1.0, 1.0, 0.50)
    boss.parent = shield_root
    boss.data.materials.append(iron_mat)

    pb_ll = arm_obj.pose.bones.get("lowerarm_l")
    if pb_ll:
        ll_mid = arm_obj.matrix_world @ pb_ll.head.lerp(pb_ll.tail, 0.62)
        # Escudo em pé afastado +3,5 cm à frente do punho para os dedos nunca atravessarem a bossa!
        _attach_to_posed_bone(shield_root, arm_obj, "lowerarm_l", ll_mid + Vector((0.095, -0.075, 0.0)), (90, 0, -52))

    arm_obj.location = Vector(location)
    arm_obj.rotation_euler = Euler((0, 0, math.radians(rot_z_deg)), "XYZ")
    return arm_obj, body_obj

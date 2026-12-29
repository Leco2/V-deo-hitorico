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
from polyhaven_oyo import (
    PH_ROOT,
    _load_image,
    make_scratched_metal_ph_material,
    make_weathered_wood_ph_material,
    make_worn_leather_ph_material,
    make_woven_cloth_ph_material,
    polyhaven_ready,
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
    """Tecido Aṣọ Òkè tecido em tear manual: listras reais + Normal/Roughness 2K de `rough_linen`."""
    mat, nt, bsdf, _ = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")

    stripes = nt.nodes.new("ShaderNodeTexWave")
    stripes.wave_type = "BANDS"
    stripes.bands_direction = "X"
    stripes.inputs["Scale"].default_value = 18.0
    stripes.inputs["Distortion"].default_value = 0.30
    stripes.inputs["Detail"].default_value = 2.0
    nt.links.new(tc.outputs["UV"], stripes.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.28
    ramp.color_ramp.elements[0].color = (0.145, 0.014, 0.008, 1.0)  # carmim real de Ṣàngó profundo!
    e1 = ramp.color_ramp.elements.new(0.64)
    e1.color = (0.018, 0.028, 0.048, 1.0)  # índigo escuro Yorùbá
    ramp.color_ramp.elements[2].position = 0.86
    ramp.color_ramp.elements[2].color = (0.28, 0.145, 0.036, 1.0)  # fio ocre-dourado artesanal
    nt.links.new(stripes.outputs["Fac"], ramp.inputs["Fac"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.24
    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.72
    nt.links.new(ramp.outputs["Color"], mix_ao.inputs[6])
    nt.links.new(ao.outputs["AO"], mix_ao.inputs[7])

    linen_man = PH_ROOT / "textures" / "rough_linen" / "manifest.json"
    if linen_man.exists():
        maps = json.loads(linen_man.read_text(encoding="utf-8"))
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (7.5, 7.5, 7.5)
        nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
        if "Diffuse" in maps:
            td = nt.nodes.new("ShaderNodeTexImage")
            td.image = _load_image(PH_ROOT / maps["Diffuse"], "sRGB")
            nt.links.new(mp.outputs["Vector"], td.inputs["Vector"])
            m_tx = nt.nodes.new("ShaderNodeMix")
            m_tx.data_type = "RGBA"
            m_tx.blend_type = "MULTIPLY"
            m_tx.inputs["Factor"].default_value = 0.65
            nt.links.new(mix_ao.outputs[2], m_tx.inputs[6])
            nt.links.new(td.outputs["Color"], m_tx.inputs[7])
            nt.links.new(m_tx.outputs[2], bsdf.inputs["Base Color"])
        else:
            nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])
        set_input(bsdf, "Roughness", 0.94)
        if "nor_gl" in maps:
            tn = nt.nodes.new("ShaderNodeTexImage")
            tn.image = _load_image(PH_ROOT / maps["nor_gl"], "Non-Color")
            nt.links.new(mp.outputs["Vector"], tn.inputs["Vector"])
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nm.inputs["Strength"].default_value = 1.65
            nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
            nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    else:
        nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])
        set_input(bsdf, "Roughness", 0.94)

    set_input(bsdf, "Specular IOR Level", 0.06)
    set_input(bsdf, "Coat Weight", 0.0)
    set_input(bsdf, "Sheen Weight", 0.14)
    set_input(bsdf, "Sheen Roughness", 0.80)
    return mat


def make_quilted_lifidi_material(name="LifidiArmorCycles"):
    """Armadura acolchoada Lifidi: trama grossa 2K real (`hessian_380`) + canais matelassados + poeira de batalha!"""
    mat, nt, bsdf, _ = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")

    channels = nt.nodes.new("ShaderNodeTexWave")
    channels.wave_type = "BANDS"
    channels.bands_direction = "X"
    channels.wave_profile = "SIN"
    channels.inputs["Scale"].default_value = 14.0
    channels.inputs["Distortion"].default_value = 0.45
    channels.inputs["Detail"].default_value = 2.0
    nt.links.new(tc.outputs["UV"], channels.inputs["Vector"])

    stitch_h = nt.nodes.new("ShaderNodeTexWave")
    stitch_h.wave_type = "BANDS"
    stitch_h.bands_direction = "Y"
    stitch_h.inputs["Scale"].default_value = 7.0
    stitch_h.inputs["Distortion"].default_value = 0.35
    nt.links.new(tc.outputs["UV"], stitch_h.inputs["Vector"])

    dirt = nt.nodes.new("ShaderNodeTexNoise")
    dirt.inputs["Scale"].default_value = 4.5
    dirt.inputs["Detail"].default_value = 8.0
    nt.links.new(tc.outputs["Object"], dirt.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.095, 0.056, 0.028, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.215, 0.138, 0.074, 1.0)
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

    quilt_mix = nt.nodes.new("ShaderNodeMath")
    quilt_mix.operation = "MULTIPLY_ADD"
    quilt_mix.inputs[1].default_value = 0.78
    nt.links.new(channels.outputs["Fac"], quilt_mix.inputs[0])
    nt.links.new(stitch_h.outputs["Fac"], quilt_mix.inputs[2])

    b_quilt = nt.nodes.new("ShaderNodeBump")
    b_quilt.inputs["Strength"].default_value = 0.45
    b_quilt.inputs["Distance"].default_value = 0.0065
    nt.links.new(quilt_mix.outputs["Value"], b_quilt.inputs["Height"])

    hess_man = PH_ROOT / "textures" / "hessian_380" / "manifest.json"
    if hess_man.exists():
        maps = json.loads(hess_man.read_text(encoding="utf-8"))
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (5.5, 5.5, 5.5)
        nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
        if "Diffuse" in maps:
            td = nt.nodes.new("ShaderNodeTexImage")
            td.image = _load_image(PH_ROOT / maps["Diffuse"], "sRGB")
            nt.links.new(mp.outputs["Vector"], td.inputs["Vector"])
            m_tx = nt.nodes.new("ShaderNodeMix")
            m_tx.data_type = "RGBA"
            m_tx.blend_type = "MULTIPLY"
            m_tx.inputs["Factor"].default_value = 0.55
            nt.links.new(mix_ao.outputs[2], m_tx.inputs[6])
            nt.links.new(td.outputs["Color"], m_tx.inputs[7])
            nt.links.new(m_tx.outputs[2], bsdf.inputs["Base Color"])
        else:
            nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])
        if "nor_gl" in maps:
            tn = nt.nodes.new("ShaderNodeTexImage")
            tn.image = _load_image(PH_ROOT / maps["nor_gl"], "Non-Color")
            nt.links.new(mp.outputs["Vector"], tn.inputs["Vector"])
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nm.inputs["Strength"].default_value = 1.50
            nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
            nt.links.new(nm.outputs["Normal"], b_quilt.inputs["Normal"])
    else:
        nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])

    set_input(bsdf, "Roughness", 0.96)
    set_input(bsdf, "Specular IOR Level", 0.06)
    set_input(bsdf, "Coat Weight", 0.0)
    set_input(bsdf, "Sheen Weight", 0.14)
    set_input(bsdf, "Sheen Roughness", 0.80)
    nt.links.new(b_quilt.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_animal_pelt_material(name="AnimalPeltFurCycles", texture_filename="leopard_pelt_oyo.png"):
    """Material de pele animal real com padrão de pelagem (Awọ Ẹkùn leopardo ou cabra/antílope) + raiz escura / ponta iluminada para pelos 3D no Cycles!"""
    mat, nt, bsdf, _ = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tpath = PROJECT_ROOT / "assets_3d" / "textures_custom" / texture_filename
    if tpath.exists():
        ti = nt.nodes.new("ShaderNodeTexImage")
        ti.image = _load_image(tpath, "sRGB")
        nt.links.new(tc.outputs["UV"], ti.inputs["Vector"])

        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = 0.16
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        mx.blend_type = "MULTIPLY"
        mx.inputs["Factor"].default_value = 0.62
        nt.links.new(ti.outputs["Color"], mx.inputs[6])
        nt.links.new(ao.outputs["AO"], mx.inputs[7])

        # Gradiente raiz->ponta real (Hair Info Intercept): subpelo profundo + pontas quentes (ZERO cinza lavado!)
        hi = nt.nodes.new("ShaderNodeHairInfo")
        hr = nt.nodes.new("ShaderNodeValToRGB")
        hr.color_ramp.elements[0].position = 0.0
        hr.color_ramp.elements[0].color = (0.48, 0.44, 0.40, 1.0)
        hr.color_ramp.elements[1].position = 1.0
        hr.color_ramp.elements[1].color = (1.12, 1.06, 0.96, 1.0)
        nt.links.new(hi.outputs["Intercept"], hr.inputs["Fac"])

        mh = nt.nodes.new("ShaderNodeMix")
        mh.data_type = "RGBA"
        mh.blend_type = "MULTIPLY"
        mh.inputs["Factor"].default_value = 0.88
        nt.links.new(mx.outputs[2], mh.inputs[6])
        nt.links.new(hr.outputs["Color"], mh.inputs[7])
        nt.links.new(mh.outputs[2], bsdf.inputs["Base Color"])
    else:
        set_input(bsdf, "Base Color", (0.22, 0.12, 0.05, 1.0))

    set_input(bsdf, "Roughness", 0.82)
    set_input(bsdf, "Specular IOR Level", 0.16)
    set_input(bsdf, "Coat Weight", 0.0)
    set_input(bsdf, "Sheen Weight", 0.12)
    set_input(bsdf, "Sheen Roughness", 0.74)
    set_input(bsdf, "Sheen Tint", (0.45, 0.30, 0.18, 1.0))

    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 85.0
    n.inputs["Detail"].default_value = 10.0
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = 0.65
    b.inputs["Distance"].default_value = 0.006
    nt.links.new(n.outputs["Fac"], b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _add_cycles_fur(
    obj,
    hair_length=0.032,
    count=1400,
    child_count=20,
    clump=0.40,
    rough=0.014,
    root_r=0.0011,
    align_dir=(0.0, 0.0, -1.0),
    density_vg=None,
):
    """
    Adiciona PELUGEM REAL 3D (Hair Particle System calibrado milimetricamente no Blender 5.2 Cycles!).
    IMPORTANTE:
    - `radius_scale = 1.0` (evita default 0.01 que deixava pelos invisíveis!)
    - `use_modifier_stack = True` e inserido ANTES do `ClothThick` (Solidify), assim os pelos acompanham
      100% a pose da Armature e nascem APENAS na face externa da pele animal (zero pelo entrando no corpo!)
    - Em `use_advanced_hair = True`, deslocamento por segmento = `normal * normal_factor + object_align_factor`,
      portanto escalamos ambos por `s = hair_length / (hair_step * 0.80)` com `normal > gravity` para nunca atravessar o couro!
    """
    mod = obj.modifiers.new("AnimalFur3D", "PARTICLE_SYSTEM")
    ps = obj.particle_systems[-1]
    st = ps.settings
    st.type = "HAIR"
    st.use_modifier_stack = True
    st.count = int(count)
    steps = 4
    st.hair_step = steps
    st.hair_length = float(hair_length)
    st.use_advanced_hair = True

    # Calibração exata verificada no Blender 5.2: normal > gravity garante pelugem cheia até no topo dos ombros!
    s = float(hair_length) / (steps * 0.80)
    st.normal_factor = s * 0.72
    st.object_align_factor = (
        float(align_dir[0]) * s * 0.34,
        float(align_dir[1]) * s * 0.34,
        float(align_dir[2]) * s * 0.34,
    )
    st.factor_random = s * 0.16
    st.length_random = 0.34

    # Espessura física real em metros (radius_scale=1.0 -> root_r = 1.1 mm afinando até 0.20 mm na ponta!)
    st.radius_scale = 1.0
    st.root_radius = float(root_r)
    st.tip_radius = float(root_r * 0.18)
    st.use_close_tip = True

    # Filhos interpolados para densidade rica de pelagem real (~25k-40k fios visíveis no Cycles!)
    st.child_type = "INTERPOLATED"
    st.rendered_child_count = int(child_count)
    if hasattr(st, "child_percent"):
        st.child_percent = min(10, int(child_count))
    elif hasattr(st, "child_nbr"):
        st.child_nbr = min(8, int(child_count))
    st.clump_factor = float(clump)
    st.roughness_1 = float(rough * 0.55)
    st.roughness_2 = float(rough * 0.35)
    st.roughness_endpoint = float(rough)

    if density_vg:
        ps.vertex_group_density = density_vg

    # Garante ordem de stack: Armature -> Subsurf -> AnimalFur3D -> ClothThick (Solidify)
    if "ClothThick" in obj.modifiers:
        cloth_idx = list(obj.modifiers).index(obj.modifiers["ClothThick"])
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_move_to_index(modifier=mod.name, index=cloth_idx)

    return ps


def make_leather_material(name="WeatheredLeatherCycles", dark=True):
    if polyhaven_ready():
        return make_worn_leather_ph_material(name=name, dark=dark)
    mat, nt, bsdf, _ = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 22.0
    n.inputs["Detail"].default_value = 10.0
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
    set_input(bsdf, "Base Color", (0.06, 0.03, 0.015, 1.0) if dark else (0.20, 0.10, 0.05, 1.0))
    set_input(bsdf, "Roughness", 0.58)
    return mat


def make_indigo_cloth_material(name="IndigoSlateSashCycles"):
    if polyhaven_ready() and (PH_ROOT / "textures" / "rough_linen" / "manifest.json").exists():
        return make_woven_cloth_ph_material(name=name, asset_id="rough_linen", tint_rgb=(0.032, 0.056, 0.095))
    mat, nt, bsdf, _ = _new_mat(name)
    set_input(bsdf, "Base Color", (0.028, 0.048, 0.082, 1.0))
    set_input(bsdf, "Roughness", 0.94)
    set_input(bsdf, "Specular IOR Level", 0.07)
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
    if polyhaven_ready():
        return make_scratched_metal_ph_material(name=name, brass=True)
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


def _load_mhclo_facial_proxy(name, mhclo_path: Path, png_path: Path, bl_verts, arm_obj, tint=(0.08, 0.06, 0.05)):
    """Carrega sobrancelhas ou cílios reais do MakeHuman (.mhclo + .obj + alpha .png) ajustados milimetricamente à face!"""
    if not mhclo_path.exists() or not png_path.exists():
        return None
    obj_path = mhclo_path.parent / mhclo_path.with_suffix(".obj").name
    if not obj_path.exists():
        return None

    uvs, faces, face_uvs = [], [], []
    with open(obj_path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            if line.startswith("vt "):
                p = line.split()
                uvs.append((float(p[1]), float(p[2])))
            elif line.startswith("f "):
                toks = line.split()[1:]
                fv, fvt = [], []
                for tok in toks:
                    parts = tok.split("/")
                    fv.append(int(parts[0]) - 1)
                    fvt.append(int(parts[1]) - 1 if len(parts) > 1 and parts[1] else 0)
                faces.append(tuple(fv))
                face_uvs.append(tuple(fvt))

    # Escala real do rosto em coordenadas Blender para offsets (.mhclo usa eixos MakeHuman: +X, +Y cima, +Z frente)
    xs_scale = ys_scale = zs_scale = 0.1
    fitted_verts = []
    in_verts = False
    with open(mhclo_path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            p = s.split()
            if p[0] == "x_scale" and len(p) >= 4:
                xs_scale = abs(bl_verts[int(p[1])].x - bl_verts[int(p[2])].x) / max(1e-5, float(p[3]))
            elif p[0] == "y_scale" and len(p) >= 4:
                ys_scale = abs(bl_verts[int(p[1])].z - bl_verts[int(p[2])].z) / max(1e-5, float(p[3]))
            elif p[0] == "z_scale" and len(p) >= 4:
                zs_scale = abs(bl_verts[int(p[1])].y - bl_verts[int(p[2])].y) / max(1e-5, float(p[3]))
            elif p[0] == "verts":
                in_verts = True
            elif in_verts:
                if len(p) >= 9:
                    v0, v1, v2 = int(p[0]), int(p[1]), int(p[2])
                    w0, w1, w2 = float(p[3]), float(p[4]), float(p[5])
                    ox, oy, oz = float(p[6]), float(p[7]), float(p[8])
                    base_pt = bl_verts[v0] * w0 + bl_verts[v1] * w1 + bl_verts[v2] * w2
                    # Converte offset MakeHuman (+X, +Y cima, +Z frente) -> Blender (+X, -Y frente, +Z cima)
                    fitted_verts.append(base_pt + Vector((ox * xs_scale, -oz * zs_scale - 0.0006, oy * ys_scale)))
                elif len(p) == 1:
                    fitted_verts.append(bl_verts[int(p[0])].copy())

    if not fitted_verts or not faces:
        return None
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.from_pydata([tuple(v) for v in fitted_verts], [], faces)
    uv_layer = mesh.uv_layers.new(name="UVMap")
    for poly, fuv in zip(mesh.polygons, face_uvs):
        for li, ui in zip(poly.loop_indices, fuv):
            if 0 <= ui < len(uvs):
                uv_layer.data[li].uv = uvs[ui]
    mesh.update()
    for poly in mesh.polygons:
        poly.use_smooth = True

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)

    mat, nt, bsdf, _ = _new_mat(f"{name}_Mat")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ti = nt.nodes.new("ShaderNodeTexImage")
    ti.image = _load_image(png_path, "sRGB")
    nt.links.new(tc.outputs["UV"], ti.inputs["Vector"])

    mt = nt.nodes.new("ShaderNodeMix")
    mt.data_type = "RGBA"
    mt.blend_type = "MULTIPLY"
    mt.inputs["Factor"].default_value = 0.85
    nt.links.new(ti.outputs["Color"], mt.inputs[6])
    mt.inputs[7].default_value = (*tint, 1.0)
    nt.links.new(mt.outputs[2], bsdf.inputs["Base Color"])
    if "Alpha" in bsdf.inputs:
        nt.links.new(ti.outputs["Alpha"], bsdf.inputs["Alpha"])
    set_input(bsdf, "Roughness", 0.72)
    obj.data.materials.append(mat)
    _attach_to_bone_rest(obj, arm_obj, "head", (0, 0, 0))
    return obj


def _load_mhclo_eyes_highpoly(name, mhclo_path: Path, png_path: Path, bl_verts, arm_obj):
    """
    Carrega os globos oculares high-poly oficiais do MakeHuman (`high-poly.mhclo` + `brown_eye.png`)
    com íris fibrosa castanha, capilares sutis na esclera, sombra AO natural das pálpebras e
    córnea física brilhante (IOR 1.38) — elimina 100% o olhar de boneco!
    """
    if not mhclo_path.exists() or not png_path.exists():
        return None
    obj_path = mhclo_path.parent / mhclo_path.with_suffix(".obj").name
    if not obj_path.exists():
        return None

    uvs, faces, face_uvs = [], [], []
    with open(obj_path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            if line.startswith("vt "):
                p = line.split()
                uvs.append((float(p[1]), float(p[2])))
            elif line.startswith("f "):
                toks = line.split()[1:]
                fv, fvt = [], []
                for tok in toks:
                    parts = tok.split("/")
                    fv.append(int(parts[0]) - 1)
                    fvt.append(int(parts[1]) - 1 if len(parts) > 1 and parts[1] else 0)
                faces.append(tuple(fv))
                face_uvs.append(tuple(fvt))

    xs_scale = ys_scale = zs_scale = 0.1
    fitted_verts = []
    in_verts = False
    with open(mhclo_path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            p = s.split()
            if p[0] == "x_scale" and len(p) >= 4:
                xs_scale = abs(bl_verts[int(p[1])].x - bl_verts[int(p[2])].x) / max(1e-5, float(p[3]))
            elif p[0] == "y_scale" and len(p) >= 4:
                ys_scale = abs(bl_verts[int(p[1])].z - bl_verts[int(p[2])].z) / max(1e-5, float(p[3]))
            elif p[0] == "z_scale" and len(p) >= 4:
                zs_scale = abs(bl_verts[int(p[1])].y - bl_verts[int(p[2])].y) / max(1e-5, float(p[3]))
            elif p[0] == "verts":
                in_verts = True
            elif in_verts:
                if len(p) >= 9:
                    v0, v1, v2 = int(p[0]), int(p[1]), int(p[2])
                    w0, w1, w2 = float(p[3]), float(p[4]), float(p[5])
                    ox, oy, oz = float(p[6]), float(p[7]), float(p[8])
                    base_pt = bl_verts[v0] * w0 + bl_verts[v1] * w1 + bl_verts[v2] * w2
                    fitted_verts.append(base_pt + Vector((ox * xs_scale, -oz * zs_scale, oy * ys_scale)))
                elif len(p) == 1:
                    fitted_verts.append(bl_verts[int(p[0])].copy())

    if not fitted_verts or not faces:
        return None
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.from_pydata([tuple(v) for v in fitted_verts], [], faces)
    uv_layer = mesh.uv_layers.new(name="UVMap")
    for poly, fuv in zip(mesh.polygons, face_uvs):
        for li, ui in zip(poly.loop_indices, fuv):
            if 0 <= ui < len(uvs):
                uv_layer.data[li].uv = uvs[ui]
    mesh.update()
    for poly in mesh.polygons:
        poly.use_smooth = True

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)

    # SLOT 0: Globo interno real (íris castanha fibrosa + esclera natural com leve AO da pálpebra!)
    mat, nt, bsdf, _ = _new_mat(f"{name}_IrisScleraMat")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ti = nt.nodes.new("ShaderNodeTexImage")
    ti.image = _load_image(png_path, "sRGB")
    nt.links.new(tc.outputs["UV"], ti.inputs["Vector"])

    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Saturation"].default_value = 1.08
    hsv.inputs["Value"].default_value = 0.86
    nt.links.new(ti.outputs["Color"], hsv.inputs["Color"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.012
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    mx.blend_type = "MULTIPLY"
    mx.inputs["Factor"].default_value = 0.32
    nt.links.new(hsv.outputs["Color"], mx.inputs[6])
    nt.links.new(ao.outputs["AO"], mx.inputs[7])
    nt.links.new(mx.outputs[2], bsdf.inputs["Base Color"])

    set_input(bsdf, "Roughness", 0.14)
    set_input(bsdf, "Specular IOR Level", 0.45)
    set_input(bsdf, "Subsurface Weight", 0.04)
    set_input(bsdf, "Subsurface Scale", 0.002)

    # SLOT 1: Córnea externa CRISTALINA TRANSPARENTE (490 faces) — reflexo úmido Fresnel IOR 1.38 + ZERO sombra bloqueando a íris!
    cmat = bpy.data.materials.new(f"{name}_CorneaGlassMat")
    if hasattr(cmat, "use_nodes"):
        cmat.use_nodes = True
    cnt = cmat.node_tree
    cnt.nodes.clear()
    c_out = cnt.nodes.new("ShaderNodeOutputMaterial")
    c_tr = cnt.nodes.new("ShaderNodeBsdfTransparent")
    c_tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    c_gl = cnt.nodes.new("ShaderNodeBsdfGlossy")
    c_gl.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    c_gl.inputs["Roughness"].default_value = 0.015
    c_fr = cnt.nodes.new("ShaderNodeFresnel")
    c_fr.inputs["IOR"].default_value = 1.38
    c_mix1 = cnt.nodes.new("ShaderNodeMixShader")
    cnt.links.new(c_fr.outputs["Fac"], c_mix1.inputs["Fac"])
    cnt.links.new(c_tr.outputs["BSDF"], c_mix1.inputs[1])
    cnt.links.new(c_gl.outputs["BSDF"], c_mix1.inputs[2])
    c_lp = cnt.nodes.new("ShaderNodeLightPath")
    c_mix2 = cnt.nodes.new("ShaderNodeMixShader")
    cnt.links.new(c_lp.outputs["Is Shadow Ray"], c_mix2.inputs["Fac"])
    cnt.links.new(c_mix1.outputs["Shader"], c_mix2.inputs[1])
    cnt.links.new(c_tr.outputs["BSDF"], c_mix2.inputs[2])
    cnt.links.new(c_mix2.outputs["Shader"], c_out.inputs["Surface"])

    obj.data.materials.append(mat)
    obj.data.materials.append(cmat)

    # Separa as 490 faces da córnea (UV no círculo branco u > 0.82, v < 0.20) das 530 faces da íris/esclera!
    for poly in mesh.polygons:
        is_cornea = any(
            uv_layer.data[li].uv[0] > 0.82 and uv_layer.data[li].uv[1] < 0.20
            for li in poly.loop_indices
        )
        poly.material_index = 1 if is_cornea else 0

    _attach_to_bone_rest(obj, arm_obj, "head", (0, 0, 0))
    return obj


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
    sub.render_levels = 2

    # OLHOS HIGH-POLY OFICIAIS MAKEHUMAN (`high-poly.mhclo` + `brown_eye.png` com íris fibrosa, capilares,
    # sombra AO da pálpebra superior e verniz físico de córnea úmida — ZERO cara de olho de boneco!)
    mh_sys = PROJECT_ROOT / "assets_3d" / "mpfb2_skins" / "makehuman_system_assets"
    eye_mhclo = mh_sys / "eyes" / "high-poly" / "high-poly.mhclo"
    eye_png = mh_sys / "eyes" / "materials" / "brown_eye.png"
    eye_obj = _load_mhclo_eyes_highpoly(f"{name_prefix}_EyesHighPoly", eye_mhclo, eye_png, bl_verts, arm_obj)
    if eye_obj is None:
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

    # Cílios reais CC0 (removidas as sobrancelhas 2D de cartão pois agora o rosto 4K tem sobrancelhas fotográficas reais!)
    _load_mhclo_facial_proxy(
        f"{name_prefix}_Eyelashes",
        mh_sys / "eyelashes" / "eyelashes02" / "eyelashes02.mhclo",
        mh_sys / "eyelashes" / "eyelashes02" / "eyelashes02.png",
        bl_verts, arm_obj, tint=(0.022, 0.018, 0.015),
    )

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

    if subdivide > 0:
        sub = obj.modifiers.new("Subsurf", "SUBSURF")
        sub.levels = subdivide
        sub.render_levels = subdivide

    if thickness > 0.0:
        sol = obj.modifiers.new("ClothThick", "SOLIDIFY")
        sol.thickness = thickness
        sol.offset = 1.0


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


def _build_diagonal_shoulder_sash(name, bl_verts, body_obj, mat, half_w=0.115, clearance=0.022, jagged=True):
    """
    Constrói manto real de PELE DE LEOPARDO (Awọ Ẹkùn) colado anatomicamente sobre o ombro esquerdo (+X)
    e torso via `body_obj.closest_point_on_mesh()` (ZERO vão flutuante de lado!) com UV 1:1 para rosetas redondas!
    """
    bpy.context.view_layer.update()
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    n_u = 52
    n_w = 12
    grid = []
    for iu in range(n_u):
        t = iu / n_u
        ang = t * math.pi * 2.0
        s = math.sin(ang)
        c = math.cos(ang)
        z_c = 1.29 + 0.255 * s
        x_c = 0.025 + 0.145 * s
        rx0, ry0, cy = _slice_body_envelope(bl_verts, min(1.50, max(1.03, z_c)), z_band=0.04, x_limit=0.24)
        y_probe = cy - c * (ry0 + 0.14)
        z_bump = max(0.0, s - 0.70) * 0.11
        center = Vector((x_c, y_probe, z_c + z_bump))

        w_here = half_w * (1.0 + 0.18 * math.sin(ang * 2.0 + 0.6) + (0.10 * math.sin(ang * 7.0) if jagged else 0.0))
        row = []
        for iw in range(n_w):
            wf = (iw / (n_w - 1) - 0.5) * 2.0
            dx = wf * w_here * 0.62 * (1.0 - 0.28 * abs(s))
            dz = -wf * w_here * 0.76 * (1.0 - 0.34 * abs(s))
            cand = center + Vector((dx, 0.0, dz))
            ok, hit_pt, hit_nrm, _ = body_obj.closest_point_on_mesh(cand)
            if ok and hit_nrm.length > 1e-4:
                # Mais alto (+2,4 cm) no peito superior sobre as contas Ìlẹ̀kẹ̀; justo (+1,4 cm) nas costas e cintura!
                front_chest = max(0.0, c) * max(0.0, (hit_pt.z - 1.28) / 0.25)
                off = clearance * (0.68 + 0.52 * min(1.0, front_chest))
                fold = math.sin(wf * math.pi * 2.5 + ang * 3.0) * 0.003
                p = hit_pt + hit_nrm.normalized() * (off + fold)
            else:
                p = center + Vector((dx, 0.0, dz))
            row.append(bm.verts.new(p))
        grid.append(row)

    for iu in range(n_u):
        inext = (iu + 1) % n_u
        # Proporção UV 1:1 (largura ~0,24 m x perímetro ~1,35 m -> v*2.8 vs u*0.50 = rosetas REDONDAS!)
        v0 = (iu / n_u) * 2.8
        v1 = ((iu + 1) / n_u) * 2.8
        for iw in range(n_w - 1):
            u0 = 0.25 + (iw / (n_w - 1)) * 0.50
            u1 = 0.25 + ((iw + 1) / (n_w - 1)) * 0.50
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
    _bind_mesh_to_body_rig(obj, body_obj, thickness=0.008, subdivide=1)
    return obj


def _build_shaggy_shoulder_pelt(name, bl_verts, body_obj, mat, leather_mat=None):
    """
    Constrói manto anatômico de PELE ANIMAL COM PELUGEM (cabra/antílope/boi africano) moldado
    justo desde a base do pescoço até os ombros inclinados e peito/costas via `closest_point_on_mesh()`
    (ZERO gola quadrada flutuante!) + amarração de couro escuro no pescoço!
    """
    bpy.context.view_layer.update()
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    segs = 60
    # De baixo (barra rasgada ~1,26 m) até o colar justo na base do pescoço (~1,53 m)
    rows_spec = [
        (0.00, 1.25, 0.29, 0.036),
        (0.18, 1.32, 0.28, 0.032),
        (0.38, 1.39, 0.26, 0.026),
        (0.58, 1.45, 0.24, 0.022),
        (0.76, 1.49, 0.19, 0.018),
        (0.90, 1.52, 0.13, 0.015),
        (1.00, 1.54, 0.085, 0.012),
    ]
    rings = []
    for vf, z_base, rad_probe, off_m in rows_spec:
        ring = []
        for si in range(segs):
            ang = (si / segs) * math.pi * 2.0
            # Borda inferior orgânica de pele animal (ponta no peito e costas, mais curta nas laterais)
            edge_drop = (0.055 * math.cos(ang * 2.0) + 0.022 * math.sin(ang * 5.0 + 0.7)) * (1.0 - vf)
            z_here = z_base - edge_drop
            # Sonda externa apontada para a superfície real do pescoço/trapézio/ombros/peito!
            px = math.sin(ang) * (rad_probe + 0.14)
            py = -math.cos(ang) * (rad_probe * 0.78 + 0.14) - 0.01
            cand = Vector((px, py, z_here))
            ok, hit_pt, hit_nrm, _ = body_obj.closest_point_on_mesh(cand)
            if ok and hit_nrm.length > 1e-4:
                # Limita a extensão lateral para cobrir deltoides sem prender nos cotovelos
                wrinkle = math.sin(ang * 8.0 + vf * 2.0) * 0.005 * (1.0 - vf)
                p = hit_pt + hit_nrm.normalized() * (off_m + wrinkle)
                # Garante que o colar superior (vf >= 0.90) abrace rente o pescoço!
                if vf >= 0.88:
                    p.z = max(p.z, z_here - 0.01)
            else:
                p = Vector((math.sin(ang) * rad_probe, -math.cos(ang) * rad_probe * 0.7, z_here))
            ring.append(bm.verts.new(p))
        rings.append(ring)

    for ri in range(len(rows_spec) - 1):
        v0 = ri / (len(rows_spec) - 1)
        v1 = (ri + 1) / (len(rows_spec) - 1)
        for si in range(segs):
            sn = (si + 1) % segs
            f = bm.faces.new((rings[ri][si], rings[ri][sn], rings[ri + 1][sn], rings[ri + 1][si]))
            for lp, uv in zip(f.loops, ((si / segs * 2.0, v0), ((si + 1) / segs * 2.0, v0), ((si + 1) / segs * 2.0, v1), (si / segs * 2.0, v1))):
                lp[uv_layer].uv = uv

    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    _bind_mesh_to_body_rig(obj, body_obj, thickness=0.009, subdivide=1)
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
            # Winding voltado para -Y (frente/fora do corpo) para que a pelugem 3D cresça para FORA!
            f = bm.faces.new((grid[iz][ix], grid[iz + 1][ix], grid[iz + 1][ix + 1], grid[iz][ix + 1]))
            for lp, uv in zip(
                f.loops,
                (
                    ((ix / (n_x - 1)) * 0.45, iz / (n_z - 1)),
                    ((ix / (n_x - 1)) * 0.45, (iz + 1) / (n_z - 1)),
                    (((ix + 1) / (n_x - 1)) * 0.45, (iz + 1) / (n_z - 1)),
                    (((ix + 1) / (n_x - 1)) * 0.45, iz / (n_z - 1)),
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


def _build_twisted_braid_tube(bm, pts, r_start=0.0082, r_end=0.0052, segs=8, twists=16.0):
    """Adiciona uma trança 3D longa real de 3 pontas entrelaçadas (perfil trilobado helicoidal) ao BMesh!"""
    if len(pts) < 3:
        return
    rings = []
    n_pts = len(pts)
    prev_t = (pts[1] - pts[0]).normalized()
    up_ref = Vector((0.0, 0.0, 1.0)) if abs(prev_t.z) < 0.85 else Vector((1.0, 0.0, 0.0))
    cur_n = prev_t.cross(up_ref).normalized()
    for i, p in enumerate(pts):
        f = i / max(1, n_pts - 1)
        if i == 0:
            tang = (pts[1] - pts[0]).normalized()
        elif i == n_pts - 1:
            tang = (pts[-1] - pts[-2]).normalized()
        else:
            tang = (pts[i + 1] - pts[i - 1]).normalized()
        if tang.length < 1e-6:
            tang = prev_t
        # Transporte paralelo do frame (evita torções súbitas!)
        cur_n = (cur_n - tang * cur_n.dot(tang))
        if cur_n.length < 1e-5:
            cur_n = tang.cross(Vector((0.0, 1.0, 0.0)) if abs(tang.y) < 0.8 else Vector((1.0, 0.0, 0.0)))
        cur_n.normalize()
        cur_b = tang.cross(cur_n).normalized()
        prev_t = tang

        r0 = r_start * (1.0 - f) + r_end * f
        if i == n_pts - 1:
            r0 *= 0.45  # ponta afinada amarrada
        ring = []
        for si in range(segs):
            ang = (si / segs) * math.pi * 2.0
            # Perfil helicoidal de 3 fios trançados reais!
            lobe = 1.0 + 0.19 * math.sin(3.0 * ang + f * twists * math.pi * 2.0)
            rad = r0 * lobe
            pos = p + (cur_n * math.cos(ang) + cur_b * math.sin(ang)) * rad
            ring.append(bm.verts.new(pos))
        rings.append(ring)

    for i in range(len(rings) - 1):
        for si in range(segs):
            sn = (si + 1) % segs
            bm.faces.new((rings[i][si], rings[i][sn], rings[i + 1][sn], rings[i + 1][si]))


def _add_scalp_hair_3d(body_obj, bl_verts, hair_mat, vg_name="ScalpBuzzHair3D", count=2600, child_count=10, hair_len=0.0042):
    """Emite cabelo crespo 3D REAL estritamente ACIMA da linha natural da testa (nunca invade a testa/sobrancelhas!)."""
    head_top = max(v.z for v in bl_verts[:13380])
    head_pts = [v for v in bl_verts[:13380] if v.z > head_top - 0.14]
    cy = sum(v.y for v in head_pts) / len(head_pts)

    vg = body_obj.vertex_groups.new(name=vg_name)
    added = 0
    for idx in range(13380):
        v = bl_verts[idx]
        if v.z < head_top - 0.155:
            continue
        # Na frente (-Y): linha do cabelo alta e limpa (~4,0 cm abaixo do topo da cabeça, BEM acima das sobrancelhas!)
        # Atrás (+Y, nuca): desce suavemente até ~14 cm abaixo do topo!
        if v.y < cy - 0.010:
            hairline_z = head_top - 0.040
        else:
            back_t = min(1.0, (v.y - (cy - 0.010)) / 0.095)
            hairline_z = (head_top - 0.040) * (1.0 - back_t) + (head_top - 0.138) * back_t
        if v.z >= hairline_z:
            w = min(1.0, max(0.35, (v.z - hairline_z) / 0.014))
            vg.add([idx], w, "REPLACE")
            added += 1
    if not added:
        return

    # Garante slot do material de cabelo preto no Body
    mat_idx = None
    for si, m in enumerate(body_obj.data.materials):
        if m == hair_mat:
            mat_idx = si + 1
            break
    if mat_idx is None:
        mat_idx = len(body_obj.data.materials) + 1
        body_obj.data.materials.append(hair_mat)

    ps = _add_cycles_fur(
        body_obj,
        hair_length=hair_len,
        count=count,
        child_count=child_count,
        clump=0.35,
        rough=0.004,
        root_r=0.00032,
        align_dir=(0.0, 0.20, 0.25),
        density_vg=vg_name,
    )
    ps.settings.material = mat_idx
    ps.settings.kink = "CURL"
    ps.settings.kink_amplitude = 0.0014
    ps.settings.kink_frequency = 4.8


def _build_sango_long_yoruba_braids(name_prefix, bl_verts, body_obj, arm_obj, hair_mat, coral_mat, brass_mat):
    """
    CABELO TRANÇADO LONGO REALISTA DE ALÁÀFIN ṢÀNGÓ (Ìrun dídì / Adóṣù Ṣàngó — NUNCA CORTADO!):
    - ZERO calota serrilhada na testa! Raízes crespas 3D reais crescendo direto do couro cabeludo (`_add_scalp_hair_3d`)!
    - 48 tranças longas finas e orgânicas (r=4,4 mm -> 2,9 mm, ZERO mangueiras grossas de borracha!)
      puxadas naturalmente para trás das orelhas e caindo longas pelos ombros e costas;
    - TODAS as 48 tranças envoltas por ~42.000 FIOS 3D CRESPOS REAIS NO CYCLES (`kink='CURL'`, 0,26 mm)
      dando silhueta macia, fibrosa e orgânica de cabelo africano trançado de verdade!
    - Apenas anéis metálicos finos de bronze/latão envelhecido (ZERO bolinhas plásticas vermelhas!)
    """
    bpy.context.view_layer.update()
    max_z = max(v.z for v in bl_verts[:13380])
    head_verts = [v for v in bl_verts[:13380] if v.z > max_z - 0.15]
    cx = sum(v.x for v in head_verts) / len(head_verts)
    cy = sum(v.y for v in head_verts) / len(head_verts)
    cz = max_z - 0.088

    # 1. Cabelo crespo de raiz crescendo direto da pele na linha da testa e coroa (ZERO peruca flutuante!)
    _add_scalp_hair_3d(body_obj, bl_verts, hair_mat, vg_name="SangoScalpRootHair", count=2200, child_count=10, hair_len=0.0068)

    bm_braids = bmesh.new()
    bm_cuffs_brass = bmesh.new()

    def project_out(pt, offset):
        ok, hp, hn, _ = body_obj.closest_point_on_mesh(pt)
        if ok and hn.length > 1e-4:
            if (pt - hp).dot(hn.normalized()) < offset:
                return hp + hn.normalized() * offset
        return pt

    def add_brass_cuff(p_prev, p_curr):
        axis = (p_curr - p_prev)
        if axis.length < 1e-5:
            axis = Vector((0, 0, -1))
        rot_m = axis.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
        ret = bmesh.ops.create_cone(
            bm_cuffs_brass, cap_ends=False, segments=12, radius1=0.0052, radius2=0.0050, depth=0.011
        )
        bmesh.ops.transform(bm_cuffs_brass, matrix=Matrix.Translation(p_curr) @ rot_m, verts=ret["verts"])

    def _smooth_pts(pts_in, passes=3):
        pts_o = [p.copy() for p in pts_in]
        for _ in range(passes):
            nxt = [pts_o[0]]
            for idx in range(1, len(pts_o) - 1):
                nxt.append(pts_o[idx - 1] * 0.25 + pts_o[idx] * 0.50 + pts_o[idx + 1] * 0.25)
            nxt.append(pts_o[-1])
            pts_o = nxt
        return pts_o

    # 2A. 14 TRANÇAS LONGAS LATERAIS PUXADAS ATRÁS DAS ORELHAS E CAINDO SUAVEMENTE SOBRE OS OMBROS (nunca cortina rígida na cara!)
    for side in (-1.0, 1.0):
        for k in range(7):
            kf = k / 6.0
            pts = []
            for i in range(16):
                t = i / 15.0
                # Puxa da linha natural da testa/têmpora passando POR TRÁS das orelhas!
                theta = (0.86 + 0.14 * kf) + t * (1.35 + 0.28 * kf)
                lat_x = side * (0.38 + 0.58 * kf) * (0.65 + 0.40 * math.sin(t * math.pi * 0.65))
                probe = Vector((
                    cx + math.sin(lat_x) * 0.16,
                    cy - math.cos(theta) * 0.18 + 0.022 * kf,
                    cz + math.sin(theta) * 0.165,
                ))
                ok, hp, hn, _ = body_obj.closest_point_on_mesh(probe)
                p = (hp + hn.normalized() * 0.0046) if (ok and hn.length > 1e-4) else probe
                pts.append(p)

            p_start = pts[-1].copy()
            # Apenas as 2 primeiras repousam sobre a parte superior da clavícula/ombro; as demais caem atrás dos ombros!
            forward_y = (-0.022 + 0.048 * kf) if k < 2 else (0.032 + 0.040 * kf)
            spread_x = side * (0.105 + 0.042 * kf + 0.009 * math.sin(k * 2.3))
            drop_len = 0.36 + 0.09 * ((k * 2) % 3) * 0.5
            for j in range(1, 45):
                s = j / 44.0
                wave_x = math.sin(s * math.pi * 2.1 + k * 1.5) * 0.008 * s
                wave_y = math.cos(s * math.pi * 1.7 + k * 1.1) * 0.006 * s
                px = p_start.x * (1.0 - s ** 0.72) + (spread_x + wave_x) * (s ** 0.72)
                py = p_start.y * (1.0 - s ** 0.85) + (cy + forward_y + wave_y) * (s ** 0.85)
                pz = p_start.z - drop_len * (s ** 1.04)
                # No ombro esquerdo (+X) passa folgado POR CIMA do manto peludo de leopardo (+6,2 cm)!
                clr = 0.062 if (side > 0 and pz < 1.58) else 0.020
                p = project_out(Vector((px, py, pz)), clr)
                pts.append(p)

            pts = _smooth_pts(pts, passes=3)
            _build_twisted_braid_tube(bm_braids, pts, r_start=0.0046, r_end=0.0030, segs=8, twists=18.0)
            if k in (0, 2):
                add_brass_cuff(pts[-10], pts[-9])

    # 2B. 20 TRANÇAS LONGAS DO TOPO DA TESTA E COROA CAINDO PELAS COSTAS (z ~ 1,22 m!)
    for row in range(-9, 11):
        rf = row / 10.0
        pts = []
        for i in range(16):
            t = i / 15.0
            theta = 0.80 + 0.10 * abs(rf) + t * (2.15 - 0.08 * abs(rf))
            ang_x = rf * 1.08 * (1.0 - 0.25 * t)
            probe = Vector((
                cx + math.sin(ang_x) * 0.16 * math.sin(theta * 0.80 + 0.25),
                cy - math.cos(theta) * 0.18,
                cz + math.sin(theta) * 0.17,
            ))
            ok, hp, hn, _ = body_obj.closest_point_on_mesh(probe)
            p = (hp + hn.normalized() * 0.0048) if (ok and hn.length > 1e-4) else probe
            pts.append(p)

        p_nape = pts[-1].copy()
        drop_back = 0.38 + 0.11 * (1.0 - abs(rf) * 0.6) + 0.022 * math.sin(row * 1.9)
        target_x = rf * 0.145
        for j in range(1, 39):
            s = j / 38.0
            wx = math.sin(s * math.pi * 1.9 + row * 0.9) * 0.009 * s
            px = p_nape.x * (1.0 - s * 0.65) + (target_x + wx) * (s * 0.65)
            py = p_nape.y + 0.044 * math.sin(s * math.pi * 0.65) + 0.024 * s
            pz = p_nape.z - drop_back * (s ** 1.04)
            p = project_out(Vector((px, py, pz)), 0.026)
            pts.append(p)

        pts = _smooth_pts(pts, passes=3)
        _build_twisted_braid_tube(bm_braids, pts, r_start=0.0048, r_end=0.0031, segs=8, twists=20.0)
        if row in (-4, 4):
            add_brass_cuff(pts[-7], pts[-6])

    # 2C. 14 TRANÇAS EXTRA DA NUCA INFERIOR (volume denso e natural atrás da cabeça!)
    for row in range(-7, 7):
        rf = (row + 0.5) / 7.0
        pts = []
        ang_nape = rf * 0.92
        probe0 = Vector((cx + math.sin(ang_nape) * 0.13, cy + 0.16, cz - 0.03))
        ok, hp, hn, _ = body_obj.closest_point_on_mesh(probe0)
        p0 = (hp + hn.normalized() * 0.006) if (ok and hn.length > 1e-4) else probe0
        pts.append(p0)
        drop_n = 0.32 + 0.09 * (1.0 - abs(rf) * 0.5)
        for j in range(1, 32):
            s = j / 31.0
            px = p0.x + rf * 0.052 * s + math.sin(s * 4.5 + row) * 0.008 * s
            py = p0.y + 0.034 * s + 0.014 * math.sin(s * math.pi)
            pz = p0.z - drop_n * s
            p = project_out(Vector((px, py, pz)), 0.020)
            pts.append(p)
        pts = _smooth_pts(pts, passes=2)
        _build_twisted_braid_tube(bm_braids, pts, r_start=0.0046, r_end=0.0030, segs=8, twists=15.0)

    bmesh.ops.recalc_face_normals(bm_braids, faces=bm_braids.faces)
    braid_mesh = bpy.data.meshes.new(f"{name_prefix}_LongBraidsMesh")
    bm_braids.to_mesh(braid_mesh)
    bm_braids.free()
    for p in braid_mesh.polygons:
        p.use_smooth = True
    braid_obj = bpy.data.objects.new(f"{name_prefix}_LongBraids", braid_mesh)
    bpy.context.scene.collection.objects.link(braid_obj)
    braid_obj.data.materials.append(hair_mat)
    _bind_mesh_to_body_rig(braid_obj, body_obj, thickness=0.0, subdivide=0)

    # ENVOLVE TODAS AS 48 TRANÇAS COM ~42.000 FIOS 3D CRESPOS REAIS NO CYCLES (mata 100% o efeito tubo de borracha!)
    ps_b = _add_cycles_fur(
        braid_obj,
        hair_length=0.0095,
        count=3200,
        child_count=13,
        clump=0.45,
        rough=0.0045,
        root_r=0.00028,
        align_dir=(0.0, 0.0, -1.0),
    )
    ps_b.settings.kink = "CURL"
    ps_b.settings.kink_amplitude = 0.0018
    ps_b.settings.kink_frequency = 4.6

    if len(bm_cuffs_brass.verts) > 0:
        cm_mesh = bpy.data.meshes.new(f"{name_prefix}_HairCuffsBrassMesh")
        bm_cuffs_brass.to_mesh(cm_mesh)
        bm_cuffs_brass.free()
        for p in cm_mesh.polygons:
            p.use_smooth = True
        co = bpy.data.objects.new(f"{name_prefix}_HairCuffsBrass", cm_mesh)
        bpy.context.scene.collection.objects.link(co)
        co.data.materials.append(brass_mat)
        _bind_mesh_to_body_rig(co, body_obj, thickness=0.0, subdivide=0)
    else:
        bm_cuffs_brass.free()


def _add_facial_stubble_3d(body_obj, bl_verts, hair_mat, density=2200, hair_len=0.0038):
    """Adiciona barba curta / bigode 3D REAL (fios finos 3-4 mm no Cycles) direto na mandíbula e queixo da malha!"""
    head_top = max(v.z for v in bl_verts[:13380])
    # Encontra a ponta do nariz para referência vertical exata
    hm = [v for v in bl_verts[:13380] if v.z > head_top - 0.22 and abs(v.x) < 0.025]
    nose_z = min(hm, key=lambda v: v.y).z if hm else (head_top - 0.145)
    mouth_z = nose_z - 0.036
    chin_z = nose_z - 0.092

    vg = body_obj.vertex_groups.new(name="FacialStubble3D")
    ids_w = []
    for idx in range(13380):
        v = bl_verts[idx]
        if v.y > -0.055 or v.z > nose_z - 0.008 or v.z < chin_z - 0.012:
            continue
        # Bigode acima do lábio superior
        is_mustache = (mouth_z + 0.008 <= v.z <= nose_z - 0.010) and (abs(v.x) < 0.032) and (v.y < -0.125)
        # Queixo e linha da mandíbula (excluindo os lábios!)
        is_chin_jaw = (chin_z - 0.008 <= v.z <= mouth_z - 0.016) and (abs(v.x) < 0.068) and (v.y < -0.075)
        # Barba lateral fina descendo das costeletas até o maxilar
        is_jawline = (mouth_z - 0.022 <= v.z <= nose_z - 0.020) and (0.042 <= abs(v.x) <= 0.074) and (v.y < -0.068)
        if is_mustache:
            ids_w.append((idx, 0.85))
        elif is_chin_jaw:
            ids_w.append((idx, 1.0))
        elif is_jawline:
            ids_w.append((idx, 0.65))
    for idx, w in ids_w:
        vg.add([idx], w, "REPLACE")
    if not ids_w:
        return

    # Adiciona slot de material de cabelo preto ao Body apenas para os pelos da barba (índice 1)
    hair_slot_idx = len(body_obj.data.materials) + 1
    body_obj.data.materials.append(hair_mat)

    ps = _add_cycles_fur(
        body_obj,
        hair_length=hair_len,
        count=density,
        child_count=3,
        clump=0.15,
        rough=0.0025,
        root_r=0.00028,
        align_dir=(0.0, 0.0, -1.0),
        density_vg="FacialStubble3D",
    )
    ps.settings.material = hair_slot_idx
    ps.settings.kink = "CURL"
    ps.settings.kink_amplitude = 0.0008
    ps.settings.kink_frequency = 3.5


def _build_warrior_head_hair_and_band(name_prefix, bl_verts, body_obj, arm_obj, hair_mat, leather_mat, brass_mat):
    """
    Substitui 100% o turbante artificial por cabeça guerreira Ẹṣọ́ autêntica:
    - Cabelo crespo africano bem rente 3D real (`30.000` micro-cachos 3,5 mm direto na pele!)
    - Faixa frontal fina de couro curtido escuro (`ìgbàdí`, 1,8 cm) moldada exatamente ao crânio
      via `closest_point_on_mesh()` + pequeno amuleto protetor de couro/latão na têmpora!
    """
    bpy.context.view_layer.update()
    _add_scalp_hair_3d(body_obj, bl_verts, hair_mat, vg_name="EsoWarriorBuzz3D", count=3000, child_count=10, hair_len=0.0036)

    max_z = max(v.z for v in bl_verts[:13380])
    head_verts = [v for v in bl_verts[:13380] if v.z > max_z - 0.14]
    cx = sum(v.x for v in head_verts) / len(head_verts)
    cy = sum(v.y for v in head_verts) / len(head_verts)

    # Faixa frontal fina de couro escuro no meio da testa (BEM acima das sobrancelhas — ZERO queda nos olhos!)
    bm = bmesh.new()
    segs = 56
    z_bot = max_z - 0.056
    z_top = max_z - 0.040
    rings = []
    for rz in (z_bot, 0.5 * (z_bot + z_top), z_top):
        ring = []
        for si in range(segs):
            a = (si / segs) * math.pi * 2.0
            zh = rz - 0.018 * (0.5 - 0.5 * math.cos(a))
            probe = Vector((cx + math.sin(a) * 0.16, cy - math.cos(a) * 0.18, zh))
            ok, hp, hn, _ = body_obj.closest_point_on_mesh(probe)
            p = (hp + hn.normalized() * 0.0042) if (ok and hn.length > 1e-4) else probe
            ring.append(bm.verts.new(p))
        rings.append(ring)

    for ri in range(2):
        for si in range(segs):
            sn = (si + 1) % segs
            bm.faces.new((rings[ri][si], rings[ri][sn], rings[ri + 1][sn], rings[ri + 1][si]))

    bm.normal_update()
    bmesh_m = bpy.data.meshes.new(f"{name_prefix}_WarBandMesh")
    bm.to_mesh(bmesh_m)
    bm.free()
    for p in bmesh_m.polygons:
        p.use_smooth = True
    band_obj = bpy.data.objects.new(f"{name_prefix}_WarBand", bmesh_m)
    bpy.context.scene.collection.objects.link(band_obj)
    band_obj.data.materials.append(leather_mat)
    sol = band_obj.modifiers.new("Thick", "SOLIDIFY")
    sol.thickness = 0.0042
    sol.offset = 1.0
    _attach_to_bone_rest(band_obj, arm_obj, "head", (0, 0, 0))

    # Pequeno medalhão / tacha de latão envelhecido no centro frontal da faixa de couro
    ok_f, hp_f, hn_f, _ = body_obj.closest_point_on_mesh(Vector((cx, cy - 0.18, 0.5 * (z_bot + z_top))))
    if ok_f:
        stud_pos = hp_f + hn_f.normalized() * 0.0085
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=0.009, location=stud_pos)
        stud = bpy.context.active_object
        stud.name = f"{name_prefix}_WarBandStud"
        stud.scale = (1.1, 0.35, 1.1)
        stud.data.materials.append(brass_mat)
        for p in stud.data.polygons:
            p.use_smooth = True
        _attach_to_bone_rest(stud, arm_obj, "head", stud_pos)


def _build_ileke_necklaces(name_prefix, bl_verts, body_obj, arm_obj, coral_mat, white_mat):
    """
    Constrói 4 voltas 100% contínuas e sem degraus de contas reais Ìlẹ̀kẹ̀ (coral vermelho + marfim)
    envolvendo o pescoço/trapézio e descendo suavemente pelo peito — curva única contínua com
    suavização laplaciana + projeção externa garantida (ZERO queixo, ZERO ombro, ZERO degrau!).
    """
    bpy.context.view_layer.update()
    neck_bone = arm_obj.data.bones.get("neck_01")
    neck_base_z = (neck_bone.head_local.z - 0.005) if neck_bone else (max(v.z for v in bl_verts[:13380]) - 0.318)
    neck_cy = neck_bone.head_local.y if neck_bone else 0.0

    bm_red = bmesh.new()
    bm_wht = bmesh.new()

    strands = [
        (0.068, 0.062, 56, 0.0062),
        (0.078, 0.112, 68, 0.0066),
        (0.088, 0.165, 80, 0.0070),
        (0.098, 0.218, 92, 0.0074),
    ]
    for s_idx, (rx_max, drop, count, b_rad) in enumerate(strands):
        # 1. Curva 3D contínua aproximada ao redor do pescoço e peito (sem ramos descontínuos!)
        pts = []
        for i in range(count):
            a = (i / count) * math.pi * 2.0  # 0 = frente (-Y), pi = nuca (+Y)
            ca = math.cos(a)
            sa = math.sin(a)
            front_w = 0.5 + 0.5 * ca
            # No pescoço/lateral/nuca fica rente ao pescoço (rx=0.062..0.074); no peito abre suavemente até rx_max
            rx_here = (0.062 + 0.004 * s_idx) * (1.0 - front_w) + rx_max * front_w
            bx = sa * rx_here
            bz = neck_base_z + 0.014 - drop * (front_w ** 1.45)
            # Sonda próxima da superfície real do pescoço/peito (nunca longe para não puxar o queixo!)
            ry_here = 0.085 + 0.055 * front_w
            cand = Vector((bx, neck_cy - ca * ry_here, bz))
            ok, hit_pt, hit_nrm, _ = body_obj.closest_point_on_mesh(cand)
            if ok and hit_nrm.length > 1e-4:
                # Se por acaso acertar acima da base do pescoço no queixo, força projeção no pescoço/peito!
                if hit_pt.z > neck_base_z + 0.030:
                    ok2, hit_pt2, hit_nrm2, _ = body_obj.closest_point_on_mesh(Vector((bx, neck_cy - ca * 0.075, neck_base_z)))
                    if ok2 and hit_nrm2.length > 1e-4:
                        hit_pt, hit_nrm = hit_pt2, hit_nrm2
                pos = hit_pt + hit_nrm.normalized() * (b_rad + 0.0032)
            else:
                pos = cand
            pts.append(pos)

        # 2. Suavização Laplaciana fechada (5 passadas) + re-projeção externa: 100% fluido e ZERO interseção!
        for _ in range(5):
            sm = []
            for i in range(count):
                p_prev = pts[(i - 1) % count]
                p_curr = pts[i]
                p_next = pts[(i + 1) % count]
                avg = p_prev * 0.25 + p_curr * 0.50 + p_next * 0.25
                ok, hit_pt, hit_nrm, _ = body_obj.closest_point_on_mesh(avg)
                if ok and hit_nrm.length > 1e-4:
                    # Só empurra para fora se o ponto suavizado ficou perto ou dentro da pele!
                    signed_d = (avg - hit_pt).dot(hit_nrm.normalized())
                    min_d = b_rad + 0.0028
                    if signed_d < min_d:
                        avg = hit_pt + hit_nrm.normalized() * min_d
                sm.append(avg)
            pts = sm

        # 3. Instancia contas uniformemente espaçadas ao longo da curva contínua final!
        for i, pos in enumerate(pts):
            target_bm = bm_wht if ((i + s_idx) % 5 == 0) else bm_red
            ret = bmesh.ops.create_icosphere(target_bm, subdivisions=2, radius=b_rad)
            bmesh.ops.translate(target_bm, vec=pos, verts=ret["verts"])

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
        # Anatomia facial Oeste-Africana / Yorùbá bem definida + olhos abertos vivos + boca fechada firme!
        ("head/head-scale-horiz-incr.target.gz", 0.28),
        ("head/head-scale-vert-decr.target.gz", 0.16),
        ("head/head-square.target.gz", 0.34),
        ("head/head-age-incr.target.gz", 0.18),
        ("cheek/l-cheek-bones-incr.target.gz", 0.56),
        ("cheek/r-cheek-bones-incr.target.gz", 0.56),
        ("cheek/l-cheek-inner-decr.target.gz", 0.32),
        ("cheek/r-cheek-inner-decr.target.gz", 0.32),
        ("chin/chin-width-incr.target.gz", 0.38),
        ("chin/chin-bones-incr.target.gz", 0.36),
        ("nose/nose-scale-horiz-incr.target.gz", 0.38),
        ("nose/nose-nostrils-width-incr.target.gz", 0.62),
        ("nose/nose-width2-incr.target.gz", 0.48),
        ("nose/nose-point-width-incr.target.gz", 0.36),
        ("mouth/mouth-lowerlip-volume-incr.target.gz", 0.24),
        ("mouth/mouth-upperlip-volume-incr.target.gz", 0.20),
        ("mouth/mouth-lowerlip-middle-up.target.gz", 0.20),
        ("mouth/mouth-upperlip-middle-down.target.gz", 0.14),
        ("mouth/mouth-laugh-lines-out.target.gz", 0.22),
        ("eyes/l-eye-bag-incr.target.gz", 0.18),
        ("eyes/r-eye-bag-incr.target.gz", 0.18),
        ("eyebrows/eyebrows-trans-forward.target.gz", 0.35),
        ("eyebrows/eyebrows-trans-down.target.gz", 0.16),
        ("expression/units/african/mouth-compression.target.gz", 0.16),
        ("expression/units/african/eyebrows-left-down.target.gz", 0.12),
        ("expression/units/african/eyebrows-right-down.target.gz", 0.12),
        ("asym/asym-jaw-1-l.target.gz", 0.18),
        ("asym/asym-eye-2-r.target.gz", 0.12),
        ("asym/asym-mouth-1-l.target.gz", 0.12),
        ("asym/asym-nose-1-r.target.gz", 0.12),
        ("asym/asym-cheek-1-l.target.gz", 0.14),
    ]
    bl_verts, uvs, body_faces, body_face_uvs = _load_mpfb_base_and_morph(targets, target_height_m=1.84)
    skin_mat = make_african_skin_material("SangoAfricanSkinCycles", sweat_level=0.15, dust_level=0.08, char_key="sango")
    arm_obj, body_obj, vg_map = _create_body_and_rig("Sango", bl_verts, uvs, body_faces, body_face_uvs, skin_mat)

    aso_mat = make_aso_oke_material("SangoAsoOke")
    indigo_mat = make_indigo_cloth_material("SangoIndigoTrim")
    leopard_mat = make_animal_pelt_material("SangoRoyalLeopardPelt", "leopard_pelt_oyo.png")
    coral_mat = make_coral_beads_material("SangoIlekeRed", white=False)
    white_mat = make_coral_beads_material("SangoIlekeWhite", white=True)
    brass_mat = make_brass_material("SangoBrassCuffs")
    leather_mat = make_leather_material("SangoSandalsLeather", dark=True)
    hair_mat = make_dark_hair_material("SangoBraidsHair")

    # 1. Saia real drapeada Aṣọ Òkè com dobras rústicas fundas (ZERO cara de plástico!)
    skirt_zs = [0.36 + i * (1.04 - 0.36) / 16.0 for i in range(17)]
    _build_draped_tube_garment(
        "SangoRoyalWrapper", bl_verts, body_obj, skirt_zs, aso_mat,
        segs=60, pad_x=0.026, pad_y=0.028,
        flare_fn=lambda vf, z: 0.062 * (1.0 - vf),
        pleat_amp=0.018, pleat_freq=11, x_limit=0.25, thickness=0.009, subdivide=1
    )

    # 2. Cinturão plano de couro escuro + avental frontal em PELE DE LEOPARDO REAL COM PELUGEM 3D (Awọ Ẹkùn!)
    sash_zs = [0.975, 1.005, 1.035, 1.065, 1.095]
    _build_draped_tube_garment(
        "SangoWaistSash", bl_verts, body_obj, sash_zs, leather_mat,
        segs=56, pad_x=0.036, pad_y=0.038,
        flare_fn=None,
        pleat_amp=0.0, pleat_freq=4, x_limit=0.24, thickness=0.009, subdivide=0
    )
    leo_apron = _build_waist_flap("SangoLeopardApron", bl_verts, body_obj, leopard_mat, z_top=1.06, z_bot=0.52, side_x=0.02)
    _add_cycles_fur(leo_apron, hair_length=0.024, count=1500, child_count=24, clump=0.28, rough=0.009, root_r=0.0009)

    # 3. MANTO REAL DE PELE DE LEOPARDO (AWỌ ẸKÙN) COLADO NO OMBRO COM PELUGEM 3D DENSA NO CYCLES!
    leo_mantle = _build_diagonal_shoulder_sash(
        "SangoLeopardPeltMantle", bl_verts, body_obj, leopard_mat,
        half_w=0.115, clearance=0.022, jagged=True
    )
    _add_cycles_fur(leo_mantle, hair_length=0.024, count=2400, child_count=26, clump=0.26, rough=0.010, root_r=0.0009)

    # 4. Colares reais de contas Ìlẹ̀kẹ̀ projetados por RAY-CAST abaixo do queixo (100% fora do corpo!)
    _build_ileke_necklaces("Sango", bl_verts, body_obj, arm_obj, coral_mat, white_mat)

    # 5. CABELO TRANÇADO LONGO SAGRADO DE ṢÀNGÓ (44 tranças 3D longas caindo pelos ombros e costas!) + barba 3D curta!
    _build_sango_long_yoruba_braids("Sango", bl_verts, body_obj, arm_obj, hair_mat, coral_mat, brass_mat)
    _add_facial_stubble_3d(body_obj, bl_verts, hair_mat, density=1800, hair_len=0.0032)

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
        # Rosto guerreiro mais largo, maduro e distinto de Ṣàngó + olhos abertos vivos + boca firme!
        ("head/head-scale-horiz-incr.target.gz", 0.38),
        ("head/head-scale-vert-decr.target.gz", 0.20),
        ("head/head-rectangular.target.gz", 0.44),
        ("head/head-age-incr.target.gz", 0.54),
        ("cheek/l-cheek-bones-incr.target.gz", 0.62),
        ("cheek/r-cheek-bones-incr.target.gz", 0.62),
        ("cheek/l-cheek-inner-decr.target.gz", 0.42),
        ("cheek/r-cheek-inner-decr.target.gz", 0.42),
        ("chin/chin-width-incr.target.gz", 0.48),
        ("chin/chin-jaw-drop-incr.target.gz", 0.34),
        ("nose/nose-scale-horiz-incr.target.gz", 0.44),
        ("nose/nose-nostrils-width-incr.target.gz", 0.68),
        ("nose/nose-width2-incr.target.gz", 0.52),
        ("nose/nose-hump-incr.target.gz", 0.32),
        ("mouth/mouth-lowerlip-middle-up.target.gz", 0.22),
        ("mouth/mouth-upperlip-middle-down.target.gz", 0.16),
        ("mouth/mouth-laugh-lines-out.target.gz", 0.38),
        ("eyes/l-eye-bag-incr.target.gz", 0.36),
        ("eyes/r-eye-bag-incr.target.gz", 0.36),
        ("eyebrows/eyebrows-trans-forward.target.gz", 0.45),
        ("eyebrows/eyebrows-trans-down.target.gz", 0.26),
        ("expression/units/african/mouth-compression.target.gz", 0.20),
        ("expression/units/african/eye-left-slit.target.gz", 0.04),
        ("expression/units/african/eye-right-slit.target.gz", 0.04),
        ("expression/units/african/eyebrows-left-down.target.gz", 0.22),
        ("expression/units/african/eyebrows-right-down.target.gz", 0.22),
        ("asym/asym-jaw-1-l.target.gz", -0.22),
        ("asym/asym-eye-2-r.target.gz", -0.15),
        ("asym/asym-mouth-1-l.target.gz", -0.14),
        ("asym/asym-nose-1-r.target.gz", -0.18),
        ("asym/asym-brown-1-r.target.gz", 0.22),
    ]
    bl_verts, uvs, body_faces, body_face_uvs = _load_mpfb_base_and_morph(targets, target_height_m=h_m)
    skin_mat = make_african_skin_material(f"EsoSkin_{variant}", sweat_level=0.20, dust_level=0.14, char_key="eso")
    arm_obj, body_obj, vg_map = _create_body_and_rig(f"EsoWarrior_{variant}", bl_verts, uvs, body_faces, body_face_uvs, skin_mat)
    hair_mat_eso = make_dark_hair_material(f"EsoBeardHair_{variant}")
    _add_facial_stubble_3d(body_obj, bl_verts, hair_mat_eso, density=2600, hair_len=0.0046)

    lifidi_mat = make_quilted_lifidi_material(f"EsoLifidi_{variant}")
    fur_hide_mat = make_animal_pelt_material(f"EsoSavannahHideFur_{variant}", "savannah_hide_fur.png")
    leather_dark = make_leather_material(f"EsoLeather_{variant}", dark=True)
    leather_shield = make_animal_pelt_material(f"EsoShieldOxhideFur_{variant}", "savannah_hide_fur.png")
    indigo_mat = make_indigo_cloth_material(f"EsoIndigo_{variant}")
    wood_mat = make_weathered_wood_ph_material(f"EsoSpearWood_{variant}") if polyhaven_ready() else make_carved_iroko_wood_material(f"EsoSpearWood_{variant}", polished_patina=False)
    iron_mat = make_scratched_metal_ph_material(f"EsoIron_{variant}", brass=False) if polyhaven_ready() else make_forged_iron_material(f"EsoIron_{variant}")
    brass_mat = make_brass_material(f"EsoBrass_{variant}")

    # 1. Túnica acolchoada Lifidi rústica com dobras orgânicas (tecido grosso de tear, ZERO plástico!)
    tunic_zs = [0.56 + i * (1.50 - 0.56) / 18.0 for i in range(19)]
    _build_draped_tube_garment(
        f"EsoLifidiTunic_{variant}", bl_verts, body_obj, tunic_zs, lifidi_mat,
        segs=56, pad_x=0.024, pad_y=0.026,
        flare_fn=lambda vf, z: 0.068 * max(0.0, 0.55 - vf) - (0.045 * max(0.0, (vf - 0.88) / 0.12)),
        pleat_amp=0.013, pleat_freq=9, x_limit=0.22, thickness=0.014, subdivide=1
    )
    # MANTO ANATÔMICO DE COURO ANIMAL COM PELUGEM 3D REAL MOLDADO NOS OMBROS E PESCOÇO!
    shaggy_mantle = _build_shaggy_shoulder_pelt(f"EsoShaggyHideMantle_{variant}", bl_verts, body_obj, fur_hide_mat, leather_dark)
    _add_cycles_fur(shaggy_mantle, hair_length=0.046, count=2100, child_count=26, clump=0.40, rough=0.017, root_r=0.0012)

    # Avental de pele animal peluda na cintura por cima do Lifidi!
    hide_apron = _build_waist_flap(f"EsoFurApron_{variant}", bl_verts, body_obj, fur_hide_mat, z_top=1.02, z_bot=0.58, side_x=0.0)
    _add_cycles_fur(hide_apron, hair_length=0.044, count=1300, child_count=22, clump=0.38, rough=0.016, root_r=0.0012)

    # Mangas curtas acolchoadas Lifidi
    _build_fitted_sleeve_or_pants(
        f"EsoSleeves_{variant}", body_obj, z_min=1.22, z_max=1.46, inflate_m=0.022, mat=lifidi_mat,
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
    # Amuletos de couro (Tírà) logo abaixo da borda peluda do manto — detalhe histórico inconfundível da cavalaria de Ọ̀yọ́!
    rx_ch, ry_ch, cy_ch = _slice_body_envelope(bl_verts, 1.18, z_band=0.04, x_limit=0.24)
    for ti, (tx, tz) in enumerate(((-0.072, 1.19), (0.0, 1.14), (0.072, 1.19))):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(tx, cy_ch - ry_ch - 0.048, tz))
        amulet = bpy.context.active_object
        amulet.name = f"EsoTiraAmulet_{variant}_{ti}"
        amulet.scale = (0.042, 0.018, 0.056)
        amulet.data.materials.append(leather_dark)
        _attach_to_bone_rest(amulet, arm_obj, "spine_03", amulet.location)

    # 3. Cabeça guerreira Ẹṣọ́ autêntica: cabelo crespo rente 3D + faixa frontal de couro escuro com latão (ZERO turbante inflado!)
    _build_warrior_head_hair_and_band(f"Eso_{variant}", bl_verts, body_obj, arm_obj, hair_mat_eso, leather_dark, brass_mat)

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
    # UV planar na face do escudo para a pelagem real do couro bovino/antílope!
    uv_sh = shm.uv_layers.new(name="UVMap")
    for poly in shm.polygons:
        for li in poly.loop_indices:
            co = shm.vertices[shm.loops[li].vertex_index].co
            uv_sh.data[li].uv = (co.x * 1.3 + 0.5, co.y * 1.3 + 0.5)
    sh_obj = bpy.data.objects.new(f"ShieldBody_{variant}", shm)
    bpy.context.scene.collection.objects.link(sh_obj)
    sh_obj.parent = shield_root
    # Slot 0 = frente com pelugem marrom/ruiva; Slot 1 = verso em couro escuro curtido (ZERO verso branco!)
    sh_obj.data.materials.append(leather_shield)
    sh_obj.data.materials.append(leather_dark)
    for p in sh_obj.data.polygons:
        p.use_smooth = True
        p.material_index = 0 if p.center.z > 0.004 else 1
    # Pelugem curta rústica APENAS na face frontal convexa (z > 0.005) penteada para baixo sob gravidade!
    vg_sf = sh_obj.vertex_groups.new(name="ShieldFrontFur")
    front_ids = [v.index for v in sh_obj.data.vertices if v.co.z > 0.005]
    if front_ids:
        vg_sf.add(front_ids, 1.0, "REPLACE")
    _add_cycles_fur(
        sh_obj, hair_length=0.020, count=1300, child_count=20, clump=0.34, rough=0.009,
        root_r=0.0010, align_dir=(0.0, -1.0, 0.0), density_vg="ShieldFrontFur"
    )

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

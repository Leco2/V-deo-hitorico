"""
Construtor dos 4 Personagens Históricos Novos do BLOCO 02 (O Sangue de Dois Mundos):
1. Ọ̀rànmíyàn (pai de Ṣàngó — Príncipe Guerreiro de Ilé-Ifẹ̀, ~40 anos, 1,89 m)
2. Rei Elempe (soberano dos Nupe / Tapa, ~58 anos, 1,78 m)
3. Princesa Torôsi (mãe de Ṣàngó — mulher jovem Nupe, ~22 anos, 1,68 m)
4. Sacerdote Nupe (ancião da cerimônia no túmulo, ~65 anos, 1,73 m)

V2 REFINADA (100% ROUPA ANATÔMICA AJUSTADA + ROSTOS ÚNICOS + TECIDOS DE TEAR REAL!):
- ZERO projeção 2D torta! Usa mapas UV nativos africanos + morph targets 3D individuais.
- ZERO "tubo inflado" prendendo os braços: todas as túnicas e mangas usam malha conformal
  rigada diretamente ao corpo (`_build_fitted_sleeve_or_pants`) + tecidos listrados de tear
  manual em PBR 2K (`rough_linen` + `hessian_380`).
- Coroa real histórica de Ilé-Ifẹ̀ (diadema de contas de coral + latão) para Ọ̀rànmíyàn.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bmesh
import bpy
from mathutils import Euler, Vector

from character_oyo import (
    _attach_to_bone_rest,
    _bind_mesh_to_body_rig,
    _build_diagonal_shoulder_sash,
    _build_fitted_sleeve_or_pants,
    _create_body_and_rig,
    _load_mpfb_base_and_morph,
    _pose_bone_armature_euler,
    _slice_body_envelope,
)
from cycles_utils import find_node, reset_scene, set_input
from polyhaven_oyo import PH_ROOT, _load_image, make_ph_pbr_material, make_weathered_wood_ph_material, polyhaven_ready

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ASSETS_3D = PROJECT_ROOT / "assets_3d"
MPFB_SKINS = ASSETS_3D / "mpfb2_skins"


def _new_mat(name):
    mat = bpy.data.materials.new(name)
    if hasattr(mat, "use_nodes"):
        mat.use_nodes = True
    nt = mat.node_tree
    return mat, nt, find_node(nt.nodes, "BSDF_PRINCIPLED"), find_node(nt.nodes, "OUTPUT_MATERIAL")


def make_native_african_skin_material(name, skin_key="middleage_male", darken=0.82, roughness=0.46):
    """Pele humana africana usando mapas UV nativos do MakeHuman (ZERO deformação 2D!)."""
    rel_map = {
        "young_male":     "makehuman_system_assets/skins/young_african_male/young_darkskinned_male_diffuse.png",
        "middleage_male": "makehuman_system_assets/skins/middleage_african_male/middleage_darkskinned_male_diffuse.png",
        "old_male":       "makehuman_system_assets/skins/old_african_male/old_darkskinned_male_diffuse.png",
        "young_female":   "makehuman_system_assets/skins/young_african_female/young_darkskinned_female_diffuse.png",
    }
    diff_path = MPFB_SKINS / rel_map.get(skin_key, rel_map["middleage_male"])
    nrm_path = MPFB_SKINS / "skins02/skins/mindfront_skin_male_african_middleage/skin_male_african_middleage_NRM.png"

    mat, nt, bsdf, _ = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")

    if diff_path.exists():
        td = nt.nodes.new("ShaderNodeTexImage")
        td.image = _load_image(diff_path, "sRGB")
        nt.links.new(tc.outputs["UV"], td.inputs["Vector"])
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.inputs["Saturation"].default_value = 0.94
        hsv.inputs["Value"].default_value = darken
        nt.links.new(td.outputs["Color"], hsv.inputs["Color"])

        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = 0.08
        mx_ao = nt.nodes.new("ShaderNodeMix")
        mx_ao.data_type = "RGBA"
        mx_ao.blend_type = "MULTIPLY"
        mx_ao.inputs["Factor"].default_value = 0.38
        nt.links.new(hsv.outputs["Color"], mx_ao.inputs[6])
        nt.links.new(ao.outputs["AO"], mx_ao.inputs[7])
        nt.links.new(mx_ao.outputs[2], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (0.095, 0.052, 0.032, 1.0)

    noise_r = nt.nodes.new("ShaderNodeTexNoise")
    noise_r.inputs["Scale"].default_value = 65.0
    noise_r.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], noise_r.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.25
    mr.inputs["From Max"].default_value = 0.75
    mr.inputs["To Min"].default_value = max(0.32, roughness - 0.08)
    mr.inputs["To Max"].default_value = min(0.68, roughness + 0.12)
    nt.links.new(noise_r.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    set_input(bsdf, "Specular IOR Level", 0.36)
    set_input(bsdf, "Coat Weight", 0.0)
    set_input(bsdf, "Subsurface Weight", 0.035)
    set_input(bsdf, "Subsurface Scale", 0.0020)
    try:
        bsdf.subsurface_method = "RANDOM_WALK_SKIN"
    except Exception:
        pass
    set_input(bsdf, "Subsurface Radius", (0.55, 0.22, 0.10))

    if nrm_path.exists():
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.image = _load_image(nrm_path, "Non-Color")
        nt.links.new(tc.outputs["UV"], tn.inputs["Vector"])
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = 0.55 if "old" not in skin_key else 0.85
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_striped_handwoven_mat(name, col_a, col_b, col_c, stripe_scale=16.0):
    """Tecido africano de tear manual (Aṣọ Òkè / Nupe weave) com listras + NormalMap 2K real (`rough_linen`)."""
    mat, nt, bsdf, _ = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "X"
    wave.inputs["Scale"].default_value = stripe_scale
    wave.inputs["Distortion"].default_value = 0.25
    wave.inputs["Detail"].default_value = 2.0
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.28
    ramp.color_ramp.elements[0].color = (*col_a, 1.0)
    e1 = ramp.color_ramp.elements.new(0.66)
    e1.color = (*col_b, 1.0)
    ramp.color_ramp.elements[2].position = 0.88
    ramp.color_ramp.elements[2].color = (*col_c, 1.0)
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.22
    mx_ao = nt.nodes.new("ShaderNodeMix")
    mx_ao.data_type = "RGBA"
    mx_ao.blend_type = "MULTIPLY"
    mx_ao.inputs["Factor"].default_value = 0.65
    nt.links.new(ramp.outputs["Color"], mx_ao.inputs[6])
    nt.links.new(ao.outputs["AO"], mx_ao.inputs[7])

    linen_man = PH_ROOT / "textures" / "rough_linen" / "manifest.json"
    if linen_man.exists():
        maps = json.loads(linen_man.read_text(encoding="utf-8"))
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (9.0, 9.0, 9.0)
        nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
        if "Diffuse" in maps:
            td = nt.nodes.new("ShaderNodeTexImage")
            td.image = _load_image(PH_ROOT / maps["Diffuse"], "sRGB")
            nt.links.new(mp.outputs["Vector"], td.inputs["Vector"])
            mx_d = nt.nodes.new("ShaderNodeMix")
            mx_d.data_type = "RGBA"
            mx_d.blend_type = "MULTIPLY"
            mx_d.inputs["Factor"].default_value = 0.52
            nt.links.new(mx_ao.outputs[2], mx_d.inputs[6])
            nt.links.new(td.outputs["Color"], mx_d.inputs[7])
            nt.links.new(mx_d.outputs[2], bsdf.inputs["Base Color"])
        else:
            nt.links.new(mx_ao.outputs[2], bsdf.inputs["Base Color"])
        if "nor_gl" in maps:
            tn = nt.nodes.new("ShaderNodeTexImage")
            tn.image = _load_image(PH_ROOT / maps["nor_gl"], "Non-Color")
            nt.links.new(mp.outputs["Vector"], tn.inputs["Vector"])
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nm.inputs["Strength"].default_value = 1.45
            nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
            nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    else:
        nt.links.new(mx_ao.outputs[2], bsdf.inputs["Base Color"])

    set_input(bsdf, "Roughness", 0.92)
    set_input(bsdf, "Specular IOR Level", 0.06)
    set_input(bsdf, "Coat Weight", 0.0)
    set_input(bsdf, "Sheen Weight", 0.14)
    return mat


def _build_lower_wrapper_skirt(name, bl_verts, z_bot, z_waist, mat, body_obj, flare=0.11):
    """Pano/saia real Yorùbá/Nupe da cintura para baixo (NUNCA envolve os braços!)."""
    bm = bmesh.new()
    segs_r, segs_z = 30, 16
    rings = []
    for iz in range(segs_z + 1):
        fz = iz / float(segs_z)
        z = z_bot + fz * (z_waist - z_bot)
        rx, ry, cy = _slice_body_envelope(bl_verts, max(z, z_waist - 0.15), z_band=0.05, x_limit=0.25)
        fl = flare * ((1.0 - fz) ** 1.35)
        ring = []
        for ir in range(segs_r):
            a = (ir / float(segs_r)) * math.pi * 2.0
            drape = 0.010 * math.sin(a * 8.0 + fz * 1.5) * (1.0 - fz)
            ring.append(bm.verts.new((
                math.cos(a) * (rx + 0.022 + fl + drape),
                cy + math.sin(a) * (ry + 0.022 + fl * 0.85 + drape),
                z,
            )))
        rings.append(ring)
    for iz in range(segs_z):
        for ir in range(segs_r):
            irn = (ir + 1) % segs_r
            bm.faces.new((rings[iz][ir], rings[iz][irn], rings[iz + 1][irn], rings[iz + 1][ir]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(m); bm.free()
    uv = m.uv_layers.new(name="UVMap")
    for p in m.polygons:
        p.use_smooth = True
        for li in p.loop_indices:
            co = m.vertices[m.loops[li].vertex_index].co
            uv.data[li].uv = (math.atan2(co.y, co.x) / math.pi, (co.z - z_bot) / max(0.1, z_waist - z_bot))
    obj = bpy.data.objects.new(name, m)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    _bind_mesh_to_body_rig(obj, body_obj, thickness=0.008, subdivide=1)
    return obj


def _build_headwrap_or_crown(name, head_center, head_rx, head_ry, head_top, arm_obj, mat, style="nupe_royal"):
    """Adorno de cabeça estruturado (diadema real de contas de Ilé-Ifẹ̀, turbante Nupe ou tranças de Torôsi)."""
    bm = bmesh.new()
    if style == "nupe_royal":
        z0 = head_top - 0.085
        for ring_i, (dz, rx_s, ry_s, minor_r) in enumerate((
            (0.00, 1.07, 1.05, 0.020),
            (0.026, 1.10, 1.08, 0.022),
            (0.052, 1.02, 1.00, 0.020),
            (0.074, 0.78, 0.76, 0.022),
            (0.088, 0.44, 0.42, 0.022),
        )):
            segs, r_seg = 28, 8
            rings_t = []
            for s in range(segs):
                a = (s / float(segs)) * math.pi * 2.0
                cx = head_center.x + math.cos(a) * (head_rx * rx_s)
                cy = head_center.y + math.sin(a) * (head_ry * ry_s)
                cz = z0 + dz + 0.004 * math.sin(a * 3.0 + ring_i)
                nrm = Vector((math.cos(a), math.sin(a), 0.0))
                up = Vector((0.0, 0.0, 1.0))
                sub_r = []
                for k in range(r_seg):
                    ka = (k / float(r_seg)) * math.pi * 2.0
                    sub_r.append(bm.verts.new(Vector((cx, cy, cz)) + nrm * (math.cos(ka) * minor_r) + up * (math.sin(ka) * minor_r)))
                rings_t.append(sub_r)
            for s in range(segs):
                sn = (s + 1) % segs
                for k in range(r_seg):
                    kn = (k + 1) % r_seg
                    bm.faces.new((rings_t[s][k], rings_t[sn][k], rings_t[sn][kn], rings_t[s][kn]))
    elif style == "ife_diadem":
        # Coroa histórica real de Ilé-Ifẹ̀ (estilo cabeças de bronze do Oni de Ifẹ̀):
        # Banda/tiara estruturada de contas de coral em 4 fileiras + crista frontal real!
        z0 = head_top - 0.078
        for row_i in range(4):
            zr = z0 + row_i * 0.022
            scale_r = 1.05 - row_i * 0.04
            n_b = 34
            for i in range(n_b):
                a = (i / float(n_b)) * math.pi * 2.0
                ret = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.011)
                bmesh.ops.translate(bm, vec=(
                    head_center.x + math.cos(a) * head_rx * scale_r,
                    head_center.y + math.sin(a) * head_ry * scale_r,
                    zr,
                ), verts=ret["verts"])
        # Crista frontal vertical real de Ilé-Ifẹ̀ (em -Y testa!)
        for ci in range(5):
            ret = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.013 * (1.0 - ci * 0.12))
            bmesh.ops.translate(bm, vec=(head_center.x, head_center.y - head_ry * 1.06, z0 + 0.065 + ci * 0.022), verts=ret["verts"])
    elif style == "torosi_braids":
        # Penteado feminino nobre Nupe: base trançada rente + coque real elegante + tranças laterais
        ret = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
        for v in ret["verts"]:
            n = 1.0 + 0.06 * math.sin(math.atan2(v.co.y, v.co.x) * 14.0)
            v.co = Vector((
                head_center.x + v.co.x * head_rx * 1.04 * n,
                head_center.y + 0.015 + v.co.y * head_ry * 1.04 * n,
                head_top - 0.03 + v.co.z * 0.095 * n,
            ))
        ret2 = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.062)
        bmesh.ops.translate(bm, vec=(head_center.x, head_center.y + 0.045, head_top + 0.045), verts=ret2["verts"])
        for bi in range(18):
            a = -0.35 + (bi / 17.0) * (math.pi + 0.70)
            sx = head_center.x + math.cos(a) * (head_rx * 1.04)
            sy = head_center.y + math.sin(a) * (head_ry * 1.06)
            length = 0.22 + (bi % 3) * 0.04
            for seg in range(7):
                u = seg / 6.0
                ret_b = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.010 * (1.0 - 0.35 * u))
                bmesh.ops.translate(bm, vec=(
                    sx + math.cos(a) * 0.015 * u,
                    sy + math.sin(a) * 0.020 * u,
                    head_top - 0.05 - u * length,
                ), verts=ret_b["verts"])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(m); bm.free()
    uv = m.uv_layers.new(name="UVMap")
    for p in m.polygons:
        p.use_smooth = True
        for li in p.loop_indices:
            co = m.vertices[m.loops[li].vertex_index].co
            uv.data[li].uv = (math.atan2(co.y - head_center.y, co.x - head_center.x) / math.pi, co.z * 3.0)
    obj = bpy.data.objects.new(name, m)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    _attach_to_bone_rest(obj, arm_obj, "head", (0, 0, 0))
    return obj


def _build_coral_necklace(name, bl_verts, z_neck, arm_obj, color=(0.52, 0.06, 0.03), rows=2):
    mat, _, bsdf, _ = _new_mat(f"{name}_Mat")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    set_input(bsdf, "Roughness", 0.30)
    bm = bmesh.new()
    for r in range(rows):
        zr = z_neck - r * 0.026
        rx, ry, cy = _slice_body_envelope(bl_verts, zr, z_band=0.025, x_limit=0.22)
        n_beads = 28 + r * 6
        for i in range(n_beads):
            a = (i / float(n_beads)) * math.pi * 2.0
            drop = -0.024 * max(0.0, -math.sin(a)) * (r + 1)
            ret = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.0075)
            bmesh.ops.translate(bm, vec=(
                math.cos(a) * (rx + 0.016 + r * 0.008),
                cy + math.sin(a) * (ry + 0.016 + r * 0.008),
                zr + drop,
            ), verts=ret["verts"])
    m = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(m); bm.free()
    obj = bpy.data.objects.new(name, m)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    _attach_to_bone_rest(obj, arm_obj, "spine_03", (0, 0, 0))
    return obj


def _build_staff_or_sword(name, arm_obj, bone_name, length=1.65, is_sword=False):
    wood_mat = make_weathered_wood_ph_material(f"{name}_Wood") if polyhaven_ready() else _new_mat(f"{name}_W")[0]
    metal_mat = (
        make_ph_pbr_material("metal_plate_02", name=f"{name}_Metal", uv_scale=(2, 2, 2), tint_rgb=(0.55, 0.48, 0.42), tint_fac=0.4, rough_add=-0.15, disp_scale=0.0)
        if polyhaven_ready() else _new_mat(f"{name}_M")[0]
    )
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    if is_sword:
        bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.016, depth=0.20, location=(0, 0, 0.0))
        hilt = bpy.context.active_object; hilt.parent = root; hilt.data.materials.append(wood_mat)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0.44))
        blade = bpy.context.active_object; blade.parent = root; blade.scale = (0.065, 0.010, 0.68)
        blade.data.materials.append(metal_mat)
    else:
        bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.018, depth=length, location=(0, 0, 0.12))
        st = bpy.context.active_object; st.parent = root; st.data.materials.append(wood_mat)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.040, location=(0, 0, 0.12 + length * 0.5))
        fin = bpy.context.active_object; fin.parent = root; fin.data.materials.append(metal_mat)

    pb = arm_obj.pose.bones.get(bone_name)
    if pb:
        root.parent = arm_obj
        root.parent_type = "BONE"
        root.parent_bone = bone_name
        root.location = Vector((0.0, 0.02, 0.0))
        # Mantém cajado/espada erguido verticalmente ao lado do corpo (NUNCA cruzando na frente do rosto!)
        root.rotation_euler = Euler((math.radians(-42 if is_sword else -6), math.radians(-14 if not is_sword else 10), 0.0), "XYZ")
    return root


def _pose_dignified_idle(arm_obj, hold_right_staff=False):
    """Postura humana natural e altiva (braço esquerdo relaxado ao lado do quadril, ZERO cruzamento!)."""
    _pose_bone_armature_euler(arm_obj, "upperarm_l", rx_deg=4, ry_deg=42, rz_deg=-12)
    _pose_bone_armature_euler(arm_obj, "lowerarm_l", rx_deg=-8, ry_deg=4, rz_deg=-6)
    if hold_right_staff:
        _pose_bone_armature_euler(arm_obj, "upperarm_r", rx_deg=-14, ry_deg=-42, rz_deg=10)
        _pose_bone_armature_euler(arm_obj, "lowerarm_r", rx_deg=-36, ry_deg=-4, rz_deg=6)
    else:
        _pose_bone_armature_euler(arm_obj, "upperarm_r", rx_deg=4, ry_deg=-42, rz_deg=12)
        _pose_bone_armature_euler(arm_obj, "lowerarm_r", rx_deg=-8, ry_deg=-4, rz_deg=6)
    _pose_bone_armature_euler(arm_obj, "spine_02", rx_deg=-2, ry_deg=0, rz_deg=0)
    _pose_bone_armature_euler(arm_obj, "head", rx_deg=-2, ry_deg=0, rz_deg=0)
    bpy.context.view_layer.update()


def _head_bounds(bl_verts):
    head_pts = [v for v in bl_verts[:13380] if v.z > max(p.z for p in bl_verts[:13380]) - 0.24]
    xs, ys, zs = [p.x for p in head_pts], [p.y for p in head_pts], [p.z for p in head_pts]
    hc = Vector((0.5 * (min(xs) + max(xs)), 0.5 * (min(ys) + max(ys)), 0.5 * (min(zs) + max(zs))))
    return hc, 0.5 * (max(xs) - min(xs)), 0.5 * (max(ys) - min(ys)), max(zs)


# =============================================================================
# OS 4 PERSONAGENS ÚNICOS DO BLOCO 02 (COM ROUPAS ANATÔMICAS CONFORMAIS!)
# =============================================================================
def build_oranmiyan(location=(0, 0, 0), rot_z_deg=0.0):
    """Ọ̀rànmíyàn (pai de Ṣàngó — Príncipe Guerreiro de Ilé-Ifẹ̀, 1,89 m, rosto largo marcante)."""
    targets = [
        ("macrodetails/african-male-young.target.gz", 0.65),
        ("macrodetails/african-male-old.target.gz", 0.35),
        ("head/head-rectangular.target.gz", 0.60),
        ("chin/chin-bones-incr.target.gz", 0.60),
        ("chin/chin-width-incr.target.gz", 0.50),
        ("nose/nose-hump-incr.target.gz", 0.45),
        ("cheek/l-cheek-bones-incr.target.gz", 0.40),
        ("cheek/r-cheek-bones-incr.target.gz", 0.40),
    ]
    bl_verts, uvs, body_faces, body_face_uvs = _load_mpfb_base_and_morph(targets, target_height_m=1.89)
    skin = make_native_african_skin_material("OranmiyanSkinNative", "middleage_male", darken=0.76, roughness=0.45)
    arm_obj, body_obj, _ = _create_body_and_rig("Oranmiyan", bl_verts, uvs, body_faces, body_face_uvs, skin)

    hc, hrx, hry, htop = _head_bounds(bl_verts)
    aso_mat = make_striped_handwoven_mat("OranmiyanAso", (0.18, 0.02, 0.01), (0.04, 0.03, 0.04), (0.38, 0.22, 0.06), 18.0)
    sash_mat = make_striped_handwoven_mat("OranmiyanSash", (0.32, 0.04, 0.02), (0.16, 0.02, 0.01), (0.48, 0.28, 0.08), 14.0)
    coral_mat, _, cb, _ = _new_mat("OranmiyanCrownCoral")
    cb.inputs["Base Color"].default_value = (0.50, 0.05, 0.02, 1.0); set_input(cb, "Roughness", 0.30)

    # Pano real da cintura para baixo + faixa diagonal real sobre o ombro esquerdo (braços 100% livres!)
    _build_lower_wrapper_skirt("OranmiyanWrapper", bl_verts, 0.14, 1.08, aso_mat, body_obj, flare=0.12)
    _build_diagonal_shoulder_sash("OranmiyanRoyalSash", bl_verts, body_obj, sash_mat, half_w=0.13, clearance=0.018, jagged=False)
    _build_headwrap_or_crown("OranmiyanIfeDiadem", hc, hrx, hry, htop, arm_obj, coral_mat, style="ife_diadem")
    _build_coral_necklace("OranmiyanCoralBeads", bl_verts, 1.54, arm_obj, color=(0.52, 0.05, 0.02), rows=3)
    _pose_dignified_idle(arm_obj, hold_right_staff=True)
    _build_staff_or_sword("OranmiyanIdaSword", arm_obj, "hand_r", is_sword=True)

    arm_obj.location = Vector(location)
    arm_obj.rotation_euler = Euler((0, 0, math.radians(rot_z_deg)), "XYZ")
    return arm_obj, body_obj


def build_rei_elempe(location=(0, 0, 0), rot_z_deg=0.0):
    """Rei Elempe (soberano dos Nupe / Tapa, ~58 anos, 1,78 m, túnica ajustada anil-ouro + mangas reais!)."""
    targets = [
        ("macrodetails/african-male-old.target.gz", 0.85),
        ("head/head-oval.target.gz", 0.60),
        ("head/head-age-incr.target.gz", 0.65),
        ("head/head-fat-decr.target.gz", 0.40),
        ("nose/nose-greek-incr.target.gz", 0.40),
        ("chin/chin-width-decr.target.gz", 0.45),
    ]
    bl_verts, uvs, body_faces, body_face_uvs = _load_mpfb_base_and_morph(targets, target_height_m=1.78)
    skin = make_native_african_skin_material("ElempeSkinNative", "old_male", darken=0.80, roughness=0.52)
    arm_obj, body_obj, _ = _create_body_and_rig("ReiElempe", bl_verts, uvs, body_faces, body_face_uvs, skin)

    hc, hrx, hry, htop = _head_bounds(bl_verts)
    indigo_mat = make_striped_handwoven_mat("ElempeIndigoWeave", (0.04, 0.08, 0.19), (0.08, 0.13, 0.25), (0.42, 0.28, 0.08), 16.0)
    gold_mat = make_striped_handwoven_mat("ElempeGoldSash", (0.38, 0.22, 0.06), (0.20, 0.11, 0.04), (0.56, 0.38, 0.12), 14.0)

    # Túnica conformal ao tronco + mangas 3/4 seguindo perfeitamente os braços! + saia longa real!
    _build_fitted_sleeve_or_pants("ElempeTunicTop", body_obj, 0.94, 1.48, 0.015, indigo_mat, mask_fn=lambda c: abs(c.x) < 0.40, subdivide=1)
    _build_lower_wrapper_skirt("ElempeLongRobe", bl_verts, 0.10, 1.02, indigo_mat, body_obj, flare=0.14)
    _build_headwrap_or_crown("ElempeNupeTurban", hc, hrx, hry, htop, arm_obj, indigo_mat, style="nupe_royal")
    _build_coral_necklace("ElempeBrassNecklace", bl_verts, 1.44, arm_obj, color=(0.56, 0.36, 0.10), rows=2)
    _pose_dignified_idle(arm_obj, hold_right_staff=True)
    _build_staff_or_sword("ElempeRoyalStaff", arm_obj, "hand_r", length=1.65, is_sword=False)

    arm_obj.location = Vector(location)
    arm_obj.rotation_euler = Euler((0, 0, math.radians(rot_z_deg)), "XYZ")
    return arm_obj, body_obj


def build_torosi(location=(0, 0, 0), rot_z_deg=0.0):
    """Princesa Torôsi (filha de Elempe e mãe de Ṣàngó — mulher jovem Nupe, ~22 anos, 1,68 m)."""
    targets = [
        ("macrodetails/african-female-young.target.gz", 1.0),
        ("head/head-oval.target.gz", 0.50),
        ("cheek/l-cheek-bones-incr.target.gz", 0.35),
        ("cheek/r-cheek-bones-incr.target.gz", 0.35),
        ("chin/chin-triangle.target.gz", 0.30),
        ("mouth/mouth-cupidsbow-incr.target.gz", 0.35),
    ]
    bl_verts, uvs, body_faces, body_face_uvs = _load_mpfb_base_and_morph(targets, target_height_m=1.68)
    skin = make_native_african_skin_material("TorosiSkinNative", "young_female", darken=0.82, roughness=0.42)
    arm_obj, body_obj, _ = _create_body_and_rig("Torosi", bl_verts, uvs, body_faces, body_face_uvs, skin)

    hc, hrx, hry, htop = _head_bounds(bl_verts)
    robe_mat = make_striped_handwoven_mat("TorosiOchreCrimson", (0.34, 0.16, 0.06), (0.24, 0.04, 0.03), (0.48, 0.32, 0.12), 18.0)
    shawl_mat = make_striped_handwoven_mat("TorosiIndigoGold", (0.06, 0.10, 0.20), (0.14, 0.18, 0.28), (0.45, 0.30, 0.10), 16.0)
    hair_mat, _, hb, _ = _new_mat("TorosiBraidsMat")
    hb.inputs["Base Color"].default_value = (0.018, 0.014, 0.012, 1.0); set_input(hb, "Roughness", 0.78)

    # Corpete conformal ajustado (sem prender braços!) + saia longa + tranças nobres + colar de coral limpo!
    _build_fitted_sleeve_or_pants("TorosiBodice", body_obj, 0.92, 1.28, 0.012, robe_mat, mask_fn=lambda c: abs(c.x) < 0.21, subdivide=1)
    _build_lower_wrapper_skirt("TorosiRoyalWrapper", bl_verts, 0.08, 0.98, robe_mat, body_obj, flare=0.14)
    _build_headwrap_or_crown("TorosiNobleBraids", hc, hrx, hry, htop, arm_obj, hair_mat, style="torosi_braids")
    _build_coral_necklace("TorosiCoralJewelry", bl_verts, 1.35, arm_obj, color=(0.56, 0.07, 0.03), rows=2)
    _pose_dignified_idle(arm_obj, hold_right_staff=False)

    arm_obj.location = Vector(location)
    arm_obj.rotation_euler = Euler((0, 0, math.radians(rot_z_deg)), "XYZ")
    return arm_obj, body_obj


def build_sacerdote_nupe(location=(0, 0, 0), rot_z_deg=0.0):
    """Sacerdote Ancestral Nupe (ancião ~65 anos, 1,73 m, vestes cerimoniais brancas ajustadas ao corpo)."""
    targets = [
        ("macrodetails/african-male-old.target.gz", 1.0),
        ("head/head-age-incr.target.gz", 0.90),
        ("head/head-fat-decr.target.gz", 0.60),
        ("head/head-invertedtriangular.target.gz", 0.45),
        ("chin/chin-bones-decr.target.gz", 0.45),
    ]
    bl_verts, uvs, body_faces, body_face_uvs = _load_mpfb_base_and_morph(targets, target_height_m=1.73)
    skin = make_native_african_skin_material("PriestSkinNative", "old_male", darken=0.74, roughness=0.58)
    arm_obj, body_obj, _ = _create_body_and_rig("SacerdoteNupe", bl_verts, uvs, body_faces, body_face_uvs, skin)

    hc, hrx, hry, htop = _head_bounds(bl_verts)
    white_mat = make_striped_handwoven_mat("PriestWhiteWeave", (0.64, 0.58, 0.50), (0.52, 0.46, 0.39), (0.74, 0.68, 0.60), 20.0)

    _build_fitted_sleeve_or_pants("PriestTunicTop", body_obj, 0.92, 1.44, 0.015, white_mat, mask_fn=lambda c: abs(c.x) < 0.38, subdivide=1)
    _build_lower_wrapper_skirt("PriestCeremonialRobe", bl_verts, 0.10, 0.98, white_mat, body_obj, flare=0.12)
    _build_headwrap_or_crown("PriestCap", hc, hrx, hry, htop, arm_obj, white_mat, style="nupe_royal")
    _build_coral_necklace("PriestWhiteBeads", bl_verts, 1.40, arm_obj, color=(0.82, 0.78, 0.70), rows=1)
    _pose_dignified_idle(arm_obj, hold_right_staff=True)
    _build_staff_or_sword("PriestRitualStaff", arm_obj, "hand_r", length=1.62, is_sword=False)

    arm_obj.location = Vector(location)
    arm_obj.rotation_euler = Euler((0, 0, math.radians(rot_z_deg)), "XYZ")
    return arm_obj, body_obj


def export_all_bloco02_character_blends():
    specs = [
        ("oranmiyan_ile_ife.blend", build_oranmiyan),
        ("rei_elempe_nupe.blend",   build_rei_elempe),
        ("torosi_nupe.blend",       build_torosi),
        ("sacerdote_nupe.blend",    build_sacerdote_nupe),
    ]
    for fname, fn in specs:
        reset_scene()
        fn((0, 0, 0), rot_z_deg=0.0)
        out_p = ASSETS_3D / fname
        for junk in (out_p.with_suffix(".blend@"), out_p.with_suffix(".blend1")):
            if junk.exists():
                try:
                    junk.unlink()
                except Exception:
                    pass
        bpy.ops.wm.save_as_mainfile(filepath=str(out_p), relative_remap=True)
        print(f"✓ Salvo personagem Bloco 02 v2: {out_p} ({out_p.stat().st_size / 1048576:.2f} MB)", flush=True)


if __name__ == "__main__":
    export_all_bloco02_character_blends()

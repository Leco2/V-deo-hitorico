"""
Ativos 3D Hero do BLOCO 03 (O Irmão Pacífico e a Ascensão do Quarto Aláàfin) — Blender 5.2 Cycles.
Consulta o estilo.md + AGENTS.md:
- ZERO livro ou papel anacrônico!
- 100% texturas PBR 2K reais do Poly Haven (Diffuse + NormalGL + Roughness + Displacement) em 3 escalas.
- ZERO poeira dourada artificial / ZERO brilho plástico.

Ativos construídos aqui:
1. `build_royal_ade_crown_altar()` — Coroa Ancestral de Ọ̀yọ́ (*Adé*) com contas de coral desgastadas,
   búzios reais e aros de latão envelhecido pousada sobre altar rústico de barro e madeira Iroko.
2. `build_tactical_clay_kingdom_map()` — Tabuleiro tático esculpido em relevo de barro laterítico
   sobre mesa de madeira Iroko com rotas comerciais, rios, marcadores de terracota (Òkò/Ọ̀yọ́, Òwu,
   Nupe, Ilé-Ifẹ̀), pontas de ferro forjado e búzios.
3. `build_cowrie_shells_cluster()` — Búzios reais (*Owó Ẹyọ*) esculpidos em macro (domo + fenda
   dentada + sujeira de terra laterítica nas ranhuras) espalhados sobre solo vermelho deslocado.
4. `build_owu_war_banner()` — Estandartes hostis de Òwu (índigo escuro/ocre) e estandartes carmesim
   de Ọ̀yọ́ em tecido pesado 2K (`rough_linen` + `hessian_380`).
5. `export_ajaka_exile_blend()` — Modelo 3D limpo de Rei Àjàká (pele UV nativa, vestes claras
   de algodão de tear manual, cajado de madeira) para uso exclusivo em silhueta distante de costas.
"""
import json
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bmesh
import bpy
from mathutils import Euler, Vector

from cycles_utils import find_node, reset_scene, set_input
from polyhaven_oyo import (
    PH_ROOT,
    _load_image,
    make_ph_pbr_material,
    make_scratched_metal_ph_material,
    make_weathered_wood_ph_material,
    make_worn_leather_ph_material,
    polyhaven_ready,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ASSETS_3D = PROJECT_ROOT / "assets_3d"


def _new_mat(name):
    mat = bpy.data.materials.new(name)
    if hasattr(mat, "use_nodes"):
        mat.use_nodes = True
    nt = mat.node_tree
    return mat, nt, find_node(nt.nodes, "BSDF_PRINCIPLED"), find_node(nt.nodes, "OUTPUT_MATERIAL")


def _apply_cubic_uv(mesh, tile_m=0.5):
    uv_l = mesh.uv_layers.active or mesh.uv_layers.new(name="UVMap")
    for poly in mesh.polygons:
        nx, ny, nz = abs(poly.normal.x), abs(poly.normal.y), abs(poly.normal.z)
        for li in poly.loop_indices:
            co = mesh.vertices[mesh.loops[li].vertex_index].co
            if nx >= ny and nx >= nz:
                uv_l.data[li].uv = (co.y / tile_m, co.z / tile_m)
            elif ny >= nx and ny >= nz:
                uv_l.data[li].uv = (co.x / tile_m, co.z / tile_m)
            else:
                uv_l.data[li].uv = (co.x / tile_m, co.y / tile_m)


def make_aged_coral_bead_mat(name="AgedCoralRoyalBead"):
    """Contas reais de coral antigo com desgaste fosco e poeira nas frestas (ZERO plástico brilhante!)."""
    mat, nt, bsdf, _ = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 48.0
    n.inputs["Detail"].default_value = 8.0
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.19, 0.028, 0.015, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.34, 0.062, 0.032, 1.0)
    nt.links.new(n.outputs["Fac"], ramp.inputs["Fac"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.025
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    mx.blend_type = "MULTIPLY"
    mx.inputs["Factor"].default_value = 0.72
    nt.links.new(ramp.outputs["Color"], mx.inputs[6])
    nt.links.new(ao.outputs["AO"], mx.inputs[7])
    nt.links.new(mx.outputs[2], bsdf.inputs["Base Color"])

    set_input(bsdf, "Roughness", 0.42)
    set_input(bsdf, "Specular IOR Level", 0.36)
    set_input(bsdf, "Coat Weight", 0.12)
    set_input(bsdf, "Coat Roughness", 0.35)
    set_input(bsdf, "Subsurface Weight", 0.05)

    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = 0.22
    b.inputs["Distance"].default_value = 0.0012
    nt.links.new(n.outputs["Fac"], b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_cowrie_shell_mat(name="CowrieShellOwoEyoMat"):
    """Esmalte natural envelhecido de búzio (*Owó Ẹyọ*) com terra laterítica nos sulcos da fenda!"""
    mat, nt, bsdf, _ = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 38.0
    n.inputs["Detail"].default_value = 9.0
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.28
    ramp.color_ramp.elements[0].color = (0.34, 0.24, 0.15, 1.0)  # manchas ocre/terra antiga
    ramp.color_ramp.elements[1].position = 0.72
    ramp.color_ramp.elements[1].color = (0.64, 0.56, 0.44, 1.0)  # marfim/esmalte natural fosco
    nt.links.new(n.outputs["Fac"], ramp.inputs["Fac"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.018
    # Escurece fenda e dentes com tom de terra vermelha seca (não preto puro!)
    mx_dirt = nt.nodes.new("ShaderNodeMix")
    mx_dirt.data_type = "RGBA"
    mx_dirt.inputs[6].default_value = (0.14, 0.055, 0.025, 1.0)
    nt.links.new(ao.outputs["AO"], mx_dirt.inputs["Factor"])
    nt.links.new(ramp.outputs["Color"], mx_dirt.inputs[7])
    nt.links.new(mx_dirt.outputs[2], bsdf.inputs["Base Color"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value = 0.25
    mr.inputs["From Max"].default_value = 0.78
    mr.inputs["To Min"].default_value = 0.26
    mr.inputs["To Max"].default_value = 0.58
    nt.links.new(n.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    set_input(bsdf, "Specular IOR Level", 0.45)
    set_input(bsdf, "Subsurface Weight", 0.08)
    set_input(bsdf, "Subsurface Scale", 0.002)

    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = 0.28
    b.inputs["Distance"].default_value = 0.0010
    nt.links.new(n.outputs["Fac"], b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _create_single_cowrie_bmesh(bm, center, rot_euler, scale=1.0):
    """Esculpe um búzio (*Monetaria moneta* / *Owó Ẹyọ*) realista (~2,6 cm) com domo + fenda central!"""
    ret = bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=1.0)
    verts = ret["verts"]
    rot_m = Euler(rot_euler, "XYZ").to_matrix()
    for v in verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        # Alongamento oval (2,6 cm x 1,7 cm x 1,1 cm) + base plana com fenda longitudinal dentada!
        sx = x * 0.0085 * scale
        sy = y * 0.0135 * scale
        if z < 0.0:
            # Base com sulco da fenda (slit) ao longo de Y e pequenos dentes laterais
            slit = math.exp(-((x / 0.16) ** 2)) * 0.0036 * scale
            teeth = 0.00055 * scale * math.sin(y * 28.0) * math.exp(-((abs(x) - 0.22) / 0.14) ** 2)
            sz = z * 0.0032 * scale + slit - teeth
        else:
            # Dorso abaulado assimétrico suave
            sz = (z ** 0.85) * 0.0072 * scale
        v.co = Vector(center) + (rot_m @ Vector((sx, sy, sz)))


# =============================================================================
# 1. COROA ANCESTRAL DE Ọ̀YỌ́ (*ADÉ*) 100% 3D NO BLENDER (TECIDO + MICRO-CONTAS + ÌBÒJÚ + ÒKÍN)
# =============================================================================
def _make_glass_bead_mat(name, base_rgb, dark_rgb, roughness=0.26):
    """Shader realista de conta antiga de coral/vidro (brilho sutil orgânico + AO nas frestas, ZERO madeira lisa!)."""
    mat, nt, bsdf, _ = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 95.0
    n.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (*dark_rgb, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (*base_rgb, 1.0)
    nt.links.new(n.outputs["Fac"], ramp.inputs["Fac"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 2
    ao.inputs["Distance"].default_value = 0.014
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    mx.blend_type = "MULTIPLY"
    mx.inputs["Factor"].default_value = 0.78
    nt.links.new(ramp.outputs["Color"], mx.inputs[6])
    nt.links.new(ao.outputs["AO"], mx.inputs[7])
    nt.links.new(mx.outputs[2], bsdf.inputs["Base Color"])

    set_input(bsdf, "Roughness", roughness)
    set_input(bsdf, "Specular IOR Level", 0.52)
    set_input(bsdf, "Coat Weight", 0.25)
    set_input(bsdf, "Coat Roughness", 0.24)
    return mat


def _build_sculpted_okin_bird_3d(bm, base_z):
    """Esculpe em 3D o pássaro real Yorùbá (*Òkín*) pousado no topo da Coroa Adé (corpo, pescoço, bico, asas, cauda e pés)."""
    for sx in (-0.0085, 0.0085):
        r_leg = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.0026, radius2=0.0022, depth=0.024)
        bmesh.ops.translate(bm, vec=(sx, 0.0, base_z + 0.012), verts=r_leg["verts"])
    r_body = bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=1.0)
    rot_b = Euler((math.radians(-22.0), 0.0, 0.0), "XYZ").to_matrix()
    for v in r_body["verts"]:
        v.co = rot_b @ Vector((v.co.x * 0.018, v.co.y * 0.032, v.co.z * 0.019)) + Vector((0.0, 0.002, base_z + 0.036))
    r_neck = bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.010, radius2=0.0072, depth=0.028)
    rot_n = Euler((math.radians(18.0), 0.0, 0.0), "XYZ").to_matrix()
    bmesh.ops.rotate(bm, verts=r_neck["verts"], cent=(0, 0, 0), matrix=rot_n)
    bmesh.ops.translate(bm, vec=(0.0, -0.022, base_z + 0.058), verts=r_neck["verts"])
    r_head = bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=10, radius=0.0115)
    for v in r_head["verts"]:
        v.co = Vector((v.co.x * 0.88, v.co.y * 1.12, v.co.z * 0.95)) + Vector((0.0, -0.028, base_z + 0.074))
    r_beak = bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.0046, radius2=0.0008, depth=0.026)
    rot_bk = Euler((math.radians(102.0), 0.0, 0.0), "XYZ").to_matrix()
    bmesh.ops.rotate(bm, verts=r_beak["verts"], cent=(0, 0, 0), matrix=rot_bk)
    bmesh.ops.translate(bm, vec=(0.0, -0.047, base_z + 0.071), verts=r_beak["verts"])
    for sx in (-1.0, 1.0):
        r_w = bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=1.0)
        rot_w = Euler((math.radians(-26.0), math.radians(sx * 10.0), math.radians(sx * -8.0)), "XYZ").to_matrix()
        for v in r_w["verts"]:
            v.co = rot_w @ Vector((v.co.x * 0.007, v.co.y * 0.028, v.co.z * 0.013)) + Vector((sx * 0.016, 0.006, base_z + 0.038))
    for ti in (-1, 0, 1):
        r_tl = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.0065, radius2=0.0025, depth=0.046)
        rot_t = Euler((math.radians(-52.0), math.radians(ti * 10.0), math.radians(ti * 14.0)), "XYZ").to_matrix()
        bmesh.ops.rotate(bm, verts=r_tl["verts"], cent=(0, 0, 0), matrix=rot_t)
        bmesh.ops.translate(bm, vec=(ti * 0.006, 0.040, base_z + 0.056), verts=r_tl["verts"])


def build_royal_ade_crown_altar(location=(0.0, 0.0, 0.0)):
    """
    Coroa Real Yorùbá (*Adé*) 100% 3D no Blender Cycles:
    - Suporte interno escuro elevado (0,22 m) para que as 68 longas franjas de contas (*ìbòjú*) caiam
      verticalmente da aba até repousarem e se espalharem sobre a tábua de madeira Iroko;
    - Base de tecido escuro bordado (`hessian_380` 2K) coberta por >4.500 micro-contas orgânicas de coral,
      índigo, ocre e marfim com variação manual (ZERO cone liso de madeira pintada!);
    - Anel de 28 búzios naturais esculpidos na aba + pássaro ancestral *Òkín* esculpido em bronze no topo!
    """
    root = bpy.data.objects.new("OyoRoyalCrownAltarRoot", None)
    bpy.context.scene.collection.objects.link(root)
    root.location = Vector(location)

    wood_mat = make_weathered_wood_ph_material("CrownAltarWood2K") if polyhaven_ready() else _new_mat("WFB")[0]
    mud_mat = (
        make_ph_pbr_material(
            "red_plaster_weathered", name="CrownAltarMud2K",
            uv_scale=(1.5, 1.5, 1.0), tint_rgb=(0.56, 0.28, 0.16),
            tint_fac=0.58, rough_add=0.16, normal_strength=1.55, disp_scale=0.0,
        )
        if polyhaven_ready() else _new_mat("MFB")[0]
    )
    cloth_mat = (
        make_ph_pbr_material(
            "hessian_380", name="CrownDarkClothSub2K",
            uv_scale=(10.0, 10.0, 10.0), tint_rgb=(0.045, 0.032, 0.025),
            tint_fac=0.88, rough_add=0.18, normal_strength=1.65, disp_scale=0.0,
        )
        if polyhaven_ready() else _new_mat("CFB")[0]
    )
    brass_mat = make_scratched_metal_ph_material("CrownOkinBronze2K", brass=True) if polyhaven_ready() else _new_mat("BFB")[0]
    coral_mat = _make_glass_bead_mat("CrownCoralMicroBead", (0.36, 0.058, 0.026), (0.14, 0.018, 0.008), roughness=0.25)
    indigo_mat = _make_glass_bead_mat("CrownIndigoMicroBead", (0.045, 0.080, 0.145), (0.014, 0.024, 0.048), roughness=0.24)
    ochre_mat = _make_glass_bead_mat("CrownOchreMicroBead", (0.48, 0.30, 0.095), (0.20, 0.12, 0.032), roughness=0.28)
    cream_mat = _make_glass_bead_mat("CrownCreamMicroBead", (0.64, 0.54, 0.38), (0.28, 0.22, 0.14), roughness=0.28)
    cowrie_mat = make_cowrie_shell_mat("CrownCowrieRimMat")

    # Pedestal/altar de barro compactado (0,80 m alt.)
    bm_alt = bmesh.new()
    bmesh.ops.create_cube(bm_alt, size=1.0)
    bmesh.ops.subdivide_edges(bm_alt, edges=bm_alt.edges, cuts=6, use_grid_fill=True)
    rng = random.Random(901)
    for v in bm_alt.verts:
        v.co = Vector((v.co.x * 1.35, v.co.y * 0.90, (v.co.z + 0.5) * 0.80))
        if v.co.z > 0.05:
            v.co.x += rng.uniform(-0.012, 0.012)
            v.co.y += rng.uniform(-0.012, 0.012)
    bmesh.ops.recalc_face_normals(bm_alt, faces=bm_alt.faces)
    m_alt = bpy.data.meshes.new("CrownAltarMudMesh")
    bm_alt.to_mesh(m_alt)
    bm_alt.free()
    _apply_cubic_uv(m_alt, tile_m=0.65)
    for p in m_alt.polygons:
        p.use_smooth = True
    alt_obj = bpy.data.objects.new("CrownAltarMud", m_alt)
    bpy.context.scene.collection.objects.link(alt_obj)
    alt_obj.parent = root
    alt_obj.data.materials.append(mud_mat)

    # Prancha grossa envelhecida de madeira Iroko (topo em z = 0.870)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.835))
    plank = bpy.context.active_object
    plank.name = "CrownAltarIrokoPlank"
    plank.scale = (1.15, 0.72, 0.070)
    bpy.ops.object.transform_apply(scale=True)
    _apply_cubic_uv(plank.data, tile_m=0.45)
    plank.parent = root
    plank.data.materials.append(wood_mat)
    table_z = 0.870

    # Suporte interno escuro de madeira sob a coroa (eleva a coroa 22 cm para a longa franja ìbòjú cair!)
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.072, depth=0.225, location=(0.0, 0.0, table_z + 0.112))
    stand = bpy.context.active_object
    stand.name = "CrownInnerDarkStand"
    stand.parent = root
    stand.data.materials.append(cloth_mat)

    # Corpo cônico real de tecido/couro escuro bordado (base z0 = 1.09, altura 0,305 m, raio 0,114 -> 0,022 m)
    z0 = table_z + 0.220
    crown_h = 0.305
    bm_c = bmesh.new()
    rings = []
    n_rings, n_segs = 18, 44
    for ir in range(n_rings + 1):
        f = ir / float(n_rings)
        z = z0 + f * crown_h
        rad = 0.114 * (1.0 - 0.80 * (f ** 1.18)) + 0.007 * math.sin(f * math.pi)
        row = []
        for s in range(n_segs):
            a = (s / float(n_segs)) * math.pi * 2.0
            wob = 0.0014 * math.sin(a * 5.0 + f * 9.0)
            row.append(bm_c.verts.new((math.cos(a) * (rad + wob), math.sin(a) * (rad + wob), z)))
        rings.append(row)
    for ir in range(n_rings):
        for s in range(n_segs):
            sn = (s + 1) % n_segs
            bm_c.faces.new((rings[ir][s], rings[ir][sn], rings[ir + 1][sn], rings[ir + 1][s]))
    bm_c.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm_c, faces=bm_c.faces)
    m_c = bpy.data.meshes.new("RoyalAdeClothCoreMesh")
    bm_c.to_mesh(m_c)
    bm_c.free()
    _apply_cubic_uv(m_c, tile_m=0.18)
    for p in m_c.polygons:
        p.use_smooth = True
    core_obj = bpy.data.objects.new("RoyalAdeClothCore", m_c)
    bpy.context.scene.collection.objects.link(core_obj)
    core_obj.parent = root
    core_obj.data.materials.append(cloth_mat)

    # 38 fileiras DENSAS de micro-contas orgânicas (~4.500 contas 3D reais!) em motivos tradicionais Yorùbá
    bm_coral = bmesh.new()
    bm_indigo = bmesh.new()
    bm_ochre = bmesh.new()
    bm_cream = bmesh.new()
    rng_b = random.Random(915)

    for ir in range(1, 39):
        f = ir / 39.0
        z = z0 + 0.014 + f * (crown_h - 0.020)
        rad = 0.114 * (1.0 - 0.80 * (f ** 1.18)) + 0.007 * math.sin(f * math.pi) + 0.0028
        cnt = max(22, int(rad * 760))
        for s in range(cnt):
            a = (s / float(cnt)) * math.pi * 2.0 + (ir % 2) * (math.pi / cnt)
            ang_deg = (math.degrees(a) % 90.0) - 45.0
            in_medallion = (0.18 < f < 0.62) and (abs(ang_deg) < 24.0)
            dist_med = math.hypot((ang_deg / 24.0), (f - 0.40) / 0.22)
            if in_medallion and 0.78 < dist_med < 0.98:
                bm_t = bm_cream
            elif in_medallion and dist_med <= 0.78:
                is_eye = (0.42 < f < 0.48) and (8.0 < abs(ang_deg) < 16.0)
                bm_t = bm_cream if is_eye else (bm_indigo if (ir + s) % 3 != 0 else bm_coral)
            else:
                zig = int((s * 0.35) + ir * 0.8) % 8
                if zig in (0, 1, 2):
                    bm_t = bm_coral
                elif zig in (3, 4):
                    bm_t = bm_indigo
                elif zig in (5, 6):
                    bm_t = bm_ochre
                else:
                    bm_t = bm_cream

            br = 0.0033 * rng_b.uniform(0.84, 1.18)
            jitter_r = rng_b.uniform(-0.0007, 0.0010)
            jitter_z = rng_b.uniform(-0.0008, 0.0008)
            ret = bmesh.ops.create_icosphere(bm_t, subdivisions=1, radius=br)
            bmesh.ops.translate(
                bm_t,
                vec=(math.cos(a) * (rad + jitter_r), math.sin(a) * (rad + jitter_r), z + jitter_z),
                verts=ret["verts"],
            )

    # 108 LONGAS FRANJAS PENDENTES (*ÌBÒJÚ*) — fios verticais densos e contínuos caindo até a mesa de madeira!
    n_strands = 108
    for fi in range(n_strands):
        a = (fi / float(n_strands)) * math.pi * 2.0 + rng_b.uniform(-0.010, 0.010)
        strand_len_extra = rng_b.uniform(0.06, 0.16)
        curl_dir = rng_b.uniform(-0.42, 0.42)
        pal_cycle = [bm_cream, bm_coral, bm_indigo, bm_ochre, bm_coral, bm_cream]
        bm_strand = pal_cycle[fi % len(pal_cycle)]
        n_beads_v = 48
        for bi in range(n_beads_v):
            t_b = bi / float(n_beads_v - 1)
            z_raw = (z0 + 0.002) - t_b * (0.225 + strand_len_extra)
            if z_raw >= table_z + 0.004:
                r_cur = 0.117 + 0.0035 * math.sin(t_b * 5.0 + fi)
                ang_cur = a + 0.010 * math.sin(t_b * 4.0 + fi * 0.7)
                z_cur = z_raw
            else:
                spill = (table_z + 0.004) - z_raw
                r_cur = 0.118 + spill * 0.92
                ang_cur = a + curl_dir * (spill * 2.8)
                z_cur = table_z + 0.0045 + 0.0012 * math.sin(fi * 1.7 + bi)
            bm_t = bm_cream if (bi % 9 == 0) else bm_strand
            br = 0.0032 * rng_b.uniform(0.90, 1.10)
            ret = bmesh.ops.create_icosphere(bm_t, subdivisions=1, radius=br)
            bmesh.ops.translate(bm_t, vec=(math.cos(ang_cur) * r_cur, math.sin(ang_cur) * r_cur, z_cur), verts=ret["verts"])

    for suf, bm_cur, mat_cur in (
        ("Coral", bm_coral, coral_mat),
        ("Indigo", bm_indigo, indigo_mat),
        ("Ochre", bm_ochre, ochre_mat),
        ("Cream", bm_cream, cream_mat),
    ):
        mb = bpy.data.meshes.new(f"RoyalAde{suf}MicroBeadsMesh")
        bm_cur.to_mesh(mb)
        bm_cur.free()
        for p in mb.polygons:
            p.use_smooth = True
        bo = bpy.data.objects.new(f"RoyalAde{suf}MicroBeads", mb)
        bpy.context.scene.collection.objects.link(bo)
        bo.parent = root
        bo.data.materials.append(mat_cur)

    # Anel denso de 28 búzios naturais esculpidos com a fenda dentada voltada para fora!
    bm_cw = bmesh.new()
    for ci in range(28):
        a = (ci / 28.0) * math.pi * 2.0
        _create_single_cowrie_bmesh(
            bm_cw,
            center=(math.cos(a) * 0.119, math.sin(a) * 0.119, z0 + 0.008),
            rot_euler=(math.radians(-82.0), math.radians(rng.uniform(-6, 6)), a + math.radians(90.0)),
            scale=0.88,
        )
    m_cw = bpy.data.meshes.new("RoyalAdeCowrieRimMesh")
    bm_cw.to_mesh(m_cw)
    bm_cw.free()
    for p in m_cw.polygons:
        p.use_smooth = True
    cw_obj = bpy.data.objects.new("RoyalAdeCowrieRim", m_cw)
    bpy.context.scene.collection.objects.link(cw_obj)
    cw_obj.parent = root
    cw_obj.data.materials.append(cowrie_mat)

    # Pássaro real *Òkín* esculpido em 3D (bronze oxidado) no topo da coroa!
    bm_bird = bmesh.new()
    _build_sculpted_okin_bird_3d(bm_bird, base_z=z0 + crown_h - 0.004)
    bmesh.ops.recalc_face_normals(bm_bird, faces=bm_bird.faces)
    m_bird = bpy.data.meshes.new("RoyalAdeOkinBirdMesh")
    bm_bird.to_mesh(m_bird)
    bm_bird.free()
    _apply_cubic_uv(m_bird, tile_m=0.08)
    for p in m_bird.polygons:
        p.use_smooth = True
    bird_obj = bpy.data.objects.new("RoyalAdeOkinBird", m_bird)
    bpy.context.scene.collection.objects.link(bird_obj)
    bird_obj.parent = root
    bird_obj.data.materials.append(brass_mat)

    return root


# =============================================================================
# 2. TABULEIRO TÁTICO DE REINOS EM BARRO E MADEIRA (CENA 09 P3 — ZERO PAPEL!)
# =============================================================================
def build_tactical_clay_kingdom_map(location=(0.0, 0.0, 0.0)):
    """
    Mapa topográfico tático esculpido em relevo de barro laterítico dentro de moldura
    pesada de madeira Iroko: rios cavados, colinas da savana, rotas comerciais e marcadores
    de terracota/ferro/búzios representando Òkò/Ọ̀yọ́, Òwu, Nupe e Ilé-Ifẹ̀!
    """
    root = bpy.data.objects.new("TacticalClayMapRoot", None)
    bpy.context.scene.collection.objects.link(root)
    root.location = Vector(location)

    wood_mat = make_weathered_wood_ph_material("TacticalTableWood2K") if polyhaven_ready() else _new_mat("TW")[0]
    clay_mat = (
        make_ph_pbr_material(
            "cracked_red_ground", name="TacticalClayRelief2K",
            uv_scale=(3.2, 2.2, 1.0), tint_rgb=(0.74, 0.42, 0.24),
            tint_fac=0.42, rough_add=0.12, normal_strength=1.45, disp_scale=0.0,
        )
        if polyhaven_ready() else _new_mat("TC")[0]
    )
    river_mat, _, rb, _ = _new_mat("TacticalRiverSlate")
    rb.inputs["Base Color"].default_value = (0.045, 0.068, 0.095, 1.0)
    set_input(rb, "Roughness", 0.34)
    iron_mat = make_scratched_metal_ph_material("TacticalIronMarkers2K", brass=False) if polyhaven_ready() else _new_mat("TI")[0]
    brass_mat = make_scratched_metal_ph_material("TacticalBrassMarkers2K", brass=True) if polyhaven_ready() else _new_mat("TB")[0]
    terra_mat = (
        make_ph_pbr_material(
            "red_mud_stones", name="TacticalTerracottaPieces2K",
            uv_scale=(4.0, 4.0, 4.0), tint_rgb=(0.68, 0.26, 0.14),
            tint_fac=0.58, rough_add=0.16, normal_strength=1.2, disp_scale=0.0,
        )
        if polyhaven_ready() else _new_mat("TT")[0]
    )
    cowrie_mat = make_cowrie_shell_mat("TacticalMapCowries")

    # Mesa rústica pesada de madeira Iroko (2,4 m x 1,6 m, tampo em z = 0,84 m)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.78))
    base = bpy.context.active_object
    base.name = "TacticalMapTableTop"
    base.scale = (2.48, 1.68, 0.12)
    bpy.ops.object.transform_apply(scale=True)
    _apply_cubic_uv(base.data, tile_m=0.65)
    base.parent = root
    base.data.materials.append(wood_mat)

    for li, (lx, ly) in enumerate(((-1.05, -0.68), (1.05, -0.68), (-1.05, 0.68), (1.05, 0.68))):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(lx, ly, 0.36))
        leg = bpy.context.active_object
        leg.name = f"TacticalTableLeg_{li}"
        leg.scale = (0.14, 0.14, 0.72)
        bpy.ops.object.transform_apply(scale=True)
        _apply_cubic_uv(leg.data, tile_m=0.5)
        leg.parent = root
        leg.data.materials.append(wood_mat)

    # Moldura elevada ao redor da bandeja de barro
    for bi, (bx, by, sx, sy) in enumerate((
        (0.0, -0.78, 2.48, 0.12), (0.0, 0.78, 2.48, 0.12),
        (-1.18, 0.0, 0.12, 1.44), (1.18, 0.0, 0.12, 1.44),
    )):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(bx, by, 0.88))
        rim = bpy.context.active_object
        rim.name = f"TacticalMapRim_{bi}"
        rim.scale = (sx, sy, 0.09)
        bpy.ops.object.transform_apply(scale=True)
        _apply_cubic_uv(rim.data, tile_m=0.5)
        rim.parent = root
        rim.data.materials.append(wood_mat)

    # Terreno topográfico esculpido em barro laterítico (malha 96x64 com rios cavados + colinas!)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=96, y_subdivisions=64, size=1.0, location=(0.0, 0.0, 0.845))
    relief = bpy.context.active_object
    relief.name = "TacticalClayTerrain"
    relief.scale = (2.24, 1.44, 1.0)
    bpy.ops.object.transform_apply(scale=True)

    def _river_y(x):
        return 0.24 * math.sin(x * 1.45 + 0.4) + 0.14 * x

    for v in relief.data.vertices:
        x, y = v.co.x, v.co.y
        # Colinas e vales da savana da África Ocidental
        hills = 0.042 * math.sin(x * 2.8) * math.cos(y * 3.1) + 0.025 * math.sin(x * 5.2 + y * 4.4)
        ridge = 0.055 * math.exp(-(((x + 0.55) / 0.45) ** 2 + ((y - 0.35) / 0.32) ** 2))
        ridge2 = 0.048 * math.exp(-(((x - 0.65) / 0.42) ** 2 + ((y + 0.25) / 0.35) ** 2))
        # Leito do rio Níger / Ọ̀ṣun cavado em baixo-relevo
        d_riv = abs(y - _river_y(x))
        river_carve = -0.048 * math.exp(-((d_riv / 0.065) ** 2))
        v.co.z = 0.855 + max(0.0, hills + ridge + ridge2) + river_carve
    for p in relief.data.polygons:
        p.use_smooth = True
    relief.parent = root
    relief.data.materials.append(clay_mat)

    # Faixa de água azul-ardósia (#4B627A / #0F1B29) dentro do leito cavado do rio!
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, 0.0, 0.822))
    water = bpy.context.active_object
    water.name = "TacticalRiverInlay"
    water.scale = (2.22, 1.42, 1.0)
    water.parent = root
    water.data.materials.append(river_mat)

    # Cidadelas esculpidas em terracota: Òkò/Ọ̀yọ́ (centro), Òwu (sudoeste rival), Nupe (norte), Ilé-Ifẹ̀ (sul)!
    kingdoms = [
        ("OyoOko",  (-0.12,  0.02, 0.875), 0.14, 0.095, brass_mat),   # Ọ̀yọ́ / Òkò (centro)
        ("Owu",     (-0.68, -0.34, 0.872), 0.12, 0.085, iron_mat),    # Òwu (rival do Ọlọ́wù!)
        ("Nupe",    ( 0.48,  0.38, 0.878), 0.11, 0.075, terra_mat),   # Terra Nupe ao norte
        ("IleIfe",  ( 0.34, -0.38, 0.872), 0.10, 0.080, terra_mat),   # Ilé-Ifẹ̀ ao sul
    ]
    for kname, (kx, ky, kz), krad, kh, kmat in kingdoms:
        # Muralha circular rústica de barro
        bpy.ops.mesh.primitive_torus_add(
            major_radius=krad, minor_radius=0.018, major_segments=24, minor_segments=8,
            location=(kx, ky, kz),
        )
        kwall = bpy.context.active_object
        kwall.name = f"KingdomWall_{kname}"
        kwall.parent = root
        kwall.data.materials.append(terra_mat)
        # Marco central do soberano (torre/obelisco de terracota ou metal)
        bpy.ops.mesh.primitive_cone_add(
            vertices=8, radius1=0.026, radius2=0.008, depth=kh,
            location=(kx, ky, kz + kh * 0.5),
        )
        ktow = bpy.context.active_object
        ktow.name = f"KingdomToken_{kname}"
        ktow.parent = root
        ktow.data.materials.append(kmat)

    # Pontas de seta / lança de ferro forjado marcando o cerco de Òwu apontando para Òkò/Ọ̀yọ́!
    for ai, (ax, ay, rot_z) in enumerate((
        (-0.46, -0.22, -32.0), (-0.38, -0.14, -36.0), (-0.54, -0.08, -14.0),
        ( 0.18,  0.22, 138.0), ( 0.08, -0.24,  62.0),
    )):
        bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.020, radius2=0.002, depth=0.085, location=(ax, ay, 0.876))
        arr = bpy.context.active_object
        arr.name = f"TacticalIronArrow_{ai}"
        arr.scale = (1.0, 0.35, 1.0)
        arr.rotation_euler = Euler((math.radians(90.0), 0.0, math.radians(rot_z)), "XYZ")
        arr.parent = root
        arr.data.materials.append(iron_mat)

    # Búzios marcando rotas comerciais e tributos ao longo do tabuleiro
    bm_mc = bmesh.new()
    rng_c = random.Random(909)
    route_pts = [
        (-0.52, -0.26), (-0.34, -0.12), (-0.22, -0.04),
        (0.06, 0.12), (0.24, 0.24), (0.38, 0.32),
        (0.12, -0.16), (0.22, -0.28),
    ]
    for rx, ry in route_pts:
        _create_single_cowrie_bmesh(
            bm_mc,
            center=(rx + rng_c.uniform(-0.02, 0.02), ry + rng_c.uniform(-0.02, 0.02), 0.876),
            rot_euler=(0.0, 0.0, rng_c.uniform(0.0, math.pi * 2.0)),
            scale=1.35,
        )
    m_mc = bpy.data.meshes.new("TacticalRouteCowriesMesh")
    bm_mc.to_mesh(m_mc)
    bm_mc.free()
    for p in m_mc.polygons:
        p.use_smooth = True
    mc_obj = bpy.data.objects.new("TacticalRouteCowries", m_mc)
    bpy.context.scene.collection.objects.link(mc_obj)
    mc_obj.parent = root
    mc_obj.data.materials.append(cowrie_mat)

    return root


# =============================================================================
# 3. BÚZIOS REAIS (*OWÓ ẸYỌ*) EM CLOSE MACRO SOBRE TERRA VERMELHA (CENA 11 P3)
# =============================================================================
def build_cowrie_shells_cluster(location=(0.0, 0.0, 0.0), count=34, spread=0.22, seed=1103):
    """Conjunto macro realista de búzios (*Owó Ẹyọ*) derramados na terra vermelha (alguns com a fenda para cima!)."""
    cowrie_mat = make_cowrie_shell_mat("MacroCowrieOwoEyoMat")
    bm = bmesh.new()
    rng = random.Random(seed)
    # 1 búzio herói bem no centro com a fenda dentada voltada para cima!
    _create_single_cowrie_bmesh(
        bm,
        center=(0.0, 0.0, 0.011),
        rot_euler=(math.radians(176.0), math.radians(4.0), math.radians(24.0)),
        scale=1.55,
    )
    for i in range(count):
        ang = rng.uniform(0.0, math.pi * 2.0)
        dist = 0.038 + (rng.random() ** 0.72) * spread
        x = math.cos(ang) * dist
        y = math.sin(ang) * dist
        face_up = (i % 2 == 0)
        rx = math.radians(180.0 + rng.uniform(-14.0, 14.0)) if face_up else math.radians(rng.uniform(-14.0, 14.0))
        ry = math.radians(rng.uniform(-12.0, 12.0))
        rz = rng.uniform(0.0, math.pi * 2.0)
        sc = rng.uniform(1.15, 1.50)
        _create_single_cowrie_bmesh(bm, center=(x, y, 0.0085 * sc), rot_euler=(rx, ry, rz), scale=sc)

    m = bpy.data.meshes.new("MacroCowrieClusterMesh")
    bm.to_mesh(m)
    bm.free()
    for p in m.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new("MacroCowrieCluster", m)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = Vector(location)
    obj.data.materials.append(cowrie_mat)
    return obj


# =============================================================================
# 4. ESTANDARTES DE GUERRA (ÒWU ÍNDIGO/OCRE vs Ọ̀YỌ́ CARMESIM)
# =============================================================================
def build_kingdom_war_banner(name="OwuWarBanner", location=(0.0, 0.0, 0.0), rot_z_deg=0.0, is_oyo=False):
    """Estandarte histórico em haste de madeira + tecido pesado 2K com pivô no topo para balançar sem entortar!"""
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    root.location = Vector(location)
    root.rotation_euler = Euler((0.0, 0.0, math.radians(rot_z_deg)), "XYZ")

    wood_mat = make_weathered_wood_ph_material(f"{name}_Wood") if polyhaven_ready() else _new_mat("BW")[0]
    iron_mat = make_scratched_metal_ph_material(f"{name}_Iron", brass=False) if polyhaven_ready() else _new_mat("BI")[0]
    tint = (0.34, 0.045, 0.025) if is_oyo else (0.042, 0.068, 0.115)
    cloth_mat = (
        make_ph_pbr_material(
            "rough_linen", name=f"{name}_Cloth2K",
            uv_scale=(3.0, 5.0, 1.0), tint_rgb=tint,
            tint_fac=0.80, rough_add=0.14, normal_strength=1.25, disp_scale=0.0,
        )
        if polyhaven_ready() else _new_mat("BC")[0]
    )

    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.024, depth=3.40, location=(0.0, 0.0, 1.70))
    pole = bpy.context.active_object
    pole.name = f"{name}_Pole"
    pole.parent = root
    pole.data.materials.append(wood_mat)

    bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.036, radius2=0.002, depth=0.28, location=(0.0, 0.0, 3.54))
    tip = bpy.context.active_object
    tip.name = f"{name}_Tip"
    tip.parent = root
    tip.data.materials.append(iron_mat)

    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.018, depth=0.92, location=(0.0, 0.0, 3.16))
    bar = bpy.context.active_object
    bar.name = f"{name}_Crossbar"
    bar.rotation_euler = Euler((0.0, math.radians(90.0), 0.0), "XYZ")
    bar.parent = root
    bar.data.materials.append(wood_mat)

    # Pivô no topo da travessa (z = 3.16) para o tecido pender e balançar no eixo X sem desgrudar da madeira!
    flag_pivot = bpy.data.objects.new(f"{name}_FlagPivot", None)
    bpy.context.scene.collection.objects.link(flag_pivot)
    flag_pivot.parent = root
    flag_pivot.location = Vector((0.0, 0.0, 3.16))

    bpy.ops.mesh.primitive_grid_add(x_subdivisions=10, y_subdivisions=18, size=1.0, location=(0.0, 0.0, -0.78))
    flag = bpy.context.active_object
    flag.name = f"{name}_Cloth"
    flag.scale = (0.78, 1.56, 1.0)
    flag.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0), "XYZ")
    bpy.ops.object.transform_apply(scale=True, rotation=True)
    # Ondulação sutil orgânica no tecido (zero na borda superior z=0 para ficar preso à travessa!)
    for v in flag.data.vertices:
        drop_f = max(0.0, -v.co.z / 1.56)
        v.co.y += 0.045 * drop_f * math.sin(v.co.x * 7.0 - v.co.z * 3.5)
    for p in flag.data.polygons:
        p.use_smooth = True
    flag.parent = flag_pivot
    flag.data.materials.append(cloth_mat)
    return root, flag_pivot


# =============================================================================
# 5. MODELO 3D DE REI ÀJÀKÁ (EXCLUSIVO PARA SILHUETA DISTANTE DE COSTAS!)
# =============================================================================
def export_ajaka_exile_blend():
    """Exporta `assets_3d/ajaka_exilio.blend` com vestes claras tecidas à mão e cajado (para silhueta distante de costas)."""
    from character_oyo import (
        _attach_to_bone_rest,
        _build_fitted_sleeve_or_pants,
        _create_body_and_rig,
        _load_mpfb_base_and_morph,
        _pose_bone_armature_euler,
    )
    from characters_bloco02 import make_native_african_skin_material, make_striped_handwoven_mat

    reset_scene()
    targets = [
        ("macrodetails/african-male-young.target.gz", 0.65),
        ("macrodetails/african-male-old.target.gz", 0.35),
        ("macrodetails/universal-male-young-averagemuscle-averageweight.target.gz", 0.80),
        ("head/head-oval.target.gz", 0.25),
        ("head/head-age-incr.target.gz", 0.22),
    ]
    bl_verts, uvs, body_faces, body_face_uvs = _load_mpfb_base_and_morph(targets, target_height_m=1.79)
    skin_mat = make_native_african_skin_material("AjakaSkinUV", skin_key="middleage_male", darken=0.80, roughness=0.48)
    arm_obj, body_obj, _ = _create_body_and_rig("Ajaka", bl_verts, uvs, body_faces, body_face_uvs, skin_mat)

    robe_mat = make_striped_handwoven_mat(
        "AjakaPeacefulRobe",
        col_a=(0.52, 0.44, 0.34),  # algodão cru / areia calma
        col_b=(0.36, 0.28, 0.20),  # linho ocre discreto
        col_c=(0.14, 0.16, 0.20),  # fino fio ardósia
        stripe_scale=14.0,
    )
    wood_mat = make_weathered_wood_ph_material("AjakaStaffWood") if polyhaven_ready() else _new_mat("AW")[0]
    leather_mat = make_worn_leather_ph_material("AjakaSandals", dark=True) if polyhaven_ready() else _new_mat("AL")[0]

    # Túnica longa conformal (agbádá/robe pacífico sem armadura) + calças + sandálias
    _build_fitted_sleeve_or_pants("AjakaRobe", body_obj, z_min=0.34, z_max=1.48, inflate_m=0.028, mat=robe_mat, subdivide=1)
    _build_fitted_sleeve_or_pants("AjakaTrousers", body_obj, z_min=0.10, z_max=0.65, inflate_m=0.018, mat=robe_mat, subdivide=1)
    for side, fname in (("l", "foot_l"), ("r", "foot_r")):
        fb = arm_obj.data.bones.get(fname)
        if fb:
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(fb.head_local.x, fb.head_local.y - 0.05, 0.012))
            sole = bpy.context.active_object
            sole.name = f"AjakaSandal_{side}"
            sole.scale = (0.105, 0.255, 0.020)
            sole.data.materials.append(leather_mat)
            _attach_to_bone_rest(sole, arm_obj, fname, sole.location)

    # Pose calma de caminhada com cajado de viajante na mão direita (para silhueta de costas!)
    _pose_bone_armature_euler(arm_obj, "upperarm_l", rx_deg=8, ry_deg=38, rz_deg=0)
    _pose_bone_armature_euler(arm_obj, "lowerarm_l", rx_deg=-12, ry_deg=4, rz_deg=0)
    _pose_bone_armature_euler(arm_obj, "upperarm_r", rx_deg=-14, ry_deg=-30, rz_deg=0)
    _pose_bone_armature_euler(arm_obj, "lowerarm_r", rx_deg=-32, ry_deg=-4, rz_deg=6)
    _pose_bone_armature_euler(arm_obj, "thigh_l", rx_deg=-8, ry_deg=0, rz_deg=0)
    _pose_bone_armature_euler(arm_obj, "thigh_r", rx_deg=8, ry_deg=0, rz_deg=0)
    bpy.context.view_layer.update()

    # Cajado de exílio apoiado no solo junto à mão direita
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.017, depth=1.78, location=(-0.34, -0.14, 0.89))
    staff = bpy.context.active_object
    staff.name = "AjakaExileStaff"
    staff.rotation_euler = Euler((math.radians(5.0), math.radians(-4.0), 0.0), "XYZ")
    staff.data.materials.append(wood_mat)
    staff.parent = arm_obj

    bpath = (ASSETS_3D / "ajaka_exilio.blend").resolve()
    for stale in (bpath.with_name(bpath.name + "@"), bpath.with_name(bpath.name + "1")):
        if stale.exists():
            stale.unlink()
    bpy.ops.wm.save_as_mainfile(filepath=str(bpath), relative_remap=True)
    print(f"SAVED_AJAKA_BLEND: {bpath}", flush=True)


if __name__ == "__main__":
    export_ajaka_exile_blend()

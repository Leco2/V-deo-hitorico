"""
Ativos 3D Hero do BLOCO 04 (O Veneno da Vitória — Timi, Gbonka e a Armadilha Política) — Blender 5.2 Cycles.
Consulta o estilo.md + AGENTS.md:
- 100% Blender 3D real (ZERO livro, ZERO poeira dourada, ZERO cone de fogo estático).
- Texturas PBR 2K reais do Poly Haven + muros sagrados pintados em branco *efun* e marrom com guerreiros.
- Fogo físico real Mantaflow OpenVDB Blackbody (`mantaflow_fire_utils.py`).

Ativos construídos aqui:
1. `build_oyo_royal_throne_dais()` — Estrado real entalhado de madeira Iroko + trono ancestral de Ọ̀yọ́ + *Oṣé Ṣàngó* em repouso.
2. `build_archery_target_stand()` — Alvo rústico de palha amarrada e madeira da fronteira de Ẹdẹ cravado de flechas de guerra.
3. `build_oyo_market_arena()` — Praça do Mercado Público de Ọ̀yọ́ (*Ọjà Ọba*) com muros sagrados branco/marrom, tendas de tecido rústico, potes de barro, arco/escudo caídos e multidão em silhueta nas sombras.
4. `build_trial_by_fire_pyre()` — Grande pira física de toras carbonizadas + carvão irregular + 3 volumes Mantaflow OpenVDB Blackbody para a Prova de Fogo de Gbonka!
"""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bmesh
import bpy
from mathutils import Euler, Vector

from assets_oyo import build_carved_opon_pillar, build_ose_sango
from cycles_utils import find_node, set_input
from load_character_blend import load_soldado_eso
from mantaflow_fire_utils import spawn_vdb_fire_instance
from polyhaven_oyo import (
    make_multilayer_oyo_stone_mud_material,
    make_oyo_palace_mural_wall_material,
    make_ph_pbr_material,
    make_scratched_metal_ph_material,
    make_weathered_wood_ph_material,
    polyhaven_ready,
)


def _apply_cubic_uv(mesh, tile_m=0.8):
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


def make_charred_ember_coal_mat(name="Bloco04EmberCoalBed"):
    """Leito orgânico de carvão preto fosco com frestas irregulares de brasa rubro-laranja (ZERO disco branco!)."""
    mat = bpy.data.materials.new(name)
    if hasattr(mat, "use_nodes"):
        mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.018, 0.014, 0.012, 1.0)
    set_input(bsdf, "Roughness", 0.96)
    set_input(bsdf, "Specular IOR Level", 0.04)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 9.0
    ns.inputs["Detail"].default_value = 6.0
    ns.inputs["Roughness"].default_value = 0.72
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])

    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.54
    cr.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    e1 = cr.color_ramp.elements.new(0.74)
    e1.color = (0.85, 0.11, 0.008, 1.0)
    cr.color_ramp.elements[-1].position = 0.92
    cr.color_ramp.elements[-1].color = (1.0, 0.34, 0.025, 1.0)
    nt.links.new(ns.outputs["Fac"], cr.inputs["Fac"])

    nt.links.new(cr.outputs["Color"], bsdf.inputs["Emission Color"])
    set_input(bsdf, "Emission Strength", 2.8)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_painted_palace_wall_segment(scene, name, location, length=12.0, height=4.5, thickness=0.72, rot_z_deg=0.0, mat=None, seed=1401):
    """Segmento real de muro sagrado de Ọ̀yọ́ pintado em branco *efun* e marrom (UV 100% em pé e topo levemente orgânico)."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=6, use_grid_fill=True)
    rng = random.Random(seed)
    for v in bm.verts:
        vx = v.co.x * length
        vy = v.co.y * thickness
        vz = (v.co.z + 0.5) * height
        if vz > height * 0.88:
            vz += 0.12 * math.sin(vx * 0.85 + seed) + rng.uniform(-0.05, 0.05)
        vy += rng.uniform(-0.02, 0.02)
        v.co = Vector((vx, vy, vz))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(m)
    bm.free()
    uv_l = m.uv_layers.new(name="UVMap")
    for poly in m.polygons:
        for li in poly.loop_indices:
            co = m.vertices[m.loops[li].vertex_index].co
            uv_l.data[li].uv = ((co.x + length * 0.5) / 8.0, co.z / max(3.6, height * 0.94))
    for p in m.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, m)
    scene.collection.objects.link(obj)
    obj.location = Vector(location)
    obj.rotation_euler = Euler((0.0, 0.0, math.radians(rot_z_deg)), "XYZ")
    if mat is not None:
        obj.data.materials.append(mat)
    return obj


# =============================================================================
# 1. ESTRADO REAL DO ALÁÀFIN (*ÀÀFIN Ọ̀YỌ́*) + TRONO DE IROKO + OṢÉ ṢÀNGÓ
# =============================================================================
def build_oyo_royal_throne_dais(scene, location=(0.0, 0.0, 0.0)):
    root = bpy.data.objects.new("OyoRoyalThroneDaisRoot", None)
    scene.collection.objects.link(root)
    root.location = Vector(location)

    wood_mat = make_weathered_wood_ph_material("ThroneIrokoWood2K") if polyhaven_ready() else bpy.data.materials.new("WFB")
    mud_mat = make_multilayer_oyo_stone_mud_material("ThroneDaisMud2K") if polyhaven_ready() else bpy.data.materials.new("MFB")
    cloth_mat = (
        make_ph_pbr_material("rough_linen", name="ThroneRoyalCrimsonCloth2K", uv_scale=(4.0, 4.0, 1.0), tint_rgb=(0.24, 0.035, 0.025), tint_fac=0.82, rough_add=0.16, normal_strength=1.35, disp_scale=0.0)
        if polyhaven_ready() else bpy.data.materials.new("CFB")
    )

    # 2 degraus largos de barro compactado laterítico
    for di, (w, d, h, z) in enumerate(((4.8, 3.6, 0.24, 0.12), (3.4, 2.5, 0.24, 0.36))):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, z))
        st = bpy.context.active_object
        st.name = f"ThroneStep_{di}"
        st.scale = (w, d, h)
        bpy.ops.object.transform_apply(scale=True)
        _apply_cubic_uv(st.data, tile_m=0.8)
        st.parent = root
        st.data.materials.append(mud_mat)

    # Trono esculpido de madeira Iroko maciça (encosto alto curvo com relevo, braços grossos e tapete carmesim escuro)
    z0 = 0.48
    parts = [
        ("Seat", (0.0, 0.0, z0 + 0.36), (1.05, 0.78, 0.16)),
        ("Base", (0.0, 0.0, z0 + 0.16), (0.88, 0.64, 0.32)),
        ("Backrest", (0.0, 0.34, z0 + 1.02), (1.02, 0.12, 1.24)),
        ("ArmL", (-0.48, 0.02, z0 + 0.56), (0.14, 0.74, 0.26)),
        ("ArmR", ( 0.48, 0.02, z0 + 0.56), (0.14, 0.74, 0.26)),
    ]
    for pname, loc_p, sc_p in parts:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc_p)
        po = bpy.context.active_object
        po.name = f"OyoThrone_{pname}"
        po.scale = sc_p
        bpy.ops.object.transform_apply(scale=True)
        _apply_cubic_uv(po.data, tile_m=0.45)
        po.parent = root
        po.data.materials.append(wood_mat)

    # Pano real escuro estendido sobre o estrado
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, -0.45, z0 + 0.008))
    rug = bpy.context.active_object
    rug.scale = (1.65, 2.1, 1.0)
    rug.parent = root
    rug.data.materials.append(cloth_mat)

    # 2 pilares entalhados de Iroko flanqueando o trono
    for sx in (-2.2, 2.2):
        build_carved_opon_pillar(name=f"ThronePillar_{sx:+.1f}", height=3.8, parent=root, mat=wood_mat, loc=(sx, 1.2, 0.0))

    # Oṣé Ṣàngó (machado duplo real) apoiado junto ao braço direito do trono!
    ose = build_ose_sango(location=(0.82, -0.05, z0 + 0.42), scale=1.05)
    ose.rotation_euler = Euler((math.radians(14.0), math.radians(-10.0), math.radians(24.0)), "XYZ")
    ose.parent = root
    return root


# =============================================================================
# 2. ALVO DE ARQUEARIA DE ẸDẸ CRAVADO DE FLECHAS DE GUERRA (CENA 15 — TIMI)
# =============================================================================
def build_archery_target_stand(scene, name, location=(0.0, 0.0, 0.0), rot_z_deg=0.0, seed=1501):
    rng = random.Random(seed)
    root = bpy.data.objects.new(name, None)
    scene.collection.objects.link(root)
    root.location = Vector(location)
    root.rotation_euler = Euler((0.0, 0.0, math.radians(rot_z_deg)), "XYZ")

    wood_mat = make_weathered_wood_ph_material(f"{name}_Wood2K") if polyhaven_ready() else bpy.data.materials.new("WFB")
    straw_mat = (
        make_ph_pbr_material("bark_brown_02", name=f"{name}_Straw2K", uv_scale=(3.0, 3.0, 1.0), tint_rgb=(0.62, 0.46, 0.24), tint_fac=0.58, rough_add=0.26, normal_strength=1.8, disp_scale=0.0)
        if polyhaven_ready() else bpy.data.materials.new("SFB")
    )

    # Tripé de madeira rústica
    for lx, rx_d, ry_d in ((-0.38, 12.0, -10.0), (0.38, 12.0, 10.0), (0.0, -24.0, 0.0)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.045, depth=1.85, location=(lx, 0.16 if lx == 0 else 0.0, 0.90))
        leg = bpy.context.active_object
        leg.rotation_euler = Euler((math.radians(rx_d), math.radians(ry_d), 0.0), "XYZ")
        leg.parent = root
        leg.data.materials.append(wood_mat)

    # Disco grosso de palha trançada (alvo militar de Timi!)
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.52, depth=0.18, location=(0.0, -0.06, 1.18))
    disc = bpy.context.active_object
    disc.rotation_euler = Euler((math.radians(80.0), 0.0, 0.0), "XYZ")
    disc.parent = root
    disc.data.materials.append(straw_mat)

    # 9 flechas de guerra cravadas agrupadas bem no centro do alvo (precisão mortal de Timi!)
    for ai in range(9):
        ax = rng.uniform(-0.18, 0.18)
        az = 1.18 + rng.uniform(-0.18, 0.18)
        bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.009, depth=0.95, location=(ax, -0.45, az))
        ar = bpy.context.active_object
        ar.rotation_euler = Euler((math.radians(86.0 + rng.uniform(-6, 6)), math.radians(rng.uniform(-6, 6)), 0.0), "XYZ")
        ar.parent = root
        ar.data.materials.append(wood_mat)
    return root


# =============================================================================
# 3. PRAÇA DO MERCADO PÚBLICO DE Ọ̀YỌ́ (*ỌJÀ ỌBA*) — CENAS 17 E 18!
# =============================================================================
def build_oyo_market_arena(scene, center=(0.0, 0.0, 0.0), with_crowd=True, seed=1701):
    """
    Praça ampla do mercado real de Ọ̀yọ́ cercada por muros sagrados pintados em branco e marrom,
    tendas rústicas de tecido/madeira, pilares entalhados, potes de barro e multidão de silhuetas ao fundo!
    """
    rng = random.Random(seed)
    cx, cy, cz = center
    mural_mat = make_oyo_palace_mural_wall_material("MarketOyoMural2K", uv_scale=(1.0, 1.0, 1.0), darken=0.84)
    wood_mat = make_weathered_wood_ph_material("MarketStallWood2K") if polyhaven_ready() else bpy.data.materials.new("WFB")
    thatch_mat = (
        make_ph_pbr_material("bark_brown_02", name="MarketStallThatch2K", uv_scale=(3.5, 3.5, 1.0), tint_rgb=(0.56, 0.42, 0.22), tint_fac=0.60, rough_add=0.25, normal_strength=1.8, disp_scale=0.0)
        if polyhaven_ready() else bpy.data.materials.new("TFB")
    )
    pot_mat = (
        make_ph_pbr_material("red_plaster_weathered", name="MarketClayPot2K", uv_scale=(2.0, 2.0, 1.0), tint_rgb=(0.52, 0.24, 0.14), tint_fac=0.60, rough_add=0.14, normal_strength=1.3, disp_scale=0.0)
        if polyhaven_ready() else bpy.data.materials.new("PFB")
    )

    # Semicírculo de 5 muros sagrados pintados em branco *efun* e marrom cercando a arena do mercado!
    wall_specs = [
        (-18.0, 10.5, 13.0, -48.0),
        ( -9.5, 17.5, 13.5, -18.0),
        (  0.0, 19.5, 14.5,   0.0),
        (  9.5, 17.5, 13.5,  18.0),
        ( 18.0, 10.5, 13.0,  48.0),
    ]
    for wi, (wx, wy, wlen, wrz) in enumerate(wall_specs):
        build_painted_palace_wall_segment(
            scene, f"MarketPaintedWall_{seed}_{wi}",
            location=(cx + wx, cy + wy, cz),
            length=wlen, height=4.6, thickness=0.78, rot_z_deg=wrz,
            mat=mural_mat, seed=seed + wi,
        )

    # 6 Tendas rústicas de mercado (postes de madeira + cobertura inclinada de palha) nas laterais da arena
    for si, (sx, sy, srz) in enumerate((
        (-12.5, 4.5, -72.0), (-11.2, 11.5, -42.0), (-5.8, 15.2, -16.0),
        (  5.8, 15.2,  16.0), ( 11.2, 11.5,  42.0), ( 12.5, 4.5,  72.0),
    )):
        st_root = bpy.data.objects.new(f"MarketStall_{seed}_{si}", None)
        scene.collection.objects.link(st_root)
        st_root.location = Vector((cx + sx, cy + sy, cz))
        st_root.rotation_euler = Euler((0.0, 0.0, math.radians(srz)), "XYZ")
        for px in (-1.45, 1.45):
            for py, ph in ((-0.95, 2.35), (0.95, 2.05)):
                bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.06, depth=ph, location=(px, py, ph * 0.5))
                p_o = bpy.context.active_object
                p_o.parent = st_root
                p_o.data.materials.append(wood_mat)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 2.24))
        rf = bpy.context.active_object
        rf.scale = (3.4, 2.35, 0.14)
        rf.rotation_euler = Euler((math.radians(-9.0), 0.0, 0.0), "XYZ")
        bpy.ops.object.transform_apply(scale=True)
        _apply_cubic_uv(rf.data, tile_m=0.8)
        rf.parent = st_root
        rf.data.materials.append(thatch_mat)
        # 2 potes de terracota sob a tenda
        for pi in range(2):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=rng.uniform(0.20, 0.28), location=(rng.uniform(-0.9, 0.9), rng.uniform(-0.4, 0.4), 0.24))
            pot = bpy.context.active_object
            pot.scale = (1.0, 1.0, 1.18)
            pot.parent = st_root
            pot.data.materials.append(pot_mat)

    # Multidão distante em silhueta escura assistindo ao redor da arena (sempre distante e nas sombras!)
    crowd = []
    if with_crowd:
        for ci in range(14):
            ang = math.radians(-78.0 + ci * (156.0 / 13.0))
            rad = rng.uniform(10.5, 13.5)
            mx = cx + math.sin(ang) * rad
            my = cy + math.cos(ang) * rad
            # Olhando para o centro da arena (em silhueta distante contra o muro e o fogo!)
            rot_to_center = math.degrees(math.atan2(cx - mx, cy - my)) + 180.0
            ca, _ = load_soldado_eso(location=(mx, my, cz), rot_z_deg=rot_to_center, tag=f"MarketCrowd_{seed}_{ci}", hide_fur_for_distant=True, variant=ci % 2)
            crowd.append(ca)
    return crowd


# =============================================================================
# 4. PIRA REAL DA PROVA DE FOGO DE GBONKA (3 VOLUMES MANTAFLOW OPENVDB BLACKBODY!)
# =============================================================================
def build_trial_by_fire_pyre(scene, name, loc, vdb_files, vdb_mat, char_wood_mat, coal_mat, scale=1.35, seed=1801):
    """Grande pira de toras carbonizadas + carvão irregular + 3 volumes físicos Mantaflow OpenVDB Blackbody!"""
    rng = random.Random(seed)
    root = bpy.data.objects.new(name, None)
    scene.collection.objects.link(root)
    root.location = Vector(loc)

    # Monte irregular largo de carvão e brasas (ZERO disco liso!)
    bm_c = bmesh.new()
    bmesh.ops.create_icosphere(bm_c, subdivisions=3, radius=1.25 * scale)
    for v in bm_c.verts:
        v.co.z = max(-0.02, v.co.z * 0.20 + 0.06 * scale)
        v.co.x *= 1.18 + 0.20 * math.sin(v.co.y * 5.0 + seed)
        v.co.y *= 0.96 + 0.20 * math.cos(v.co.x * 5.0 + seed)
        v.co.z += rng.uniform(-0.03, 0.06) * scale
    m_c = bpy.data.meshes.new(f"{name}_CoalMesh")
    bm_c.to_mesh(m_c)
    bm_c.free()
    coals = bpy.data.objects.new(f"{name}_Coals", m_c)
    scene.collection.objects.link(coals)
    coals.parent = root
    coals.data.materials.append(coal_mat)

    # 16 toras carbonizadas empilhadas em forma de pira real
    for li in range(16):
        ang = (li / 16.0) * math.pi * 2.0 + rng.uniform(-0.25, 0.25)
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=9, radius=rng.uniform(0.075, 0.125) * scale, depth=rng.uniform(1.6, 2.35) * scale,
            location=(math.cos(ang) * 0.55 * scale, math.sin(ang) * 0.55 * scale, rng.uniform(0.14, 0.44) * scale),
        )
        log = bpy.context.active_object
        log.rotation_euler = Euler((math.radians(rng.uniform(58, 84)), math.radians(rng.uniform(-18, 18)), ang), "XYZ")
        log.parent = root
        log.data.materials.append(char_wood_mat)

    # 3 volumes Mantaflow OpenVDB Blackbody formando uma muralha de chamas real (Gbonka sai pelo centro!)
    vdb_handles = []
    vdb_specs = [
        (-1.15,  0.15, 1.15,  15.0,  0),
        ( 1.15,  0.10, 1.12, 165.0, 18),
        ( 0.00,  0.75, 1.38, -75.0, 34),
    ]
    for vi, (ox, oy, vsc, vrz, voff) in enumerate(vdb_specs):
        vh = spawn_vdb_fire_instance(
            scene, f"{name}_MantaflowVDB_{vi}",
            location=(loc[0] + ox * scale, loc[1] + oy * scale, loc[2] - 0.14 * scale),
            vdb_files=vdb_files, mat=vdb_mat,
            scale=vsc * scale, rot_z_deg=vrz, frame_offset=voff,
        )
        vdb_handles.append(vh)

    pl = bpy.data.lights.new(f"{name}_PyreLight", type="POINT")
    pl.energy = 1250.0 * scale
    pl.color = (1.0, 0.36, 0.05)
    pl.shadow_soft_size = 0.85 * scale
    po = bpy.data.objects.new(f"{name}_PyreLight", pl)
    scene.collection.objects.link(po)
    po.location = Vector((loc[0], loc[1], loc[2] + 1.85 * scale))
    return root, po, vdb_handles

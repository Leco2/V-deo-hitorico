"""
Ativos 3D Hero do BLOCO 05 (A Noite de Fogo, o Exílio e o Mistério de Kòso — Ọba Kòso) — Blender 5.2 Cycles.
Consulta obrigatória ao estilo.md + AGENTS.md:
- 100% Blender 3D Cycles real com texturas PBR 2K Poly Haven + muros sagrados pintados branco/marrom.
- ZERO livro, ZERO poeira dourada/faíscas artificiais, ZERO cone de fogo estático, ZERO corda ou violência gráfica.
- Fogo 100% físico real via Mantaflow OpenVDB Blackbody (`mantaflow_fire_utils.py`).

Ativos construídos:
1. `build_ritual_ado_gourd()`        — Cabaça ritualística autêntica Yorùbá (Àdó/Ìgbá) em macro 85 mm sobre rocha vulcânica.
2. `build_bata_drums_ensemble()`     — Conjunto real de Tambores Sagrados Bàtá (Ìyáàlù, Ìtọ́tele, Ọmẹlẹ) com couro tenso e cordas 3D.
3. `build_sacred_karite_tree()`      — Grande Árvore Sagrada de Karité em Kòso (tronco fissurado 2K, raízes, copa orgânica + folhas ao vento).
4. `build_fractal_storm_lightning()` — Raio fractal finíssimo 3D com ramificações dendríticas + nuvens volumétricas iluminadas.
5. `build_volumetric_storm_clouds()` — Banco de nuvens tempestuosas volumétricas reais (#0F1B29) com ruído 3D.
6. `build_koso_sacred_shrine_altar()`— Altar limpo de pedra/laterita sob a Árvore de Karité em Kòso ao amanhecer.
7. `build_fallen_spears_and_cloths()`— Lanças, escudos e panos caídos na praça deserta (elipse respeitosa sem gore).
8. `build_oyo_palace_valley_complex()`— Palácio Real Ààfin Ọ̀yọ́ panorâmico no vale para vistas da colina e raio vertical.
"""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

from assets_bloco04 import (
    _apply_cubic_uv,
    build_painted_palace_wall_segment,
    make_charred_ember_coal_mat,
)
from assets_oyo import build_carved_opon_pillar, build_ose_sango
from cycles_utils import find_node, set_input
from load_character_blend import load_soldado_eso
from polyhaven_oyo import (
    load_ph_model_prototypes,
    make_multilayer_oyo_stone_mud_material,
    make_oyo_palace_mural_wall_material,
    make_ph_pbr_material,
    make_scratched_metal_ph_material,
    make_weathered_wood_ph_material,
    polyhaven_ready,
    spawn_instance,
)


def _set_smooth(mesh):
    for p in mesh.polygons:
        p.use_smooth = True


def aim_obj_at(obj, target):
    """Aponta qualquer objeto/luz/câmera (-Z frente, +Y cima) para `target` sem alterar lens."""
    direction = Vector(target) - obj.location
    if direction.length > 1e-6:
        obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def spawn_ph_obj(scene, proto, name, location, rot_z_deg=0.0, scale=1.0, sink_z=0.0, parent=None):
    """Wrapper seguro para `polyhaven_oyo.spawn_instance` com parent opcional."""
    inst = spawn_instance(
        name, proto, loc=tuple(location),
        rot_deg=(0.0, 0.0, float(rot_z_deg)),
        scale=(scale, scale, scale) if isinstance(scale, (int, float)) else scale,
        sink_z=sink_z,
    )
    if parent is not None:
        inst.parent = parent
    return inst


def spawn_unarmed_yoruba_citizen(location=(0.0, 0.0, 0.0), rot_z_deg=180.0, scale=0.97, tag="Citizen", variant=0):
    """
    Carrega figura Yorùbá autêntica em túnica escura terrosa (escondendo recursivamente 100% da lança e do
    escudo, inclusive aro/bossa filhos de ShieldRoot/SpearRoot — e SEM o traje listrado de Àjàká!).
    """
    arm, objs = load_soldado_eso(
        location=location, rot_z_deg=rot_z_deg, scale=scale,
        tag=tag, hide_fur_for_distant=True, variant=variant,
    )
    weapon_keys = ("spear", "oko", "lance", "shield", "escudo", "tip", "shaft", "blade", "axe")
    for ob in objs:
        ln = ob.name.lower()
        if any(k in ln for k in weapon_keys):
            ob.hide_render = True
            ob.hide_viewport = True
            for ch in ob.children_recursive:
                ch.hide_render = True
                ch.hide_viewport = True
    return arm, objs


def make_potsherd_pavement_material(name="OyoPotsherdPavement2K"):
    """
    Pavimento arqueológico real de cacos cerâmicos (*potsherd pavement*, séc. XIII–XIV em Ọ̀yọ́-Ilé —
    Agbaje-Williams, 1983): fragmentos planos de terracota assentados em mosaico rústico sobre argila.
    """
    mat = (
        make_ph_pbr_material(
            "red_laterite_soil_stones", name=name,
            uv_scale=(6.0, 6.0, 1.0), tint_rgb=(0.56, 0.28, 0.16),
            tint_fac=0.58, rough_add=0.14, normal_strength=1.5, disp_scale=0.0,
        )
        if polyhaven_ready() else bpy.data.materials.new(name)
    )
    if hasattr(mat, "use_nodes") and mat.use_nodes:
        nt = mat.node_tree
        bsdf = find_node(nt.nodes, "BSDF_PRINCIPLED")
        if bsdf:
            tc = nt.nodes.new("ShaderNodeTexCoord")
            vor = nt.nodes.new("ShaderNodeTexVoronoi")
            vor.feature = "DISTANCE_TO_EDGE"
            vor.inputs["Scale"].default_value = 28.0
            nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
            bmp = nt.nodes.new("ShaderNodeBump")
            bmp.inputs["Strength"].default_value = 0.42
            bmp.inputs["Distance"].default_value = 0.015
            nt.links.new(vor.outputs["Distance"], bmp.inputs["Height"])
            if bsdf.inputs["Normal"].is_linked:
                prev_n = bsdf.inputs["Normal"].links[0].from_socket
                nt.links.new(prev_n, bmp.inputs["Normal"])
            nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_organic_mud_gate_tower(scene, name, location, width=3.6, height=6.8, mat=None, seed=2025):
    """Torre orgânica afilada de barro/taipa Yorùbá (relevo natural e topo arredondado — ZERO cubo liso!)."""
    rng = random.Random(seed)
    bm_tw = bmesh.new()
    bmesh.ops.create_cube(bm_tw, size=1.0)
    bmesh.ops.subdivide_edges(bm_tw, edges=bm_tw.edges, cuts=5, use_grid_fill=True)
    for v in bm_tw.verts:
        z_u = v.co.z + 0.5
        taper = 1.0 - 0.24 * z_u
        vx = v.co.x * width * taper + rng.uniform(-0.07, 0.07)
        vy = v.co.y * width * taper + rng.uniform(-0.07, 0.07)
        vz = z_u * height + (0.14 * math.sin(v.co.x * 6.0 + seed) if z_u > 0.9 else 0.0)
        v.co = Vector((vx, vy, vz))
    bmesh.ops.recalc_face_normals(bm_tw, faces=bm_tw.faces)
    m_tw = bpy.data.meshes.new(f"{name}_Mesh")
    bm_tw.to_mesh(m_tw)
    bm_tw.free()
    _apply_cubic_uv(m_tw, tile_m=1.4)
    _set_smooth(m_tw)
    tw = bpy.data.objects.new(name, m_tw)
    scene.collection.objects.link(tw)
    tw.location = Vector(location)
    if mat is not None:
        tw.data.materials.append(mat)
    return tw


def _revolve_profile_mesh(name, profile_rz, segs=48, jitter_seed=None, jitter_amt=0.0):
    """Cria malha de revolução 3D suave com UVs cilíndricos limpos para cabaças, tambores e potes."""
    rng = random.Random(jitter_seed) if jitter_seed is not None else None
    bm = bmesh.new()
    rings = []
    n_rows = len(profile_rz)
    for row_i, (r, z) in enumerate(profile_rz):
        ring = []
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs
            rr = r
            if rng is not None and jitter_amt > 0.0 and 0 < row_i < n_rows - 1:
                rr *= 1.0 + jitter_amt * (
                    0.55 * math.sin(ang * 3.0 + row_i * 0.45)
                    + 0.30 * math.cos(ang * 5.0 - row_i * 0.25)
                    + rng.uniform(-0.18, 0.18)
                )
            v = bm.verts.new((rr * math.cos(ang), rr * math.sin(ang), z))
            ring.append(v)
        rings.append(ring)

    for row_i in range(n_rows - 1):
        r0 = rings[row_i]
        r1 = rings[row_i + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))

    # Fecha tampas se raio > 0
    if profile_rz[0][0] > 1e-4:
        vc = bm.verts.new((0.0, 0.0, profile_rz[0][1]))
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((rings[0][sn], rings[0][s], vc))
    if profile_rz[-1][0] > 1e-4:
        vc = bm.verts.new((0.0, 0.0, profile_rz[-1][1]))
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((rings[-1][s], rings[-1][sn], vc))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = bpy.data.meshes.new(name)
    bm.to_mesh(m)
    bm.free()

    # UVs cilíndricos limpos
    uv_l = m.uv_layers.new(name="UVMap")
    z_min = min(p[1] for p in profile_rz)
    z_span = max(1e-4, max(p[1] for p in profile_rz) - z_min)
    for poly in m.polygons:
        for li in poly.loop_indices:
            co = m.vertices[m.loops[li].vertex_index].co
            u = (math.atan2(co.y, co.x) / (2.0 * math.pi)) + 0.5
            v = (co.z - z_min) / z_span
            uv_l.data[li].uv = (u * 2.0, v * 1.5)
    _set_smooth(m)
    return m


# =============================================================================
# 1. CABAÇA RITUALÍSTICA YORÙBÁ (ÀDÓ / ÌGBÁ) SOBRE ROCHA VULCÂNICA — MACRO 85 MM
# =============================================================================
def build_ritual_ado_gourd(scene, location=(0.0, 0.0, 0.0), scale=1.0, seed=1901):
    """
    Cabaça ritualística autêntica Yorùbá (Àdó) de duplo bojo com amarrilhos de ráfia trançada,
    rolha de madeira esculpida, contas de barro escuro e base de rocha vulcânica escura.
    ZERO brilho neon/mágico — 100% materialidade fotográfica histórica para close 85 mm!
    """
    rng = random.Random(seed)
    root = bpy.data.objects.new("RitualAdoGourdRoot", None)
    scene.collection.objects.link(root)
    root.location = Vector(location)
    root.scale = Vector((scale, scale, scale))

    # Material da cabaça envelhecida (casca orgânica marrom-ocre patinada + micro-sulcos!)
    gourd_mat = (
        make_ph_pbr_material(
            "red_plaster_weathered", name="AdoGourdSkin2K",
            uv_scale=(2.4, 2.4, 1.0), tint_rgb=(0.34, 0.17, 0.075),
            tint_fac=0.72, rough_add=-0.16, normal_strength=1.35, disp_scale=0.0,
        )
        if polyhaven_ready() else bpy.data.materials.new("GourdFB")
    )
    bsdf_g = find_node(gourd_mat.node_tree.nodes, "BSDF_PRINCIPLED")
    if bsdf_g:
        set_input(bsdf_g, "Specular IOR Level", 0.36)
        set_input(bsdf_g, "Coat Weight", 0.16)
        set_input(bsdf_g, "Coat Roughness", 0.42)

    cord_mat = (
        make_ph_pbr_material(
            "hessian_380", name="AdoRaffiaCord2K",
            uv_scale=(8.0, 8.0, 1.0), tint_rgb=(0.42, 0.30, 0.16),
            tint_fac=0.68, rough_add=0.22, normal_strength=1.8, disp_scale=0.0,
        )
        if polyhaven_ready() else bpy.data.materials.new("CordFB")
    )
    wood_mat = make_weathered_wood_ph_material("AdoStopperWood2K") if polyhaven_ready() else bpy.data.materials.new("WoodFB")
    basalt_mat = (
        make_ph_pbr_material(
            "rock_boulder_cracked", name="VolcanicSlabBasalt2K",
            uv_scale=(3.2, 3.2, 1.0), tint_rgb=(0.14, 0.13, 0.13),
            tint_fac=0.78, rough_add=0.14, normal_strength=2.0, disp_scale=0.0,
        )
        if polyhaven_ready() else bpy.data.materials.new("BasaltFB")
    )
    clay_bead_mat = (
        make_ph_pbr_material(
            "red_mud_stones", name="AdoDarkBead2K",
            uv_scale=(3.0, 3.0, 1.0), tint_rgb=(0.26, 0.055, 0.035),
            tint_fac=0.80, rough_add=-0.08, normal_strength=0.9, disp_scale=0.0,
        )
        if polyhaven_ready() else bpy.data.materials.new("BeadFB")
    )

    # 1) Rocha vulcânica escura facetada (pedestal natural onde repousa a cabaça)
    bm_r = bmesh.new()
    bmesh.ops.create_icosphere(bm_r, subdivisions=4, radius=0.52)
    for v in bm_r.verts:
        nx, ny, nz = v.co.x, v.co.y, v.co.z
        # Achata o topo em z = 0.24 para a cabaça assentar firmemente!
        z_new = (nz * 0.34) + 0.12
        if z_new > 0.235:
            z_new = 0.235 + (z_new - 0.235) * 0.14
        if z_new < 0.0:
            z_new = 0.0
        crag = 0.045 * math.sin(nx * 11.0 + ny * 9.0) + 0.03 * math.cos(ny * 14.0 - nz * 8.0) + rng.uniform(-0.012, 0.012)
        v.co = Vector((nx * 1.18 + crag, ny * 0.98 + crag * 0.8, z_new))
    bmesh.ops.recalc_face_normals(bm_r, faces=bm_r.faces)
    m_rock = bpy.data.meshes.new("VolcanicBasaltSlabMesh")
    bm_r.to_mesh(m_rock)
    bm_r.free()
    _apply_cubic_uv(m_rock, tile_m=0.45)
    _set_smooth(m_rock)
    rock_obj = bpy.data.objects.new("VolcanicBasaltSlab", m_rock)
    scene.collection.objects.link(rock_obj)
    rock_obj.parent = root
    rock_obj.data.materials.append(basalt_mat)

    # 2) Corpo orgânico da cabaça Àdó (curva densa + Subdivision Surface 3 -> silhueta 100% orgânica sem facetas!)
    z_base = 0.232
    profile = [
        (0.055, z_base + 0.000),
        (0.095, z_base + 0.015),
        (0.132, z_base + 0.042),
        (0.158, z_base + 0.078),
        (0.170, z_base + 0.118),
        (0.168, z_base + 0.156),
        (0.150, z_base + 0.194),
        (0.122, z_base + 0.228),
        (0.092, z_base + 0.256),
        (0.070, z_base + 0.282),  # cintura onde passa a ráfia
        (0.078, z_base + 0.308),
        (0.094, z_base + 0.340),  # bojo superior arredondado
        (0.098, z_base + 0.372),
        (0.088, z_base + 0.402),
        (0.068, z_base + 0.430),
        (0.048, z_base + 0.456),  # gargalo suave
        (0.044, z_base + 0.474),
        (0.050, z_base + 0.486),  # borda
        (0.036, z_base + 0.490),
    ]
    m_gourd = _revolve_profile_mesh("AdoGourdBodyMesh", profile, segs=64, jitter_seed=seed, jitter_amt=0.018)
    gourd_obj = bpy.data.objects.new("AdoGourdBody", m_gourd)
    scene.collection.objects.link(gourd_obj)
    gourd_obj.parent = root
    gourd_obj.rotation_euler = Euler((math.radians(2.8), math.radians(-2.2), math.radians(18.0)), "XYZ")
    sub_g = gourd_obj.modifiers.new("GourdSubsurf", "SUBSURF")
    sub_g.levels = 2
    sub_g.render_levels = 2
    gourd_obj.data.materials.append(gourd_mat)

    # 3) Rolha de madeira entalhada / cortiça rústica selando a boca da cabaça
    stopper_prof = [
        (0.032, z_base + 0.472),
        (0.038, z_base + 0.502),
        (0.045, z_base + 0.532),
        (0.040, z_base + 0.556),
        (0.024, z_base + 0.570),
    ]
    m_stop = _revolve_profile_mesh("AdoStopperMesh", stopper_prof, segs=36, jitter_seed=seed + 7, jitter_amt=0.03)
    stop_obj = bpy.data.objects.new("AdoStopper", m_stop)
    scene.collection.objects.link(stop_obj)
    stop_obj.parent = gourd_obj
    sub_s = stop_obj.modifiers.new("StopSubsurf", "SUBSURF")
    sub_s.levels = 1
    sub_s.render_levels = 1
    stop_obj.data.materials.append(wood_mat)

    # 4) Amarrilhos de ráfia trançada na cintura (4 voltas reais) + 8 cordões suaves abraçando o bojo inferior!
    for ci in range(4):
        zc = z_base + 0.268 + ci * 0.010
        rc = 0.074 + abs(ci - 1.5) * 0.005
        bpy.ops.mesh.primitive_torus_add(
            major_segments=48, minor_segments=14,
            major_radius=rc, minor_radius=0.0058,
            location=(0.0, 0.0, zc),
        )
        t_obj = bpy.context.active_object
        t_obj.name = f"AdoRaffiaWrap_{ci}"
        t_obj.rotation_euler = Euler((math.radians(rng.uniform(-2.5, 2.5)), math.radians(rng.uniform(-2.5, 2.5)), 0.0), "XYZ")
        _set_smooth(t_obj.data)
        t_obj.parent = gourd_obj
        t_obj.data.materials.append(cord_mat)

    # Cordões verticais contínuos seguindo exatamente o perfil curvo da cabaça (10 pontos -> curva 100% orgânica!)
    lower_profile = profile[1:10]
    for si in range(8):
        ang0 = 2.0 * math.pi * si / 8.0
        cd = bpy.data.curves.new(f"AdoNetCord_{si}", "CURVE")
        cd.dimensions = "3D"
        cd.bevel_depth = 0.0038
        cd.bevel_resolution = 3
        sp = cd.splines.new("NURBS")
        pts = []
        for idx_p, (rp, zp) in enumerate(reversed(lower_profile)):
            ang = ang0 + 0.05 * math.sin(idx_p * 0.8 + si)
            rr = rp + 0.0055
            pts.append((rr * math.cos(ang), rr * math.sin(ang), zp))
        sp.points.add(len(pts) - 1)
        for pi, pt in enumerate(pts):
            sp.points[pi].co = (pt[0], pt[1], pt[2], 1.0)
        sp.use_endpoint_u = True
        c_obj = bpy.data.objects.new(f"AdoNetCord_{si}", cd)
        scene.collection.objects.link(c_obj)
        c_obj.parent = gourd_obj
        c_obj.data.materials.append(cord_mat)

        # Pequena conta de barro/coral envelhecido pendurada na cintura
        bpy.ops.mesh.primitive_uv_sphere_add(
            segments=14, ring_count=10, radius=0.010,
            location=(0.088 * math.cos(ang0 + 0.2), 0.088 * math.sin(ang0 + 0.2), z_base + 0.262),
        )
        bd = bpy.context.active_object
        bd.scale = (1.0, 1.0, 1.32)
        _set_smooth(bd.data)
        bd.parent = gourd_obj
        bd.data.materials.append(clay_bead_mat)

    # 5) Pequena tigela de barro escuro com pó mineral/ervas secas ao lado da cabaça (detalhe de profundidade)
    bowl_prof = [
        (0.065, z_base + 0.000),
        (0.095, z_base + 0.025),
        (0.108, z_base + 0.062),
        (0.098, z_base + 0.068),
        (0.082, z_base + 0.035),
    ]
    m_bowl = _revolve_profile_mesh("RitualHerbBowlMesh", bowl_prof, segs=32, jitter_seed=seed + 31, jitter_amt=0.03)
    bowl_o = bpy.data.objects.new("RitualHerbBowl", m_bowl)
    scene.collection.objects.link(bowl_o)
    bowl_o.location = Vector((-0.26, 0.14, 0.0))
    bowl_o.parent = root
    bowl_o.data.materials.append(clay_bead_mat)
    return root


# =============================================================================
# 2. TAMBORES SAGRADOS BÀTÁ DE KÒSO (ÌYÁÀLÙ + ÌTỌ́TELE + ỌMẸLẸ) — MACRO 85 MM
# =============================================================================
def _build_single_bata_drum(scene, name, parent, length=0.68, r_big=0.145, r_small=0.082,
                            wood_mat=None, skin_mat=None, strap_mat=None, brass_mat=None, seed=2401):
    """Constrói um tambor Bàtá autêntico Yorùbá (corpo cônico entalhado + 2 peles de couro + 24 cordas de tensão 3D)."""
    rng = random.Random(seed)
    root = bpy.data.objects.new(name, None)
    scene.collection.objects.link(root)
    root.parent = parent

    # Corpo de madeira Iroko cônico assimétrico (alinhado em Z inicialmente, depois rotacionado horizontal)
    half = length * 0.5
    profile = []
    n_pts = 18
    for i in range(n_pts):
        u = i / float(n_pts - 1)  # 0 = ponta fina (ṣáṣá), 1 = ponta larga (ẹnu)
        z = -half + u * length
        # Perfil característico curvo do Bàtá (ligeira cintura orgânica perto da ponta menor)
        r = r_small + (r_big - r_small) * (u ** 1.18) + 0.008 * math.sin(u * math.pi)
        # 2 frisos entalhados sutis na madeira
        if abs(u - 0.32) < 0.04 or abs(u - 0.72) < 0.04:
            r += 0.006
        profile.append((r, z))
    m_body = _revolve_profile_mesh(f"{name}_WoodBodyMesh", profile, segs=44, jitter_seed=seed, jitter_amt=0.012)
    body = bpy.data.objects.new(f"{name}_WoodBody", m_body)
    scene.collection.objects.link(body)
    body.parent = root
    if wood_mat:
        body.data.materials.append(wood_mat)

    # Peles de couro tensas nas duas extremidades (avançadas ±1,6 cm fora da madeira para ZERO sobreposição!)
    for end_name, z_end, r_end in (("EnuBig", half + 0.015, r_big), ("SasaSmall", -half - 0.015, r_small)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=44, radius=r_end * 1.01, depth=0.018, location=(0.0, 0.0, z_end))
        head = bpy.context.active_object
        head.name = f"{name}_{end_name}_Skin"
        _set_smooth(head.data)
        head.parent = root
        if skin_mat:
            head.data.materials.append(skin_mat)

        # Aro de couro espesso abraçando a borda da pele
        bpy.ops.mesh.primitive_torus_add(
            major_segments=44, minor_segments=12,
            major_radius=r_end + 0.010, minor_radius=0.015,
            location=(0.0, 0.0, z_end - (0.010 if z_end > 0 else -0.010)),
        )
        rim = bpy.context.active_object
        rim.name = f"{name}_{end_name}_LeatherRim"
        _set_smooth(rim.data)
        rim.parent = root
        if strap_mat:
            rim.data.materials.append(strap_mat)

    # 24 tiras de couro tenso (ọ̀sán) abraçando o exterior do tambor sem afundar na madeira!
    n_straps = 24
    for si in range(n_straps):
        a0 = 2.0 * math.pi * si / n_straps
        a1 = a0 + (2.0 * math.pi / n_straps) * (0.65 if si % 2 == 0 else -0.65)
        cd = bpy.data.curves.new(f"{name}_Strap_{si}", "CURVE")
        cd.dimensions = "3D"
        cd.bevel_depth = 0.0048
        cd.bevel_resolution = 2
        sp = cd.splines.new("POLY")
        pts = []
        for k in range(7):
            u = k / 6.0
            ang = a0 + (a1 - a0) * u
            z = -half - 0.004 + u * (length + 0.008)
            r_wood = r_small + (r_big - r_small) * (u ** 1.18) + 0.008 * math.sin(u * math.pi)
            r = r_wood + 0.018 + 0.002 * rng.uniform(-1.0, 1.0)
            pts.append((r * math.cos(ang), r * math.sin(ang), z))
        sp.points.add(len(pts) - 1)
        for pi, pt in enumerate(pts):
            sp.points[pi].co = (pt[0], pt[1], pt[2], 1.0)
        s_obj = bpy.data.objects.new(f"{name}_Strap_{si}", cd)
        scene.collection.objects.link(s_obj)
        s_obj.parent = root
        if strap_mat:
            s_obj.data.materials.append(strap_mat)

    # Cinturão central de tensão apertando as tiras + anéis de latão sagrado (ṣaworo) no tambor líder
    for ci in range(3):
        zc = -0.04 + ci * 0.028
        rc = (r_small + (r_big - r_small) * 0.48) + 0.019
        bpy.ops.mesh.primitive_torus_add(
            major_segments=40, minor_segments=10,
            major_radius=rc, minor_radius=0.0075,
            location=(0.0, 0.0, zc),
        )
        belt = bpy.context.active_object
        _set_smooth(belt.data)
        belt.parent = root
        if strap_mat:
            belt.data.materials.append(strap_mat)

    if brass_mat is not None and r_big >= 0.13:
        for bi in range(6):
            ang = 2.0 * math.pi * bi / 6.0
            bpy.ops.mesh.primitive_torus_add(
                major_segments=16, minor_segments=8,
                major_radius=0.016, minor_radius=0.003,
                location=((r_big + 0.026) * math.cos(ang), (r_big + 0.026) * math.sin(ang), half - 0.025),
            )
            ring_b = bpy.context.active_object
            ring_b.rotation_euler = Euler((math.radians(90.0), 0.0, ang), "XYZ")
            ring_b.parent = root
            ring_b.data.materials.append(brass_mat)

    return root


def build_bata_drums_ensemble(scene, location=(0.0, 0.0, 0.0), scale=1.0):
    """
    Três Tambores Sagrados Bàtá de Kòso (Ìyáàlù ao centro, Ìtọ́tele à esquerda, Ọmẹlẹ à direita)
    repousando sobre esteira trançada de ráfia e suportes baixos de Iroko no pátio real.
    """
    root = bpy.data.objects.new("BataDrumsEnsembleRoot", None)
    scene.collection.objects.link(root)
    root.location = Vector(location)
    root.scale = Vector((scale, scale, scale))

    wood_mat = make_weathered_wood_ph_material("BataIrokoWood2K") if polyhaven_ready() else bpy.data.materials.new("WFB")
    skin_mat = (
        make_ph_pbr_material(
            "leather_white", name="BataRawhideSkin2K",
            uv_scale=(5.5, 5.5, 1.0), tint_rgb=(0.56, 0.42, 0.27),
            tint_fac=0.62, rough_add=0.18, normal_strength=1.95, disp_scale=0.0,
        )
        if polyhaven_ready() else bpy.data.materials.new("SFB")
    )
    strap_mat = (
        make_ph_pbr_material(
            "leather_red_02", name="BataLeatherStraps2K",
            uv_scale=(10.0, 10.0, 1.0), tint_rgb=(0.20, 0.088, 0.042),
            tint_fac=0.76, rough_add=0.14, normal_strength=2.1, disp_scale=0.0,
        )
        if polyhaven_ready() else bpy.data.materials.new("StFB")
    )
    mat_mat = (
        make_ph_pbr_material(
            "hessian_380", name="BataWovenMat2K",
            uv_scale=(18.0, 12.0, 1.0), tint_rgb=(0.44, 0.30, 0.16),
            tint_fac=0.64, rough_add=0.28, normal_strength=2.3, disp_scale=0.0,
        )
        if polyhaven_ready() else bpy.data.materials.new("MatFB")
    )
    brass_mat = make_scratched_metal_ph_material("BataSaworoBrass2K", brass=True) if polyhaven_ready() else bpy.data.materials.new("BrFB")

    # Esteira baixa trançada de ráfia onde repousam os tambores sagrados
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.014))
    rug = bpy.context.active_object
    rug.name = "BataSacredRaffiaMat"
    rug.scale = (2.15, 1.35, 0.028)
    bpy.ops.object.transform_apply(scale=True)
    _apply_cubic_uv(rug.data, tile_m=0.55)
    rug.parent = root
    rug.data.materials.append(mat_mat)

    # 1) Ìyáàlù (Tambor Mãe central — maior e em destaque macro!)
    iya = _build_single_bata_drum(
        scene, "Bata_Iyaalu", root, length=0.74, r_big=0.158, r_small=0.088,
        wood_mat=wood_mat, skin_mat=skin_mat, strap_mat=strap_mat, brass_mat=brass_mat, seed=2401,
    )
    iya.location = Vector((0.0, -0.04, 0.178))
    iya.rotation_euler = Euler((math.radians(82.0), math.radians(-12.0), math.radians(108.0)), "XYZ")

    # 2) Ìtọ́tele (médio à esquerda-trás)
    ito = _build_single_bata_drum(
        scene, "Bata_Itotele", root, length=0.58, r_big=0.128, r_small=0.072,
        wood_mat=wood_mat, skin_mat=skin_mat, strap_mat=strap_mat, brass_mat=None, seed=2402,
    )
    ito.location = Vector((-0.56, 0.22, 0.148))
    ito.rotation_euler = Euler((math.radians(84.0), math.radians(8.0), math.radians(66.0)), "XYZ")

    # 3) Ọmẹlẹ (menor inclinado à direita-trás, em pé inclinado)
    ome = _build_single_bata_drum(
        scene, "Bata_Omele", root, length=0.44, r_big=0.105, r_small=0.064,
        wood_mat=wood_mat, skin_mat=skin_mat, strap_mat=strap_mat, brass_mat=None, seed=2403,
    )
    ome.location = Vector((0.52, 0.20, 0.235))
    ome.rotation_euler = Euler((math.radians(16.0), math.radians(-14.0), math.radians(-24.0)), "XYZ")

    # Baquetas de couro rígido (bìlálà) repousando ao lado do Ìyáàlù
    for bi, (bx, by, rz) in enumerate(((0.18, -0.26, 22.0), (0.28, -0.22, 34.0))):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(bx, by, 0.036))
        stk = bpy.context.active_object
        stk.name = f"BataBilala_{bi}"
        stk.scale = (0.34, 0.022, 0.010)
        bpy.ops.object.transform_apply(scale=True)
        stk.rotation_euler = Euler((0.0, 0.0, math.radians(rz)), "XYZ")
        stk.parent = root
        stk.data.materials.append(strap_mat)

    return root


# =============================================================================
# 3. GRANDE ÁRVORE SAGRADA DE KARITÉ EM KÒSO (ELIPSE SOLENE — ZERO CORDA!)
# =============================================================================
def build_sacred_karite_tree(scene, location=(0.0, 0.0, 0.0), scale=1.0, seed=2201):
    """
    Árvore monumental e ancestral de Karité (Vitellaria paradoxa) da savana Yorùbá:
    - Tronco largo profundamente fissurado (PBR 2K knotted_pine_bark + displace orgânico)
    - Raízes superficiais fortes abraçando a terra vermelha
    - Galhos retorcidos abrindo em copa larga majestosa
    - Folhagem densa 3D real usando protótipos botânicos Poly Haven (searsia_burchellii) tingidos
      no verde-oliva seco/escuro do estilo.md (ZERO verde neon, ZERO corda!).
    """
    rng = random.Random(seed)
    root = bpy.data.objects.new("SacredKariteTreeRoot", None)
    scene.collection.objects.link(root)
    root.location = Vector(location)
    root.scale = Vector((scale, scale, scale))

    bark_mat = (
        make_ph_pbr_material(
            "knotted_pine_bark", name="KariteBark2K",
            uv_scale=(1.4, 1.4, 1.4), tint_rgb=(0.20, 0.14, 0.095),
            tint_fac=0.64, rough_add=0.22, normal_strength=2.8, disp_scale=0.0,
        )
        if polyhaven_ready() else bpy.data.materials.new("BarkFB")
    )
    # Projeta a casca 2K em triplanar BOX (coordenada Object) para fissuras fundas reais mesmo nas curvas do tronco!
    if hasattr(bark_mat, "use_nodes") and bark_mat.use_nodes:
        nt_b = bark_mat.node_tree
        tc_b = find_node(nt_b.nodes, "TEX_COORD")
        mp_b = find_node(nt_b.nodes, "MAPPING")
        if tc_b and mp_b:
            for lk in list(mp_b.inputs["Vector"].links):
                nt_b.links.remove(lk)
            nt_b.links.new(tc_b.outputs["Object"], mp_b.inputs["Vector"])
        for nd in nt_b.nodes:
            if nd.type == "TEX_IMAGE":
                nd.projection = "BOX"
                nd.projection_blend = 0.25

    def _add_branch_curve(name, pts_r, bevel_res=5):
        cd = bpy.data.curves.new(name, "CURVE")
        cd.dimensions = "3D"
        cd.bevel_depth = 1.0
        cd.bevel_resolution = bevel_res
        cd.use_fill_caps = True
        sp = cd.splines.new("POLY")
        sp.points.add(len(pts_r) - 1)
        for i, (x, y, z, rad) in enumerate(pts_r):
            sp.points[i].co = (x, y, z, 1.0)
            sp.points[i].radius = rad
        obj = bpy.data.objects.new(name, cd)
        scene.collection.objects.link(obj)
        obj.parent = root
        obj.data.materials.append(bark_mat)
        return obj

    # Tronco principal grosso e ligeiramente retorcido (até z = 4.4 m)
    trunk_pts = [
        (0.0, 0.0, -0.35, 1.05),
        (0.06, -0.04, 0.85, 0.78),
        (-0.08, 0.08, 2.10, 0.68),
        (0.10, 0.04, 3.35, 0.62),
        (0.04, -0.05, 4.30, 0.54),
    ]
    _add_branch_curve("KariteTrunkMain", trunk_pts, bevel_res=7)

    # 6 raízes grossas espalhando-se sobre o solo vermelho
    for ri in range(6):
        ang = (2.0 * math.pi * ri / 6.0) + rng.uniform(-0.22, 0.22)
        L = rng.uniform(2.4, 3.6)
        r_pts = [
            (0.42 * math.cos(ang), 0.42 * math.sin(ang), 0.95, 0.34),
            (L * 0.48 * math.cos(ang + 0.12), L * 0.48 * math.sin(ang + 0.12), 0.28, 0.22),
            (L * math.cos(ang - 0.08), L * math.sin(ang - 0.08), -0.18, 0.08),
        ]
        _add_branch_curve(f"KariteRoot_{ri}", r_pts, bevel_res=4)

    # 7 galhos primários majestosos + 14 sub-galhos formando a silhueta icônica da árvore de Karité
    canopy_anchors = []
    bough_specs = [
        (  0.0, 6.4, 8.2, 0.36),
        ( 52.0, 6.8, 7.6, 0.34),
        (108.0, 6.2, 8.4, 0.33),
        (164.0, 7.0, 7.4, 0.36),
        (218.0, 6.5, 8.1, 0.34),
        (274.0, 6.9, 7.5, 0.35),
        (322.0, 5.8, 8.8, 0.31),
    ]
    for bi, (deg, reach, top_z, rad0) in enumerate(bough_specs):
        ang = math.radians(deg + rng.uniform(-10.0, 10.0))
        dx, dy = math.cos(ang), math.sin(ang)
        p0 = (0.12 * dx, 0.12 * dy, 3.85 + rng.uniform(-0.25, 0.35), rad0)
        p1 = (reach * 0.38 * dx + rng.uniform(-0.3, 0.3), reach * 0.38 * dy + rng.uniform(-0.3, 0.3), 5.35 + rng.uniform(-0.2, 0.4), rad0 * 0.72)
        p2 = (reach * 0.74 * dx + rng.uniform(-0.4, 0.4), reach * 0.74 * dy + rng.uniform(-0.4, 0.4), top_z - 0.8 + rng.uniform(-0.3, 0.3), rad0 * 0.44)
        p3 = (reach * dx, reach * dy, top_z, rad0 * 0.16)
        _add_branch_curve(f"KariteBough_{bi}", [p0, p1, p2, p3], bevel_res=5)
        canopy_anchors.append((p2[0], p2[1], p2[2] + 0.35))
        canopy_anchors.append((p3[0], p3[1], p3[2]))

        # 2 sub-galhos laterais
        for side in (-1, 1):
            ang_s = ang + side * rng.uniform(0.45, 0.82)
            s_len = rng.uniform(2.2, 3.5)
            sp0 = (p1[0], p1[1], p1[2], rad0 * 0.42)
            sp1 = (p1[0] + s_len * 0.6 * math.cos(ang_s), p1[1] + s_len * 0.6 * math.sin(ang_s), p1[2] + 1.4, rad0 * 0.24)
            sp2 = (p1[0] + s_len * math.cos(ang_s), p1[1] + s_len * math.sin(ang_s), p1[2] + 2.3 + rng.uniform(-0.4, 0.6), 0.06)
            _add_branch_curve(f"KariteSubBough_{bi}_{side}", [sp0, sp1, sp2], bevel_res=3)
            canopy_anchors.append((sp2[0], sp2[1], sp2[2]))

    # Copa de folhagem orgânica densa (protótipos reais `searsia_burchellii` do Poly Haven!)
    canopy_anchors.extend([
        (0.0, 0.0, 9.2), (1.8, 1.5, 8.8), (-1.9, 1.2, 8.9),
        (1.4, -1.8, 8.7), (-1.5, -1.6, 8.8), (0.0, 2.8, 8.4), (0.0, -2.6, 8.3),
    ])
    leaf_protos = load_ph_model_prototypes("searsia_burchellii", dry_savannah_tint=(0.28, 0.26, 0.14)) if polyhaven_ready() else []
    if leaf_protos:
        for ci, (cx, cy, cz) in enumerate(canopy_anchors):
            proto = leaf_protos[ci % len(leaf_protos)]
            sc_c = rng.uniform(1.65, 2.45)
            inst = spawn_ph_obj(
                scene, proto, f"KariteCanopyCluster_{ci}",
                location=(cx, cy, cz - 1.55),
                rot_z_deg=rng.uniform(0.0, 360.0),
                scale=sc_c,
                parent=root,
            )
            inst.rotation_euler = Euler((
                math.radians(rng.uniform(-16.0, 16.0)),
                math.radians(rng.uniform(-16.0, 16.0)),
                math.radians(rng.uniform(0.0, 360.0)),
            ), "XYZ")
    else:
        # Fallback orgânico caso rodando sem assets Poly Haven
        fol_mat = bpy.data.materials.new("KariteFoliageFallback")
        fol_mat.use_nodes = True
        bsdf_f = find_node(fol_mat.node_tree.nodes, "BSDF_PRINCIPLED")
        if bsdf_f:
            bsdf_f.inputs["Base Color"].default_value = (0.06, 0.075, 0.042, 1.0)
            set_input(bsdf_f, "Roughness", 0.85)
        for ci, (cx, cy, cz) in enumerate(canopy_anchors):
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=rng.uniform(1.6, 2.3), location=(cx, cy, cz))
            o = bpy.context.active_object
            o.scale = (1.2, 1.1, 0.68)
            o.parent = root
            o.data.materials.append(fol_mat)

    # 36 folhas secas de Karité (marrom-ocre foscas, ZERO brilho!) para animar caindo ao vento
    leaf_mat = bpy.data.materials.new("KariteDryFallingLeaf")
    if hasattr(leaf_mat, "use_nodes"):
        leaf_mat.use_nodes = True
    bsdf_l = find_node(leaf_mat.node_tree.nodes, "BSDF_PRINCIPLED")
    if bsdf_l:
        bsdf_l.inputs["Base Color"].default_value = (0.14, 0.095, 0.052, 1.0)
        set_input(bsdf_l, "Roughness", 0.82)
    falling_leaves = []
    bm_lf = bmesh.new()
    v0 = bm_lf.verts.new((0.0, -0.07, 0.0))
    v1 = bm_lf.verts.new((0.032, 0.0, 0.008))
    v2 = bm_lf.verts.new((0.0, 0.07, -0.005))
    v3 = bm_lf.verts.new((-0.032, 0.0, 0.008))
    bm_lf.faces.new((v0, v1, v2, v3))
    m_lf = bpy.data.meshes.new("KariteLeafBladeMesh")
    bm_lf.to_mesh(m_lf)
    bm_lf.free()
    m_lf.materials.append(leaf_mat)

    for li in range(36):
        lo = bpy.data.objects.new(f"KariteWindLeaf_{li}", m_lf)
        scene.collection.objects.link(lo)
        lo.parent = root
        ang = rng.uniform(0.0, 2.0 * math.pi)
        rad = rng.uniform(1.8, 6.8)
        base_pos = Vector((rad * math.cos(ang), rad * math.sin(ang), rng.uniform(1.4, 7.6)))
        lo.location = base_pos
        lo.rotation_euler = Euler((rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28)), "XYZ")
        falling_leaves.append({
            "obj": lo,
            "base": base_pos,
            "phase": rng.uniform(0.0, 6.28),
            "fall_speed": rng.uniform(0.28, 0.58),
            "drift_x": rng.uniform(0.65, 1.35),
        })

    return root, falling_leaves


def animate_karite_wind_leaves(leaves, t_sec: float):
    """Move suavemente as folhas secas caindo ao vento crepuscular (zero brilho, 100% orgânico)."""
    for lf in leaves:
        bx, by, bz = lf["base"]
        ph = lf["phase"]
        cycle = (t_sec * lf["fall_speed"] + ph) % 6.2
        z = max(0.08, bz - cycle * 0.92)
        x = bx + cycle * lf["drift_x"] + 0.35 * math.sin(t_sec * 1.9 + ph)
        y = by + 0.28 * math.cos(t_sec * 1.4 + ph)
        lf["obj"].location = Vector((x, y, z))
        lf["obj"].rotation_euler = Euler((t_sec * 1.6 + ph, t_sec * 1.1 - ph, t_sec * 2.1 + ph), "XYZ")


# =============================================================================
# 4. RAIO FRACTAL FINÍSSIMO + NUVENS VOLUMÉTRICAS REAIS DE TEMPESTADE (#0F1B29)
# =============================================================================
def _fractal_points(p0, p1, rng, depth=6, jitter=2.6):
    pts = [Vector(p0), Vector(p1)]
    cur = jitter
    for _ in range(depth):
        nxt = [pts[0]]
        for i in range(len(pts) - 1):
            mid = (pts[i] + pts[i + 1]) * 0.5
            mid.x += rng.uniform(-cur, cur)
            mid.y += rng.uniform(-cur * 0.65, cur * 0.65)
            nxt.append(mid)
            nxt.append(pts[i + 1])
        pts = nxt
        cur *= 0.52
    return pts


def build_fractal_storm_lightning(scene, name, p_top, p_bottom, core_radius=0.026, branches=5, seed=2001, strength=185.0):
    """
    Raio físico ultra-fino realista (1 canal principal fino cortante + poucas ramificações capilares sutis —
    ZERO aparência de árvore branca ou desenho 2D grosso!).
    """
    rng = random.Random(seed)
    root = bpy.data.objects.new(name, None)
    scene.collection.objects.link(root)

    mat = bpy.data.materials.new(f"{name}_Mat")
    if hasattr(mat, "use_nodes"):
        mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.76, 0.90, 1.0, 1.0)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])

    def _make_curve(cname, pts, r_start, r_end):
        cd = bpy.data.curves.new(cname, "CURVE")
        cd.dimensions = "3D"
        cd.bevel_depth = 1.0
        cd.bevel_resolution = 2
        sp = cd.splines.new("POLY")
        sp.points.add(len(pts) - 1)
        n = max(1, len(pts) - 1)
        for i, p in enumerate(pts):
            u = i / float(n)
            sp.points[i].co = (p.x, p.y, p.z, 1.0)
            sp.points[i].radius = r_start * (1.0 - u) + r_end * u
        obj = bpy.data.objects.new(cname, cd)
        scene.collection.objects.link(obj)
        obj.parent = root
        obj.data.materials.append(mat)
        return obj

    main_pts = _fractal_points(p_top, p_bottom, rng, depth=6, jitter=2.3)
    _make_curve(f"{name}_MainChannel", main_pts, core_radius, core_radius * 0.45)

    # Apenas 4-5 ramificações capilares finíssimas espalhando-se de forma assimétrica natural!
    for bi in range(branches):
        idx = rng.randint(len(main_pts) // 6, int(len(main_pts) * 0.68))
        origin = main_pts[idx]
        side = -1.0 if (bi % 2 == 0) else 1.0
        span_z = rng.uniform(4.5, 11.0)
        end = origin + Vector((side * rng.uniform(3.2, 8.5), rng.uniform(-3.0, 3.0), -span_z))
        b_pts = _fractal_points(origin, end, rng, depth=4, jitter=1.1)
        _make_curve(f"{name}_Fork_{bi}", b_pts, core_radius * 0.34, core_radius * 0.06)

    return root, em


def build_volumetric_storm_clouds(scene, name="StormCloudDeck", center=(0.0, 22.0, 28.0), size=(95.0, 72.0, 14.0), density=0.055):
    """
    Nuvens tempestuosas volumétricas reais no Cycles (Principled Volume com ruído 3D + máscara elipsoidal suave),
    reagindo fisicamente ao clarão azul-elétrico do relâmpago por dentro!
    """
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=center)
    box = bpy.context.active_object
    box.name = name
    box.scale = size
    bpy.ops.object.transform_apply(scale=True)

    mat = bpy.data.materials.new(f"{name}_VolMat")
    if hasattr(mat, "use_nodes"):
        mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.14, 0.20, 0.28, 1.0)
    vol.inputs["Anisotropy"].default_value = 0.48

    tc = nt.nodes.new("ShaderNodeTexCoord")
    # Gradiente elipsoidal em Generated (0..1) para bordas macias sem aresta de cubo!
    sub = nt.nodes.new("ShaderNodeVectorMath")
    sub.operation = "SUBTRACT"
    sub.inputs[1].default_value = (0.5, 0.5, 0.5)
    nt.links.new(tc.outputs["Generated"], sub.inputs[0])

    ln = nt.nodes.new("ShaderNodeVectorMath")
    ln.operation = "LENGTH"
    nt.links.new(sub.outputs["Vector"], ln.inputs[0])

    falloff = nt.nodes.new("ShaderNodeMapRange")
    falloff.clamp = True
    falloff.inputs["From Min"].default_value = 0.48
    falloff.inputs["From Max"].default_value = 0.14
    falloff.inputs["To Min"].default_value = 0.0
    falloff.inputs["To Max"].default_value = 1.0
    nt.links.new(ln.outputs["Value"], falloff.inputs["Value"])

    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 3.2
    ns.inputs["Detail"].default_value = 7.0
    ns.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Generated"], ns.inputs["Vector"])

    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.36
    cr.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    cr.color_ramp.elements[1].position = 0.72
    cr.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ns.outputs["Fac"], cr.inputs["Fac"])

    m1 = nt.nodes.new("ShaderNodeMath")
    m1.operation = "MULTIPLY"
    nt.links.new(falloff.outputs["Result"], m1.inputs[0])
    nt.links.new(cr.outputs["Color"], m1.inputs[1])

    m2 = nt.nodes.new("ShaderNodeMath")
    m2.operation = "MULTIPLY"
    m2.inputs[1].default_value = density
    nt.links.new(m1.outputs["Value"], m2.inputs[0])
    nt.links.new(m2.outputs["Value"], vol.inputs["Density"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])

    box.data.materials.append(mat)
    box.visible_shadow = False
    return box


# =============================================================================
# 5. SANTUÁRIO DE KÒSO (ALTAR LIMPO DE PEDRA E LATERITA SOB A ÁRVORE DE KARITÉ)
# =============================================================================
def build_koso_sacred_shrine_altar(scene, location=(0.0, 0.0, 0.0)):
    """Altar sagrado e sóbrio de Kòso em laterita compactada, pedras basálticas e Oṣé Ṣàngó sob a árvore de Karité."""
    root = bpy.data.objects.new("KosoSacredAltarRoot", None)
    scene.collection.objects.link(root)
    root.location = Vector(location)

    mud_mat = make_multilayer_oyo_stone_mud_material("KosoAltarMud2K") if polyhaven_ready() else bpy.data.materials.new("MFB")
    stone_mat = (
        make_ph_pbr_material(
            "rock_boulder_cracked", name="KosoAltarBasalt2K",
            uv_scale=(2.5, 2.5, 1.0), tint_rgb=(0.18, 0.16, 0.15),
            tint_fac=0.68, rough_add=0.14, normal_strength=1.8, disp_scale=0.0,
        )
        if polyhaven_ready() else bpy.data.materials.new("SFB")
    )
    cloth_mat = (
        make_ph_pbr_material(
            "rough_linen", name="KosoAltarCrimsonCloth2K",
            uv_scale=(4.0, 4.0, 1.0), tint_rgb=(0.28, 0.045, 0.03),
            tint_fac=0.80, rough_add=0.18, normal_strength=1.4, disp_scale=0.0,
        )
        if polyhaven_ready() else bpy.data.materials.new("CFB")
    )
    clay_mat = (
        make_ph_pbr_material(
            "red_plaster_weathered", name="KosoOfferingBowl2K",
            uv_scale=(2.5, 2.5, 1.0), tint_rgb=(0.48, 0.22, 0.12),
            tint_fac=0.62, rough_add=0.15, normal_strength=1.2, disp_scale=0.0,
        )
        if polyhaven_ready() else bpy.data.materials.new("ClFB")
    )

    # 2 degraus circulares de laterita compactada
    for di, (rad, h, z) in enumerate(((2.65, 0.24, 0.12), (1.85, 0.28, 0.38))):
        bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=rad, depth=h, location=(0.0, 0.0, z))
        st = bpy.context.active_object
        st.name = f"KosoAltarStep_{di}"
        _apply_cubic_uv(st.data, tile_m=0.85)
        st.parent = root
        st.data.materials.append(mud_mat)

    # Pedra de altar central + pano ritual carmesim discreto
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.78))
    altar = bpy.context.active_object
    altar.scale = (1.35, 0.92, 0.56)
    bpy.ops.object.transform_apply(scale=True)
    _apply_cubic_uv(altar.data, tile_m=0.5)
    altar.parent = root
    altar.data.materials.append(stone_mat)

    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, -0.02, 1.068))
    drape = bpy.context.active_object
    drape.scale = (1.18, 0.80, 1.0)
    drape.parent = root
    drape.data.materials.append(cloth_mat)

    # Oṣé Ṣàngó repousando em pé inclinado sobre o altar sagrado
    ose = build_ose_sango(location=(0.0, 0.05, 1.48), scale=1.05)
    ose.rotation_euler = Euler((math.radians(8.0), math.radians(-6.0), math.radians(15.0)), "XYZ")
    ose.parent = root

    # 3 tigelas rituais de barro limpas ao redor do altar
    for bi, (bx, by) in enumerate(((-0.78, -0.45), (0.82, -0.40), (0.0, -0.82))):
        b_prof = [(0.11, 0.52), (0.17, 0.58), (0.19, 0.68), (0.17, 0.69), (0.13, 0.60)]
        mb = _revolve_profile_mesh(f"KosoBowl_{bi}", b_prof, segs=24, jitter_seed=2450 + bi, jitter_amt=0.03)
        bo = bpy.data.objects.new(f"KosoBowl_{bi}", mb)
        scene.collection.objects.link(bo)
        bo.location = Vector((bx, by, 0.0))
        bo.parent = root
        bo.data.materials.append(clay_mat)

    return root


# =============================================================================
# 6. LANÇAS, ESCUDOS E PANOS CAÍDOS NA PRAÇA DESERTA (ELIPSE SEM GORE — CENA 21)
# =============================================================================
def build_fallen_spears_and_cloths(scene, center=(0.0, 0.0, 0.0), seed=2101):
    """Elipse respeitosa para o dia sombrio em Ọ̀yọ́: lanças, escudos rachados e panos caídos na terra vermelha."""
    rng = random.Random(seed)
    root = bpy.data.objects.new("FallenWeaponsSquareRoot", None)
    scene.collection.objects.link(root)
    root.location = Vector(center)

    wood_mat = make_weathered_wood_ph_material("FallenSpearWood2K") if polyhaven_ready() else bpy.data.materials.new("WFB")
    iron_mat = make_scratched_metal_ph_material("FallenSpearIron2K", brass=False) if polyhaven_ready() else bpy.data.materials.new("IFB")
    shield_mat = (
        make_ph_pbr_material(
            "leather_red_02", name="FallenShieldLeather2K",
            uv_scale=(4.2, 4.2, 1.0), tint_rgb=(0.18, 0.085, 0.045),
            tint_fac=0.76, rough_add=0.20, normal_strength=2.1, disp_scale=0.0,
        )
        if polyhaven_ready() else bpy.data.materials.new("ShFB")
    )
    cloth_mat = (
        make_ph_pbr_material(
            "rough_linen", name="FallenWeatheredCloth2K",
            uv_scale=(6.0, 6.0, 1.0), tint_rgb=(0.24, 0.095, 0.058),
            tint_fac=0.80, rough_add=0.28, normal_strength=2.0, disp_scale=0.0,
        )
        if polyhaven_ready() else bpy.data.materials.new("ClFB")
    )

    # 18 lanças caídas/cravadas obliquamente na terra vermelha
    for si in range(18):
        sx = rng.uniform(-7.5, 7.5)
        sy = rng.uniform(-4.5, 6.5)
        stuck = (si % 4 == 0)
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.017, depth=2.15, location=(sx, sy, 0.85 if stuck else 0.032))
        sp = bpy.context.active_object
        sp.name = f"FallenSpear_{si}"
        if stuck:
            sp.rotation_euler = Euler((math.radians(rng.uniform(-24.0, 24.0)), math.radians(rng.uniform(-24.0, 24.0)), math.radians(rng.uniform(0, 360))), "XYZ")
        else:
            sp.rotation_euler = Euler((math.radians(88.5), math.radians(rng.uniform(-3.0, 3.0)), math.radians(rng.uniform(0, 360))), "XYZ")
        sp.parent = root
        sp.data.materials.append(wood_mat)

        bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.042, depth=0.28, location=(0.0, 0.0, 1.15))
        tip = bpy.context.active_object
        tip.scale = (0.45, 1.0, 1.0)
        tip.parent = sp
        tip.data.materials.append(iron_mat)

    # 7 escudos de couro envelhecido caídos na poeira (com bossa central de ferro forjado!)
    for shi in range(7):
        sx = rng.uniform(-6.2, 6.2)
        sy = rng.uniform(-3.8, 5.2)
        rad_s = rng.uniform(0.38, 0.48)
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=rad_s, depth=0.045, location=(sx, sy, 0.045))
        sh = bpy.context.active_object
        sh.scale = (0.85, 1.15, 1.0)
        sh.rotation_euler = Euler((math.radians(rng.uniform(-8.0, 8.0)), math.radians(rng.uniform(-8.0, 8.0)), math.radians(rng.uniform(0, 360))), "XYZ")
        _apply_cubic_uv(sh.data, tile_m=0.45)
        sh.parent = root
        sh.data.materials.append(shield_mat)

        bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=8, radius=0.085, location=(0.0, 0.0, 0.032))
        boss = bpy.context.active_object
        boss.scale = (1.0, 1.0, 0.45)
        boss.parent = sh
        boss.data.materials.append(iron_mat)

    # 9 panos/mantos amassados caídos na terra vermelha
    for ci in range(9):
        cx = rng.uniform(-6.8, 6.8)
        cy = rng.uniform(-4.0, 5.5)
        bm = bmesh.new()
        bmesh.ops.create_grid(bm, x_segments=10, y_segments=10, size=rng.uniform(0.55, 0.95))
        for v in bm.verts:
            v.co.z = 0.03 + 0.055 * math.sin(v.co.x * 7.5 + ci) * math.cos(v.co.y * 6.5 - ci) + rng.uniform(0.0, 0.025)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mc = bpy.data.meshes.new(f"FallenClothMesh_{ci}")
        bm.to_mesh(mc)
        bm.free()
        _apply_cubic_uv(mc, tile_m=0.6)
        _set_smooth(mc)
        co = bpy.data.objects.new(f"FallenCloth_{ci}", mc)
        scene.collection.objects.link(co)
        co.location = Vector((cx, cy, 0.0))
        co.rotation_euler = Euler((0.0, 0.0, math.radians(rng.uniform(0, 360))), "XYZ")
        co.parent = root
        co.data.materials.append(cloth_mat)

    return root


# =============================================================================
# 7. COMPLEXO PANORÂMICO DO PALÁCIO REAL ÀÀFIN Ọ̀YỌ́ NO VALE (CENAS 19 E 20!)
# =============================================================================
def build_oyo_palace_valley_complex(scene, center=(0.0, 0.0, 0.0), scale=1.0, charred=False, seed=1920):
    """
    Complexo arquitetônico completo do Palácio Real Ààfin Ọ̀yọ́:
    - Muralha externa perimetral com muros pintados em branco *efun* e marrom
    - Pátios internos retangulares com telhados inclinados de palha/sapê (deslocamento 3D real!)
    - Grande Pavilhão Central do Aláàfin (alvo do raio na Cena 20!)
    """
    rng = random.Random(seed)
    root = bpy.data.objects.new("OyoPalaceValleyComplex", None)
    scene.collection.objects.link(root)
    root.location = Vector(center)
    root.scale = Vector((scale, scale, scale))

    mural_mat = make_oyo_palace_mural_wall_material(
        "ValleyPalaceMural2K", uv_scale=(1.0, 1.0, 1.0), darken=0.42 if charred else 0.86
    )
    mud_mat = (
        make_ph_pbr_material(
            "red_plaster_weathered", name="ValleyPalaceMud2K",
            uv_scale=(5.5, 5.5, 1.0),
            tint_rgb=(0.14, 0.10, 0.08) if charred else (0.50, 0.26, 0.14),
            tint_fac=0.72 if charred else 0.56, rough_add=0.26, normal_strength=2.1, disp_scale=0.0,
        )
        if polyhaven_ready() else bpy.data.materials.new("MFB")
    )
    thatch_mat = (
        make_ph_pbr_material(
            "bark_brown_02", name="ValleyPalaceThatch2K",
            uv_scale=(8.0, 8.0, 1.0),
            tint_rgb=(0.06, 0.048, 0.042) if charred else (0.14, 0.085, 0.042),
            tint_fac=0.88 if charred else 0.88, rough_add=0.35, normal_strength=2.6, disp_scale=0.0,
        )
        if polyhaven_ready() else bpy.data.materials.new("ThFB")
    )
    bsdf_th = find_node(thatch_mat.node_tree.nodes, "BSDF_PRINCIPLED") if hasattr(thatch_mat, "use_nodes") else None
    if bsdf_th:
        set_input(bsdf_th, "Specular IOR Level", 0.05)

    # Muralha retangular do recinto palaciano (56 m × 44 m)
    wall_defs = [
        ("PalWall_FrontL", (-17.5, -22.0, 0.0), 21.0, 4.8, 0.0),
        ("PalWall_FrontR", ( 17.5, -22.0, 0.0), 21.0, 4.8, 0.0),
        ("PalWall_Back",   (  0.0,  22.0, 0.0), 56.0, 5.2, 0.0),
        ("PalWall_Left",   (-28.0,   0.0, 0.0), 44.0, 5.0, 90.0),
        ("PalWall_Right",  ( 28.0,   0.0, 0.0), 44.0, 5.0, 90.0),
    ]
    for wn, loc, ln, h, rz in wall_defs:
        w = build_painted_palace_wall_segment(scene, wn, loc, length=ln, height=h, thickness=1.05, rot_z_deg=rz, mat=mural_mat, seed=seed + len(wn))
        w.parent = root

    # Torres orgânicas cônicas de barro/taipa flanqueando o portão real (afiladas + relevo orgânico + topo de sapê — ZERO cubo liso!)
    for sx in (-6.5, 6.5):
        bm_tw = bmesh.new()
        bmesh.ops.create_cube(bm_tw, size=1.0)
        bmesh.ops.subdivide_edges(bm_tw, edges=bm_tw.edges, cuts=5, use_grid_fill=True)
        for v in bm_tw.verts:
            z_u = v.co.z + 0.5  # 0..1
            taper = 1.0 - 0.24 * z_u
            vx = v.co.x * 3.8 * taper + rng.uniform(-0.07, 0.07)
            vy = v.co.y * 3.8 * taper + rng.uniform(-0.07, 0.07)
            vz = z_u * 6.8 + (0.14 * math.sin(v.co.x * 6.0) if z_u > 0.9 else 0.0)
            v.co = Vector((vx, vy, vz))
        bmesh.ops.recalc_face_normals(bm_tw, faces=bm_tw.faces)
        m_tw = bpy.data.meshes.new(f"GateTowerMudMesh_{sx:+.1f}")
        bm_tw.to_mesh(m_tw)
        bm_tw.free()
        _apply_cubic_uv(m_tw, tile_m=1.4)
        _set_smooth(m_tw)
        tw = bpy.data.objects.new(f"GateTowerMud_{sx:+.1f}", m_tw)
        scene.collection.objects.link(tw)
        tw.location = Vector((sx, -22.0, 0.0))
        tw.parent = root
        tw.data.materials.append(mud_mat)

    def _add_compound_hall(hname, loc, wx, wy, wh, roof_h):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(loc[0], loc[1], loc[2] + wh * 0.5))
        b = bpy.context.active_object
        b.name = f"{hname}_Walls"
        b.scale = (wx, wy, wh)
        bpy.ops.object.transform_apply(scale=True)
        _apply_cubic_uv(b.data, tile_m=1.2)
        b.parent = root
        b.data.materials.append(mud_mat)

        # Telhado alto piramidal de sapê com relevo geométrico real (nunca pirâmide lisa!)
        bm = bmesh.new()
        ox, oy = wx * 0.62, wy * 0.62
        v0 = bm.verts.new((-ox, -oy, 0.0))
        v1 = bm.verts.new(( ox, -oy, 0.0))
        v2 = bm.verts.new(( ox,  oy, 0.0))
        v3 = bm.verts.new((-ox,  oy, 0.0))
        vt0 = bm.verts.new((-wx * 0.24, 0.0, roof_h))
        vt1 = bm.verts.new(( wx * 0.24, 0.0, roof_h))
        bm.faces.new((v0, v1, vt1, vt0))
        bm.faces.new((v2, v3, vt0, vt1))
        bm.faces.new((v1, v2, vt1))
        bm.faces.new((v3, v0, vt0))
        bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=4, use_grid_fill=True)
        for v in bm.verts:
            v.co.z += rng.uniform(-0.08, 0.08)
            v.co.x += rng.uniform(-0.06, 0.06)
            v.co.y += rng.uniform(-0.06, 0.06)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mr = bpy.data.meshes.new(f"{hname}_RoofMesh")
        bm.to_mesh(mr)
        bm.free()
        _apply_cubic_uv(mr, tile_m=1.1)
        _set_smooth(mr)
        ro = bpy.data.objects.new(f"{hname}_Roof", mr)
        scene.collection.objects.link(ro)
        ro.location = Vector((loc[0], loc[1], loc[2] + wh - 0.15))
        ro.parent = root
        ro.data.materials.append(thatch_mat)

    # Grande Pavilhão Real Central (Ààfin) + 6 alas de pátio ao redor
    _add_compound_hall("PalaceGrandHall", (0.0, 2.0, 0.0), 15.0, 10.5, 4.6, 5.4)
    _add_compound_hall("PalaceWingWest",  (-16.5, 2.5, 0.0), 9.5, 16.0, 3.6, 3.6)
    _add_compound_hall("PalaceWingEast",  ( 16.5, 2.5, 0.0), 9.5, 16.0, 3.6, 3.6)
    _add_compound_hall("PalaceWingNorth", (  0.0, 15.0, 0.0), 22.0, 7.2, 3.8, 3.8)
    _add_compound_hall("PalaceSouthL",    (-14.5, -13.5, 0.0), 10.0, 6.2, 3.3, 3.0)
    _add_compound_hall("PalaceSouthR",    ( 14.5, -13.5, 0.0), 10.0, 6.2, 3.3, 3.0)

    # Casas/compostos secundários da cidade de Ọ̀yọ́ espalhados ao redor do palácio no vale
    outer_spots = [
        (-42.0, -18.0), (-45.0, 12.0), (-38.0, 34.0), (42.0, -15.0),
        (46.0, 14.0), (36.0, 36.0), (-14.0, 38.0), (16.0, 40.0),
        (-36.0, -34.0), (34.0, -36.0),
    ]
    for hi, (hx, hy) in enumerate(outer_spots):
        _add_compound_hall(
            f"OyoOuterCompound_{hi}", (hx, hy, 0.0),
            rng.uniform(7.0, 11.5), rng.uniform(5.5, 8.0),
            rng.uniform(2.6, 3.4), rng.uniform(2.4, 3.2),
        )

    # ARQUEOLOGIA REAL (Soper & Darling, 1980): Anel concêntrico externo de muralha *Odi* de terra batida!
    odi_segs = [
        ("OdiRing_SouthL", (-36.0, -48.0, 0.0), 46.0, 4.2,  8.0),
        ("OdiRing_SouthR", ( 36.0, -48.0, 0.0), 46.0, 4.2, -8.0),
        ("OdiRing_West",   (-62.0,   0.0, 0.0), 86.0, 4.4, 90.0),
        ("OdiRing_East",   ( 62.0,   0.0, 0.0), 86.0, 4.4, 90.0),
        ("OdiRing_North",  (  0.0,  52.0, 0.0), 116.0, 4.4, 0.0),
    ]
    for oname, oloc, olen, oh, orz in odi_segs:
        ow = build_painted_palace_wall_segment(scene, oname, oloc, length=olen, height=oh, thickness=1.8, rot_z_deg=orz, mat=mud_mat, seed=seed + len(oname))
        ow.parent = root

    # ARQUEOLOGIA REAL (Agbaje-Williams, 1983): Reservatório artificial de água dentro da muralha do palácio!
    water_mat = bpy.data.materials.new("OyoPalaceReservoirWater")
    if hasattr(water_mat, "use_nodes"):
        water_mat.use_nodes = True
    bsdf_w = find_node(water_mat.node_tree.nodes, "BSDF_PRINCIPLED")
    if bsdf_w:
        bsdf_w.inputs["Base Color"].default_value = (0.04, 0.07, 0.09, 1.0)
        set_input(bsdf_w, "Roughness", 0.08)
        set_input(bsdf_w, "Specular IOR Level", 0.85)
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=6.8, depth=0.35, location=(-36.0, -2.0, 0.12))
    res_rim = bpy.context.active_object
    res_rim.scale = (1.15, 0.85, 1.0)
    res_rim.parent = root
    res_rim.data.materials.append(mud_mat)
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=5.6, depth=0.08, location=(-36.0, -2.0, 0.24))
    res_w = bpy.context.active_object
    res_w.scale = (1.15, 0.85, 1.0)
    res_w.parent = root
    res_w.data.materials.append(water_mat)

    return root

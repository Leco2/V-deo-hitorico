"""
Ativos 3D reais em escala métrica (Blender Z-up) para o documentário de Ọ̀yọ́-Ilé e Aláàfin Ṣàngó:
- Muralha laterítica Odì em ruínas (com brechas de erosão, raízes gigantes e capim da savana)
- Pórtico do Palácio Real Ààfin (muro laterítico, pilares esculpidos Opón, telhado de palha e impluvium)
- Terreno da savana de Old Oyo + colina de granito (Òkè Ajaka)
- Relíquia sagrada Oṣé Ṣàngó (machado duplo esculpido em Iroko com cintas de ferro)
- Volume histórico aberto (The History of the Yorubas — Samuel Johnson)
"""
import math
import bmesh
import bpy
from mathutils import Euler, Vector

from materials_oyo import (
    make_antique_book_materials,
    make_carved_iroko_wood_material,
    make_forged_iron_material,
    make_gnarled_root_bark_material,
    make_granite_hill_material,
    make_laterite_mud_material,
    make_savannah_earth_material,
    make_thatch_or_grass_material,
)


def _smooth(obj, subdiv=0, adaptive=False):
    for p in obj.data.polygons:
        p.use_smooth = True
    if subdiv > 0 or adaptive:
        mod = obj.modifiers.new("Subsurf", "SUBSURF")
        mod.levels = max(1, subdiv)
        mod.render_levels = max(2, subdiv)
        if adaptive and hasattr(mod, "use_adaptive_subdivision"):
            mod.use_adaptive_subdivision = True


def _link(name, mesh, parent=None, mat=None, loc=(0, 0, 0), rot=(0, 0, 0)):
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    if mat is not None:
        obj.data.materials.append(mat)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(rot, "XYZ")
    return obj


def _create_box_mesh(name, sx, sy, sz, segs=(8, 4, 8)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=max(segs) // 2, use_grid_fill=True)
    for v in bm.verts:
        v.co = Vector((v.co.x * sx, v.co.y * sy, (v.co.z + 0.5) * sz))
    m = bpy.data.meshes.new(name)
    bm.to_mesh(m)
    bm.free()
    return m


def build_carved_opon_pillar(name="OponPillar", height=3.2, parent=None, mat=None, loc=(0, 0, 0)):
    """Pilar de varanda Yorùbá (Opón) esculpido em madeira dura Iroko com relevos geométricos e capitel."""
    if mat is None:
        mat = make_carved_iroko_wood_material()
    z_segs = 48
    r_segs = 28
    verts = []
    faces = []

    for iz in range(z_segs + 1):
        t = iz / z_segs
        z = t * height
        # Perfil esculpido tradicional Yorùbá: base sólida -> figura/anéis esculpidos -> capitel em forquilha
        r = 0.175
        if t < 0.12:
            r = 0.21 - (t / 0.12) * 0.03
        elif 0.15 < t < 0.72:
            # 3 módulos esculpidos (cabeça/tronco estilizado + anéis rituais)
            r = 0.145 + 0.042 * math.sin((t - 0.15) / 0.57 * math.pi * 5.0) ** 2
        elif t > 0.86:
            # Capitel alargado para sustentar a viga do telhado
            r = 0.17 + ((t - 0.86) / 0.14) * 0.11

        for ir in range(r_segs):
            a = (ir / r_segs) * math.pi * 2.0
            # Relevo entalhado ao redor do fuste
            carve = 0.012 * math.sin(a * 6.0 + z * 5.0) if 0.16 < t < 0.82 else 0.0
            # Fissura vertical sutil de secagem na madeira
            crack = -0.014 if abs(a - 1.1) < 0.09 and 0.2 < t < 0.7 else 0.0
            rr = r + carve + crack
            verts.append((math.cos(a) * rr, math.sin(a) * rr, z))

    for iz in range(z_segs):
        for ir in range(r_segs):
            ir_n = (ir + 1) % r_segs
            a = iz * r_segs + ir
            b = (iz + 1) * r_segs + ir
            c = (iz + 1) * r_segs + ir_n
            d = iz * r_segs + ir_n
            faces.append((a, d, c, b))

    m = bpy.data.meshes.new(name)
    m.from_pydata(verts, [], faces)
    m.update()
    obj = _link(name, m, parent=parent, mat=mat, loc=loc)
    _smooth(obj, subdiv=1)
    return obj


def build_aafin_portico(location=(0, 0, 0)):
    """Seção de pátio e pórtico do Palácio Real Ààfin de Ọ̀yọ́-Ilé (altura total ~5,5 m)."""
    root = bpy.data.objects.new("AafinPalacePortico", None)
    bpy.context.scene.collection.objects.link(root)
    root.location = Vector(location)

    mud_mat = make_laterite_mud_material("AafinLateriteIntact", ruined=False)
    wood_mat = make_carved_iroko_wood_material("AafinOponWood", polished_patina=False)
    thatch_mat = make_thatch_or_grass_material("AafinThatchRoof", dry=True)

    # Plataforma/degrau elevado da varanda
    plinth = _link("VerandaPlinth", _create_box_mesh("PlinthM", 12.0, 4.4, 0.45, (6, 4, 2)), parent=root, mat=mud_mat, loc=(0, 0.4, 0))
    _smooth(plinth, subdiv=0)

    # Parede posterior grossa de barro vermelho laterítico (cantos firmes com Bevel, SEM Subsurf almofadado!)
    for sx, lx in ((4.6, -3.7), (4.6, 3.7)):
        w = _link(f"BackWall_{lx:.1f}", _create_box_mesh(f"BW_{lx:.1f}", sx, 0.95, 3.8, (10, 4, 10)), parent=root, mat=mud_mat, loc=(lx, 1.8, 0.42))
        bev = w.modifiers.new("EdgeBevel", "BEVEL")
        bev.width = 0.06
        bev.segments = 2
        _smooth(w, subdiv=0)
    lintel = _link("DoorLintel", _create_box_mesh("LintelM", 2.9, 0.95, 1.25, (6, 3, 4)), parent=root, mat=mud_mat, loc=(0, 1.8, 2.97))
    bev_l = lintel.modifiers.new("EdgeBevel", "BEVEL")
    bev_l.width = 0.05
    _smooth(lintel, subdiv=0)

    # 4 Pilares esculpidos Opón sustentando o beiral da varanda
    for idx, px in enumerate((-4.8, -1.6, 1.6, 4.8)):
        build_carved_opon_pillar(f"Opon_{idx}", height=3.15, parent=root, mat=wood_mat, loc=(px, -1.35, 0.42))

    # Viga horizontal de madeira Iroko
    beam = _link("VerandaBeam", _create_box_mesh("BeamM", 11.8, 0.28, 0.26, (6, 2, 2)), parent=root, mat=wood_mat, loc=(0, -1.35, 3.50))
    _smooth(beam, subdiv=0)

    # Telhado de palha em 4 camadas sobrepostas com franjas irregulares de palha pendente (zero almofada lisa!)
    bm = bmesh.new()
    for layer in range(4):
        y_base = -2.25 + layer * 1.15
        z_base = 3.55 + layer * 0.42
        nx = 76
        for ix in range(nx):
            fx = ix / nx
            x0 = -6.5 + fx * 13.0
            x1 = x0 + (13.0 / nx) * 1.25
            jagged = 0.18 + ((ix * 37 + layer * 19) % 10) * 0.045
            tilt = ((ix * 13 + layer * 7) % 5 - 2) * 0.03
            v0 = bm.verts.new((x0, y_base + 1.45, z_base + 0.56))
            v1 = bm.verts.new((x1, y_base + 1.45, z_base + 0.56))
            v2 = bm.verts.new((x1 + tilt, y_base - 0.15, z_base - jagged))
            v3 = bm.verts.new((x0 + tilt, y_base - 0.15, z_base - jagged * 0.82))
            bm.faces.new((v0, v1, v2, v3))
    rm = bpy.data.meshes.new("ThatchRoofLayered")
    bm.to_mesh(rm)
    bm.free()
    roof = _link("ThatchRoof", rm, parent=root, mat=thatch_mat)
    solid = roof.modifiers.new("ThatchThick", "SOLIDIFY")
    solid.thickness = 0.12
    _smooth(roof, subdiv=0)

    return root


def _build_gnarled_root_mesh(name, ctrl_pts, r_segs=14, subdiv_len=5, seed=0):
    """Constrói uma raiz orgânica retorcida e nodosa (com casca esculpida em geometria real, zero tubo liso!)."""
    # Interpolação Catmull-Rom suave ao longo dos pontos (x, y, z, rad)
    samples = []
    n = len(ctrl_pts)
    for i in range(n - 1):
        p0 = ctrl_pts[max(0, i - 1)]
        p1 = ctrl_pts[i]
        p2 = ctrl_pts[i + 1]
        p3 = ctrl_pts[min(n - 1, i + 2)]
        steps = subdiv_len if i < n - 2 else subdiv_len + 1
        for s in range(steps):
            t = s / subdiv_len
            t2 = t * t
            t3 = t2 * t
            coords = []
            for k in range(4):
                v = 0.5 * (
                    (2.0 * p1[k])
                    + (-p0[k] + p2[k]) * t
                    + (2.0 * p0[k] - 5.0 * p1[k] + 4.0 * p2[k] - p3[k]) * t2
                    + (-p0[k] + 3.0 * p1[k] - 3.0 * p2[k] + p3[k]) * t3
                )
                coords.append(v)
            # Torção orgânica sutil no trajeto da raiz
            wiggle = math.sin((i + t) * 4.5 + seed * 1.7) * 0.045 * coords[3]
            samples.append((Vector((coords[0] + wiggle, coords[1] - abs(wiggle) * 0.4, coords[2])), max(0.012, coords[3])))

    bm = bmesh.new()
    rings = []
    u_prev = None
    for si, (pt, rad) in enumerate(samples):
        if si == 0:
            tang = (samples[1][0] - pt).normalized()
        elif si == len(samples) - 1:
            tang = (pt - samples[-2][0]).normalized()
        else:
            tang = (samples[si + 1][0] - samples[si - 1][0]).normalized()
        # Transporte paralelo contínuo (ZERO torção/pinch de 90° em raízes verticais!)
        if u_prev is None:
            ref = Vector((0, 1, 0)) if abs(tang.y) < 0.85 else Vector((1, 0, 0))
            u_ax = tang.cross(ref).normalized()
        else:
            u_proj = u_prev - tang * u_prev.dot(tang)
            u_ax = u_proj.normalized() if u_proj.length > 1e-4 else u_prev
        u_prev = u_ax
        v_ax = tang.cross(u_ax).normalized()
        ring = []
        for ri in range(r_segs):
            a = (ri / r_segs) * math.pi * 2.0
            # Cristas longitudinais suaves de raiz de figueira (sem quinas artificiais)
            flute = (
                1.0
                + 0.14 * math.sin(a * 4.0 + si * 0.25 + seed)
                + 0.08 * math.cos(a * 6.0 - si * 0.35)
                + 0.06 * math.sin(si * 0.65 + seed * 2.1)
            )
            r_here = rad * flute
            pos = pt + (u_ax * math.cos(a) + v_ax * math.sin(a)) * r_here
            ring.append(bm.verts.new(pos))
        rings.append(ring)

    for si in range(len(rings) - 1):
        for ri in range(r_segs):
            rn = (ri + 1) % r_segs
            bm.faces.new((rings[si][ri], rings[si][rn], rings[si + 1][rn], rings[si + 1][ri]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])

    m = bpy.data.meshes.new(name)
    bm.to_mesh(m)
    bm.free()
    # UV métrico cilíndrico contínuo para casca fotogramétrica 2K (NormalMap + Displacement!)
    uv_layer = m.uv_layers.new(name="UVMap")
    for poly in m.polygons:
        for li in poly.loop_indices:
            co = m.vertices[m.loops[li].vertex_index].co
            uv_layer.data[li].uv = (math.atan2(co.y, co.x) / math.pi, (co.z + co.x * 0.4) * 0.85)
    for p in m.polygons:
        p.use_smooth = True
    return m


def build_ruined_odi_wall(
    location=(0, 0, 0),
    with_roots=True,
    seed=0,
    mud_mat=None,
    root_mat=None,
    grass_mat=None,
    include_procedural_grass=True,
):
    """Muralha defensiva laterítica Odì de Ọ̀yọ́-Ilé em ruínas, com UV métrico real para PBR 2K."""
    root = bpy.data.objects.new(f"OdiRuinedWall_{seed}", None)
    bpy.context.scene.collection.objects.link(root)
    root.location = Vector(location)

    mud_ruin = mud_mat or make_laterite_mud_material(f"OdiLateriteRuined_{seed}", ruined=True)
    root_bark = root_mat or make_gnarled_root_bark_material(f"GiantRootsBark_{seed}")
    grass_m = grass_mat or make_thatch_or_grass_material(f"SavannahTallGrass_{seed}", dry=True)

    # Muralha trapezoidal de PEDRA + BARRO erodida (alta resolução 112x44 com degraus quebrados — ZERO onda lisa!)
    nx, nz = 112, 44
    verts = []
    faces = []
    b1_pos = 0.68 if seed == 0 else (0.25 + ((seed * 37) % 55) * 0.01)
    b2_pos = 0.22 if seed == 0 else (0.18 + ((seed * 53) % 62) * 0.01)
    for iz in range(nz + 1):
        fz = iz / nz
        for ix in range(nx + 1):
            fx = ix / nx
            x = (fx - 0.5) * 14.0
            breach = (
                1.0
                - (0.52 if seed == 0 else 0.42 + (seed % 3) * 0.14) * math.exp(-((fx - b1_pos) / 0.13) ** 2)
                - 0.28 * math.exp(-((fx - b2_pos) / 0.11) ** 2)
            )
            # Degraus quebrados irregulares de blocos de pedra/laterita desabados (substitui onda lisa!)
            step_x = math.floor(x * 1.45 + seed)
            block_step = (((int(step_x) * 37 + seed * 13) % 11) - 5) * 0.055
            crag_top = math.sin(x * 2.9 + seed) * 0.18 + math.cos(x * 6.3 - seed * 2) * 0.11 + block_step
            max_h = max(1.15, (4.45 * breach) + crag_top)
            z = fz * max_h
            # Fiadas de pedra/barro + reentrâncias verticais de erosão + blocos salientes em 3D!
            course_bump = math.sin(z * 7.2 + x * 0.45) * 0.055
            stone_chunk = math.sin(x * 3.8 + math.floor(z * 2.6) * 2.1 + seed) * 0.075
            rain_gully = math.sin(x * 5.2 + seed * 3.1) * 0.065 * fz
            # Base mais larga formando talude natural no contato com o chão
            base_flare = 0.45 * math.exp(-((z / 0.75) ** 2))
            half_thick = (1.30 * (1.0 - fz * 0.48)) + base_flare + course_bump + stone_chunk + rain_gully
            verts.append((x, -half_thick, z))
            verts.append((x, half_thick, z))

    def idx_f(iz, ix): return (iz * (nx + 1) + ix) * 2
    def idx_b(iz, ix): return (iz * (nx + 1) + ix) * 2 + 1

    for iz in range(nz):
        for ix in range(nx):
            faces.append((idx_f(iz, ix), idx_f(iz, ix + 1), idx_f(iz + 1, ix + 1), idx_f(iz + 1, ix)))
            faces.append((idx_b(iz, ix), idx_b(iz + 1, ix), idx_b(iz + 1, ix + 1), idx_b(iz, ix + 1)))
    for ix in range(nx):
        faces.append((idx_f(nz, ix), idx_f(nz, ix + 1), idx_b(nz, ix + 1), idx_b(nz, ix)))

    wm = bpy.data.meshes.new(f"OdiWallMesh_{seed}")
    wm.from_pydata(verts, [], faces)
    # UV métrico limpo (1 tile = 3,2 m) para mapas PBR 2K (Diffuse + NormalGL + Roughness + Displacement)!
    uv_w = wm.uv_layers.new(name="UVMap")
    for poly in wm.polygons:
        for li in poly.loop_indices:
            co = wm.vertices[wm.loops[li].vertex_index].co
            uv_w.data[li].uv = ((co.x + 7.0) / 3.2, (co.z + abs(co.y) * 0.35) / 3.2)
    wm.update()
    wall = _link(f"OdiWallBody_{seed}", wm, parent=root, mat=mud_ruin)
    # Subdivisão física fixa (render_levels=2 -> ~79 mil polígonos na muralha para Displacement real sem estourar RAM!)
    _smooth(wall, subdiv=2 if seed == 0 else 1, adaptive=False)

    # Raízes gigantes retorcidas + gavinhas secundárias (SOMENTE na muralha principal ou onde solicitado!)
    if with_roots:
        # Tronco antigo partido abraçando o topo da muralha + 11 raízes principais e secundárias sinuosas!
        root_paths = [
            # Base do tronco fundida diretamente na árvore africana real plantada no topo (z ~ 4.4 m — ZERO toco cortado!)
            [(0.18, 0.08, 4.75, 0.28), (0.22, -0.02, 4.40, 0.38), (0.18, -0.14, 4.05, 0.42), (0.12, -0.45, 3.65, 0.34)],
            # Raiz mestra esquerda descendo em S sobre o barro rachado
            [(0.15, -0.25, 4.25, 0.34), (-0.45, -0.82, 3.45, 0.24), (-1.05, -1.18, 2.55, 0.19), (-1.85, -1.42, 1.55, 0.14), (-2.65, -1.78, 0.65, 0.09), (-3.85, -2.55, 0.02, 0.03)],
            # Raiz mestra direita serpenteando até os escombros
            [(0.22, -0.22, 4.22, 0.32), (0.95, -0.85, 3.35, 0.23), (1.45, -1.18, 2.30, 0.18), (2.25, -1.48, 1.30, 0.13), (2.95, -1.85, 0.50, 0.08), (3.85, -2.75, 0.02, 0.025)],
            # Raiz central frontal (foco do Plano 2 close-up!)
            [(0.12, -0.45, 3.85, 0.26), (-0.18, -0.98, 3.05, 0.19), (0.22, -1.24, 2.15, 0.15), (-0.12, -1.48, 1.25, 0.11), (0.35, -1.76, 0.45, 0.07), (0.85, -2.65, 0.02, 0.02)],
            # Ramificações médias agarrando as rachaduras da parede (detalhe rico no Plano 2!)
            [(-0.45, -0.82, 3.45, 0.15), (-1.35, -0.96, 2.90, 0.11), (-2.55, -1.15, 2.05, 0.08), (-3.75, -1.48, 0.90, 0.055), (-4.95, -2.15, 0.02, 0.018)],
            [(0.95, -0.85, 3.35, 0.14), (1.85, -0.92, 2.75, 0.10), (2.95, -1.15, 1.75, 0.075), (3.95, -1.55, 0.65, 0.045), (4.85, -2.25, 0.02, 0.016)],
            [(-1.05, -1.18, 2.55, 0.12), (-0.75, -1.32, 1.85, 0.085), (-1.15, -1.56, 1.05, 0.058), (-0.85, -1.92, 0.35, 0.036), (-1.15, -2.75, 0.02, 0.014)],
            [(1.45, -1.18, 2.30, 0.11), (0.98, -1.38, 1.62, 0.078), (1.28, -1.62, 0.85, 0.050), (1.75, -2.05, 0.28, 0.032), (2.15, -2.80, 0.02, 0.014)],
            # Gavinhas finas superficiais cruzando o close-up (Plano 2!)
            [(-0.18, -0.98, 3.05, 0.065), (0.48, -1.16, 2.55, 0.048), (0.82, -1.35, 1.85, 0.034), (0.55, -1.62, 0.95, 0.022), (0.20, -2.10, 0.08, 0.012)],
            [(0.22, -1.24, 2.15, 0.058), (-0.42, -1.38, 1.65, 0.042), (-0.58, -1.64, 0.92, 0.028), (-0.25, -2.05, 0.18, 0.014)],
            [(-1.85, -1.42, 1.55, 0.068), (-2.25, -1.58, 0.95, 0.044), (-1.95, -1.98, 0.25, 0.024), (-2.35, -2.85, 0.02, 0.012)],
        ]
        for r_idx, pts in enumerate(root_paths):
            rm = _build_gnarled_root_mesh(f"GiantRoot_{seed}_{r_idx}", pts, r_segs=16, subdiv_len=6, seed=seed * 17 + r_idx)
            robj = _link(f"GiantRoot_{seed}_{r_idx}", rm, parent=root, mat=root_bark)
            _smooth(robj, subdiv=1, adaptive=False)

    # Blocos caídos / escombros de laterita na base da ruína (com UV para PBR 2K!)
    for rb in range(18):
        bm_rb = bmesh.new()
        bmesh.ops.create_icosphere(bm_rb, subdivisions=2, radius=0.22 + ((rb + seed) % 4) * 0.13)
        for v in bm_rb.verts:
            jit = 1.0 + 0.22 * math.sin(v.co.x * 7.0 + rb + seed) * math.cos(v.co.y * 6.0)
            v.co = Vector((v.co.x * 1.35 * jit, v.co.y * 1.10 * jit, v.co.z * 0.62 * jit))
        rm_b = bpy.data.meshes.new(f"Rubble_{seed}_{rb}")
        bm_rb.to_mesh(rm_b)
        bm_rb.free()
        uv_r = rm_b.uv_layers.new(name="UVMap")
        for poly in rm_b.polygons:
            for li in poly.loop_indices:
                co = rm_b.vertices[rm_b.loops[li].vertex_index].co
                uv_r.data[li].uv = (co.x * 1.6, co.y * 1.6 + co.z * 1.2)
        for p in rm_b.polygons:
            p.use_smooth = True
        rx = -5.8 + rb * 0.68 + math.sin(rb * 3.1 + seed) * 0.35
        ry = -1.48 - ((rb + seed) % 4) * 0.38
        _link(f"Rubble_{seed}_{rb}", rm_b, parent=root, mat=mud_ruin, loc=(rx, ry, 0.10), rot=(0.25 * rb, 0.15 * rb, rb + seed))

    # Touceiras procedurais opcionais (desligadas quando usamos capim fotogramétrico real do Poly Haven!)
    if include_procedural_grass:
        bm_g = bmesh.new()
        for tuft in range(72):
            tx = -6.6 + (tuft / 71.0) * 13.2 + math.sin(tuft * 4.3 + seed) * 0.42
            ty = -1.45 - ((tuft * 29 + seed * 11) % 22) * 0.11
            for blade in range(14):
                ang = (blade / 14.0) * math.pi * 2.0 + tuft * 0.4 + seed
                h = 0.58 + ((tuft * 7 + blade * 11 + seed * 3) % 10) * 0.10
                lean = 0.26 + (blade % 4) * 0.12
                bx = tx + math.cos(ang) * 0.15
                by = ty + math.sin(ang) * 0.15
                dx = math.cos(ang) * lean
                dy = math.sin(ang) * lean
                px = -math.sin(ang) * 0.020
                py = math.cos(ang) * 0.020
                v0 = bm_g.verts.new((bx - px, by - py, -0.04))
                v1 = bm_g.verts.new((bx + px, by + py, -0.04))
                v2 = bm_g.verts.new((bx + dx * 0.52 + px * 0.45, by + dy * 0.52 + py * 0.45, h * 0.60))
                v3 = bm_g.verts.new((bx + dx * 0.52 - px * 0.45, by + dy * 0.52 - py * 0.45, h * 0.60))
                v4 = bm_g.verts.new((bx + dx, by + dy, h))
                bm_g.faces.new((v0, v1, v2, v3))
                bm_g.faces.new((v3, v2, v4))
        gm = bpy.data.meshes.new(f"SavannahGrassTufts_{seed}")
        bm_g.to_mesh(gm)
        bm_g.free()
        _link(f"SavannahGrassTufts_{seed}", gm, parent=root, mat=grass_m)

    return root


def build_ose_sango(location=(0, 0, 0), scale=1.0):
    """
    Oṣé Ṣàngó — machado duplo cerimonial tradicional Yorùbá (~0,62 m de altura):
    - Duas PEDRAS TALHADAS (Ẹdun Àrá — pedras de raio em basalto/granito lascado com PBR 2K `rock_boulder_cracked`!)
    - Amarração cruzada em couro curtido 2K (`leather_red_02`) + anéis de ferro forjado arranhado (`metal_plate_02`)
    - Cabo de madeira dura Iroko (`rough_wood` 2K) com ENTALHES REAIS EM YORÙBÁ (`ṢÀNGÓ • KÁBÍYÈSÍ • Ọ̀YỌ́ • ẸDUN ÀRÁ`),
      raios em zigue-zague e marcas sagradas de Odù gravados em baixo-relevo na madeira!
    """
    from pathlib import Path
    from cycles_utils import find_node, set_input
    from polyhaven_oyo import (
        PH_ROOT,
        _load_image,
        make_ph_pbr_material,
        make_scratched_metal_ph_material,
        make_worn_leather_ph_material,
        polyhaven_ready,
    )

    root = bpy.data.objects.new("OseSangoRelic", None)
    bpy.context.scene.collection.objects.link(root)
    root.location = Vector(location)
    root.scale = (scale, scale, scale)

    # 1. Material do cabo: madeira Iroko 2K real (`rough_wood`) + mapa de entalhe Yorùbá em baixo-relevo!
    carving_png = Path(__file__).resolve().parent.parent / "assets_3d" / "textures_custom" / "ose_sango_yoruba_carving.png"
    if polyhaven_ready():
        wood_mat = make_ph_pbr_material(
            "rough_wood", name="OseSangoYorubaWood2K", uv_scale=(1.4, 2.2, 1.4),
            tint_rgb=(0.56, 0.36, 0.21), tint_fac=0.56, normal_strength=1.45, disp_scale=0.012,
            use_uv=True, anti_tile=False
        )
        # Pedra talhada (Ẹdun Àrá — basalto/granito escuro lascado com arestas claras!)
        stone_mat = make_ph_pbr_material(
            "rock_boulder_cracked", name="OseEdunAraCarvedStone2K", uv_scale=(2.2, 2.2, 2.2),
            tint_rgb=(0.48, 0.44, 0.40), tint_fac=0.55, normal_strength=1.80, disp_scale=0.016,
            rough_add=-0.06, use_uv=True, anti_tile=False
        )
        # Destaca lascas claras nas quinas da pedra talhada via Pointiness (reage na contraluz!)
        snt = stone_mat.node_tree
        sbsdf = find_node(snt.nodes, "BSDF_PRINCIPLED")
        sgeom = snt.nodes.new("ShaderNodeNewGeometry")
        spt = snt.nodes.new("ShaderNodeMapRange")
        spt.clamp = True
        spt.inputs["From Min"].default_value = 0.50
        spt.inputs["From Max"].default_value = 0.62
        spt.inputs["To Min"].default_value = 0.0
        spt.inputs["To Max"].default_value = 0.38
        snt.links.new(sgeom.outputs["Pointiness"], spt.inputs["Value"])
        sbc = sbsdf.inputs["Base Color"]
        if sbc.is_linked:
            old_sock = sbc.links[0].from_socket
            snt.links.remove(sbc.links[0])
            smx = snt.nodes.new("ShaderNodeMix")
            smx.data_type = "RGBA"
            snt.links.new(spt.outputs["Result"], smx.inputs["Factor"])
            snt.links.new(old_sock, smx.inputs[6])
            smx.inputs[7].default_value = (0.34, 0.30, 0.26, 1.0)
            snt.links.new(smx.outputs[2], sbc)

        iron_mat = make_scratched_metal_ph_material("OseSangoIronBand2K", brass=False)
        leather_mat = make_worn_leather_ph_material("OseSangoLashingLeather2K", dark=True)
    else:
        wood_mat = make_carved_iroko_wood_material("OseSangoIroko", polished_patina=True)
        stone_mat = make_granite_hill_material("OseEdunAraStoneFallback")
        iron_mat = make_forged_iron_material("OseSangoIronBand")
        leather_mat = wood_mat

    # Injeta o mapa 2K de inscrições Yorùbá e raios (escurecendo e esculpindo o sulco no cabo!)
    if carving_png.exists():
        wnt = wood_mat.node_tree
        wbsdf = find_node(wnt.nodes, "BSDF_PRINCIPLED")
        wtc = wnt.nodes.new("ShaderNodeTexCoord")
        t_carv = wnt.nodes.new("ShaderNodeTexImage")
        t_carv.image = _load_image(carving_png, "Non-Color")
        wnt.links.new(wtc.outputs["UV"], t_carv.inputs["Vector"])

        # Escurece os sulcos entalhados/pirogravados (0 = preto queimado no entalhe, 1 = madeira intacta)
        wbc = wbsdf.inputs["Base Color"]
        if wbc.is_linked:
            src_col = wbc.links[0].from_socket
            wnt.links.remove(wbc.links[0])
            cramp = wnt.nodes.new("ShaderNodeValToRGB")
            cramp.color_ramp.elements[0].position = 0.20
            cramp.color_ramp.elements[0].color = (0.06, 0.03, 0.015, 1.0)  # sulco pirogravado profundo
            cramp.color_ramp.elements[1].position = 0.80
            cramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
            wnt.links.new(t_carv.outputs["Color"], cramp.inputs["Fac"])
            wmx = wnt.nodes.new("ShaderNodeMix")
            wmx.data_type = "RGBA"
            wmx.blend_type = "MULTIPLY"
            wmx.inputs["Factor"].default_value = 0.92
            wnt.links.new(src_col, wmx.inputs[6])
            wnt.links.new(cramp.outputs["Color"], wmx.inputs[7])
            wnt.links.new(wmx.outputs[2], wbc)

        # Bump profundo do entalhe Yorùbá somado ao Normal Map da madeira!
        b_carv = wnt.nodes.new("ShaderNodeBump")
        b_carv.inputs["Strength"].default_value = 0.95
        b_carv.inputs["Distance"].default_value = 0.008
        wnt.links.new(t_carv.outputs["Color"], b_carv.inputs["Height"])
        wnrm = wbsdf.inputs["Normal"]
        if wnrm.is_linked:
            prev_n = wnrm.links[0].from_socket
            wnt.links.remove(wnrm.links[0])
            wnt.links.new(prev_n, b_carv.inputs["Normal"])
        wnt.links.new(b_carv.outputs["Normal"], wnrm)

    # 2. Cabo esculpido de madeira dura Iroko (0,58 m) com UV cilíndrico limpo para as inscrições Yorùbá!
    z_segs, r_segs = 52, 32
    verts, faces = [], []
    for iz in range(z_segs + 1):
        t = iz / z_segs
        z = t * 0.58
        r = 0.023 + 0.007 * math.sin(t * math.pi)
        if 0.66 < t < 0.88:
            # Encaixe robusto onde as duas pedras talhadas são cravadas e amarradas
            r = 0.036 + 0.012 * math.sin(((t - 0.66) / 0.22) * math.pi)
        elif 0.06 < t < 0.14 or 0.58 < t < 0.64:
            # Anéis esculpidos rituais no punho
            r += 0.005 * math.sin(t * 95.0) ** 2
        for ir in range(r_segs):
            a = (ir / r_segs) * math.pi * 2.0
            verts.append((math.cos(a) * r, math.sin(a) * r, z))
    for iz in range(z_segs):
        for ir in range(r_segs):
            ir_n = (ir + 1) % r_segs
            a = iz * r_segs + ir
            b = (iz + 1) * r_segs + ir
            c = (iz + 1) * r_segs + ir_n
            d = iz * r_segs + ir_n
            faces.append((a, d, c, b))
    hm = bpy.data.meshes.new("OseHandle")
    hm.from_pydata(verts, [], faces)
    # UV cilíndrico contínuo (Y=1 no topo perto das pedras, Y=0 na base -> texto Yorùbá em pé e legível!)
    uv_h = hm.uv_layers.new(name="UVMap")
    for poly in hm.polygons:
        for li in poly.loop_indices:
            vi = hm.loops[li].vertex_index
            iz = vi // r_segs
            ir = vi % r_segs
            u = ir / r_segs
            v = iz / z_segs
            uv_h.data[li].uv = (u, v)
    hm.update()
    hobj = _link("OseHandle", hm, parent=root, mat=wood_mat)
    _smooth(hobj, subdiv=1)

    # 3. DUAS PEDRAS TALHADAS (ẸDUN ÀRÁ — pedras de raio lascadas à mão, ZERO madeira lisa!)
    for side, sname in ((1, "R"), (-1, "L")):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=9, use_grid_fill=True)
        for v in bm.verts:
            u = (v.co.x + 0.5)   # 0 (encaixe no cabo) -> 1 (gume lascado externo)
            w = v.co.z           # -0.5..+0.5 (alarga em cunha talhada para fora!)
            d = v.co.y           # espessura grossa no centro afinando em gume de pedra lascada!
            # Lascas orgânicas de talhe em pedra (conchoidal flaking!)
            flake = (
                0.0045 * math.sin(u * 26.0 + w * 18.0 + side)
                + 0.0032 * math.cos(u * 42.0 - w * 29.0)
                + 0.0020 * math.sin(u * 70.0 + d * 40.0)
            )
            edge_chip = 0.008 * math.sin(w * 28.0 + side * 2.0) * (u ** 2)
            # Forma autêntica de pedra de raio (celta neolítica talhada alargando em arco!)
            x = side * (0.018 + u * 0.168 + edge_chip)
            arc_lift = 0.042 * (u ** 1.35)
            blade_half_h = 0.042 + 0.135 * (u ** 0.85)
            # Arredonda levemente os cantos da cunha de pedra
            corner_round = 1.0 - 0.16 * (abs(w) * 2.0) ** 3 * (u ** 2)
            z = 0.455 + arc_lift + w * blade_half_h * corner_round
            # Perfil biconvexo de pedra talhada (mais espessa na lombada central, afiando no gume!)
            thick = (0.036 * (1.0 - 0.78 * (u ** 1.45)) * (1.0 - 0.35 * (abs(w) * 2.0) ** 2)) + flake
            y = d * max(0.003, thick)
            v.co = Vector((x, y, z))

        lm = bpy.data.meshes.new(f"OseEdunAraStone_{sname}")
        bm.to_mesh(lm)
        bm.free()
        uv_s = lm.uv_layers.new(name="UVMap")
        for poly in lm.polygons:
            for li in poly.loop_indices:
                co = lm.vertices[lm.loops[li].vertex_index].co
                uv_s.data[li].uv = (co.x * 5.0 + 0.5, co.z * 5.0)
        lobj = _link(f"OseEdunAraStone_{sname}", lm, parent=root, mat=stone_mat)
        _smooth(lobj, subdiv=1)

    # 4. Amarração cruzada em X de tiras de couro curtido 2K prendendo as duas pedras talhadas no cabo!
    for idx, (ang_x, ang_y, z_off) in enumerate((
        (36, 38, 0.46), (-36, 38, 0.46), (36, -38, 0.46), (-36, -38, 0.46),
        (10, 0, 0.41), (-10, 0, 0.50),
    )):
        bpy.ops.mesh.primitive_torus_add(
            major_radius=0.048, minor_radius=0.0085, major_segments=28, minor_segments=10,
            location=(0, 0, z_off)
        )
        strap = bpy.context.active_object
        strap.name = f"OseLeatherStrap_{idx}"
        strap.parent = root
        strap.rotation_euler = Euler((math.radians(ang_x), math.radians(ang_y), 0.0), "XYZ")
        strap.scale = (1.15, 0.88, 1.0)
        strap.data.materials.append(leather_mat)

    # 5. 2 anéis de ferro forjado arranhado prendendo a base da cabeça do machado
    for z_ring in (0.365, 0.395):
        bpy.ops.mesh.primitive_torus_add(
            major_radius=0.032, minor_radius=0.0065, major_segments=24, minor_segments=10, location=(0, 0, z_ring)
        )
        ring = bpy.context.active_object
        ring.parent = root
        ring.data.materials.append(iron_mat)

    return root


def build_samuel_johnson_book(location=(0, 0, 0), scale=1.0):
    """Volume aberto envelhecido (The History of the Yorubas — Samuel Johnson, 1921)."""
    root = bpy.data.objects.new("SamuelJohnsonBook", None)
    bpy.context.scene.collection.objects.link(root)
    root.location = Vector(location)
    root.scale = (scale, scale, scale)

    leather_mat, paper_mat = make_antique_book_materials()

    # Capa de couro aberta
    cover = _link("BookCover", _create_box_mesh("CoverM", 0.46, 0.31, 0.014, (4, 4, 1)), parent=root, mat=leather_mat)
    _smooth(cover, subdiv=0)

    # Páginas curvas esquerda e direita
    for side, sname in ((-1, "L"), (1, "R")):
        bm = bmesh.new()
        bmesh.ops.create_grid(bm, x_segments=14, y_segments=10, size=1.0)
        for v in bm.verts:
            u = (v.co.x + 1.0) * 0.5  # 0 (lombada) -> 1 (borda)
            x = side * (0.005 + u * 0.205)
            y = v.co.y * 0.14
            arch = math.sin(u * math.pi) * 0.024 + (1.0 - u) * 0.006
            v.co = Vector((x, y, 0.018 + arch))
        pm = bpy.data.meshes.new(f"BookPage_{sname}")
        bm.to_mesh(pm)
        bm.free()
        pobj = _link(f"BookPage_{sname}", pm, parent=root, mat=paper_mat)
        solid = pobj.modifiers.new("PagesThick", "SOLIDIFY")
        solid.thickness = 0.022
        solid.offset = -1.0
        _smooth(pobj, subdiv=1)

    return root


def build_old_oyo_savannah_patch(location=(0, 0, 0)):
    """Diorama de paisagem de Old Oyo: solo laterítico vermelho + colina de granito (Òkè Ajaka) + capim."""
    root = bpy.data.objects.new("OldOyoSavannahLandscape", None)
    bpy.context.scene.collection.objects.link(root)
    root.location = Vector(location)

    earth_mat = make_savannah_earth_material()
    granite_mat = make_granite_hill_material()
    grass_mat = make_thatch_or_grass_material("SavannahDryGrass", dry=True)

    # Terreno ondulado de savana (60 m x 60 m)
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=72, y_segments=72, size=30.0)
    for v in bm.verts:
        x, y = v.co.x, v.co.y
        z = math.sin(x * 0.11) * 0.45 + math.cos(y * 0.09) * 0.42 + math.sin((x + y) * 0.25) * 0.16
        # Elevação natural em direção à colina ao fundo (+Y)
        z += max(0.0, (y - 6.0) * 0.18)
        v.co.z = z
    tm = bpy.data.meshes.new("SavannahTerrain")
    bm.to_mesh(tm)
    bm.free()
    terr = _link("SavannahTerrain", tm, parent=root, mat=earth_mat)
    _smooth(terr, subdiv=1)

    # Colina / afloramento monumental de granito (Òkè Ajaka) com matacões empilhados
    boulder_specs = [
        ((0.0, 17.5, 5.2), (11.5, 7.8, 7.2), 0.2),
        ((-7.5, 15.0, 3.1), (6.5, 5.2, 4.4), -0.4),
        ((7.8, 16.2, 3.4), (7.2, 5.4, 4.8), 0.5),
        ((1.5, 12.2, 1.8), (4.2, 3.2, 2.4), 0.9),
    ]
    for idx, (loc, sc, rz) in enumerate(boulder_specs):
        bm_r = bmesh.new()
        bmesh.ops.create_icosphere(bm_r, subdivisions=3, radius=1.0)
        for v in bm_r.verts:
            f = 1.0 + 0.16 * math.sin(v.co.x * 4.0 + idx) * math.cos(v.co.y * 3.5) + 0.08 * math.sin(v.co.z * 6.0)
            v.co = Vector((v.co.x * sc[0] * f, v.co.y * sc[1] * f, v.co.z * sc[2] * f))
        rm = bpy.data.meshes.new(f"OkeAjakaRock_{idx}")
        bm_r.to_mesh(rm)
        bm_r.free()
        robj = _link(f"OkeAjakaRock_{idx}", rm, parent=root, mat=granite_mat, loc=loc, rot=(0, 0, rz))
        _smooth(robj, subdiv=1)

    # Capim alto da savana em toda a frente
    bm_g = bmesh.new()
    for i in range(420):
        gx = ((i * 97) % 440) * 0.1 - 22.0
        gy = ((i * 61) % 240) * 0.1 - 14.0
        gz = math.sin(gx * 0.11) * 0.45 + math.cos(gy * 0.09) * 0.42
        h = 0.65 + ((i * 23) % 10) * 0.085
        ang = (i * 2.1) % (math.pi * 2)
        v0 = bm_g.verts.new((gx - 0.04, gy, gz - 0.05))
        v1 = bm_g.verts.new((gx + 0.04, gy, gz - 0.05))
        v2 = bm_g.verts.new((gx + math.cos(ang) * 0.25, gy + math.sin(ang) * 0.25, gz + h))
        bm_g.faces.new((v0, v1, v2))
    gm = bpy.data.meshes.new("SavannahGrassField")
    bm_g.to_mesh(gm)
    bm_g.free()
    _link("SavannahGrassField", gm, parent=root, mat=grass_mat)

    return root

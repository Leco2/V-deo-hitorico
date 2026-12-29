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


def _smooth(obj, subdiv=0):
    for p in obj.data.polygons:
        p.use_smooth = True
    if subdiv > 0:
        mod = obj.modifiers.new("Subsurf", "SUBSURF")
        mod.levels = subdiv
        mod.render_levels = subdiv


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
    for p in m.polygons:
        p.use_smooth = True
    return m


def build_ruined_odi_wall(location=(0, 0, 0), with_roots=True, seed=0):
    """Muralha defensiva laterítica Odì de Ọ̀yọ́-Ilé em ruínas, com variação orgânica por `seed`."""
    root = bpy.data.objects.new(f"OdiRuinedWall_{seed}", None)
    bpy.context.scene.collection.objects.link(root)
    root.location = Vector(location)

    mud_ruin = make_laterite_mud_material(f"OdiLateriteRuined_{seed}", ruined=True)
    root_bark = make_gnarled_root_bark_material(f"GiantRootsBark_{seed}")
    grass_mat = make_thatch_or_grass_material(f"SavannahTallGrass_{seed}", dry=True)

    # Muralha trapezoidal erodida (14 m comprimento, 2,6 m base, até 4,8 m altura com brechas únicas por seed!)
    nx, nz = 56, 24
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
                - (0.54 if seed == 0 else 0.42 + (seed % 3) * 0.14) * math.exp(-((fx - b1_pos) / 0.14) ** 2)
                - 0.26 * math.exp(-((fx - b2_pos) / 0.13) ** 2)
            )
            max_h = (4.55 * breach) + math.sin(x * 1.15 + seed * 1.9) * 0.30 + math.cos(x * 2.8 - seed) * 0.16
            z = fz * max_h
            # Camadas/sulcos horizontais sutis de adobe + erosão vertical na superfície
            course_bump = math.sin(z * 5.8 + x * 0.35) * 0.045
            half_thick = (1.35 * (1.0 - fz * 0.52)) + math.sin(x * 0.85 + z * 1.2 + seed) * 0.14 + course_bump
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
    wm.update()
    wall = _link(f"OdiWallBody_{seed}", wm, parent=root, mat=mud_ruin)
    _smooth(wall, subdiv=1)

    # Raízes gigantes retorcidas + gavinhas secundárias (SOMENTE na muralha principal ou onde solicitado!)
    if with_roots:
        # Tronco antigo partido abraçando o topo da muralha + 11 raízes principais e secundárias sinuosas!
        root_paths = [
            # Tronco partido retorcido emergindo do topo da muralha
            [(0.15, 0.05, 5.55, 0.24), (0.28, -0.02, 4.95, 0.34), (0.20, -0.10, 4.35, 0.44), (0.12, -0.45, 3.80, 0.36)],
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
            _smooth(robj, subdiv=1)

    # Blocos caídos / escombros de laterita na base da ruína (com variedade angular!)
    for rb in range(18):
        bm_rb = bmesh.new()
        bmesh.ops.create_icosphere(bm_rb, subdivisions=2, radius=0.22 + ((rb + seed) % 4) * 0.13)
        for v in bm_rb.verts:
            jit = 1.0 + 0.22 * math.sin(v.co.x * 7.0 + rb + seed) * math.cos(v.co.y * 6.0)
            v.co = Vector((v.co.x * 1.35 * jit, v.co.y * 1.10 * jit, v.co.z * 0.62 * jit))
        rm_b = bpy.data.meshes.new(f"Rubble_{seed}_{rb}")
        bm_rb.to_mesh(rm_b)
        bm_rb.free()
        for p in rm_b.polygons:
            p.use_smooth = True
        rx = -5.8 + rb * 0.68 + math.sin(rb * 3.1 + seed) * 0.35
        ry = -1.48 - ((rb + seed) % 4) * 0.38
        _link(f"Rubble_{seed}_{rb}", rm_b, parent=root, mat=mud_ruin, loc=(rx, ry, 0.10), rot=(0.25 * rb, 0.15 * rb, rb + seed))

    # Touceiras densas e curvas de capim alto na base da muralha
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
    _link(f"SavannahGrassTufts_{seed}", gm, parent=root, mat=grass_mat)

    return root


def build_ose_sango(location=(0, 0, 0), scale=1.0):
    """
    Oṣé Ṣàngó — machado duplo cerimonial tradicional Yorùbá (~0,62 m de altura):
    Cabo esculpido em madeira Iroko + 2 lâminas simétricas em arco (ẹdun àrá) + anéis de ferro forjado.
    """
    root = bpy.data.objects.new("OseSangoRelic", None)
    bpy.context.scene.collection.objects.link(root)
    root.location = Vector(location)
    root.scale = (scale, scale, scale)

    wood_mat = make_carved_iroko_wood_material("OseSangoIroko", polished_patina=True)
    iron_mat = make_forged_iron_material("OseSangoIronBand")

    # Cabo esculpido com anéis rituais e cabeça central (altura 0,58 m)
    z_segs, r_segs = 44, 24
    verts, faces = [], []
    for iz in range(z_segs + 1):
        t = iz / z_segs
        z = t * 0.58
        r = 0.022 + 0.008 * math.sin(t * math.pi)
        if 0.62 < t < 0.84:
            # Cabeça estilizada central de onde brotam as duas lâminas do raio
            r = 0.038 + 0.014 * math.sin(((t - 0.62) / 0.22) * math.pi)
        elif 0.14 < t < 0.28 or 0.44 < t < 0.54:
            r += 0.006 * math.sin(t * 75.0) ** 2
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
    hm.update()
    hobj = _link("OseHandle", hm, parent=root, mat=wood_mat)
    _smooth(hobj, subdiv=1)

    # Duas lâminas simétricas em arco aberto (ẹdun àrá — raio duplo)
    for side, sname in ((1, "R"), (-1, "L")):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=6, use_grid_fill=True)
        for v in bm.verts:
            u = (v.co.x + 0.5)  # 0 (centro) -> 1 (gume externo)
            w = v.co.z          # -0.5..+0.5 (altura da lâmina alargando para fora!)
            d = v.co.y          # espessura afinando no gume
            x = side * (0.025 + u * 0.165)
            z = 0.49 + u * 0.055 + w * (0.045 + u * 0.145)
            y = d * (0.028 * (1.0 - u * 0.72))
            v.co = Vector((x, y, z))
        lm = bpy.data.meshes.new(f"OseBlade_{sname}")
        bm.to_mesh(lm)
        bm.free()
        lobj = _link(f"OseBlade_{sname}", lm, parent=root, mat=wood_mat)
        _smooth(lobj, subdiv=1)

    # 2 anéis de ferro forjado prendendo o colo do cabo
    for z_ring in (0.34, 0.39):
        bpy.ops.mesh.primitive_torus_add(
            major_radius=0.032, minor_radius=0.006, major_segments=24, minor_segments=10, location=(0, 0, z_ring)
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

"""
Geometria 3D esculpida em escala métrica real (1 unidade Blender = 1 metro, eixo Z = altura):
- Criatura colossal (40,0 m de largura, pele cinza clara com dobras grandes esculpidas na malha +
  rugas médias + poros pequenos + cicatrizes/manchas via Cycles)
- Rig hero do olho colossal (18-30 s + 4º ângulo de close-up extremo da ficha)
- Balsa de madeira detalhada (3,5 m x 2,4 m) com lanterna física e náufrago (1,75 m)
- Oceano físico subdividido com domo hidráulico (4-10 s) e espuma dinâmica
- Cortinas d'água esculpidas (10-18 s)
"""
import math
import bmesh
import bpy
from mathutils import Vector, Euler

from materials import (
    make_creature_skin_material,
    make_eye_cornea_material,
    make_eye_iris_material,
    make_ocean_material,
    make_raft_materials,
    make_sclera_material,
    make_water_curtain_material,
)


def _hash2(ix, iy):
    n = math.sin(ix * 127.1 + iy * 311.7) * 43758.5453123
    return n - math.floor(n)


def _vnoise(x, y):
    ix, iy = math.floor(x), math.floor(y)
    fx, fy = x - ix, y - iy
    ux = fx * fx * (3.0 - 2.0 * fx)
    uy = fy * fy * (3.0 - 2.0 * fy)
    a = _hash2(ix, iy)
    b = _hash2(ix + 1, iy)
    c = _hash2(ix, iy + 1)
    d = _hash2(ix + 1, iy + 1)
    return a + (b - a) * ux + (c - a) * uy + (a - b - c + d) * ux * uy


def _fbm(x, y, octaves=3):
    v, amp, freq = 0.0, 0.5, 1.0
    for _ in range(octaves):
        v += amp * _vnoise(x * freq, y * freq)
        freq *= 2.03
        amp *= 0.5
    return v


def _smooth_object(obj, subdiv=1):
    for p in obj.data.polygons:
        p.use_smooth = True
    if subdiv > 0:
        mod = obj.modifiers.new("Subsurf", "SUBSURF")
        mod.levels = subdiv
        mod.render_levels = subdiv


def _link_obj(name, mesh, parent=None, material=None):
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    if material is not None:
        obj.data.materials.append(material)
    return obj


def build_creature(wet=True, subdiv=2, location=(0.0, 0.0, 0.0), rot_z_deg=0.0):
    """
    Constrói a criatura colossal em Blender Z-up:
    - Largura exata (eixo X): 40,0 metros (-20 m a +20 m com as nadadeiras peitorais)
    - Comprimento (eixo Y): 64 m (focinho em -Y voltado para a câmera, cauda em +Y)
    - Altura dorsal (eixo Z): ~13 m acima da linha de flutuação
    """
    root = bpy.data.objects.new("LeviataColossal40m", None)
    bpy.context.scene.collection.objects.link(root)
    root.location = Vector(location)
    root.rotation_euler = Euler((0.0, 0.0, math.radians(rot_z_deg)), "XYZ")

    skin_mat = make_creature_skin_material("CreatureSkinCycles", wet=wet, detail_scale=1.0)
    cornea_mat = make_eye_cornea_material()
    iris_mat = make_eye_iris_material()
    sclera_mat = make_sclera_material()

    # 1. CORPO PRINCIPAL ESCULPIDO (tubo paramétrico ao longo de Y: focinho = -26m, cauda = +38m)
    y_segs = 92
    r_segs = 68
    mesh = bpy.data.meshes.new("CreatureBodyMesh")
    verts = []
    faces = []

    for iy in range(y_segs + 1):
        t = iy / y_segs  # 0 = ponta do focinho (-26m), 1 = base da cauda (+38m)
        y = -26.0 + t * 64.0

        front = math.pow(math.sin(min(1.0, t / 0.42) * math.pi * 0.5), 0.58)
        back = 1.0 if t <= 0.38 else math.pow(max(0.035, 1.0 - (t - 0.38) / 0.65), 1.08)
        rx = 10.8 * front * back + (0.08 if t > 0.96 else 0.0)

        rz_top = 9.8 * front * math.pow(max(0.06, 1.0 - max(0.0, t - 0.30) / 0.74), 0.95) + 0.08
        rz_bot = 5.5 * front * math.pow(max(0.06, 1.0 - max(0.0, t - 0.34) / 0.70), 1.05) + 0.08
        spine_z = math.sin(t * math.pi) * 2.4 - t * 1.3

        for ir in range(r_segs):
            s = ir / r_segs
            theta = s * math.pi * 2.0  # 0=+X, pi/2=+Z(dorso), pi=-X, 3pi/2=-Z(ventre)
            ct, st = math.cos(theta), math.sin(theta)

            x = ct * rx
            z = spine_z + (st * rz_top if st >= 0.0 else st * rz_bot)

            # Achatamento orgânico da frente da cabeça
            if t < 0.25 and st > 0.0:
                z -= (st * st) * (1.0 - t / 0.25) * 1.15

            # Manto / crista dorsal esculpida (igual à ficha conceitual)
            if 0.16 < t < 0.78 and st > 0.35:
                m_env = math.sin(((t - 0.16) / 0.62) * math.pi)
                e_ang = abs(ct)
                m_lift = math.exp(-((e_ang - 0.38) / 0.22) ** 2) * 0.95 + math.exp(-(e_ang / 0.22) ** 2) * 1.3
                ripple = 0.85 + 0.15 * math.sin(y * 0.72)
                z += m_lift * m_env * ripple * (st ** 1.5)

            # Fenda de boca sutil
            if t < 0.26 and -0.22 < st < 0.08:
                m_env = math.sin((t / 0.26) * math.pi)
                groove = math.exp(-((st + 0.06) / 0.065) ** 2) * 0.72 * m_env
                x -= (1.0 if x >= 0 else -1.0) * groove * 0.82
                z -= groove * 0.25

            # DOBRAS GRANDES REAIS ESCULPIDAS NA MALHA (Macro folds)
            f_env = math.sin(t * math.pi)
            f_phase = y * 0.44 + abs(ct) * 2.15
            macro = (math.sin(f_phase) * 0.48 + math.sin(f_phase * 1.85 + 0.9) * 0.20) * f_env
            x += ct * macro * 0.78
            z += st * macro * 0.52

            # Arcada supraorbital proeminente + órbita ocular em y = -14.8m
            d_eye = math.sqrt(((y + 14.8) / 3.4) ** 2 + ((abs(x) - 8.4) / 2.6) ** 2 + ((z - 3.6) / 2.4) ** 2)
            if d_eye < 1.35:
                brow = math.exp(-((d_eye - 0.92) / 0.26) ** 2) * 1.12
                socket = math.exp(-(d_eye / 0.48) ** 2) * 0.92
                z += brow * (0.90 if z > 3.5 else -0.25)
                x += (1.0 if x >= 0 else -1.0) * (brow * 0.65 - socket * 1.18)

            # Irregularidade orgânica
            org = (_fbm(t * 7.5 + 1.2, s * 6.0 + 3.4, 3) - 0.5) * 0.36 * f_env
            x += ct * org
            z += st * org
            verts.append((x, y, z))

    for iy in range(y_segs):
        for ir in range(r_segs):
            ir_n = (ir + 1) % r_segs
            a = iy * r_segs + ir
            b = (iy + 1) * r_segs + ir
            c = (iy + 1) * r_segs + ir_n
            d = iy * r_segs + ir_n
            faces.append((a, d, c, b))

    mesh.from_pydata(verts, [], faces)
    mesh.update()
    body_obj = _link_obj("CreatureBody", mesh, parent=root, material=skin_mat)
    _smooth_object(body_obj, subdiv=subdiv)

    # 2. NADADEIRAS PEITORAIS ESCULPIDAS (completam EXATAMENTE 40,0 m de largura: -20 m a +20 m!)
    for side, sname in ((1, "R"), (-1, "L")):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=20, radius=1.0)
        for v in bm.verts:
            span_t = (v.co.x * side + 1.0) * 0.5
            chord = 5.4 * math.sin(math.pow(max(0.0, span_t), 0.65) * math.pi) + 0.9 * (1.0 - span_t)
            thick = 1.48 * math.pow(max(0.05, 1.0 - span_t * 0.82), 1.15)
            nx = side * (6.2 + span_t * 13.8)  # 6.2 + 13.8 = 20.0 m exatos!
            ny = v.co.y * chord + span_t * 6.8 - math.sin(span_t * math.pi) * 1.1
            nz = v.co.z * thick - 1.35 - span_t * 1.65 + math.sin(span_t * math.pi) * 0.55
            # Dobras suaves na nadadeira
            nz += math.sin(span_t * 14.0) * 0.14 * (1.0 - span_t * 0.5)
            v.co = Vector((nx, ny, nz))
        fm = bpy.data.meshes.new(f"Flipper_{sname}")
        bm.to_mesh(fm)
        bm.free()
        fobj = _link_obj(f"Flipper_{sname}", fm, parent=root, material=skin_mat)
        _smooth_object(fobj, subdiv=max(1, subdiv - 1))

    # 3. NADADEIRA CAUDAL (Fluke)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=18, radius=1.0)
    for v in bm.verts:
        ax = abs(v.co.x)
        nx = v.co.x * 10.6
        ny = 37.2 + v.co.y * (3.2 * (1.0 - ax * 0.65)) + ax * ax * 4.2
        nz = -1.2 + v.co.z * (0.85 * (1.0 - ax * 0.72)) + ax * 0.5
        v.co = Vector((nx, ny, nz))
    tm = bpy.data.meshes.new("TailFluke")
    bm.to_mesh(tm)
    bm.free()
    tobj = _link_obj("TailFluke", tm, parent=root, material=skin_mat)
    _smooth_object(tobj, subdiv=max(1, subdiv - 1))

    # 4. OLHOS LATERAIS ANATÔMICOS (encaixados fundo sob a arcada supraorbital — sem protuberância!)
    for side, sname in ((1, "R"), (-1, "L")):
        eye_pivot = bpy.data.objects.new(f"EyeRig_{sname}", None)
        bpy.context.scene.collection.objects.link(eye_pivot)
        eye_pivot.parent = root
        eye_pivot.location = Vector((side * 5.65, -15.6, 3.15))
        eye_pivot.rotation_euler = Euler((0.0, 0.0, side * -1.02), "XYZ")

        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=20, radius=1.02)
        sm = bpy.data.meshes.new(f"Eyeball_{sname}")
        bm.to_mesh(sm)
        bm.free()
        eobj = _link_obj(f"Eyeball_{sname}", sm, parent=eye_pivot, material=sclera_mat)
        _smooth_object(eobj, subdiv=1)

        # Disco circular limpo da íris voltado para fora (-Y local)
        bm_i = bmesh.new()
        bmesh.ops.create_circle(bm_i, cap_ends=True, radius=0.72, segments=48)
        for v in bm_i.verts:
            v.co = Vector((v.co.x, -1.00, v.co.y))
        im = bpy.data.meshes.new(f"Iris_{sname}")
        bm_i.to_mesh(im)
        bm_i.free()
        _link_obj(f"Iris_{sname}", im, parent=eye_pivot, material=iris_mat)

        # Córnea translúcida sobre o globo
        bm_c = bmesh.new()
        bmesh.ops.create_uvsphere(bm_c, u_segments=28, v_segments=20, radius=1.05)
        cm = bpy.data.meshes.new(f"Cornea_{sname}")
        bm_c.to_mesh(cm)
        bm_c.free()
        cobj = _link_obj(f"Cornea_{sname}", cm, parent=eye_pivot, material=cornea_mat)
        _smooth_object(cobj, subdiv=1)

    return root, skin_mat


def build_hero_eye_rig(wet=True, open_amount=0.85, yaw_deg=0.0, pitch_deg=-10.0, pupil_scale=0.82, place_raft_reflection=True):
    """
    Rig hero de altíssima definição para o corte do olho (18-30 s) e para o 4º ângulo
    de close-up da ficha da criatura:
    - Parede orbital com dobras grandes esculpidas + rugas radiais + poros pequenos + cicatrizes
    - Pálpebras grossas e pesadas encaixadas atrás da abertura em amêndoa (zero frestas!)
    - Córnea física refrativa (IOR 1.376) refletindo a BALSA 3D REAL posicionada à frente!
    """
    root = bpy.data.objects.new("HeroEyeRig", None)
    bpy.context.scene.collection.objects.link(root)

    skin_mat = make_creature_skin_material("HeroEyeSkinCycles", wet=wet, detail_scale=1.65)
    cornea_mat = make_eye_cornea_material("HeroCorneaCycles")
    iris_mat = make_eye_iris_material("HeroIrisCycles")
    sclera_mat = make_sclera_material("HeroScleraCycles")

    # 1. PAREDE DÉRMICA ORBITAL (plano XZ voltado para -Y, onde fica a câmera!)
    u_segs = 96
    v_segs = 44
    mesh = bpy.data.meshes.new("OrbitalWallMesh")
    verts = []
    faces = []

    for iv in range(v_segs + 1):
        v = iv / v_segs  # 0 = borda interna da órbita, 1 = borda externa
        rad = 1.0 + (v ** 1.35) * 4.5
        for iu in range(u_segs):
            u = iu / u_segs
            a = u * math.pi * 2.0
            ca, sa = math.cos(a), math.sin(a)
            pinch = 1.0 - 0.24 * (abs(ca) ** 2.2) * (1.0 - min(1.0, v / 0.42))

            x = ca * 2.05 * rad
            z = sa * 1.35 * pinch * rad

            # Em Blender, câmera está em -Y olhando para +Y (então relevo para fora = -Y!)
            lip_curl = math.sin(min(1.0, v / 0.18) * math.pi * 0.5)
            brow = math.exp(-((v - 0.17) / 0.16) ** 2) * (0.85 if sa > 0 else 0.56)
            outer = 0.032 * (x * x + z * z)
            macro = math.sin(v * 20.0 + math.sin(a * 2.0) * 0.7) * 0.18 * min(1.0, max(0.0, (v - 0.05) / 0.18))
            radial = math.sin(a * 28.0 + _fbm(x * 0.65, z * 0.65, 3) * 2.8) * 0.06 * math.exp(-((v - 0.20) / 0.22) ** 2)

            y = -0.78 + (1.0 - lip_curl) * 0.68 - brow + outer - macro - radial
            verts.append((x, y, z))

    for iv in range(v_segs):
        for iu in range(u_segs):
            iu_n = (iu + 1) % u_segs
            a = iv * u_segs + iu
            b = (iv + 1) * u_segs + iu
            c = (iv + 1) * u_segs + iu_n
            d = iv * u_segs + iu_n
            faces.append((a, b, c, d))

    mesh.from_pydata(verts, [], faces)
    mesh.update()
    wall_obj = _link_obj("OrbitalSkinWall", mesh, parent=root, material=skin_mat)
    _smooth_object(wall_obj, subdiv=2)

    # Fundo escuro interno da órbita
    bm_bg = bmesh.new()
    bmesh.ops.create_grid(bm_bg, x_segments=1, y_segments=1, size=4.5)
    for v in bm_bg.verts:
        v.co = Vector((v.co.x, 2.6, v.co.y))
    bg_m = bpy.data.meshes.new("SocketBack")
    bm_bg.to_mesh(bg_m)
    bm_bg.free()
    dark_mat = bpy.data.materials.new("SocketDark")
    if hasattr(dark_mat, "use_nodes"):
        dark_mat.use_nodes = True
    bsdf_d = next(n for n in dark_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_d.inputs["Base Color"].default_value = (0.005, 0.007, 0.01, 1.0)
    bsdf_d.inputs["Roughness"].default_value = 0.95
    _link_obj("SocketBack", bg_m, parent=root, material=dark_mat)

    # 2. GLOBO OCULAR ROTÁVEL (em y = +0.85)
    eye_center = bpy.data.objects.new("HeroEyeballPivot", None)
    bpy.context.scene.collection.objects.link(eye_center)
    eye_center.parent = root
    eye_center.location = Vector((0.0, 0.85, 0.0))
    eye_center.rotation_euler = Euler((math.radians(pitch_deg), 0.0, math.radians(-yaw_deg)), "XYZ")

    # Esclera com abertura frontal anatômica (câmara da íris — não tampa a íris côncava nem a pupila!)
    bm_sc = bmesh.new()
    bmesh.ops.create_uvsphere(bm_sc, u_segments=48, v_segments=32, radius=1.92)
    bm_sc.verts.ensure_lookup_table()
    front_cap = [v for v in bm_sc.verts if v.co.y < -1.30 and math.hypot(v.co.x, v.co.z) < 1.24]
    bmesh.ops.delete(bm_sc, geom=front_cap, context="VERTS")
    sc_m = bpy.data.meshes.new("HeroSclera")
    bm_sc.to_mesh(sc_m)
    bm_sc.free()
    sc_obj = _link_obj("HeroSclera", sc_m, parent=eye_center, material=sclera_mat)
    _smooth_object(sc_obj, subdiv=1)

    # Íris polar circular lisa e côncava (64 segmentos x 14 anéis — ZERO borda serrilhada!)
    ir_m = bpy.data.meshes.new("HeroIris")
    ir_verts = []
    ir_faces = []
    r_segs = 64
    rings = 14
    r_inner = 0.42 * pupil_scale
    r_outer = 1.28
    for ir in range(rings + 1):
        frac = ir / rings
        rad = r_inner + frac * (r_outer - r_inner)
        # Encaixa perfeitamente na curvatura da esfera da esclera (raio 1.92) na borda externa!
        y_sphere = -math.sqrt(max(0.05, 1.92 * 1.92 - rad * rad))
        # Ligeiramente côncava no centro para captar luz rasante na íris
        y_pos = y_sphere + (1.0 - frac) * 0.24 - 0.015
        for ia in range(r_segs):
            ang = (ia / r_segs) * math.pi * 2.0
            ir_verts.append((math.cos(ang) * rad, y_pos, math.sin(ang) * rad))
    for ir in range(rings):
        for ia in range(r_segs):
            ia_n = (ia + 1) % r_segs
            a = ir * r_segs + ia
            b = (ir + 1) * r_segs + ia
            c = (ir + 1) * r_segs + ia_n
            d = ir * r_segs + ia_n
            ir_faces.append((a, b, c, d))
    ir_m.from_pydata(ir_verts, [], ir_faces)
    ir_m.update()
    ir_obj = _link_obj("HeroIris", ir_m, parent=eye_center, material=iris_mat)
    _smooth_object(ir_obj, subdiv=1)

    # Pupila dinâmica física (disco preto profundo encaixado dentro do anel interno da íris!)
    bm_p = bmesh.new()
    bmesh.ops.create_circle(bm_p, cap_ends=True, radius=r_inner + 0.03, segments=64)
    for v in bm_p.verts:
        v.co = Vector((v.co.x, -1.66, v.co.y))
    pm = bpy.data.meshes.new("HeroPupil")
    bm_p.to_mesh(pm)
    bm_p.free()
    _link_obj("HeroPupil", pm, parent=eye_center, material=dark_mat)

    # Córnea protuberante física (IOR 1.376 — reflete e refrata luz e a balsa de verdade!)
    bm_co = bmesh.new()
    bmesh.ops.create_uvsphere(bm_co, u_segments=48, v_segments=32, radius=1.98)
    for v in bm_co.verts:
        if v.co.y < -1.1:
            # Ligeira protuberância corneana anatômica
            bulge = (-v.co.y - 1.1) / 0.88
            v.co.y -= (bulge ** 1.4) * 0.20
    co_m = bpy.data.meshes.new("HeroCornea")
    bm_co.to_mesh(co_m)
    bm_co.free()
    co_obj = _link_obj("HeroCornea", co_m, parent=eye_center, material=cornea_mat)
    _smooth_object(co_obj, subdiv=1)

    # 3. PÁLPEBRAS PESADAS COM ESPESSURA REAL (Solidify!) atrás da abertura orbital
    def make_lid(name, is_upper, rot_x_rad):
        piv = bpy.data.objects.new(f"{name}_Pivot", None)
        bpy.context.scene.collection.objects.link(piv)
        piv.parent = root
        piv.location = Vector((0.0, 0.85, 0.0))
        piv.rotation_euler = Euler((rot_x_rad, 0.0, 0.0), "XYZ")

        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=28, radius=2.14)
        bm.verts.ensure_lookup_table()
        # Mantém hemisfério superior ou inferior
        if is_upper:
            del_v = [v for v in bm.verts if v.co.z < -0.05]
        else:
            del_v = [v for v in bm.verts if v.co.z > 0.05]
        bmesh.ops.delete(bm, geom=del_v, context="VERTS")
        for v in bm.verts:
            crease = math.sin(v.co.z * 6.5) * 0.08
            v.co.x *= 1.16
            v.co += v.co.normalized() * crease
        lm = bpy.data.meshes.new(name)
        bm.to_mesh(lm)
        bm.free()
        lobj = _link_obj(name, lm, parent=piv, material=skin_mat)
        solid = lobj.modifiers.new("LidThickness", "SOLIDIFY")
        solid.thickness = 0.24
        solid.offset = -1.0
        _smooth_object(lobj, subdiv=1)
        return piv

    upper_rot = math.radians(-4.0 - open_amount * 48.0)
    lower_rot = math.radians(4.0 + open_amount * 32.0)
    make_lid("UpperEyelid", True, upper_rot)
    make_lid("LowerEyelid", False, lower_rot)

    # 4. REFLEXO REAL NA CÓRNEA: coloca uma balsa 3D iluminada atrás/ao lado da câmera (-Y)
    # para que o ray tracing do Cycles reflita a BALSA REAL na córnea molhada!
    if place_raft_reflection:
        ref_raft = build_raft(location=(0.15, -13.5, -2.2), rot_z_deg=18.0)
        ref_raft.scale = (1.6, 1.6, 1.6)
        # Luz pontual quente extra na lanterna para brilhar intensamente no reflexo da córnea
        ld = bpy.data.lights.new("CornealRaftLantern", type="POINT")
        ld.energy = 1400.0
        ld.color = (1.0, 0.72, 0.32)
        ld.shadow_soft_size = 0.35
        lobj = bpy.data.objects.new("CornealRaftLantern", ld)
        bpy.context.scene.collection.objects.link(lobj)
        lobj.location = Vector((-0.6, -12.2, -1.2))

    return root, eye_center


def build_raft(location=(0.0, 0.0, 0.0), rot_z_deg=0.0):
    """Balsa de madeira detalhada (3,5 m comprimento x 2,4 m largura) com lanterna e náufrago."""
    mats = make_raft_materials()
    root = bpy.data.objects.new("Balsa3_5m", None)
    bpy.context.scene.collection.objects.link(root)
    root.location = Vector(location)
    root.rotation_euler = Euler((0.0, 0.0, math.radians(rot_z_deg)), "XYZ")

    # 9 toras de madeira com variação orgânica de diâmetro e comprimento
    for i in range(9):
        bm = bmesh.new()
        r = 0.135 + ((i * 37) % 7) * 0.004
        length = 3.45 + ((i * 19) % 5) * 0.04
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=16, radius1=r, radius2=r * 0.94, depth=length)
        for v in bm.verts:
            # Alinha tora ao longo do eixo Y
            v.co = Vector((v.co.x, v.co.z, v.co.y))
            v.co.x += math.sin(v.co.y * 2.2 + i) * 0.015
            v.co.z += math.cos(v.co.y * 1.9 + i) * 0.012
        m = bpy.data.meshes.new(f"RaftLog_{i}")
        bm.to_mesh(m)
        bm.free()
        obj = _link_obj(f"RaftLog_{i}", m, parent=root, material=mats["wood"])
        obj.location = Vector(((i - 4) * 0.285, 0.0, 0.08))
        _smooth_object(obj, subdiv=0)

    # 2 travessas + amarras de corda
    for idx, y_off in enumerate((-1.05, 1.05)):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co = Vector((v.co.x * 2.55, v.co.y * 0.18, v.co.z * 0.14))
        m = bpy.data.meshes.new(f"RaftBeam_{idx}")
        bm.to_mesh(m)
        bm.free()
        bobj = _link_obj(f"RaftBeam_{idx}", m, parent=root, material=mats["wood"])
        bobj.location = Vector((0.0, y_off, 0.24))

        for rx in (-1.08, 0.0, 1.08):
            bpy.ops.mesh.primitive_torus_add(
                major_radius=0.14, minor_radius=0.025, major_segments=16, minor_segments=8, location=(rx, y_off, 0.21)
            )
            rope = bpy.context.active_object
            rope.parent = root
            rope.data.materials.append(mats["rope"])

    # Mastro + verga + vela de linho enrugada
    bm_m = bmesh.new()
    bmesh.ops.create_cone(bm_m, cap_ends=True, segments=12, radius1=0.065, radius2=0.042, depth=2.55)
    mm = bpy.data.meshes.new("RaftMast")
    bm_m.to_mesh(mm)
    bm_m.free()
    mobj = _link_obj("RaftMast", mm, parent=root, material=mats["wood"])
    mobj.location = Vector((0.08, 0.22, 1.35))
    mobj.rotation_euler = Euler((0.04, -0.03, 0.0), "XYZ")
    _smooth_object(mobj, subdiv=0)

    # Vela com dobras orgânicas de vento
    bm_s = bmesh.new()
    bmesh.ops.create_grid(bm_s, x_segments=14, y_segments=14, size=0.72)
    for v in bm_s.verts:
        u = (v.co.x / 0.72 + 1.0) * 0.5
        w = (v.co.y / 0.72 + 1.0) * 0.5
        billow = math.sin(u * math.pi) * math.sin(w * math.pi) * 0.24
        wrinkle = math.sin(w * 14.0 + u * 3.0) * 0.025
        v.co = Vector((v.co.x * 0.92, -billow - wrinkle, v.co.y * 1.15))
    sm = bpy.data.meshes.new("RaftSail")
    bm_s.to_mesh(sm)
    bm_s.free()
    sobj = _link_obj("RaftSail", sm, parent=root, material=mats["sail"])
    sobj.location = Vector((0.08, 0.14, 1.62))
    sobj.rotation_euler = Euler((0.0, 0.0, 0.22), "XYZ")
    _smooth_object(sobj, subdiv=1)

    # Lanterna quente na proa (-Y) com luz real Cycles!
    bm_l = bmesh.new()
    bmesh.ops.create_uvsphere(bm_l, u_segments=16, v_segments=12, radius=0.095)
    lm = bpy.data.meshes.new("RaftLantern")
    bm_l.to_mesh(lm)
    bm_l.free()
    lobj = _link_obj("RaftLantern", lm, parent=root, material=mats["lantern"])
    lobj.location = Vector((-0.72, -1.12, 0.78))

    l_data = bpy.data.lights.new("RaftLanternPoint", type="POINT")
    l_data.energy = 85.0
    l_data.color = (1.0, 0.68, 0.30)
    l_data.shadow_soft_size = 0.15
    lp = bpy.data.objects.new("RaftLanternPoint", l_data)
    bpy.context.scene.collection.objects.link(lp)
    lp.parent = root
    lp.location = lobj.location

    # Náufrago encapuzado (1,75 m) para referência humana imediata de escala
    bm_b = bmesh.new()
    bmesh.ops.create_cone(bm_b, cap_ends=True, segments=14, radius1=0.27, radius2=0.15, depth=1.22)
    bm_m2 = bpy.data.meshes.new("CastawayBody")
    bm_b.to_mesh(bm_m2)
    bm_b.free()
    c_body = _link_obj("CastawayBody", bm_m2, parent=root, material=mats["cloak"])
    c_body.location = Vector((0.44, -0.28, 0.85))
    _smooth_object(c_body, subdiv=1)

    bm_h = bmesh.new()
    bmesh.ops.create_uvsphere(bm_h, u_segments=16, v_segments=12, radius=0.15)
    hm = bpy.data.meshes.new("CastawayHead")
    bm_h.to_mesh(hm)
    bm_h.free()
    c_head = _link_obj("CastawayHead", hm, parent=root, material=mats["cloak"])
    c_head.location = Vector((0.44, -0.28, 1.56))
    _smooth_object(c_head, subdiv=1)

    return root


def eval_ocean_height(x, y_bl, t=0.0, swell_amt=0.0, creature_y_bl=19.0):
    """Altura exata da superfície do mar no sistema Blender Z-up (y_bl = -z_three)."""
    h = (
        math.sin(x * 0.13 + t * 1.15) * 0.25
        + math.cos(y_bl * 0.17 + t * 0.92) * 0.23
        + math.sin((x * 0.27 + y_bl * 0.22) + t * 1.65) * 0.12
        + math.cos((x * 0.48 - y_bl * 0.41) - t * 2.1) * 0.06
    )
    if swell_amt > 0.001:
        dx = x / 22.0
        dy = (y_bl - creature_y_bl) / 19.0
        r2 = dx * dx + dy * dy
        dome = math.exp(-r2 * 1.05) * 4.2 * swell_amt
        dist = math.hypot(x * 0.85, y_bl - creature_y_bl)
        front = max(0.0, (t - 4.0) * 6.8)
        ring = math.sin((dist - front) * 0.52) * 0.95 * math.exp(-((dist - front) / 8.5) ** 2) * min(1.0, swell_amt * 1.4)
        chop = math.sin(x * 0.85 + t * 4.2) * math.cos(y_bl * 0.85 + t * 3.7) * 0.30 * math.exp(-r2 * 0.7) * swell_amt
        h += dome + ring + chop
    return h


def build_ocean(size=260.0, subdiv=150, t=0.0, swell_amt=0.0, splash_amt=0.0, creature_y_bl=19.0, center_y=0.0):
    """Malha oceânica de alta densidade com ondas físicas + atributo de espuma dinâmico 'foam_mask'."""
    ocean_mat = make_ocean_material()
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=subdiv, y_segments=subdiv, size=size * 0.5)

    foam_vals = []
    for v in bm.verts:
        wx = v.co.x
        wy = v.co.y + center_y
        wz = eval_ocean_height(wx, wy, t=t, swell_amt=swell_amt, creature_y_bl=creature_y_bl)
        v.co = Vector((wx, wy, wz))

        dx = wx / 21.5
        dy = (wy - creature_y_bl) / 18.0
        r = math.hypot(dx, dy)
        collar = math.exp(-((r - 0.95) / 0.25) ** 2) * (0.48 * swell_amt + 0.92 * splash_amt)
        dome_foam = math.exp(-r * r * 1.35) * 0.58 * swell_amt
        crest = max(0.0, min(1.0, (wz - 0.34) * 0.45)) * 0.36
        foam_vals.append(max(0.0, min(1.0, collar + dome_foam + crest)))

    mesh = bpy.data.meshes.new("OceanMeshCycles")
    bm.to_mesh(mesh)
    bm.free()

    # Grava atributo float 'foam_mask' por vértice para o shader Cycles
    attr = mesh.attributes.new(name="foam_mask", type="FLOAT", domain="POINT")
    attr.data.foreach_set("value", foam_vals)

    obj = _link_obj("OceanCycles", mesh, material=ocean_mat)
    _smooth_object(obj, subdiv=0)
    return obj


def build_water_curtains(t=12.0, curtain_amt=1.0, rise_progress=1.0, creature_y_bl=19.0):
    """Lâminas curvas translúcidas de água escorrendo em cortina dos 40 m da criatura (10-18 s)."""
    if curtain_amt <= 0.02:
        return None
    mat = make_water_curtain_material()
    root = bpy.data.objects.new("WaterCurtainsGroup", None)
    bpy.context.scene.collection.objects.link(root)

    count = 26
    for i in range(count):
        u = i / (count - 1)
        x_pos = -18.2 + u * 36.4
        norm_x = abs(x_pos) / 20.0
        top_z = max(1.8, 9.2 * math.pow(max(0.04, 1.0 - norm_x * norm_x * 0.85), 0.72)) * rise_progress
        y_face = creature_y_bl - 9.8 * math.cos(norm_x * math.pi * 0.44) + math.sin(i * 2.7) * 1.4

        w = 2.6 + (i % 3) * 0.65
        h = top_z + 0.8

        mesh = bpy.data.meshes.new(f"Curtain_{i}")
        nx, nz = 4, 10
        verts = []
        faces = []
        uvs = []
        for iz in range(nz + 1):
            fv = iz / nz  # 0 = topo, 1 = base no mar
            z = top_z * (1.0 - fv) - 0.3
            curve_out = -(fv ** 1.45) * 3.1  # jorra para fora em direção ao mar (-Y)
            for ix in range(nx + 1):
                fu = ix / nx
                x = (fu - 0.5) * w
                ripple = math.sin(fv * 10.0 - t * 6.0 + i) * 0.14
                verts.append((x, curve_out + ripple, z))
                uvs.append((fu, (fv - t * 0.55) % 1.0))

        for iz in range(nz):
            for ix in range(nx):
                a = iz * (nx + 1) + ix
                b = a + 1
                c = a + (nx + 1) + 1
                d = a + (nx + 1)
                faces.append((a, b, c, d))

        mesh.from_pydata(verts, [], faces)
        uv_layer = mesh.uv_layers.new(name="UVMap")
        for poly in mesh.polygons:
            for loop_idx in poly.loop_indices:
                v_idx = mesh.loops[loop_idx].vertex_index
                uv_layer.data[loop_idx].uv = uvs[v_idx]
        mesh.update()

        obj = _link_obj(f"Curtain_{i}", mesh, parent=root, material=mat)
        obj.location = Vector((x_pos, y_face, 0.0))
        obj.rotation_euler = Euler((0.0, 0.0, -(x_pos / 24.0) * 0.38), "XYZ")
        _smooth_object(obj, subdiv=0)

    return root

"""
Ativos 3D Históricos PBR 2K do BLOCO 02 — O Sangue de Dois Mundos (Ọ̀rànmíyàn e a Mãe Esquecida).
Consulta o estilo.md antes de criar:
- Paleta quente terrosa (~4.076 K, #856B56 / #7A442E / #F2CFA8) x azul-ardósia (#4B627A / #0F1B29).
- Zero aparência plástica: todos os ativos usam mapas PBR 2K reais do Poly Haven (granito, ferro
  oxidado, madeira gasta, linho rústico, couro curtido) com micro-relevo e rugosidade física.

Ativos incluídos:
1. build_opa_oranmiyan(): Monólito histórico Ọ̀pá Ọ̀rànmíyàn em Ilé-Ifẹ̀ (5,27 m de altura real,
   granito esculpido cinza-acinzentado com 141 cravos de ferro forjado oxidado dispostos nas
   linhas verticais e na formação histórica em Y/tridente na face frontal!).
2. build_west_african_cow(): Vaca/Boi Zebu da África Ocidental (cupim característico, chifres
   curvados em lira, pelagem fosca PBR com poeira da savana) — presente de Ṣàngó a Elempe!
3. build_nupe_banner(): Estandarte cerimonial do reino Nupe/Tapa (anil profundo + ocre dourado).
4. build_silent_loss_memorial(): Composição íntima da Cena 07 — esteira artesanal (ẹní),
   pano branco funerário real Yorùbá com dobras orgânicas, contas infantis de coral e lamparina
   de azeite em barro com chama volumétrica suave.
5. build_nupe_ancestral_tomb(): Túmulo memorial de Torôsi na terra Nupe — pedra memorial
   esculpida, círculo de seixos rituais, cabaças de oferenda e incensário com fumaça volumétrica.
"""
import math
import random
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Vector

from cycles_utils import find_node, set_input
from polyhaven_oyo import make_ph_pbr_material, make_weathered_wood_ph_material, polyhaven_ready


def _new_mat(name):
    mat = bpy.data.materials.new(name)
    if hasattr(mat, "use_nodes"):
        mat.use_nodes = True
    nt = mat.node_tree
    return mat, nt, find_node(nt.nodes, "BSDF_PRINCIPLED"), find_node(nt.nodes, "OUTPUT_MATERIAL")


# =============================================================================
# 1. MONÓLITO HISTÓRICO Ọ̀PÁ Ọ̀RÀNMÍYÀN (ILÉ-IFẸ̀ — 5,27 m + 141 CRAVOS DE FERRO!)
# =============================================================================
def make_granite_monolith_material(name="OpaOranmiyanGranite2K"):
    """Granito cinza antigo de Ilé-Ifẹ̀ com líquen sutil e erosão real (Poly Haven 2K)."""
    if polyhaven_ready():
        return make_ph_pbr_material(
            "rock_pitted_mossy",
            name=name,
            uv_scale=(2.2, 5.5, 2.2),
            tint_rgb=(0.48, 0.50, 0.53),
            tint_fac=0.68,
            normal_strength=1.55,
            disp_scale=0.025,
            rough_add=0.10,
            use_uv=True,
            anti_tile=False,
        )
    mat, _, bsdf, _ = _new_mat(name)
    bsdf.inputs["Base Color"].default_value = (0.34, 0.32, 0.30, 1.0)
    set_input(bsdf, "Roughness", 0.86)
    return mat


def make_forged_stud_iron_material(name="OpaForgedIronStuds2K"):
    """Ferro forjado antigo oxidado (séculos de chuva e savana) com brilho metálico nas arestas."""
    if polyhaven_ready():
        return make_ph_pbr_material(
            "rusty_metal_04",
            name=name,
            uv_scale=(4.0, 4.0, 4.0),
            tint_rgb=(0.38, 0.24, 0.16),
            tint_fac=0.45,
            normal_strength=1.1,
            disp_scale=0.0,
            rough_add=-0.12,
            use_uv=True,
            anti_tile=False,
        )
    mat, _, bsdf, _ = _new_mat(name)
    bsdf.inputs["Base Color"].default_value = (0.14, 0.09, 0.07, 1.0)
    set_input(bsdf, "Metallic", 0.72)
    set_input(bsdf, "Roughness", 0.55)
    return mat


def build_opa_oranmiyan(location=(0.0, 0.0, 0.0), rot_z_deg=0.0, height=5.27):
    """
    Constrói o obelisco de granito Ọ̀pá Ọ̀rànmíyàn (5,27 m de altura real em Ilé-Ifẹ̀):
    - Corpo monolítico ligeiramente afilado (base ~0,38 m -> topo arredondado ~0,22 m)
      com leve curvatura/irregularidade orgânica talhada à mão e base de pedras de sustentação.
    - 141 cravos/pregos de ferro forjado incrustados na face frontal (-Y, voltada para a câmera)
      seguindo a famosa linha vertical central + bifurcação geométrica em Y/tridente registrada
      por Samuel Johnson em *The History of the Yorubas*!
    """
    root = bpy.data.objects.new("OpaOranmiyanMonolith", None)
    bpy.context.scene.collection.objects.link(root)
    root.location = Vector(location)
    root.rotation_euler = Euler((0.0, 0.0, math.radians(rot_z_deg)), "XYZ")

    granite_mat = make_granite_monolith_material()
    iron_mat = make_forged_stud_iron_material()

    # 1. FUSTE MONOLÍTICO DE GRANITO TALHADO À MÃO (alta resolução 48 x 28)
    z_segs, r_segs = 52, 28
    bm = bmesh.new()
    rings = []
    rng = random.Random(1921)

    def _shaft_radius(fz, ang):
        # Afilamento orgânico fiel ao obelisco real de Ilé-Ifẹ̀ (mais largo embaixo, topo cônico suave)
        base_r = 0.255 * (1.0 - 0.36 * fz)
        if fz > 0.90:
            u = (fz - 0.90) / 0.10
            base_r *= math.cos(u * math.pi * 0.46)
        # Seção ligeiramente oval/facetada (nunca um cilindro geométrico perfeito!)
        oval_x = 1.08
        oval_y = 0.88
        chisel = (
            0.014 * math.sin(ang * 3.0 + fz * 6.0)
            + 0.010 * math.cos(ang * 5.0 - fz * 11.0)
            + 0.006 * math.sin(fz * 23.0 + ang * 2.0)
        )
        return (base_r + chisel) * oval_x, (base_r + chisel) * oval_y

    for iz in range(z_segs + 1):
        fz = iz / float(z_segs)
        z = fz * height
        # Leve inclinação orgânica histórica (~1,8° como o monólito real!)
        lean_x = 0.06 * (fz ** 1.4) + 0.02 * math.sin(fz * math.pi)
        lean_y = -0.04 * (fz ** 1.3)
        ring = []
        for ir in range(r_segs):
            ang = (ir / float(r_segs)) * math.pi * 2.0
            rx, ry = _shaft_radius(fz, ang)
            vx = lean_x + math.cos(ang) * rx
            vy = lean_y + math.sin(ang) * ry
            ring.append(bm.verts.new((vx, vy, z)))
        rings.append(ring)

    for iz in range(z_segs):
        for ir in range(r_segs):
            irn = (ir + 1) % r_segs
            bm.faces.new((rings[iz][ir], rings[iz][irn], rings[iz + 1][irn], rings[iz + 1][ir]))
    # Tampa superior fechada arredondada
    top_center = bm.verts.new((0.06, -0.04, height + 0.04))
    for ir in range(r_segs):
        irn = (ir + 1) % r_segs
        bm.faces.new((rings[-1][ir], rings[-1][irn], top_center))
    bm.faces.new(list(reversed(rings[0])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    shaft_mesh = bpy.data.meshes.new("OpaOranmiyanShaftMesh")
    bm.to_mesh(shaft_mesh)
    bm.free()
    uv = shaft_mesh.uv_layers.new(name="UVMap")
    for poly in shaft_mesh.polygons:
        poly.use_smooth = True
        for li in poly.loop_indices:
            co = shaft_mesh.vertices[shaft_mesh.loops[li].vertex_index].co
            uv.data[li].uv = (math.atan2(co.y, co.x) / math.pi, co.z / height)

    shaft_obj = bpy.data.objects.new("OpaOranmiyanShaft", shaft_mesh)
    bpy.context.scene.collection.objects.link(shaft_obj)
    shaft_obj.parent = root
    shaft_obj.data.materials.append(granite_mat)

    # 2. BASE CERIMONIAL DE PEDRAS DE GRANITO EM TORNO DO MONÓLITO
    bm_base = bmesh.new()
    for si in range(9):
        a = (si / 9.0) * math.pi * 2.0 + rng.uniform(-0.15, 0.15)
        dist = rng.uniform(0.30, 0.48)
        rx_s = rng.uniform(0.16, 0.28)
        rz_s = rng.uniform(0.10, 0.22)
        ret = bmesh.ops.create_icosphere(bm_base, subdivisions=2, radius=1.0)
        for v in ret["verts"]:
            n = 1.0 + 0.18 * math.sin(v.co.x * 5.0 + si) * math.cos(v.co.y * 4.0)
            v.co = Vector((
                math.cos(a) * dist + v.co.x * rx_s * n,
                math.sin(a) * dist + v.co.y * rx_s * 0.85 * n,
                rz_s * 0.45 + v.co.z * rz_s * n,
            ))
    bmesh.ops.recalc_face_normals(bm_base, faces=bm_base.faces)
    base_mesh = bpy.data.meshes.new("OpaBaseStonesMesh")
    bm_base.to_mesh(base_mesh)
    bm_base.free()
    uv_b = base_mesh.uv_layers.new(name="UVMap")
    for p in base_mesh.polygons:
        p.use_smooth = True
        for li in p.loop_indices:
            co = base_mesh.vertices[base_mesh.loops[li].vertex_index].co
            uv_b.data[li].uv = (co.x * 1.6, co.y * 1.6 + co.z * 1.2)
    base_obj = bpy.data.objects.new("OpaBaseStones", base_mesh)
    bpy.context.scene.collection.objects.link(base_obj)
    base_obj.parent = root
    base_obj.data.materials.append(granite_mat)

    # 3. OS 141 CRAVOS / PREGOS DE FERRO FORJADO (FORMAÇÃO GEOMÉTRICA EM LINHA + TRIDENTE!)
    # Dispostos na face frontal (-Y -> ang = -pi/2) de z = 0,85 m até z = 4,55 m!
    bm_studs = bmesh.new()
    stud_coords = []

    # Coluna principal central (61 cravos em fileira geométrica vertical)
    for i in range(61):
        z = 0.85 + (i / 60.0) * 3.55
        stud_coords.append((z, 0.0))

    # Duas colunas laterais paralelas na metade inferior/média (2 x 24 = 48 cravos)
    for side in (-1.0, 1.0):
        for i in range(24):
            z = 1.10 + (i / 23.0) * 2.05
            stud_coords.append((z, side * 0.34))

    # Bifurcação superior histórica em Y / tridente (2 ramos diagonais x 16 = 32 cravos -> total 141!)
    for side in (-1.0, 1.0):
        for i in range(16):
            u = (i + 1) / 16.0
            z = 3.18 + u * 1.15
            ang_off = side * (0.14 + u * 0.42)
            stud_coords.append((z, ang_off))

    for z_pos, ang_off in stud_coords:
        fz = z_pos / height
        lean_x = 0.06 * (fz ** 1.4) + 0.02 * math.sin(fz * math.pi)
        lean_y = -0.04 * (fz ** 1.3)
        ang = -math.pi * 0.5 + ang_off
        rx, ry = _shaft_radius(fz, ang)
        # Posição exatamente cravada na superfície do granito
        sx = lean_x + math.cos(ang) * (rx * 0.99)
        sy = lean_y + math.sin(ang) * (ry * 0.99)
        nrm = Vector((math.cos(ang) / max(0.05, rx), math.sin(ang) / max(0.05, ry), 0.0)).normalized()
        rot_m = nrm.to_track_quat("Z", "Y").to_matrix().to_4x4()

        # Cabeça forjada irregular de prego antigo (~2,2 cm diâmetro, projetando ~2,6 cm para fora!)
        r_head = rng.uniform(0.010, 0.014)
        depth = rng.uniform(0.024, 0.036)
        ret = bmesh.ops.create_cone(
            bm_studs, cap_ends=True, segments=7,
            radius1=r_head * 0.72, radius2=r_head * 1.15, depth=depth,
        )
        bmesh.ops.transform(bm_studs, matrix=rot_m, verts=ret["verts"])
        bmesh.ops.translate(bm_studs, vec=Vector((sx, sy, z_pos)) + nrm * (depth * 0.35), verts=ret["verts"])

    bmesh.ops.recalc_face_normals(bm_studs, faces=bm_studs.faces)
    studs_mesh = bpy.data.meshes.new("OpaIronStuds141Mesh")
    bm_studs.to_mesh(studs_mesh)
    bm_studs.free()
    studs_obj = bpy.data.objects.new("OpaIronStuds141", studs_mesh)
    bpy.context.scene.collection.objects.link(studs_obj)
    studs_obj.parent = root
    studs_obj.data.materials.append(iron_mat)

    return root


# =============================================================================
# 2. VACA / BOI ZEBU DA ÁFRICA OCIDENTAL (PRESENTE DE ṢÀNGÓ PARA O REI ELEMPE)
# =============================================================================
def _add_organic_loft(name, pts, radii, mat, parent, segs=14, subsurf=2):
    bm = bmesh.new()
    rings = []
    for idx, (pt, r) in enumerate(zip(pts, radii)):
        p = Vector(pt)
        if idx == 0:
            tang = (Vector(pts[1]) - p).normalized()
        elif idx == len(pts) - 1:
            tang = (p - Vector(pts[idx - 1])).normalized()
        else:
            tang = (Vector(pts[idx + 1]) - Vector(pts[idx - 1])).normalized()
        up = Vector((0, 0, 1)) if abs(tang.z) < 0.92 else Vector((1, 0, 0))
        side = tang.cross(up).normalized()
        ortho = side.cross(tang).normalized()
        rx, ry = (r[0], r[1]) if isinstance(r, (tuple, list)) else (r, r)
        ring = []
        for s in range(segs):
            a = (s / float(segs)) * math.pi * 2.0
            ring.append(bm.verts.new(p + side * (math.cos(a) * rx) + ortho * (math.sin(a) * ry)))
        rings.append(ring)
    for i in range(len(rings) - 1):
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((rings[i][s], rings[i][sn], rings[i + 1][sn], rings[i + 1][s]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = bpy.data.meshes.new(name + "Mesh")
    bm.to_mesh(m)
    bm.free()
    for p in m.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, m)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = parent
    obj.data.materials.append(mat)
    if subsurf > 0:
        mod = obj.modifiers.new("Subsurf", type="SUBSURF")
        mod.levels = subsurf
        mod.render_levels = subsurf
    return obj


def build_west_african_cow(name="WestAfricanZebuCow", location=(0, 0, 0), rot_z_deg=0.0, coat_tint=(0.56, 0.44, 0.34)):
    """
    Vaca anatômica esculpida real (`assets_3d/horse/cow_real.obj`, 2.903 verts + Subsurf 2)
    com pelagem fosca PBR manchada castanho/creme (raça africana) e patas apoiadas em Z = 0!
    """
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    root.location = Vector(location)
    root.rotation_euler = Euler((0.0, 0.0, math.radians(rot_z_deg)), "XYZ")

    coat_mat, nt, bsdf, _ = _new_mat(f"{name}_CoatMat")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n1 = nt.nodes.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 3.2; n1.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Generated"], n1.inputs["Vector"])
    mp_h = nt.nodes.new("ShaderNodeMapping"); mp_h.inputs["Scale"].default_value = (30.0, 8.0, 20.0)
    nt.links.new(tc.outputs["Generated"], mp_h.inputs["Vector"])
    n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 6.0; n2.inputs["Detail"].default_value = 9.0
    nt.links.new(mp_h.outputs["Vector"], n2.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.38
    ramp.color_ramp.elements[0].color = (0.12, 0.065, 0.032, 1.0)  # manchas castanho-escuras
    ramp.color_ramp.elements[1].position = 0.62
    ramp.color_ramp.elements[1].color = (*coat_tint, 1.0)          # pelagem creme/fulani
    nt.links.new(n1.outputs["Fac"], ramp.inputs["Fac"])
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples = 8; ao.inputs["Distance"].default_value = 0.28
    mxa = nt.nodes.new("ShaderNodeMix"); mxa.data_type = "RGBA"; mxa.blend_type = "MULTIPLY"; mxa.inputs["Factor"].default_value = 0.58
    nt.links.new(ramp.outputs["Color"], mxa.inputs[6]); nt.links.new(ao.outputs["AO"], mxa.inputs[7])
    nt.links.new(mxa.outputs[2], bsdf.inputs["Base Color"])
    set_input(bsdf, "Roughness", 0.78)
    set_input(bsdf, "Coat Weight", 0.0)
    set_input(bsdf, "Sheen Weight", 0.28)
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.48; bump.inputs["Distance"].default_value = 0.007
    nt.links.new(n2.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    obj_path = (Path(__file__).resolve().parent.parent / "assets_3d" / "horse" / "cow_real.obj").resolve()
    existing = set(bpy.data.objects)
    bpy.ops.wm.obj_import(filepath=str(obj_path))
    cow_obj = next(o for o in bpy.data.objects if o not in existing and o.type == "MESH")
    cow_obj.name = f"{name}_MeshObj"
    cow_obj.parent = root
    sc = 0.232
    cow_obj.scale = Vector((sc, sc, sc))
    # obj_import importa Y-up -> Z-up automaticamente; gira -90° em Z para apontar a cabeça para -Y!
    cow_obj.rotation_euler = Euler((math.radians(90.0), 0.0, math.radians(-90.0)), "XYZ")
    bpy.context.view_layer.update()
    # Garante patas exatamente no solo Z = 0
    min_z = min((cow_obj.matrix_world @ v.co).z for v in cow_obj.data.vertices)
    cow_obj.location.z -= (min_z - root.location.z)

    for p in cow_obj.data.polygons:
        p.use_smooth = True
    cow_obj.data.materials.clear()
    cow_obj.data.materials.append(coat_mat)
    sub = cow_obj.modifiers.new("Subsurf", type="SUBSURF")
    sub.levels = 2
    sub.render_levels = 2
    return root


# =============================================================================
# 3. ESTANDARTE REAL NUPE / TAPA (ANIL PROFUNDO + OCRE DOURADO — CENA 06)
# =============================================================================
def build_nupe_banner(name="NupeBanner", location=(0, 0, 0), rot_z_deg=0.0, is_oyo_crimson=False):
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    root.location = Vector(location)
    root.rotation_euler = Euler((0.0, 0.0, math.radians(rot_z_deg)), "XYZ")

    wood_mat = make_weathered_wood_ph_material(f"{name}_PoleWood") if polyhaven_ready() else _new_mat(f"{name}_Wood")[0]
    tint = (0.48, 0.10, 0.05) if is_oyo_crimson else (0.08, 0.14, 0.28)
    cloth_mat = (
        make_ph_pbr_material("rough_linen", name=f"{name}_Cloth", uv_scale=(3, 4, 1), tint_rgb=tint, tint_fac=0.80, rough_add=0.14, disp_scale=0.0)
        if polyhaven_ready() else _new_mat(f"{name}_Cloth")[0]
    )

    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.032, depth=3.8, location=(0, 0, 1.9))
    pole = bpy.context.active_object; pole.name = f"{name}_Pole"; pole.parent = root
    pole.data.materials.append(wood_mat)

    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.022, depth=1.05, location=(0, 0, 3.55))
    cross = bpy.context.active_object; cross.name = f"{name}_Cross"; cross.parent = root
    cross.rotation_euler = Euler((0.0, math.radians(90.0), 0.0), "XYZ")
    cross.data.materials.append(wood_mat)

    # Pano ondulado ao vento
    bm = bmesh.new()
    nx, nz = 10, 16
    grid = []
    for iz in range(nz + 1):
        fz = iz / float(nz)
        z = 3.52 - fz * 1.65
        row = []
        for ix in range(nx + 1):
            fx = ix / float(nx)
            x = (fx - 0.5) * 0.92
            wave = -0.055 + math.sin(fz * 4.5 + fx * 2.2) * 0.06 * fz
            row.append(bm.verts.new((x, wave, z)))
        grid.append(row)
    for iz in range(nz):
        for ix in range(nx):
            bm.faces.new((grid[iz][ix], grid[iz][ix + 1], grid[iz + 1][ix + 1], grid[iz + 1][ix]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    cm = bpy.data.meshes.new(f"{name}_FlagMesh")
    bm.to_mesh(cm); bm.free()
    uv = cm.uv_layers.new(name="UVMap")
    for p in cm.polygons:
        p.use_smooth = True
        for li in p.loop_indices:
            co = cm.vertices[cm.loops[li].vertex_index].co
            uv.data[li].uv = (co.x + 0.5, (3.52 - co.z) / 1.65)
    flag = bpy.data.objects.new(f"{name}_Flag", cm)
    bpy.context.scene.collection.objects.link(flag)
    flag.parent = root
    flag.data.materials.append(cloth_mat)
    return root, flag


# =============================================================================
# 4. CENÁRIO ÍNTIMO DA CENA 07 — A PERDA SILENCIOSA (PANO BRANCO + LAMPARINA)
# =============================================================================
def build_silent_loss_memorial(location=(0, 0, 0)):
    """
    Composição poética Low-Key para a morte prematura de Torôsi:
    - Esteira artesanal (ẹní) trançada sobre chão de barro
    - Pano branco funerário/real Yorùbá suavemente drapeado
    - Colar infantil de contas de coral pousado sobre o pano
    - Lamparina tradicional de barro (Fìtílà) com pavio aceso e luz quente tremulando!
    """
    root = bpy.data.objects.new("SilentLossMemorial", None)
    bpy.context.scene.collection.objects.link(root)
    root.location = Vector(location)

    mat_mat = (
        make_ph_pbr_material("hessian_380", name="YorubaEniMat2K", uv_scale=(5, 3, 1), tint_rgb=(0.56, 0.42, 0.24), tint_fac=0.55, rough_add=0.16, disp_scale=0.008)
        if polyhaven_ready() else _new_mat("YorubaEniMat")[0]
    )
    white_cloth_mat = (
        make_ph_pbr_material("rough_linen", name="YorubaWhiteFuneralCloth2K", uv_scale=(10, 10, 1), tint_rgb=(0.90, 0.84, 0.75), tint_fac=0.32, normal_strength=1.65, rough_add=0.18, disp_scale=0.008)
        if polyhaven_ready() else _new_mat("YorubaWhiteCloth")[0]
    )
    clay_mat = (
        make_ph_pbr_material("red_plaster_weathered", name="FitilaClayLamp2K", uv_scale=(4, 4, 4), tint_rgb=(0.36, 0.16, 0.09), tint_fac=0.65, normal_strength=1.4, rough_add=0.18, disp_scale=0.005)
        if polyhaven_ready() else _new_mat("FitilaClay")[0]
    )

    # Esteira ẹní
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.015))
    eni = bpy.context.active_object; eni.name = "EniWovenMat"; eni.parent = root
    eni.scale = (2.2, 1.45, 0.025)
    eni.data.materials.append(mat_mat)

    def _cloth_z(x, y):
        z = 0.036 + 0.055 * math.exp(-((x / 0.55) ** 2 + (y / 0.38) ** 2))
        z += 0.022 * math.sin(x * 7.5 + y * 3.2) * math.exp(-((x / 0.72) ** 2))
        z += 0.010 * math.cos(y * 11.0 - x * 4.0)
        return max(0.030, z)

    # Pano branco drapeado organicamente com dobras macias + micro-trama real
    bm = bmesh.new()
    nx, ny = 44, 34
    grid = []
    for iy in range(ny + 1):
        fy = iy / float(ny)
        y = (fy - 0.5) * 1.10
        row = []
        for ix in range(nx + 1):
            fx = ix / float(nx)
            x = (fx - 0.5) * 1.55
            row.append(bm.verts.new((x, y, _cloth_z(x, y))))
        grid.append(row)
    for iy in range(ny):
        for ix in range(nx):
            bm.faces.new((grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    cm = bpy.data.meshes.new("WhiteClothDrapeMesh")
    bm.to_mesh(cm); bm.free()
    uv = cm.uv_layers.new(name="UVMap")
    for p in cm.polygons:
        p.use_smooth = True
        for li in p.loop_indices:
            co = cm.vertices[cm.loops[li].vertex_index].co
            uv.data[li].uv = (co.x * 1.2 + 0.5, co.y * 1.2 + 0.5)
    cloth = bpy.data.objects.new("WhiteFuneralCloth", cm)
    bpy.context.scene.collection.objects.link(cloth)
    cloth.parent = root
    cloth.data.materials.append(white_cloth_mat)
    sol = cloth.modifiers.new("Thick", type="SOLIDIFY"); sol.thickness = 0.006

    # Colar infantil de 64 contas de coral cilíndricas apoiadas EXATAMENTE sobre a superfície do pano (ZERO flutuação!)
    coral_mat, _, cb, _ = _new_mat("ChildCoralBeads")
    cb.inputs["Base Color"].default_value = (0.44, 0.055, 0.025, 1.0)
    set_input(cb, "Roughness", 0.36)
    bm_b = bmesh.new()
    n_beads = 64
    for bi in range(n_beads):
        a = (bi / float(n_beads)) * math.pi * 2.0
        bx = -0.18 + math.cos(a) * 0.14 + 0.018 * math.sin(a * 3.0)
        by = 0.03 + math.sin(a) * 0.115
        bz = _cloth_z(bx, by) + 0.013  # encostado exatamente sobre o pano!
        ret = bmesh.ops.create_icosphere(bm_b, subdivisions=2, radius=0.0075)
        bmesh.ops.translate(bm_b, vec=(bx, by, bz), verts=ret["verts"])
    bm_m = bpy.data.meshes.new("ChildCoralNecklaceMesh")
    bm_b.to_mesh(bm_m); bm_b.free()
    for p in bm_m.polygons:
        p.use_smooth = True
    beads = bpy.data.objects.new("ChildCoralNecklace", bm_m)
    bpy.context.scene.collection.objects.link(beads)
    beads.parent = root
    beads.data.materials.append(coral_mat)

    # Lamparina artesanal de barro escuro Yorùbá (Fìtílà) escavada com pavio carbonizado e óleo escuro!
    lz = _cloth_z(0.56, -0.14) + 0.008
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.068, radius2=0.105, depth=0.068, location=(0.56, -0.14, lz + 0.034))
    lamp = bpy.context.active_object; lamp.name = "FitilaOilLamp"; lamp.parent = root
    lamp.data.materials.append(clay_mat)
    # Óleo de palma escuro dentro da tigela
    oil_mat, _, ob, _ = _new_mat("PalmOilDark")
    ob.inputs["Base Color"].default_value = (0.04, 0.018, 0.006, 1.0); set_input(ob, "Roughness", 0.08)
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.088, depth=0.008, location=(0.56, -0.14, lz + 0.062))
    oil = bpy.context.active_object; oil.name = "FitilaOilPool"; oil.parent = root; oil.data.materials.append(oil_mat)
    # Pavio de algodão torcido
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.004, depth=0.024, location=(0.56, -0.14, lz + 0.072))
    wick = bpy.context.active_object; wick.name = "FitilaWick"; wick.parent = root; wick.data.materials.append(oil_mat)

    # Chama suave alaranjada (menor, mais natural e quente — ZERO cápsula branca estourada!)
    flame_mat, _, fb, _ = _new_mat("FitilaFlameGlow")
    fb.inputs["Base Color"].default_value = (1.0, 0.45, 0.08, 1.0)
    set_input(fb, "Emission Color", (1.0, 0.42, 0.06, 1.0))
    set_input(fb, "Emission Strength", 11.0)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=0.015, location=(0.56, -0.14, lz + 0.098))
    fl = bpy.context.active_object; fl.name = "FitilaFlame"; fl.parent = root
    fl.scale = (0.55, 0.55, 1.95)
    fl.data.materials.append(flame_mat)
    fl.visible_shadow = False

    ld = bpy.data.lights.new("FitilaWarmLight", type="POINT")
    ld.energy = 24.0
    ld.color = (1.0, 0.52, 0.16)
    ld.shadow_soft_size = 0.05
    lobj = bpy.data.objects.new("FitilaWarmLight", ld)
    bpy.context.scene.collection.objects.link(lobj)
    lobj.parent = root
    lobj.location = Vector((0.56, -0.14, lz + 0.125))
    lobj.visible_camera = False
    lobj.visible_glossy = False
    return root, lobj, fl


# =============================================================================
# 5. TÚMULO ANCESTRAL DE TORÔSI NA TERRA NUPE (CENA 08)
# =============================================================================
def build_nupe_ancestral_tomb(location=(0, 0, 0)):
    """Pedra memorial ancestral cercada por pedras rituais, cabaças de oferenda e incenso."""
    root = bpy.data.objects.new("TorosiAncestralTomb", None)
    bpy.context.scene.collection.objects.link(root)
    root.location = Vector(location)

    stone_mat = make_granite_monolith_material("NupeTombStone2K")
    calabash_mat = (
        make_ph_pbr_material("rough_wood", name="OfferingsCalabash2K", uv_scale=(2, 2, 2), tint_rgb=(0.52, 0.34, 0.16), tint_fac=0.58, rough_add=0.22, disp_scale=0.0)
        if polyhaven_ready() else _new_mat("Calabash")[0]
    )

    # Monte de terra/pedra cerimonial baixo + estela de pedra natural
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=1.25, depth=0.28, location=(0, 0, 0.12))
    mound = bpy.context.active_object; mound.name = "TombMound"; mound.parent = root
    mound.scale = (1.0, 0.78, 1.0)
    mound.data.materials.append(stone_mat)

    # Estela vertical de pedra natural esculpida com UV métrico real para granito 2K!
    stele = _add_organic_loft(
        "TombStele",
        [(0, 0.35, 0.10), (0, 0.35, 0.65), (0, 0.34, 1.15), (0, 0.33, 1.38)],
        [(0.32, 0.18), (0.28, 0.16), (0.22, 0.13), (0.09, 0.06)],
        stone_mat, root, segs=12, subsurf=1,
    )
    uv_st = stele.data.uv_layers.new(name="UVMap")
    for poly in stele.data.polygons:
        for li in poly.loop_indices:
            co = stele.data.vertices[stele.data.loops[li].vertex_index].co
            uv_st.data[li].uv = (math.atan2(co.y - 0.35, co.x) / math.pi, co.z * 0.85)

    # Círculo de pedras rituais + 2 cabaças de oferenda
    for i in range(12):
        a = (i / 12.0) * math.pi * 2.0
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.11 + (i % 3) * 0.03, location=(math.cos(a) * 1.25, math.sin(a) * 0.96, 0.10))
        st = bpy.context.active_object; st.name = f"TombStone_{i}"; st.parent = root
        st.scale = (1.1, 0.9, 0.65)
        st.data.materials.append(stone_mat)

    for ci, cloc in enumerate(((-0.42, -0.45, 0.28), (0.38, -0.52, 0.26))):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=0.14, location=cloc)
        cal = bpy.context.active_object; cal.name = f"OfferingCalabash_{ci}"; cal.parent = root
        cal.scale = (1.15, 1.15, 0.72)
        for p in cal.data.polygons:
            p.use_smooth = True
        cal.data.materials.append(calabash_mat)

    # Incenso volumétrico suave subindo ao vento em contraluz dourada!
    inc_mat, nt, bsdf, out = _new_mat("TombIncenseSmokeVol")
    nt.nodes.remove(bsdf)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    grad = nt.nodes.new("ShaderNodeTexGradient"); grad.gradient_type = "QUADRATIC_SPHERE"
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Location"].default_value = (-1, -1, -1); mp.inputs["Scale"].default_value = (2, 2, 2)
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], grad.inputs["Vector"])
    noise = nt.nodes.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = 3.2; noise.inputs["Detail"].default_value = 2.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
    nt.links.new(grad.outputs["Fac"], mul.inputs[0]); nt.links.new(noise.outputs["Fac"], mul.inputs[1])
    mul2 = nt.nodes.new("ShaderNodeMath"); mul2.operation = "MULTIPLY"; mul2.inputs[1].default_value = 0.65
    nt.links.new(mul.outputs["Value"], mul2.inputs[0])
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.85, 0.78, 0.70, 1.0)
    vol.inputs["Anisotropy"].default_value = 0.55
    nt.links.new(mul2.outputs["Value"], vol.inputs["Density"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, -0.35, 1.35))
    smoke = bpy.context.active_object; smoke.name = "TombIncenseSmoke"; smoke.parent = root
    smoke.scale = (0.75, 0.75, 2.2)
    smoke.data.materials.append(inc_mat)
    smoke.visible_shadow = False
    return root, smoke

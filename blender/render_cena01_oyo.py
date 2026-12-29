"""
Cena 01 Oficial em Blender + Cycles — As Ruínas de Ọ̀yọ́-Ilé (0 s -> 18 s).
Consulta o estilo.md antes de criar:
- Paleta bipolar quente laterita/savana (#7A442E, #856B56, #F2CFA8 a ~4.076 K) x horizonte azul-ardósia (#4B627A)
- Sol rasante 21° (azimute 48°), neblina/poeira volumétrica (VolumeScatter), AgX Low/Mid-Key
- Lê exatamente scenes/cena01_oyo_ile/camera.json exportado pelo Animatic Three.js!

Uso:
  blender --factory-startup -b -P blender/render_cena01_oyo.py -- \
    --camera scenes/cena01_oyo_ile/camera.json \
    --out-dir output/cena01_oyo_stills \
    --quality still-low \
    --frames 60,204,372
"""
import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bmesh
import bpy
from mathutils import Euler, Vector

from assets_oyo import (
    build_aafin_portico,
    build_carved_opon_pillar,
    build_ruined_odi_wall,
)
from cycles_utils import aim_camera, apply_estilo_md_world, configure_cycles, reset_scene
from materials_oyo import (
    make_carved_iroko_wood_material,
    make_granite_hill_material,
    make_laterite_mud_material,
    make_savannah_earth_material,
    make_thatch_or_grass_material,
)


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--camera", default="scenes/cena01_oyo_ile/camera.json")
    p.add_argument("--out-dir", default="output/cena01_oyo_frames")
    p.add_argument("--quality", choices=["still-low", "video-low", "final", "final-1080p"], default="still-low")
    p.add_argument("--samples", type=int, default=None)
    p.add_argument("--frames", default=None)
    p.add_argument("--start-frame", type=int, default=None)
    p.add_argument("--end-frame", type=int, default=None)
    return p.parse_args(argv)


def _eval_terrain_z(x, y):
    # Planície suavemente ondulada da savana de Old Oyo, quase plana na zona das ruínas (-20..+30)
    base = math.sin(x * 0.055) * 0.45 + math.cos(y * 0.048) * 0.42 + math.sin((x - y) * 0.14) * 0.16
    # Suaviza ao redor da muralha principal (x in [-12,12], y in [-8,8])
    flat_mask = 1.0 - 0.72 * math.exp(-((x / 18.0) ** 2 + (y / 14.0) ** 2))
    hill_rise = max(0.0, (y - 42.0) * 0.24)
    return base * flat_mask + hill_rise


def _build_savannah_tree(name, loc, scale, trunk_mat, foliage_mat, seed=0):
    """Acácia oeste-africana realista: galhos finos ramificados + centenas de folhinhas orgânicas (ZERO almofada!)."""
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    root.location = Vector(loc)
    root.scale = (scale, scale, scale)
    root.rotation_euler = Euler((0.0, 0.0, seed * 1.15), "XYZ")

    # Tronco retorcido + 6 galhos principais + sub-galhos abertos em guarda-chuva
    branches = [
        [(0, 0, -0.25, 1, 0.30), (0.18, 0.08, 1.4, 1, 0.22), (0.05, 0.14, 2.7, 1, 0.16), (-0.85, 0.45, 4.1, 1, 0.09), (-2.1, 0.85, 4.95, 1, 0.035)],
        [(0.05, 0.14, 2.5, 1, 0.16), (0.95, -0.25, 3.8, 1, 0.095), (2.25, -0.75, 4.85, 1, 0.035)],
        [(0.08, 0.10, 2.4, 1, 0.14), (-0.35, -1.05, 3.7, 1, 0.085), (-0.85, -2.15, 4.75, 1, 0.030)],
        [(0.04, 0.12, 2.6, 1, 0.14), (0.45, 1.25, 3.9, 1, 0.080), (0.95, 2.35, 4.85, 1, 0.030)],
        [(-0.85, 0.45, 4.1, 1, 0.075), (-1.45, -0.65, 4.85, 1, 0.025)],
        [(0.95, -0.25, 3.8, 1, 0.070), (1.65, 0.95, 4.80, 1, 0.025)],
        [(0.05, 0.14, 2.8, 1, 0.11), (-0.15, 0.20, 4.35, 1, 0.06), (0.10, -0.10, 5.25, 1, 0.022)],
    ]
    for bi, pts in enumerate(branches):
        c = bpy.data.curves.new(f"{name}_B{bi}", type="CURVE")
        c.dimensions = "3D"
        c.bevel_depth = 1.0
        c.bevel_resolution = 4
        c.use_fill_caps = True
        sp = c.splines.new("NURBS")
        sp.points.add(len(pts) - 1)
        for pi, (x, y, z, w, r) in enumerate(pts):
            sp.points[pi].co = (x, y, z, w)
            sp.points[pi].radius = r
        sp.use_endpoint_u = True
        o = bpy.data.objects.new(f"{name}_B{bi}", c)
        bpy.context.scene.collection.objects.link(o)
        o.parent = root
        o.data.materials.append(trunk_mat)

    # Copa aérea de acácia feita de ~320 raminhos/clusters individuais de folhas miúdas (filtra luz real do Cycles!)
    bm_leaf = bmesh.new()
    canopy_centers = [
        (-2.0, 0.75, 5.05, 1.55, 1.35, 0.42),
        (2.15, -0.65, 4.95, 1.65, 1.40, 0.42),
        (-0.80, -2.0, 4.85, 1.45, 1.30, 0.38),
        (0.85, 2.15, 4.95, 1.45, 1.30, 0.38),
        (0.05, 0.05, 5.35, 1.95, 1.75, 0.48),
        (-1.35, -0.60, 4.95, 1.30, 1.20, 0.35),
        (1.55, 0.85, 4.90, 1.30, 1.20, 0.35),
    ]
    for ci, (cx, cy, cz, rx, ry, rz) in enumerate(canopy_centers):
        for li in range(48):
            h1 = ((li * 73 + ci * 31 + seed * 19) % 1000) / 1000.0
            h2 = ((li * 157 + ci * 59 + seed * 41) % 1000) / 1000.0
            h3 = ((li * 241 + ci * 83 + seed * 13) % 1000) / 1000.0
            ang = h1 * math.pi * 2.0
            rr = math.sqrt(h2)
            lx = cx + math.cos(ang) * rx * rr
            ly = cy + math.sin(ang) * ry * rr
            lz = cz + (h3 - 0.5) * 2.0 * rz * (1.0 - 0.45 * rr)
            # Pequeno raminho em cruz de 2 folhas alongadas (~0,34 m x 0,14 m) com inclinação orgânica
            yaw = h2 * math.pi * 2.0
            pitch = (h3 - 0.5) * 0.7
            for cross in (0.0, 1.15):
                a = yaw + cross
                ca, sa = math.cos(a), math.sin(a)
                L = 0.24 + (li % 4) * 0.055
                W = 0.095 + (li % 3) * 0.025
                dz = math.sin(pitch) * L
                v0 = bm_leaf.verts.new((lx - ca * L, ly - sa * L, lz - dz))
                v1 = bm_leaf.verts.new((lx - sa * W, ly + ca * W, lz + 0.03))
                v2 = bm_leaf.verts.new((lx + ca * L, ly + sa * L, lz + dz))
                v3 = bm_leaf.verts.new((lx + sa * W, ly - ca * W, lz - 0.02))
                bm_leaf.faces.new((v0, v1, v2, v3))

    lm = bpy.data.meshes.new(f"{name}_AcaciaLeaves")
    bm_leaf.to_mesh(lm)
    bm_leaf.free()
    lobj = bpy.data.objects.new(f"{name}_AcaciaLeaves", lm)
    bpy.context.scene.collection.objects.link(lobj)
    lobj.parent = root
    lobj.data.materials.append(foliage_mat)


def build_oyo_ile_ruins_world(scene):
    earth_mat = make_savannah_earth_material("OyoSceneLateriteEarth")
    granite_mat = make_granite_hill_material("OkeAjakaGranite")
    mud_ruin = make_laterite_mud_material("OyoSceneRuinMud", ruined=True)
    wood_mat = make_carved_iroko_wood_material("OyoSceneDeadWood", polished_patina=False)
    grass_mat = make_thatch_or_grass_material("OyoSceneDryGrass", dry=True)
    foliage_mat = make_thatch_or_grass_material("OyoSceneAcaciaCanopy", dry=False)

    # 1. TERRENO EXTENSO DE SAVANA E TERRA VERMELHA (320 m x 320 m — sem borda de plano no horizonte!)
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=140, y_segments=140, size=160.0)
    for v in bm.verts:
        wx = v.co.x
        wy = v.co.y + 30.0
        v.co = Vector((wx, wy, _eval_terrain_z(wx, wy)))
    tm = bpy.data.meshes.new("OyoSavannahTerrainMesh")
    bm.to_mesh(tm)
    bm.free()
    terr = bpy.data.objects.new("OyoSavannahTerrain", tm)
    bpy.context.scene.collection.objects.link(terr)
    terr.data.materials.append(earth_mat)
    for p in terr.data.polygons:
        p.use_smooth = True

    # 2. MURALHA PRINCIPAL ODÌ EM RUÍNAS + RAÍZES GIGANTES RETORCIDAS (alvo dos Planos 1 e 2!)
    build_ruined_odi_wall(location=(0.0, 0.0, _eval_terrain_z(0.0, 0.0) - 0.15), with_roots=True, seed=0)

    # 3. EXTENSÕES CONCÊNTRICAS DAS MURALHAS ODÌ (únicas por seed, SEM clonar as raízes da muralha principal!)
    extra_walls = [
        ((-15.5, 4.5, 0.0), 16.0, 0.92),
        ((15.5, 3.8, 0.0), -18.0, 0.88),
        ((-26.0, 15.0, 0.0), 68.0, 0.85),
        ((26.5, 14.0, 0.0), -64.0, 0.85),
        ((-14.0, 26.5, 0.0), 12.0, 0.95),
        ((12.5, 27.2, 0.0), -10.0, 0.90),
        ((0.0, 34.0, 0.0), 4.0, 1.05),
    ]
    for idx, (loc, rz_deg, sc) in enumerate(extra_walls):
        z0 = _eval_terrain_z(loc[0], loc[1]) - 0.20
        w = build_ruined_odi_wall(location=(loc[0], loc[1], z0), with_roots=False, seed=idx + 1)
        w.name = f"OdiPerimeter_{idx}"
        w.rotation_euler = Euler((0.0, 0.0, math.radians(rz_deg)), "XYZ")
        w.scale = (sc, sc, sc * 0.92)

    # Vestígios do pátio do antigo Palácio Real Ààfin no interior das muralhas (y_bl = 16 m)
    # Paredes lateríticas semi-ruídas + pilares esculpidos Opón ainda de pé ou tombados!
    aafin_z = _eval_terrain_z(0.0, 16.0) - 0.1
    for px, py, rot_x, rot_y in (
        (-5.2, 14.2, 0.0, 0.06),
        (-1.8, 14.2, 0.0, -0.04),
        (1.9, 14.2, 0.08, 0.05),
        (5.1, 14.5, 1.48, 0.35),  # pilar tombado na terra vermelha!
    ):
        p = build_carved_opon_pillar(f"RuinedOpon_{px:.1f}", height=3.1, mat=wood_mat, loc=(px, py, aafin_z))
        p.rotation_euler = Euler((rot_x, rot_y, 0.4), "XYZ")

    # Fundações retangulares do impluvium do Ààfin (visíveis na panorâmica do Plano 3!)
    for idx, (fx, fy, sx, sy, sz) in enumerate((
        (0.0, 17.8, 14.0, 1.1, 2.8),
        (-7.2, 13.8, 1.1, 8.8, 2.2),
        (7.2, 13.8, 1.1, 8.8, 1.9),
        (-3.5, 9.6, 5.5, 0.9, 1.2),
        (3.8, 9.6, 5.2, 0.9, 1.4),
    )):
        bm_f = bmesh.new()
        bmesh.ops.create_cube(bm_f, size=1.0)
        bmesh.ops.subdivide_edges(bm_f, edges=bm_f.edges[:], cuts=4, use_grid_fill=True)
        for v in bm_f.verts:
            eros = math.sin(v.co.x * 7.0 + idx) * 0.16 if v.co.z > 0 else 0.0
            v.co = Vector((v.co.x * sx, v.co.y * sy, (v.co.z + 0.5) * (sz + eros)))
        fm = bpy.data.meshes.new(f"AafinRuinWall_{idx}")
        bm_f.to_mesh(fm)
        bm_f.free()
        fo = bpy.data.objects.new(f"AafinRuinWall_{idx}", fm)
        bpy.context.scene.collection.objects.link(fo)
        fo.location = Vector((fx, fy, _eval_terrain_z(fx, fy) - 0.15))
        fo.data.materials.append(mud_ruin)
        for p in fo.data.polygons:
            p.use_smooth = True

    # 4. COLINAS DE GRANITO (ÒKÈ AJAKA) EM ALTA RESOLUÇÃO GEOLÓGICA (ZERO facetas low-poly!)
    hills = [
        ((0.0, 74.0, 9.0), (28.0, 15.0, 17.0), 0.18),
        ((-36.0, 68.0, 6.5), (22.0, 13.0, 13.0), -0.35),
        ((35.0, 70.0, 7.0), (24.0, 14.0, 14.0), 0.42),
        ((-14.0, 60.0, 4.0), (13.0, 9.0, 7.8), 0.8),
        ((18.0, 62.0, 4.4), (14.0, 9.5, 8.6), -0.6),
        ((62.0, 78.0, 5.5), (26.0, 15.0, 11.5), 0.25),
        ((-62.0, 76.0, 5.0), (24.0, 14.0, 10.5), -0.22),
    ]
    for hi, (loc, sc, rz) in enumerate(hills):
        bm_h = bmesh.new()
        bmesh.ops.create_icosphere(bm_h, subdivisions=5, radius=1.0)
        for v in bm_h.verts:
            # Estratos graníticos suaves + cristas erodidas (sem triângulos pontudos!)
            strata = 0.06 * math.sin(v.co.z * 11.0 + v.co.x * 2.5 + hi)
            ridge = 0.14 * math.sin(v.co.x * 3.2 + hi) * math.cos(v.co.y * 2.9 - hi * 0.7)
            crag = 0.045 * math.cos((v.co.x + v.co.y) * 7.5 + hi)
            f = 1.0 + ridge + strata + crag
            v.co = Vector((v.co.x * sc[0] * f, v.co.y * sc[1] * f, v.co.z * sc[2] * f))
        hm = bpy.data.meshes.new(f"OkeAjakaHill_{hi}")
        bm_h.to_mesh(hm)
        bm_h.free()
        ho = bpy.data.objects.new(f"OkeAjakaHill_{hi}", hm)
        bpy.context.scene.collection.objects.link(ho)
        ho.location = Vector(loc)
        ho.rotation_euler = Euler((0, 0, rz), "XYZ")
        ho.data.materials.append(granite_mat)
        for p in ho.data.polygons:
            p.use_smooth = True

    # 5. ÁRVORES DE SAVANA / ACÁCIAS SECAS CERCANDO AS RUÍNAS (com variação natural!)
    tree_spots = [
        (-13.0, -7.5, 1.15), (12.5, -6.5, 1.05), (-22.0, 8.0, 1.35),
        (21.0, 11.0, 1.25), (-8.5, 22.0, 1.10), (13.0, 21.0, 1.30),
        (-28.0, 28.0, 1.45), (27.0, 30.0, 1.40), (3.5, 42.0, 1.35),
    ]
    for ti, (tx, ty, ts) in enumerate(tree_spots):
        _build_savannah_tree(
            f"SavannahTree_{ti}", (tx, ty, _eval_terrain_z(tx, ty) - 0.1), ts, wood_mat, foliage_mat, seed=ti + 1
        )

    # 6. CAMPO DENSO DE CAPIM ALTO DA SAVANA ("engolida pelo mato alto" — 950 touceiras ricas!)
    bm_g = bmesh.new()
    for tuft in range(950):
        r1 = ((tuft * 73 + 19) % 1000) / 1000.0
        r2 = ((tuft * 197 + 41) % 1000) / 1000.0
        # 55% adensado no corredor frontal da câmera (-22..-1 m) para Plano 1 exuberante!
        if tuft < 520:
            tx = (r1 - 0.5) * 26.0
            ty = -21.5 + r2 * 22.0
        else:
            tx = (r1 - 0.5) * 58.0
            ty = -14.0 + r2 * 56.0
        # Mantém trilha estreita irregular de terra vermelha no eixo central do Plano 1
        trail_x = math.sin(ty * 0.25) * 0.55
        if abs(tx - trail_x) < 1.05 and -18.0 < ty < -2.5:
            tx += 1.35 if (tx - trail_x) >= 0 else -1.35
        tz = _eval_terrain_z(tx, ty)
        n_blades = 11 if tuft < 520 else 7
        for blade in range(n_blades):
            ang = (blade / n_blades) * math.pi * 2.0 + tuft * 0.37
            h = 0.55 + ((tuft * 7 + blade * 13) % 12) * 0.095
            lean = 0.24 + (blade % 5) * 0.11
            bx = tx + math.cos(ang) * 0.18
            by = ty + math.sin(ang) * 0.18
            # Brisa suave da savana inclinada para +X
            dx = math.cos(ang) * lean + 0.14
            dy = math.sin(ang) * lean
            px = -math.sin(ang) * 0.018
            py = math.cos(ang) * 0.018
            v0 = bm_g.verts.new((bx - px, by - py, tz - 0.05))
            v1 = bm_g.verts.new((bx + px, by + py, tz - 0.05))
            v2 = bm_g.verts.new((bx + dx * 0.52 + px * 0.45, by + dy * 0.52 + py * 0.45, tz + h * 0.62))
            v3 = bm_g.verts.new((bx + dx * 0.52 - px * 0.45, by + dy * 0.52 - py * 0.45, tz + h * 0.62))
            v4 = bm_g.verts.new((bx + dx, by + dy, tz + h))
            bm_g.faces.new((v0, v1, v2, v3))
            bm_g.faces.new((v3, v2, v4))
    gm = bpy.data.meshes.new("SavannahTallGrassField")
    bm_g.to_mesh(gm)
    bm_g.free()
    gobj = bpy.data.objects.new("SavannahTallGrassField", gm)
    bpy.context.scene.collection.objects.link(gobj)
    gobj.data.materials.append(grass_mat)


def main():
    args = parse_args()
    cam_path = Path(args.camera).resolve()
    cam_json = json.loads(cam_path.read_text(encoding="utf-8"))
    frames_by_num = {f["frame"]: f for f in cam_json["frames"]}

    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.frames:
        target_frames = [int(x.strip()) for x in args.frames.split(",") if x.strip()]
    elif args.start_frame is not None and args.end_frame is not None:
        target_frames = list(range(args.start_frame, args.end_frame + 1))
    else:
        target_frames = [60, 204, 372]  # 1 foto de controle por plano!

    # Constrói o mundo de Ọ̀yọ́-Ilé UMA única vez e move só a câmera por frame (muito rápido!)
    scene = reset_scene()
    configure_cycles(scene, quality=args.quality, samples=args.samples, exposure=-0.35)
    # Luz rasante lateral-frontal de estilo.md (sol 20°, azimute 124° = ~56° fora do eixo da câmera!)
    # Esculpe o barro rachado, as raízes gigantes do Plano 2 e projeta sombras diagonais longas!
    apply_estilo_md_world(scene, sun_elev_deg=20.0, sun_azim_deg=124.0, add_volumetric_fog=True)
    build_oyo_ile_ruins_world(scene)

    cam_data = bpy.data.cameras.new("OyoScene01Cam")
    cam_obj = bpy.data.objects.new("OyoScene01Cam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    for fnum in target_frames:
        if fnum not in frames_by_num:
            raise ValueError(f"Frame {fnum} não existe em {cam_path}")
        fd = frames_by_num[fnum]
        aim_camera(
            cam_obj,
            location=fd["pos_blender"],
            target=fd["target_blender"],
            focal_mm=fd["focal_mm"],
            sensor_width=36.0,
            roll_deg=fd.get("roll_deg", 0.0),
        )
        out_file = out_dir / f"frame_{fnum:06d}.png"
        print(f"[Cycles:{args.quality}] Cena 01 frame {fnum} (t={fd['t']:.2f}s, {fd['shot']}) -> {out_file}", flush=True)
        scene.render.filepath = str(out_file)
        bpy.ops.render.render(write_still=True)
        print(f"[Cycles] OK frame {fnum}", flush=True)


if __name__ == "__main__":
    main()

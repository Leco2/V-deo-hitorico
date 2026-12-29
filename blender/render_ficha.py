"""
Renderiza qualquer uma das 3 fichas técnicas do projeto em Blender + Cycles com LUZ NEUTRA 5500K
e 4 ângulos padronizados: 1) Frente, 2) Lateral, 3) Costas e 4) Bem de Perto (close-up de textura).

Uso:
  blender --factory-startup -b -P blender/render_ficha.py -- --asset creature --quality still-low --out fichas/criatura/ficha-criatura-cycles.png
  blender --factory-startup -b -P blender/render_ficha.py -- --asset raft     --quality still-low --out fichas/balsa/ficha-balsa-cycles.png
  blender --factory-startup -b -P blender/render_ficha.py -- --asset ocean    --quality still-low --out fichas/mar/ficha-mar-cycles.png
"""
import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bpy
from mathutils import Vector

from assets import build_creature, build_hero_eye_rig, build_ocean, build_raft
from cycles_utils import aim_camera, apply_neutral_studio_world, configure_cycles, reset_scene


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--asset", choices=["creature", "raft", "ocean"], default="creature")
    p.add_argument("--quality", default="still-low")
    p.add_argument("--samples", type=int, default=None)
    p.add_argument("--tile-w", type=int, default=640)
    p.add_argument("--tile-h", type=int, default=360)
    p.add_argument("--out", required=True)
    return p.parse_args(argv)


def add_neutral_floor(z_level=-5.6):
    bpy.ops.mesh.primitive_plane_add(size=240.0, location=(0.0, 0.0, z_level))
    floor = bpy.context.active_object
    mat = bpy.data.materials.new("NeutralFloor")
    if hasattr(mat, "use_nodes"):
        mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.19, 0.20, 0.21, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.92
    floor.data.materials.append(mat)
    return floor


def render_4_views(scene, cam_obj, views, tmp_dir):
    paths = []
    for idx, v in enumerate(views):
        aim_camera(
            cam_obj,
            location=v["loc"],
            target=v["target"],
            focal_mm=v.get("focal", 50.0),
            ortho_scale=v.get("ortho", None),
        )
        out_p = str(tmp_dir / f"view_{idx}.png")
        scene.render.filepath = out_p
        bpy.ops.render.render(write_still=True)
        paths.append((v["label"], out_p))
    return paths


def main():
    args = parse_args()
    out_path = Path(args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_dir = out_path.parent / f".tmp_{args.asset}"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    scene = reset_scene()
    preset = configure_cycles(
        scene,
        quality=args.quality,
        width=args.tile_w,
        height=args.tile_h,
        samples=args.samples or (24 if args.quality == "still-low" else 64),
    )
    apply_neutral_studio_world(scene)

    cam_data = bpy.data.cameras.new("FichaCam")
    cam_obj = bpy.data.objects.new("FichaCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    if args.asset == "creature":
        add_neutral_floor(z_level=-5.8)
        build_creature(wet=False, subdiv=preset["subdiv"], location=(0, 0, 0), rot_z_deg=0)
        # Balsa de 3,5 m à frente para referência visual real dos 40 m
        build_raft(location=(0.0, -33.0, -5.65), rot_z_deg=0)
        views = [
            {"label": "1. FRENTE (LARGURA 40m vs BALSA 3.5m)", "loc": (0, -78, 3.6), "target": (0, 0, 3.6), "ortho": 48.0},
            {"label": "2. LATERAL / PERFIL (EMERSAO 13m)", "loc": (82, 4, 3.6), "target": (0, 4, 3.6), "ortho": 76.0},
            {"label": "3. COSTAS (BACK 40m)", "loc": (0, 82, 3.6), "target": (0, 0, 3.6), "ortho": 48.0},
            # 4º ângulo igual ao vídeo BARO: BEM DE PERTO na pele cinza clara (dobras + rugas + poros + cicatrizes)!
            {"label": "4. BEM DE PERTO (DOBRAS, RUGAS, POROS, CICATRIZES)", "loc": (17.5, -20.5, 6.2), "target": (6.8, -12.5, 4.2), "focal": 75.0},
        ]
    elif args.asset == "raft":
        add_neutral_floor(z_level=-0.12)
        build_raft(location=(0, 0, 0), rot_z_deg=0)
        views = [
            {"label": "1. FRENTE (BALSA 3.5m x 2.4m)", "loc": (0, -7.2, 1.3), "target": (0, 0, 1.15), "ortho": 4.4},
            {"label": "2. LATERAL / PERFIL", "loc": (7.2, 0, 1.3), "target": (0, 0, 1.15), "ortho": 5.2},
            {"label": "3. COSTAS (BACK)", "loc": (0, 7.2, 1.3), "target": (0, 0, 1.15), "ortho": 4.4},
            {"label": "4. BEM DE PERTO (MADEIRA, CORDAS, LANTERNA)", "loc": (-2.1, -2.5, 1.25), "target": (-0.25, -0.75, 0.55), "focal": 65.0},
        ]
    else:  # ocean
        build_ocean(size=90.0, subdiv=130, t=6.5, swell_amt=0.75, splash_amt=0.85, creature_y_bl=0.0, center_y=0.0)
        views = [
            {"label": "1. MAR ABERTO (ONDAS + ESPUMA)", "loc": (0, -34, 8.5), "target": (0, 0, 0.5), "focal": 35.0},
            {"label": "2. LINHA D'AGUA (ALTURA 1.15m)", "loc": (0, -28, 1.35), "target": (0, 2, 1.4), "focal": 35.0},
            {"label": "3. TOPO (COLAR DE ESPUMA 40m)", "loc": (0, -2, 56.0), "target": (0, 0, 0), "focal": 38.0},
            {"label": "4. BEM DE PERTO (MICRO-ONDAS + ESPUMA)", "loc": (8.5, -13.5, 3.2), "target": (3.0, -5.5, 0.6), "focal": 65.0},
        ]

    rendered = render_4_views(scene, cam_obj, views, tmp_dir)

    # Compõe prancha 2x2 usando apenas bpy.data.images (zero dependência externa no Python do Blender!)
    w, h = args.tile_w, args.tile_h
    sheet_w, sheet_h = w * 2, h * 2
    sheet = bpy.data.images.new("FichaSheet2x2", width=sheet_w, height=sheet_h, alpha=False)
    buf = [0.18] * (sheet_w * sheet_h * 4)

    # Posições no buffer bottom-up do Blender:
    # idx 0 (Frente): top-left  (ox=0, oy=h)
    # idx 1 (Lateral): top-right (ox=w, oy=h)
    # idx 2 (Costas): bottom-left (ox=0, oy=0)
    # idx 3 (Close-up): bottom-right (ox=w, oy=0)
    offsets = [(0, h), (w, h), (0, 0), (w, 0)]
    for idx, (_, pth) in enumerate(rendered):
        im = bpy.data.images.load(pth)
        px = list(im.pixels)
        ox, oy = offsets[idx]
        for row in range(h):
            src_start = row * w * 4
            dst_start = ((oy + row) * sheet_w + ox) * 4
            buf[dst_start:dst_start + w * 4] = px[src_start:src_start + w * 4]
        bpy.data.images.remove(im)

    sheet.pixels.foreach_set(buf)
    sheet.filepath_raw = str(out_path)
    sheet.file_format = "PNG"
    sheet.save()
    print(f"SAVED_FICHA_CYCLES: {out_path}")


if __name__ == "__main__":
    main()

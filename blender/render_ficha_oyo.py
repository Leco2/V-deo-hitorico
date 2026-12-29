"""
Renderiza as fichas técnicas 3D de Ọ̀yọ́-Ilé no Blender Cycles em LUZ NEUTRA 5500K (4 ângulos:
Frente, Lateral, Costas/Alternativo e Bem de Perto).

Uso:
  blender --factory-startup -b -P blender/render_ficha_oyo.py -- --asset arquitetura --out fichas/oyo_ile/ficha-arquitetura-cycles.png
  blender --factory-startup -b -P blender/render_ficha_oyo.py -- --asset paisagem_reliquias --out fichas/oyo_ile/ficha-paisagem-reliquias-cycles.png
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bpy
from mathutils import Vector

from assets_oyo import (
    build_aafin_portico,
    build_old_oyo_savannah_patch,
    build_ose_sango,
    build_ruined_odi_wall,
    build_samuel_johnson_book,
)
from cycles_utils import aim_camera, apply_neutral_studio_world, configure_cycles, reset_scene


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--asset", choices=["arquitetura", "paisagem_reliquias"], default="arquitetura")
    p.add_argument("--samples", type=int, default=20)
    p.add_argument("--tile-w", type=int, default=480)
    p.add_argument("--tile-h", type=int, default=270)
    p.add_argument("--out", required=True)
    return p.parse_args(argv)


def add_neutral_floor(z=0.0):
    bpy.ops.mesh.primitive_plane_add(size=200.0, location=(0.0, 0.0, z))
    fl = bpy.context.active_object
    mat = bpy.data.materials.new("NeutralStudioFloor")
    if hasattr(mat, "use_nodes"):
        mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.20, 0.21, 0.22, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.90
    fl.data.materials.append(mat)
    return fl


def compose_2x2(rendered_paths, w, h, out_path):
    sheet_w, sheet_h = w * 2, h * 2
    sheet = bpy.data.images.new("FichaOyo2x2", width=sheet_w, height=sheet_h, alpha=False)
    buf = [0.18] * (sheet_w * sheet_h * 4)
    offsets = [(0, h), (w, h), (0, 0), (w, 0)]
    for idx, pth in enumerate(rendered_paths):
        im = bpy.data.images.load(pth)
        px = list(im.pixels)
        ox, oy = offsets[idx]
        for row in range(h):
            s = row * w * 4
            d = ((oy + row) * sheet_w + ox) * 4
            buf[d:d + w * 4] = px[s:s + w * 4]
        bpy.data.images.remove(im)
    sheet.pixels.foreach_set(buf)
    sheet.filepath_raw = str(out_path)
    sheet.file_format = "PNG"
    sheet.save()


def main():
    args = parse_args()
    out_path = Path(args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_dir = out_path.parent / f".tmp_{args.asset}"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    scene = reset_scene()
    configure_cycles(scene, quality="still-low", width=args.tile_w, height=args.tile_h, samples=args.samples)
    apply_neutral_studio_world(scene)

    cam_data = bpy.data.cameras.new("OyoFichaCam")
    cam_obj = bpy.data.objects.new("OyoFichaCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    if args.asset == "arquitetura":
        add_neutral_floor(z=0.0)
        # Pórtico do Ààfin em x = -11m | Muralha Odì em ruínas em x = +11m
        build_aafin_portico(location=(-11.0, 0.0, 0.0))
        build_ruined_odi_wall(location=(11.0, 0.0, 0.0))
        views = [
            # 1. Frente do Pórtico Ààfin (pilares Opón + barro vermelho + telhado palha)
            {"loc": (-11.0, -14.0, 2.7), "target": (-11.0, 0.5, 2.6), "focal": 38.0},
            # 2. Muralha Odì em ruínas (terra vermelha + raízes gigantes + capim alto)
            {"loc": (11.0, -15.5, 2.4), "target": (11.0, 0.0, 2.1), "focal": 38.0},
            # 3. 3/4 comparativo do Pórtico Ààfin mostrando volume e beiral
            {"loc": (-19.5, -10.5, 4.2), "target": (-10.5, 0.2, 2.4), "focal": 42.0},
            # 4. BEM DE PERTO: macro da laterita rachada + pilar de madeira Iroko esculpido Opón
            {"loc": (-10.4, -4.4, 2.15), "target": (-12.5, -0.8, 1.95), "focal": 75.0},
        ]
    else:
        add_neutral_floor(z=-0.8)
        # Savana + colina Òkè Ajaka em x = -40m; Oṣé Ṣàngó em (0, 0, 0); Livro Samuel Johnson em (4.5, 0, 0)
        build_old_oyo_savannah_patch(location=(-42.0, 0.0, 0.0))
        # Pedestal neutro para as relíquias
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(2.2, 0.0, -0.4))
        ped = bpy.context.active_object
        ped.scale = (7.5, 2.8, 0.8)
        pmat = bpy.data.materials.new("Pedestal")
        if hasattr(pmat, "use_nodes"):
            pmat.use_nodes = True
        next(n for n in pmat.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (0.17, 0.18, 0.19, 1.0)
        ped.data.materials.append(pmat)

        build_ose_sango(location=(0.0, 0.0, 0.02), scale=1.0)
        build_samuel_johnson_book(location=(3.6, 0.0, 0.02), scale=1.0)

        views = [
            # 1. Paisagem Old Oyo (savana + terra vermelha + colina de granito Òkè Ajaka)
            {"loc": (-42.0, -18.0, 4.5), "target": (-42.0, 12.0, 3.2), "focal": 35.0},
            # 2. Relíquia Oṣé Ṣàngó inteira (0,62 m completa no enquadramento!)
            {"loc": (0.0, -1.68, 0.34), "target": (0.0, 0.0, 0.34), "focal": 52.0},
            # 3. Livro histórico aberto (Samuel Johnson — The History of the Yorubas)
            {"loc": (3.6, -0.68, 0.42), "target": (3.6, 0.0, 0.04), "focal": 55.0},
            # 4. BEM DE PERTO: macro das lâminas esculpidas do Oṣé Ṣàngó (madeira Iroko + ferro)
            {"loc": (0.14, -0.68, 0.46), "target": (0.0, 0.0, 0.46), "focal": 72.0},
        ]

    rendered = []
    for i, v in enumerate(views):
        aim_camera(cam_obj, location=v["loc"], target=v["target"], focal_mm=v["focal"])
        p = str(tmp_dir / f"v_{i}.png")
        scene.render.filepath = p
        bpy.ops.render.render(write_still=True)
        rendered.append(p)

    compose_2x2(rendered, args.tile_w, args.tile_h, out_path)
    print(f"SAVED_OYO_FICHA: {out_path}")


if __name__ == "__main__":
    main()

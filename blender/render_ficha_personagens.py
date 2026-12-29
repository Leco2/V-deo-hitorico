"""
Gera os arquivos .blend reutilizáveis + renderiza as fichas 3D reais em luz neutra 5500K
(4 ângulos: Frente, Lateral, Costas e Bem de Perto) no Blender Cycles para:
  1) Aláàfin Ṣàngó (Olúfìràn)
  2) Soldado / Guerreiro Ẹṣọ́ de Ọ̀yọ́

Uso:
  blender --factory-startup -b -P blender/render_ficha_personagens.py -- --char sango --out fichas/sango/ficha-sango-cycles.png --save-blend assets_3d/alaafin_sango.blend
  blender --factory-startup -b -P blender/render_ficha_personagens.py -- --char soldado_eso --out fichas/cavalaria_eso/ficha-soldado-eso-cycles.png --save-blend assets_3d/soldado_eso_oyo.blend
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bpy
from mathutils import Vector

from character_oyo import build_alaafin_sango, build_eso_soldier
from cycles_utils import aim_camera, apply_neutral_studio_world, configure_cycles, reset_scene


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--char", choices=["sango", "soldado_eso"], default="sango")
    p.add_argument("--samples", type=int, default=20)
    p.add_argument("--tile-w", type=int, default=480)
    p.add_argument("--tile-h", type=int, default=360)
    p.add_argument("--out", required=True)
    p.add_argument("--save-blend", default=None)
    return p.parse_args(argv)


def add_neutral_floor():
    bpy.ops.mesh.primitive_plane_add(size=40.0, location=(0.0, 0.0, 0.0))
    fl = bpy.context.active_object
    mat = bpy.data.materials.new("NeutralFloorChar")
    if hasattr(mat, "use_nodes"):
        mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.20, 0.21, 0.22, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.90
    fl.data.materials.append(mat)


def setup_portrait_neutral_lights(scene):
    """Luz neutra 5500K calibrada para escala humana (1,8 m — bem mais próxima que a da criatura de 40 m!)."""
    nt = scene.world.node_tree
    bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.22, 0.23, 0.24, 1.0)
    bg.inputs["Strength"].default_value = 0.72

    # Remove luzes antigas de escala 40m e coloca softboxes de estúdio humano 5500K
    for o in list(bpy.data.objects):
        if o.type == "LIGHT":
            bpy.data.objects.remove(o, do_unlink=True)

    def add_softbox(name, loc, target, energy, sx, sy):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.color = (1.0, 1.0, 1.0)
        ld.shape = "RECTANGLE"
        ld.size = sx
        ld.size_y = sy
        obj = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(obj)
        obj.location = Vector(loc)
        obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()

    add_softbox("HumanKey5500K", (2.6, -2.8, 2.4), (0, 0, 1.15), 320.0, 2.2, 2.4)
    add_softbox("HumanFill5500K", (-2.8, -2.2, 1.8), (0, 0, 1.10), 185.0, 2.6, 2.4)
    add_softbox("HumanRim5500K", (0.2, 2.8, 2.2), (0, 0, 1.25), 140.0, 2.4, 1.8)


def compose_2x2(paths, w, h, out_path):
    sw, sh = w * 2, h * 2
    sheet = bpy.data.images.new("CharSheet2x2", width=sw, height=sh, alpha=False)
    buf = [0.20] * (sw * sh * 4)
    offsets = [(0, h), (w, h), (0, 0), (w, 0)]
    for idx, pth in enumerate(paths):
        im = bpy.data.images.load(pth)
        px = list(im.pixels)
        ox, oy = offsets[idx]
        for row in range(h):
            s = row * w * 4
            d = ((oy + row) * sw + ox) * 4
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
    tmp_dir = out_path.parent / f".tmp_{args.char}"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    scene = reset_scene()
    configure_cycles(scene, quality="still-low", width=args.tile_w, height=args.tile_h, samples=args.samples)
    apply_neutral_studio_world(scene)
    setup_portrait_neutral_lights(scene)
    add_neutral_floor()

    if args.char == "sango":
        build_alaafin_sango(location=(0, 0, 0), rot_z_deg=0.0, pose="royal_idle")
        target_mid = (0.0, 0.0, 0.94)
        close_loc = (0.18, -1.18, 1.66)
        close_tgt = (0.0, 0.0, 1.59)
        dist = 4.25
    else:
        build_eso_soldier(location=(0, 0, 0), rot_z_deg=0.0, variant=0, pose="warrior_stand")
        target_mid = (0.0, 0.0, 1.48)
        close_loc = (0.22, -1.24, 1.62)
        close_tgt = (0.0, 0.0, 1.54)
        dist = 6.10

    cam_data = bpy.data.cameras.new("CharCam")
    cam_obj = bpy.data.objects.new("CharCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    if args.save_blend:
        bpath = Path(args.save_blend).resolve()
        bpath.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(bpath))
        print(f"SAVED_BLEND: {bpath}", flush=True)

    views = [
        {"loc": (0.0, -dist, target_mid[2]), "target": target_mid, "focal": 55.0},       # 1. Frente
        {"loc": (dist, 0.0, target_mid[2]), "target": target_mid, "focal": 55.0},        # 2. Lateral
        {"loc": (0.0, dist, target_mid[2]), "target": target_mid, "focal": 55.0},        # 3. Costas
        {"loc": close_loc, "target": close_tgt, "focal": 85.0},                          # 4. Bem de perto
    ]

    paths = []
    for i, v in enumerate(views):
        aim_camera(cam_obj, location=v["loc"], target=v["target"], focal_mm=v["focal"])
        p = str(tmp_dir / f"v_{i}.png")
        scene.render.filepath = p
        bpy.ops.render.render(write_still=True)
        paths.append(p)

    compose_2x2(paths, args.tile_w, args.tile_h, out_path)
    print(f"SAVED_CHAR_CYCLES: {out_path}", flush=True)


if __name__ == "__main__":
    main()

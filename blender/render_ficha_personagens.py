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
    p.add_argument("--variant", type=int, default=0)
    p.add_argument("--samples", type=int, default=20)
    p.add_argument("--tile-w", type=int, default=480)
    p.add_argument("--tile-h", type=int, default=360)
    p.add_argument("--out", required=True)
    p.add_argument("--save-blend", default=None)
    p.add_argument("--skip-sheet", action="store_true")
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
    """Iluminação esculpida de lookdev (Key lateral 3:1 + Rim de contraluz) — revela poros, cicatrizes Àbàjà e pelos 3D!"""
    nt = scene.world.node_tree
    bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.11, 0.11, 0.115, 1.0)
    bg.inputs["Strength"].default_value = 0.42

    for o in list(bpy.data.objects):
        if o.type == "LIGHT":
            bpy.data.objects.remove(o, do_unlink=True)

    def add_softbox(name, loc, target, energy, color, sx, sy):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.color = color
        ld.shape = "RECTANGLE"
        ld.size = sx
        ld.size_y = sy
        obj = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(obj)
        obj.location = Vector(loc)
        obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()

    # Key rasante lateral 48° (~4.800K) para esculpir cicatrizes, músculos, dobras de tecido e pelos!
    add_softbox("HumanKeySculpt", (3.1, -2.1, 2.3), (0, 0, 1.25), 340.0, (1.0, 0.94, 0.87), 1.3, 1.8)
    # Fill frio sutil (razão ~3.5:1 — sem lavar o rosto!)
    add_softbox("HumanFillCool", (-3.2, -2.0, 1.7), (0, 0, 1.15), 95.0, (0.82, 0.90, 1.0), 2.4, 2.2)
    # Rim light forte de contraluz para acender os pelos 3D das peles animais e recortar silhueta!
    add_softbox("HumanRimFur", (-0.8, 2.7, 2.4), (0, 0, 1.30), 280.0, (1.0, 0.90, 0.78), 1.8, 1.8)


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
        # Retrato 3/4 completo (olhos, sobrancelhas, cicatrizes Àbàjà, tranças, colares Ìlẹ̀kẹ̀ e pelugem de leopardo!)
        close_loc = (0.36, -1.16, 1.66)
        close_tgt = (0.0, -0.02, 1.60)
        dist = 4.25
    else:
        build_eso_soldier(location=(0, 0, 0), rot_z_deg=0.0, variant=args.variant, pose="warrior_stand")
        target_mid = (0.0, 0.0, 1.48)
        close_loc = (0.36, -1.18, 1.63)
        close_tgt = (0.0, -0.02, 1.56)
        dist = 6.10

    cam_data = bpy.data.cameras.new("CharCam")
    cam_obj = bpy.data.objects.new("CharCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    if args.save_blend:
        bpath = Path(args.save_blend).resolve()
        bpath.parent.mkdir(parents=True, exist_ok=True)
        for stale in (bpath.with_name(bpath.name + "@"), bpath.with_name(bpath.name + "1")):
            if stale.exists():
                try:
                    stale.unlink()
                except Exception:
                    pass
        bpy.ops.wm.save_as_mainfile(filepath=str(bpath), relative_remap=True)
        print(f"SAVED_BLEND: {bpath}", flush=True)

    if args.skip_sheet:
        return

    views = [
        {"loc": (0.0, -dist, target_mid[2]), "target": target_mid, "focal": 55.0},       # 1. Frente
        {"loc": (dist, 0.0, target_mid[2]), "target": target_mid, "focal": 55.0},        # 2. Lateral
        {"loc": (0.0, dist, target_mid[2]), "target": target_mid, "focal": 55.0},        # 3. Costas
        {"loc": close_loc, "target": close_tgt, "focal": 72.0},                          # 4. Retrato 3/4 completo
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

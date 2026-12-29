"""
Renderiza um close-up de estúdio cinematográfico do Oṣé Ṣàngó atualizado:
- Duas pedras talhadas (Ẹdun Àrá) com lascas e textura de pedra 2K real
- Amarração cruzada de couro curtido + anéis de ferro forjado arranhado
- Cabo de madeira Iroko 2K entalhado com símbolos Yorùbá, marcas de Odù e inscrição em Yorùbá!
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bpy
from mathutils import Euler, Vector

from assets_oyo import build_ose_sango
from cycles_utils import aim_camera, apply_neutral_studio_world, configure_cycles, reset_scene


def main():
    out_path = Path(sys.argv[sys.argv.index("--out") + 1]).resolve() if "--out" in sys.argv else Path("fichas/sango/ficha-ose-sango-pedra-yoruba.png").resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.parent / ".tmp_ose_hero"
    tmp.mkdir(parents=True, exist_ok=True)

    scene = reset_scene()
    configure_cycles(scene, quality="still-low", width=540, height=540, samples=24)
    apply_neutral_studio_world(scene, bg_hex=(0.08, 0.075, 0.07))

    # Substitui luzes de 40 m por iluminação de produto rasante 3/4 + contraluz dourada para destacar lascas da pedra e entalhes Yorùbá!
    for o in list(bpy.data.objects):
        if o.type == "LIGHT":
            bpy.data.objects.remove(o, do_unlink=True)

    def add_light(name, loc, tgt, energy, color, sx, sy):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.color = color
        ld.shape = "RECTANGLE"
        ld.size = sx
        ld.size_y = sy
        obj = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(obj)
        obj.location = Vector(loc)
        obj.rotation_euler = (Vector(tgt) - obj.location).to_track_quat("-Z", "Y").to_euler()

    add_light("OseKeyRaking", (0.75, -0.55, 0.62), (0, 0, 0.34), 68.0, (1.0, 0.90, 0.78), 0.45, 0.55)
    add_light("OseFillCool", (-0.85, -0.55, 0.35), (0, 0, 0.32), 20.0, (0.72, 0.84, 1.0), 0.70, 0.70)
    add_light("OseRimBack", (-0.15, 0.75, 0.65), (0, 0, 0.42), 85.0, (1.0, 0.82, 0.60), 0.60, 0.40)

    ose = build_ose_sango(location=(0, 0, 0), scale=1.0)
    # Gira o cabo para alinhar exatamente a face com "ṢÀNGÓ / KÁBÍYÈSÍ / Ọ̀YỌ́-ILÉ" voltada para a câmera (-Y)!
    ose.rotation_euler = Euler((0, 0, math.radians(-180.0)), "XYZ")

    cam_data = bpy.data.cameras.new("OseCam")
    cam_obj = bpy.data.objects.new("OseCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    # 2 ângulos lado a lado: esquerda = machado inteiro em destaque; direita = close macro nas pedras talhadas + entalhe Yorùbá!
    views = [
        {"loc": (0.0, -0.92, 0.33), "target": (0.0, 0.0, 0.32), "focal": 65.0},
        {"loc": (0.14, -0.44, 0.32), "target": (0.0, 0.0, 0.30), "focal": 72.0},
    ]
    paths = []
    for i, v in enumerate(views):
        aim_camera(cam_obj, location=v["loc"], target=v["target"], focal_mm=v["focal"])
        p = str(tmp / f"ose_{i}.png")
        scene.render.filepath = p
        bpy.ops.render.render(write_still=True)
        paths.append(p)

    # Junta lado a lado (1080x540)
    w, h = 540, 540
    sheet = bpy.data.images.new("OseSheet", width=w * 2, height=h, alpha=False)
    buf = [0.08] * (w * 2 * h * 4)
    for idx, pth in enumerate(paths):
        im = bpy.data.images.load(pth)
        px = list(im.pixels)
        ox = idx * w
        for row in range(h):
            s = row * w * 4
            d = (row * (w * 2) + ox) * 4
            buf[d:d + w * 4] = px[s:s + w * 4]
        bpy.data.images.remove(im)
    sheet.pixels.foreach_set(buf)
    sheet.filepath_raw = str(out_path)
    sheet.file_format = "PNG"
    sheet.save()
    print(f"SAVED_OSE_HERO: {out_path}", flush=True)


if __name__ == "__main__":
    main()

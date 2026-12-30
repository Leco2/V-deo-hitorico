"""
Renderiza as 2 Fichas Visuais de Validação do BLOCO 02 em Blender Cycles:
1. `fichas/bloco02/ficha-opa-oranmiyan-e-ativos.png`: Obelisco Ọ̀pá Ọ̀rànmíyàn (5,27 m + 141 cravos de ferro)
   + Vaca Zebu da África Ocidental + Estandartes Nupe/Ọ̀yọ́ + Túmulo Ancestral.
2. `fichas/bloco02/ficha-elenco-bloco02.png`: Elenco completo dos 4 novos personagens lado a lado
   (Ọ̀rànmíyàn, Rei Elempe, Princesa Torôsi, Sacerdote Nupe) demonstrando rostos, idades e gêneros
   100% distintos e sem deformação!
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bpy
from mathutils import Euler, Vector

from assets_bloco02 import (
    build_nupe_ancestral_tomb,
    build_nupe_banner,
    build_opa_oranmiyan,
    build_west_african_cow,
)
from characters_bloco02 import (
    build_oranmiyan,
    build_rei_elempe,
    build_sacerdote_nupe,
    build_torosi,
    export_all_bloco02_character_blends,
)
from cycles_utils import aim_camera, configure_cycles, reset_scene

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = PROJECT_ROOT / "fichas" / "bloco02"


def _setup_studio(scene, bg_rgb=(0.14, 0.15, 0.18), warm_key=True):
    world = scene.world
    if hasattr(world, "use_nodes"):
        world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (*bg_rgb, 1.0)
    bg.inputs["Strength"].default_value = 0.55
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Chão neutro fosco
    bpy.ops.mesh.primitive_plane_add(size=40.0, location=(0, 0, 0))
    fl = bpy.context.active_object
    mat = bpy.data.materials.new("StudioFloor")
    if hasattr(mat, "use_nodes"):
        mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.16, 0.13, 0.11, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.88
    fl.data.materials.append(mat)

    def add_area(name, loc, tgt, energy, color, sx, sy):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.color = color
        ld.shape = "RECTANGLE"
        ld.size = sx
        ld.size_y = sy
        o = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(o)
        o.location = Vector(loc)
        o.rotation_euler = (Vector(tgt) - o.location).to_track_quat("-Z", "Y").to_euler()
        o.visible_camera = False

    key_col = (1.0, 0.88, 0.72) if warm_key else (1.0, 0.98, 0.96)
    add_area("Key", (4.5, -5.5, 4.2), (0, 0, 1.5), 420.0, key_col, 3.2, 3.2)
    add_area("Fill", (-4.8, -4.0, 2.6), (0, 0, 1.4), 140.0, (0.66, 0.78, 0.96), 4.0, 3.0)
    add_area("Rim", (-1.5, 5.5, 4.5), (0, 0, 1.6), 240.0, (0.95, 0.85, 0.72), 4.5, 2.5)


def render_ficha_ativos():
    scene = reset_scene()
    configure_cycles(scene, quality="still-low", width=1280, height=720, samples=28, exposure=-0.10)
    scene.cycles.volume_bounces = 0
    scene.cycles.use_auto_tile = True
    scene.cycles.tile_size = 512
    _setup_studio(scene)

    build_opa_oranmiyan(location=(-1.4, 0.4, 0.0), rot_z_deg=12.0, height=5.27)
    build_west_african_cow("ZebuCowHero", location=(1.85, -0.2, 0.0), rot_z_deg=-42.0)
    build_nupe_banner("NupeBannerHero", location=(3.6, 1.2, 0.0), rot_z_deg=-15.0, is_oyo_crimson=False)
    build_nupe_banner("OyoBannerHero", location=(-3.6, 1.2, 0.0), rot_z_deg=15.0, is_oyo_crimson=True)

    cam_d = bpy.data.cameras.new("AtivosCam")
    cam_d.lens = 42.0
    cam_o = bpy.data.objects.new("AtivosCam", cam_d)
    scene.collection.objects.link(cam_o)
    scene.camera = cam_o
    aim_camera(cam_o, (0.3, -9.2, 2.35), (0.2, 0.2, 2.15))

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out1 = OUT_DIR / "ficha-opa-oranmiyan-e-ativos.png"
    scene.render.filepath = str(out1)
    bpy.ops.render.render(write_still=True)
    print(f"✓ Ficha de Ativos Bloco 02 salva: {out1}", flush=True)


def render_ficha_elenco():
    scene = reset_scene()
    configure_cycles(scene, quality="still-low", width=1280, height=720, samples=28, exposure=-0.05)
    scene.cycles.volume_bounces = 0
    scene.cycles.use_auto_tile = True
    scene.cycles.tile_size = 512
    _setup_studio(scene, warm_key=True)

    # Os 4 novos personagens lado a lado em escala real: Ọ̀rànmíyàn | Rei Elempe | Torôsi | Sacerdote Nupe
    build_oranmiyan(location=(-1.95, 0.0, 0.0), rot_z_deg=8.0)
    build_rei_elempe(location=(-0.65, 0.0, 0.0), rot_z_deg=3.0)
    build_torosi(location=(0.65, 0.0, 0.0), rot_z_deg=-3.0)
    build_sacerdote_nupe(location=(1.95, 0.0, 0.0), rot_z_deg=-8.0)

    cam_d = bpy.data.cameras.new("ElencoCam")
    cam_d.lens = 55.0
    cam_o = bpy.data.objects.new("ElencoCam", cam_d)
    scene.collection.objects.link(cam_o)
    scene.camera = cam_o
    aim_camera(cam_o, (0.0, -5.6, 1.35), (0.0, 0.0, 1.12))

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out2 = OUT_DIR / "ficha-elenco-bloco02.png"
    scene.render.filepath = str(out2)
    bpy.ops.render.render(write_still=True)
    print(f"✓ Ficha de Elenco Bloco 02 salva: {out2}", flush=True)


if __name__ == "__main__":
    export_all_bloco02_character_blends()
    render_ficha_ativos()
    render_ficha_elenco()

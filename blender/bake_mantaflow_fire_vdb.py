"""
Simulador Físico Real de Fogo & Fumaça Mantaflow (OpenVDB) no Blender 5.2!
Gera uma sequência física real de arquivos `.vdb` (`density`, `flame`, `temperature`) em
`assets_3d/vdb_fire/data/fluid_data_XXXX.vdb` com turbulência de vento, vorticidade e
combustão real de combustível — ZERO cones estáticos, ZERO texturas borradas!

Uso:
  blender --factory-startup -b -P blender/bake_mantaflow_fire_vdb.py -- --out-dir assets_3d/vdb_fire --res 64 --frames 80
"""
import argparse
import math
import shutil
import sys
from pathlib import Path

import bpy
from mathutils import Euler, Vector

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out-dir", default="assets_3d/vdb_fire")
    p.add_argument("--res", type=int, default=64)
    p.add_argument("--frames", type=int, default=80)
    return p.parse_args(argv)


def main():
    args = parse_args()
    cache_dir = (PROJECT_ROOT / args.out_dir).resolve()
    if cache_dir.exists():
        shutil.rmtree(cache_dir, ignore_errors=True)
    cache_dir.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = args.frames

    # 1. Domínio Mantaflow Gas (Fogo + Fumaça em OpenVDB real!)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 1.85))
    dom = bpy.context.active_object
    dom.name = "MantaflowFireDomain"
    dom.scale = (2.6, 2.2, 3.7)
    bpy.ops.object.transform_apply(scale=True)

    mod_d = dom.modifiers.new("Fluid", "FLUID")
    mod_d.fluid_type = "DOMAIN"
    ds = mod_d.domain_settings
    ds.domain_type = "GAS"
    ds.resolution_max = int(args.res)
    ds.use_adaptive_domain = True
    ds.adapt_margin = 4
    ds.adapt_threshold = 0.004
    ds.alpha = -0.001
    ds.beta = 2.4              # empuxo físico intenso subindo!
    ds.vorticity = 1.65        # redemoinhos reais nas línguas de fogo e fumaça!
    ds.use_dissolve_smoke = True
    ds.dissolve_speed = 32
    ds.use_dissolve_smoke_log = True

    # Parâmetros reais de combustão Mantaflow
    ds.burning_rate = 0.85
    ds.flame_smoke = 2.1       # gera fumaça escura densa saindo das pontas do fogo!
    ds.flame_vorticity = 1.25
    ds.flame_ignition = 1.2
    ds.flame_max_temp = 3.2
    ds.flame_smoke_color = (0.04, 0.036, 0.034)

    # Alta resolução de turbulência (Noise) para línguas de fogo bem recortadas!
    ds.use_noise = True
    ds.noise_scale = 2
    ds.noise_strength = 1.4

    # Cache OpenVDB real em disco
    ds.cache_directory = str(cache_dir)
    ds.cache_type = "ALL"
    ds.cache_data_format = "OPENVDB"
    ds.openvdb_cache_compress_type = "BLOSC"
    ds.cache_frame_start = 1
    ds.cache_frame_end = args.frames

    # 2. Emissor irregular de combustível/fogo na base (simulando lenha acesa!)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.46, location=(0.0, 0.0, 0.36))
    flow = bpy.context.active_object
    flow.name = "FireFuelEmitter"
    flow.scale = (1.15, 0.92, 0.38)
    bpy.ops.object.transform_apply(scale=True)

    mod_f = flow.modifiers.new("Fluid", "FLUID")
    mod_f.fluid_type = "FLOW"
    fs = mod_f.flow_settings
    fs.flow_type = "BOTH"        # Fogo + Fumaça físicos!
    fs.flow_behavior = "INFLOW"
    fs.fuel_amount = 1.85
    fs.temperature = 2.4
    fs.density = 0.85
    fs.smoke_color = (0.05, 0.045, 0.042)
    fs.use_initial_velocity = True
    fs.velocity_normal = 0.65
    fs.velocity_random = 0.85
    fs.surface_distance = 1.2

    # 3. Força de Vento lateral + Turbulência para chamas inclinadas e orgânicas!
    bpy.ops.object.effector_add(type="WIND", location=(-1.8, 0.0, 1.4))
    wind = bpy.context.active_object
    wind.rotation_euler = Euler((0.0, math.radians(78.0), math.radians(15.0)), "XYZ")
    wind.field.strength = 2.6
    wind.field.noise = 1.8
    wind.field.flow = 0.4

    bpy.ops.object.effector_add(type="TURBULENCE", location=(0.0, 0.0, 1.5))
    turb = bpy.context.active_object
    turb.field.strength = 4.2
    turb.field.size = 0.55
    turb.field.noise = 1.4

    # 4. Executa o Bake físico real do Mantaflow!
    bpy.context.view_layer.objects.active = dom
    dom.select_set(True)
    print(f"[Mantaflow] Simulando {args.frames} frames OpenVDB (res={args.res}, noise=2x) em {cache_dir}...", flush=True)
    bpy.ops.fluid.bake_all()

    vdbs = sorted(cache_dir.rglob("*.vdb"))
    print(f"[Mantaflow] OK! Total de arquivos OpenVDB gerados: {len(vdbs)}", flush=True)
    if vdbs:
        print(f"  Primeiro: {vdbs[0]} ({vdbs[0].stat().st_size // 1024} KB)", flush=True)
        print(f"  Último:   {vdbs[-1]} ({vdbs[-1].stat().st_size // 1024} KB)", flush=True)


if __name__ == "__main__":
    main()

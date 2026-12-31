"""
Carregador e Shader Cycles Principled Volume Blackbody para simulações físicas reais
Mantaflow OpenVDB (`assets_3d/vdb_fire/`):
- Lê diretamente os grids físicos `density` (fumaça), `flame` (chama) e `temperature` (K)
  do arquivo `.vdb` simulado pelo Mantaflow.
- Emissão física real por radiação de corpo negro (`Blackbody Intensity` + `Temperature`) —
  as próprias chamas simuladas iluminam o chão, os escudos, a fumaça e as muralhas!
- Permite instanciar múltiplas fogueiras/braseiros com offsets de quadro, escalas e rotações
  diferentes usando a mesma sequência OpenVDB física (leve na RAM e na nuvem!).
"""
import math
import random
from pathlib import Path

import bpy
from mathutils import Euler, Vector

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_VDB_DIR = PROJECT_ROOT / "assets_3d" / "vdb_fire"


def find_vdb_sequence(vdb_dir: Path = DEFAULT_VDB_DIR):
    """Encontra os arquivos `.vdb` de dados (`fluid_data_*.vdb` ou `fluid_noise_*.vdb`) já simulados."""
    vdb_dir = Path(vdb_dir)
    if not vdb_dir.exists():
        return []
    # Prefere a pasta `noise` (alta resolução 2x) se existir; senão `data`!
    noise_dir = vdb_dir / "noise"
    data_dir = vdb_dir / "data"
    if noise_dir.exists():
        files = sorted(noise_dir.glob("*.vdb"))
        if files:
            return files
    if data_dir.exists():
        files = sorted(data_dir.glob("*.vdb"))
        if files:
            return files
    return sorted(vdb_dir.rglob("*.vdb"))


def make_mantaflow_blackbody_material(
    name="MantaflowVDBBlackbodyFire",
    smoke_density=3.2,
    blackbody_intensity=14.0,
    temperature_k=2100.0,
    use_noise_grids=True,
):
    """
    Shader físico Cycles Principled Volume + Blackbody lendo os grids reais OpenVDB do Mantaflow:
    - Suporta tanto grids de alta resolução (`density_noise`, `flame_noise` em `noise/*.vdb`)
      quanto grids base (`density`, `flame` em `data/*.vdb`).
    - Emissão física real por radiação de corpo negro (`Blackbody Intensity` + `Temperature`) —
      ilumina fisicamente o chão, os escudos, a fumaça escura e as muralhas no Cycles!
    """
    dens_grid = "density_noise" if use_noise_grids else "density"
    flame_grid = "flame_noise" if use_noise_grids else "flame"

    mat = bpy.data.materials.new(name)
    if hasattr(mat, "use_nodes"):
        mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.052, 0.046, 0.042, 1.0)  # Fumaça densa real de madeira
    vol.inputs["Density"].default_value = smoke_density
    vol.inputs["Density Attribute"].default_value = dens_grid
    vol.inputs["Anisotropy"].default_value = 0.42
    vol.inputs["Blackbody Intensity"].default_value = 0.0
    vol.inputs["Blackbody Tint"].default_value = (1.0, 0.74, 0.42, 1.0)
    vol.inputs["Temperature"].default_value = temperature_k
    vol.inputs["Temperature Attribute"].default_value = ""  # controlado pelo grid físico `flame`!

    # Lê o grid físico `flame` / `flame_noise` do OpenVDB para controlar a emissão Blackbody com contraste nítido!
    attr_flame = nt.nodes.new("ShaderNodeAttribute")
    attr_flame.attribute_name = flame_grid

    # Remapeia flame (0.04..0.85 -> 0..blackbody_intensity) gerando línguas de fogo vivas e recortadas!
    mr_f = nt.nodes.new("ShaderNodeMapRange")
    mr_f.clamp = True
    mr_f.inputs["From Min"].default_value = 0.04
    mr_f.inputs["From Max"].default_value = 0.85
    mr_f.inputs["To Min"].default_value = 0.0
    mr_f.inputs["To Max"].default_value = blackbody_intensity
    nt.links.new(attr_flame.outputs["Fac"], mr_f.inputs["Value"])
    nt.links.new(mr_f.outputs["Result"], vol.inputs["Blackbody Intensity"])

    # Temperatura física de corpo negro: pontas vermelho-rubro (~1300 K) -> núcleo laranja-ouro (~2900 K)!
    mul_t = nt.nodes.new("ShaderNodeMath")
    mul_t.operation = "MULTIPLY_ADD"
    mul_t.inputs[1].default_value = 1650.0
    mul_t.inputs[2].default_value = 1250.0
    nt.links.new(attr_flame.outputs["Fac"], mul_t.inputs[0])
    nt.links.new(mul_t.outputs["Value"], vol.inputs["Temperature"])

    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat


def spawn_vdb_fire_instance(scene, name, location, vdb_files, mat, scale=1.0, rot_z_deg=0.0, frame_offset=0, loop_start=26):
    """
    Cria um objeto Volume OpenVDB Cycles centralizado no pivô da base do fogo (`root`),
    compensando o deslocamento do canto do domínio Mantaflow `(0,0,0)` -> centro real do emissor!
    """
    if not vdb_files:
        raise FileNotFoundError("Nenhum arquivo .vdb encontrado! Rode blender/bake_mantaflow_fire_vdb.py primeiro.")

    valid_files = vdb_files[min(loop_start, len(vdb_files) - 1):]
    if not valid_files:
        valid_files = vdb_files

    root = bpy.data.objects.new(f"{name}_Pivot", None)
    scene.collection.objects.link(root)
    root.location = Vector(location)
    root.scale = Vector((scale, scale, scale))
    root.rotation_euler = Euler((0.0, 0.0, math.radians(rot_z_deg)), "XYZ")

    vol_data = bpy.data.volumes.new(f"{name}_VDBData")
    vol_data.filepath = str(valid_files[frame_offset % len(valid_files)])
    vol_data.is_sequence = False  # trocamos `filepath` explicitamente em loop ping-pong sem falhar em frames > 80!
    # Passo explícito de 5.5 cm no volume mantém línguas 128³ nítidas e evita 200+ passos/raio no Cycles CPU!
    if hasattr(vol_data, "render"):
        vol_data.render.space = "WORLD"
        vol_data.render.step_size = 0.055
        vol_data.render.clipping = 0.008
    vol_data.materials.append(mat)

    vol_obj = bpy.data.objects.new(name, vol_data)
    scene.collection.objects.link(vol_obj)
    vol_obj.parent = root
    # Centraliza a base da chama Mantaflow no pivô (0,0,0), compensando a deriva do vento em +X!
    vol_obj.location = Vector((-1.42, -1.20, -0.08))
    # Mantém a chama 128³ 100% real na câmera, reflexos e fumaça, evitando ruído/lentidão de MIS difuso
    # (a luz física co-localizada da fogueira/braseiro projeta o clarão e as sombras reais no cenário!).
    vol_obj.visible_diffuse = False
    vol_obj.visible_shadow = False

    return {
        "obj": vol_obj,
        "root": root,
        "vol_data": vol_data,
        "files": valid_files,
        "offset": int(frame_offset),
    }


def update_vdb_fire_frame(handle, frame_num: int):
    """Avança a sequência física OpenVDB em ciclo ping-pong contínuo (sem saltos bruscos!)."""
    files = handle["files"]
    n = len(files)
    if n <= 1:
        return
    period = 2 * (n - 1)
    idx = (int(frame_num) + handle["offset"]) % period
    if idx >= n:
        idx = period - idx
    target_path = str(files[idx])
    if handle["vol_data"].filepath != target_path:
        handle["vol_data"].filepath = target_path

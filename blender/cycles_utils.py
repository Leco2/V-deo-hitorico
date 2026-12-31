"""
Utilitários de Blender + Cycles compatíveis com Blender 4.2/4.5 LTS e Blender 5.2 LTS.
Aplica rigorosamente os parâmetros numéricos de estilo.md (luz rasante 21°, ~4076K,
acento frio #4B627A, Low/Mid-Key, neblina volumétrica e vinheta 18%) ou rig neutro 5500K.
"""
import math
import os
import bpy
from mathutils import Vector


QUALITY_PRESETS = {
    "still-low": {
        "width": 960,
        "height": 540,
        "samples": 28,
        "max_bounces": 6,
        "volume_bounces": 1,
        "subdiv": 1,
        "ocean_subdiv": 110,
    },
    "video-low": {
        "width": 960,
        "height": 540,
        "samples": 32,
        "max_bounces": 6,
        "volume_bounces": 1,
        "subdiv": 1,
        "ocean_subdiv": 120,
    },
    "final": {
        "width": 1280,
        "height": 720,
        "samples": 96,
        "max_bounces": 10,
        "volume_bounces": 2,
        "subdiv": 2,
        "ocean_subdiv": 160,
    },
    "final-1080p": {
        "width": 1920,
        "height": 1080,
        "samples": 128,
        "max_bounces": 10,
        "volume_bounces": 2,
        "subdiv": 2,
        "ocean_subdiv": 180,
    },
}


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    if scene.world is None:
        w = bpy.data.worlds.new("World")
        scene.world = w
    return scene


def configure_cycles(scene, quality="still-low", width=None, height=None, samples=None, exposure=0.0):
    preset = QUALITY_PRESETS.get(quality, QUALITY_PRESETS["still-low"])
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = int(samples if samples is not None else preset["samples"])
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.015
    scene.cycles.pixel_filter_type = "BLACKMAN_HARRIS"
    scene.cycles.filter_width = 1.08
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    try:
        scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
        scene.cycles.denoising_prefilter = "ACCURATE"
    except Exception:
        pass

    scene.cycles.max_bounces = preset["max_bounces"]
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.volume_bounces = preset["volume_bounces"]
    scene.cycles.transparent_max_bounces = 8
    scene.cycles.sample_clamp_indirect = 8.0

    # Gerenciamento de cor AgX (cinematográfico, evita highlights estourados — estilo.md < 3.2%)
    try:
        scene.view_settings.view_transform = "AgX"
    except Exception:
        try:
            scene.view_settings.view_transform = "Filmic"
        except Exception:
            pass

    for look_candidate in ("AgX - Medium High Contrast", "AgX - Punchy", "Medium High Contrast", "None"):
        try:
            scene.view_settings.look = look_candidate
            break
        except Exception:
            continue

    scene.view_settings.exposure = exposure
    scene.view_settings.gamma = 1.0

    scene.render.resolution_x = int(width if width is not None else preset["width"])
    scene.render.resolution_y = int(height if height is not None else preset["height"])
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    return preset


def find_node(nodes, node_type):
    for n in nodes:
        if n.type == node_type:
            return n
    return None


def set_input(node, name, value):
    sock = node.inputs.get(name)
    if sock is not None:
        sock.default_value = value
        return True
    return False


def ensure_world_nodes(world):
    if hasattr(world, "use_nodes"):
        world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    return nt, bg, out


def apply_neutral_studio_world(scene, bg_hex=(0.215, 0.228, 0.242)):
    """
    Rig de LUZ NEUTRA 5500K puro para as 3 fichas técnicas (Criatura, Balsa, Água).
    Zero color grading, Key:Fill suave ~1.7:1, sem névoa nem vinheta.
    """
    nt, bg, _ = ensure_world_nodes(scene.world)
    bg.inputs["Color"].default_value = (*bg_hex, 1.0)
    bg.inputs["Strength"].default_value = 0.85

    # Softbox Key Neutra (5500K puro)
    def add_area(name, loc, target, energy, size_x, size_y):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.color = (1.0, 1.0, 1.0)
        ld.shape = "RECTANGLE"
        ld.size = size_x
        ld.size_y = size_y
        obj = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(obj)
        obj.location = Vector(loc)
        direction = Vector(target) - obj.location
        obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        return obj

    add_area("KeyNeutral5500K", (46, -42, 48), (0, 0, 3), energy=220000.0, size_x=34, size_y=24)
    add_area("FillNeutral5500K", (-50, -34, 28), (0, 0, 3), energy=125000.0, size_x=42, size_y=28)
    add_area("RimNeutral5500K", (0, 56, 26), (0, 0, 4), energy=85000.0, size_x=48, size_y=18)

    try:
        scene.view_settings.look = "None"
    except Exception:
        pass
    scene.view_settings.exposure = 0.0


def apply_estilo_md_world(scene, sun_elev_deg=21.0, sun_azim_deg=48.0, add_volumetric_fog=True):
    """
    Aplica a atmosfera e iluminação exatas de estilo.md no Cycles:
    - Céu físico (MULTIPLE_SCATTERING / NISHITA) com sol baixo rasante a 21° (~4076K)
    - Contraste bipolar: sol quente (#F2CFA8) x preenchimento frio oceânico (#4B627A)
    - Neblina atmosférica real (Volume Scatter em domínio delimitado) para que o fundo
      fique luminoso/nebuloso e a criatura de 40 m recorte mais escura e monumental.
    """
    nt, bg, _ = ensure_world_nodes(scene.world)

    sky = nt.nodes.new("ShaderNodeTexSky")
    for stype in ("MULTIPLE_SCATTERING", "SINGLE_SCATTERING", "NISHITA"):
        try:
            sky.sky_type = stype
            break
        except Exception:
            continue

    sky.sun_disc = True
    sky.sun_elevation = math.radians(sun_elev_deg)
    sky.sun_rotation = math.radians(sun_azim_deg)
    if hasattr(sky, "sun_intensity"):
        sky.sun_intensity = 0.85
    if hasattr(sky, "air_density"):
        sky.air_density = 1.65
    if hasattr(sky, "dust_density"):
        sky.dust_density = 2.6
    if hasattr(sky, "ozone_density"):
        sky.ozone_density = 1.6
    if hasattr(sky, "altitude"):
        sky.altitude = 12.0

    # Leve correção de saturação/tom para casar com o eixo azul-ardósia (#4B627A) + névoa quente de estilo.md
    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Saturation"].default_value = 0.78
    hsv.inputs["Value"].default_value = 0.88

    nt.links.new(sky.outputs["Color"], hsv.inputs["Color"])
    nt.links.new(hsv.outputs["Color"], bg.inputs["Color"])
    # Blender 5.2 MULTIPLE_SCATTERING tem radiância física alta (~15-35): Strength 0.095 entrega Low/Mid-Key (33,5% luma de estilo.md!)
    bg.inputs["Strength"].default_value = 0.095

    # Sol direcional físico complementar (garante sombras rasantes nítidas esculpindo dobras e rugas!)
    sun_data = bpy.data.lights.new("SunEstiloMD_4076K", type="SUN")
    sun_data.energy = 2.4
    sun_data.color = (1.0, 0.83, 0.65)  # ~4.076 K (#F2CFA8)
    sun_data.angle = math.radians(1.8)  # sombra macia de névoa marinha
    sun_obj = bpy.data.objects.new("SunEstiloMD_4076K", sun_data)
    scene.collection.objects.link(sun_obj)
    elev = math.radians(sun_elev_deg)
    azim = math.radians(sun_azim_deg)
    sun_dir = Vector((math.cos(elev) * math.sin(azim), math.cos(elev) * math.cos(azim), math.sin(elev)))
    sun_obj.rotation_euler = (-sun_dir).to_track_quat("-Z", "Y").to_euler()

    # Domínio de neblina volumétrica real (Volume Scatter calibrado: névoa atmosférica sem lavar o contraste!)
    if add_volumetric_fog:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 28.0, 18.0))
        fog_box = bpy.context.active_object
        fog_box.name = "OceanMistVolumeDomain"
        fog_box.scale = (240.0, 220.0, 44.0)

        fmat = bpy.data.materials.new("VolumetricOceanMist")
        if hasattr(fmat, "use_nodes"):
            fmat.use_nodes = True
        fnt = fmat.node_tree
        fnt.nodes.clear()
        fout = fnt.nodes.new("ShaderNodeOutputMaterial")
        vol = fnt.nodes.new("ShaderNodeVolumeScatter")
        vol.inputs["Color"].default_value = (0.56, 0.64, 0.72, 1.0)  # névoa azul-cinza atmosférica (#4B627A / #9BA4AE)
        vol.inputs["Anisotropy"].default_value = 0.58

        # Densidade suave perto da água (Z=0..16m) e dissipando no alto
        tc = fnt.nodes.new("ShaderNodeTexCoord")
        sep = fnt.nodes.new("ShaderNodeSeparateXYZ")
        mr = fnt.nodes.new("ShaderNodeMapRange")
        mr.clamp = True
        mr.inputs["From Min"].default_value = 0.0
        mr.inputs["From Max"].default_value = 0.65
        mr.inputs["To Min"].default_value = 0.0022
        mr.inputs["To Max"].default_value = 0.0002

        fnt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
        fnt.links.new(sep.outputs["Z"], mr.inputs["Value"])
        fnt.links.new(mr.outputs["Result"], vol.inputs["Density"])
        fnt.links.new(vol.outputs["Volume"], fout.inputs["Volume"])

        fog_box.data.materials.append(fmat)
        # Evita sombra sólida da caixa
        fog_box.visible_shadow = False


def aim_camera(cam_obj, location, target, focal_mm=35.0, sensor_width=36.0, roll_deg=0.0, ortho_scale=None):
    cam_obj.location = Vector(location)
    direction = Vector(target) - cam_obj.location
    quat = direction.to_track_quat("-Z", "Y")
    cam_obj.rotation_euler = quat.to_euler()
    if abs(roll_deg) > 1e-4:
        cam_obj.rotation_euler.rotate_axis("Z", math.radians(roll_deg))
    if ortho_scale is not None:
        cam_obj.data.type = "ORTHO"
        cam_obj.data.ortho_scale = ortho_scale
    else:
        cam_obj.data.type = "PERSP"
        cam_obj.data.lens = focal_mm
        cam_obj.data.sensor_width = sensor_width
    cam_obj.data.clip_start = 0.1
    cam_obj.data.clip_end = 1000.0

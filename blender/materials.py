"""
Shaders PBR físicos em Cycles (ZERO cara de plástico!):
1. Pele da Criatura (cinza clara #BCC2C7):
   - Nível 1: Dobras grandes (macro wave + displacement real)
   - Nível 2: Rugas médias (anisotropic meso creases + bump)
   - Nível 3: Poros pequenos (Voronoi F1 denso + micro grain)
   - Imperfeições reais: cicatrizes, manchas orgânicas, Ambient Occlusion nas cavidades,
     Subsurface Scattering e faixas irregulares de molhado vs. seco (Coat Weight/Roughness).
2. Olho Colossal: Córnea física refrativa (IOR 1.376, reflexo real da balsa!) + Íris fibrosa.
3. Oceano + Espuma dinâmica: Água IOR 1.333 + espuma celular por altura/colar.
4. Balsa: Madeira envelhecida úmida na linha d'água, corda fibrosa, vela translúcida e lanterna.
"""
import bpy
from cycles_utils import find_node, set_input


def _new_material(name):
    mat = bpy.data.materials.new(name)
    if hasattr(mat, "use_nodes"):
        mat.use_nodes = True
    nt = mat.node_tree
    bsdf = find_node(nt.nodes, "BSDF_PRINCIPLED")
    out = find_node(nt.nodes, "OUTPUT_MATERIAL")
    return mat, nt, bsdf, out


def make_creature_skin_material(name="CreatureSkinCycles", wet=True, detail_scale=1.0):
    mat, nt, bsdf, out = _new_material(name)
    try:
        mat.displacement_method = "BOTH"
    except Exception:
        pass

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (detail_scale, detail_scale, detail_scale)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    # --- NÍVEL 1: DOBRAS GRANDES (Macro Folds) ---
    macro_wave = nt.nodes.new("ShaderNodeTexWave")
    macro_wave.wave_type = "BANDS"
    macro_wave.bands_direction = "Y"
    macro_wave.wave_profile = "SIN"
    macro_wave.inputs["Scale"].default_value = 0.14
    macro_wave.inputs["Distortion"].default_value = 6.2
    macro_wave.inputs["Detail"].default_value = 3.5
    macro_wave.inputs["Detail Scale"].default_value = 1.4
    macro_wave.inputs["Detail Roughness"].default_value = 0.55
    nt.links.new(mp.outputs["Vector"], macro_wave.inputs["Vector"])

    # --- NÍVEL 2: RUGAS MÉDIAS (Meso Wrinkles) ---
    meso_wave = nt.nodes.new("ShaderNodeTexWave")
    meso_wave.wave_type = "BANDS"
    meso_wave.bands_direction = "DIAGONAL"
    meso_wave.inputs["Scale"].default_value = 0.92
    meso_wave.inputs["Distortion"].default_value = 10.5
    meso_wave.inputs["Detail"].default_value = 6.0
    meso_wave.inputs["Detail Scale"].default_value = 2.0
    meso_wave.inputs["Detail Roughness"].default_value = 0.65
    nt.links.new(mp.outputs["Vector"], meso_wave.inputs["Vector"])

    meso_noise = nt.nodes.new("ShaderNodeTexNoise")
    meso_noise.inputs["Scale"].default_value = 1.45
    meso_noise.inputs["Detail"].default_value = 8.0
    meso_noise.inputs["Roughness"].default_value = 0.68
    nt.links.new(mp.outputs["Vector"], meso_noise.inputs["Vector"])

    meso_mix = nt.nodes.new("ShaderNodeMath")
    meso_mix.operation = "MULTIPLY_ADD"
    meso_mix.inputs[1].default_value = 0.62
    nt.links.new(meso_wave.outputs["Fac"], meso_mix.inputs[0])
    nt.links.new(meso_noise.outputs["Fac"], meso_mix.inputs[2])

    # --- NÍVEL 3: POROS PEQUENOS (Micro Pores via Voronoi F1 + Fine Grain) ---
    pore_vor = nt.nodes.new("ShaderNodeTexVoronoi")
    pore_vor.feature = "F1"
    pore_vor.inputs["Scale"].default_value = 26.0
    nt.links.new(mp.outputs["Vector"], pore_vor.inputs["Vector"])

    pore_map = nt.nodes.new("ShaderNodeMapRange")
    pore_map.clamp = True
    pore_map.inputs["From Min"].default_value = 0.0
    pore_map.inputs["From Max"].default_value = 0.34
    pore_map.inputs["To Min"].default_value = 0.0   # centro do poro = cavidade funda
    pore_map.inputs["To Max"].default_value = 1.0   # borda ao redor do poro = pele lisa
    nt.links.new(pore_vor.outputs["Distance"], pore_map.inputs["Value"])

    micro_grain = nt.nodes.new("ShaderNodeTexNoise")
    micro_grain.inputs["Scale"].default_value = 72.0
    micro_grain.inputs["Detail"].default_value = 6.0
    micro_grain.inputs["Roughness"].default_value = 0.72
    nt.links.new(mp.outputs["Vector"], micro_grain.inputs["Vector"])

    # --- IMPERFEIÇÕES 1: CICATRIZES (Scars via Voronoi Distance to Edge mascarado) ---
    scar_map_coord = nt.nodes.new("ShaderNodeMapping")
    scar_map_coord.inputs["Scale"].default_value = (0.12, 0.42, 0.18)
    nt.links.new(mp.outputs["Vector"], scar_map_coord.inputs["Vector"])

    scar_vor = nt.nodes.new("ShaderNodeTexVoronoi")
    scar_vor.feature = "DISTANCE_TO_EDGE"
    scar_vor.inputs["Scale"].default_value = 1.35
    nt.links.new(scar_map_coord.outputs["Vector"], scar_vor.inputs["Vector"])

    scar_line = nt.nodes.new("ShaderNodeMapRange")
    scar_line.clamp = True
    scar_line.inputs["From Min"].default_value = 0.0
    scar_line.inputs["From Max"].default_value = 0.022
    scar_line.inputs["To Min"].default_value = 1.0
    scar_line.inputs["To Max"].default_value = 0.0
    nt.links.new(scar_vor.outputs["Distance"], scar_line.inputs["Value"])

    scar_mask_noise = nt.nodes.new("ShaderNodeTexNoise")
    scar_mask_noise.inputs["Scale"].default_value = 0.18
    scar_mask_noise.inputs["Detail"].default_value = 3.0
    nt.links.new(mp.outputs["Vector"], scar_mask_noise.inputs["Vector"])

    scar_mask_rng = nt.nodes.new("ShaderNodeMapRange")
    scar_mask_rng.clamp = True
    scar_mask_rng.inputs["From Min"].default_value = 0.56
    scar_mask_rng.inputs["From Max"].default_value = 0.70
    nt.links.new(scar_mask_noise.outputs["Fac"], scar_mask_rng.inputs["Value"])

    scar_final = nt.nodes.new("ShaderNodeMath")
    scar_final.operation = "MULTIPLY"
    nt.links.new(scar_line.outputs["Result"], scar_final.inputs[0])
    nt.links.new(scar_mask_rng.outputs["Result"], scar_final.inputs[1])

    # --- IMPERFEIÇÕES 2: MANCHAS ORGÂNICAS + CAVIDADE AO (Ambient Occlusion real do Cycles!) ---
    blotch_noise = nt.nodes.new("ShaderNodeTexNoise")
    blotch_noise.inputs["Scale"].default_value = 0.22
    blotch_noise.inputs["Detail"].default_value = 5.0
    blotch_noise.inputs["Roughness"].default_value = 0.62
    nt.links.new(mp.outputs["Vector"], blotch_noise.inputs["Vector"])

    blotch_ramp = nt.nodes.new("ShaderNodeValToRGB")
    blotch_ramp.color_ramp.elements[0].position = 0.28
    blotch_ramp.color_ramp.elements[0].color = (0.36, 0.39, 0.42, 1.0)  # mancha cinza mais escura
    e_mid = blotch_ramp.color_ramp.elements.new(0.55)
    e_mid.color = (0.50, 0.53, 0.56, 1.0)  # pele cinza clara base (#BCC2C7 em linear ~0.50-0.55!)
    blotch_ramp.color_ramp.elements[2].position = 0.80
    blotch_ramp.color_ramp.elements[2].color = (0.64, 0.67, 0.70, 1.0)  # áreas calosas/claras
    nt.links.new(blotch_noise.outputs["Fac"], blotch_ramp.inputs["Fac"])

    # Escurece os sulcos das dobras grandes + poros + Ambient Occlusion físico
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 1.65

    fold_dark = nt.nodes.new("ShaderNodeMapRange")
    fold_dark.clamp = True
    fold_dark.inputs["From Min"].default_value = 0.0
    fold_dark.inputs["From Max"].default_value = 1.0
    fold_dark.inputs["To Min"].default_value = 0.62
    fold_dark.inputs["To Max"].default_value = 1.04
    nt.links.new(macro_wave.outputs["Fac"], fold_dark.inputs["Value"])

    ao_x_fold = nt.nodes.new("ShaderNodeMath")
    ao_x_fold.operation = "MULTIPLY"
    nt.links.new(ao.outputs["AO"], ao_x_fold.inputs[0])
    nt.links.new(fold_dark.outputs["Result"], ao_x_fold.inputs[1])

    col_occluded = nt.nodes.new("ShaderNodeMix")
    col_occluded.data_type = "RGBA"
    col_occluded.blend_type = "MULTIPLY"
    col_occluded.inputs["Factor"].default_value = 0.88
    nt.links.new(blotch_ramp.outputs["Color"], col_occluded.inputs[6])
    nt.links.new(ao_x_fold.outputs["Value"], col_occluded.inputs[7])

    # Mistura cicatrizes mais claras sobre a pele
    col_with_scars = nt.nodes.new("ShaderNodeMix")
    col_with_scars.data_type = "RGBA"
    col_with_scars.blend_type = "MIX"
    nt.links.new(scar_final.outputs["Value"], col_with_scars.inputs["Factor"])
    nt.links.new(col_occluded.outputs[2], col_with_scars.inputs[6])
    col_with_scars.inputs[7].default_value = (0.72, 0.74, 0.76, 1.0)  # cicatriz esbranquiçada antiga
    nt.links.new(col_with_scars.outputs[2], bsdf.inputs["Base Color"])

    # --- IMPERFEIÇÕES 3: VARIAÇÃO REAL DE MOLHADO VS SECO (zero brilho plástico uniforme!) ---
    wet_coord = nt.nodes.new("ShaderNodeMapping")
    wet_coord.inputs["Scale"].default_value = (0.45, 0.45, 0.10)  # estrias verticais escorrendo!
    nt.links.new(mp.outputs["Vector"], wet_coord.inputs["Vector"])

    wet_noise = nt.nodes.new("ShaderNodeTexNoise")
    wet_noise.inputs["Scale"].default_value = 1.8
    wet_noise.inputs["Detail"].default_value = 5.0
    wet_noise.inputs["Roughness"].default_value = 0.6
    nt.links.new(wet_coord.outputs["Vector"], wet_noise.inputs["Vector"])

    rough_map = nt.nodes.new("ShaderNodeMapRange")
    rough_map.clamp = True
    rough_map.inputs["From Min"].default_value = 0.30
    rough_map.inputs["From Max"].default_value = 0.72
    if wet:
        # Pele molhada saindo do mar: partes encharcadas (0.20) x partes foscas/rugosas (0.64)
        rough_map.inputs["To Min"].default_value = 0.22
        rough_map.inputs["To Max"].default_value = 0.66
    else:
        # Ficha de luz neutra: pele úmida natural acetinada (0.48 - 0.80) para máxima leitura de poros
        rough_map.inputs["To Min"].default_value = 0.48
        rough_map.inputs["To Max"].default_value = 0.80
    nt.links.new(wet_noise.outputs["Fac"], rough_map.inputs["Value"])
    nt.links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])

    # Película de água irregular (Coat Weight variando de 0.15 a 0.95 nas estrias molhadas!)
    if wet and bsdf.inputs.get("Coat Weight") is not None:
        coat_map = nt.nodes.new("ShaderNodeMapRange")
        coat_map.clamp = True
        coat_map.inputs["From Min"].default_value = 0.35
        coat_map.inputs["From Max"].default_value = 0.75
        coat_map.inputs["To Min"].default_value = 0.12
        coat_map.inputs["To Max"].default_value = 0.95
        nt.links.new(wet_noise.outputs["Fac"], coat_map.inputs["Value"])
        nt.links.new(coat_map.outputs["Result"], bsdf.inputs["Coat Weight"])
        set_input(bsdf, "Coat Roughness", 0.06)
        set_input(bsdf, "Coat IOR", 1.333)
    else:
        set_input(bsdf, "Coat Weight", 0.08)
        set_input(bsdf, "Coat Roughness", 0.28)

    # Subsurface Scattering orgânico (suaviza luz nas bordas das dobras e pálpebras!)
    set_input(bsdf, "Subsurface Weight", 0.12)
    set_input(bsdf, "Subsurface Scale", 0.14)
    set_input(bsdf, "Subsurface Radius", (0.55, 0.62, 0.68))
    set_input(bsdf, "Specular IOR Level", 0.45)

    # --- CADEIA DE BUMP EM 3 NÍVEIS + DISPLACEMENT REAL ---
    # Bump 1: Poros pequenos + micro grão
    pore_grain = nt.nodes.new("ShaderNodeMath")
    pore_grain.operation = "MULTIPLY_ADD"
    pore_grain.inputs[1].default_value = 0.75
    nt.links.new(pore_map.outputs["Result"], pore_grain.inputs[0])
    nt.links.new(micro_grain.outputs["Fac"], pore_grain.inputs[2])

    bump_pores = nt.nodes.new("ShaderNodeBump")
    bump_pores.inputs["Strength"].default_value = 0.55
    bump_pores.inputs["Distance"].default_value = 0.025
    nt.links.new(pore_grain.outputs["Value"], bump_pores.inputs["Height"])

    # Bump 2: Rugas médias + sulcos de cicatrizes
    meso_minus_scar = nt.nodes.new("ShaderNodeMath")
    meso_minus_scar.operation = "SUBTRACT"
    nt.links.new(meso_mix.outputs["Value"], meso_minus_scar.inputs[0])
    scar_depth = nt.nodes.new("ShaderNodeMath")
    scar_depth.operation = "MULTIPLY"
    scar_depth.inputs[1].default_value = 0.65
    nt.links.new(scar_final.outputs["Value"], scar_depth.inputs[0])
    nt.links.new(scar_depth.outputs["Value"], meso_minus_scar.inputs[1])

    bump_meso = nt.nodes.new("ShaderNodeBump")
    bump_meso.inputs["Strength"].default_value = 0.75
    bump_meso.inputs["Distance"].default_value = 0.14
    nt.links.new(meso_minus_scar.outputs["Value"], bump_meso.inputs["Height"])
    nt.links.new(bump_pores.outputs["Normal"], bump_meso.inputs["Normal"])

    # Bump 3: Dobras grandes (Macro)
    bump_macro = nt.nodes.new("ShaderNodeBump")
    bump_macro.inputs["Strength"].default_value = 0.85
    bump_macro.inputs["Distance"].default_value = 0.48
    nt.links.new(macro_wave.outputs["Fac"], bump_macro.inputs["Height"])
    nt.links.new(bump_meso.outputs["Normal"], bump_macro.inputs["Normal"])
    nt.links.new(bump_macro.outputs["Normal"], bsdf.inputs["Normal"])

    # True Displacement Cycles (deforma a própria silhueta com as dobras grandes!)
    disp = nt.nodes.new("ShaderNodeDisplacement")
    disp.inputs["Midlevel"].default_value = 0.5
    disp.inputs["Scale"].default_value = 0.34 / max(detail_scale, 0.2)
    nt.links.new(macro_wave.outputs["Fac"], disp.inputs["Height"])
    nt.links.new(disp.outputs["Displacement"], out.inputs["Displacement"])

    return mat


def make_eye_cornea_material(name="EyeCorneaCycles"):
    """Córnea física 100% transparente e reflexiva (IOR 1.376): reflete a BALSA REAL 3D no Cycles!"""
    mat, nt, bsdf, _ = _new_material(name)
    set_input(bsdf, "Base Color", (1.0, 1.0, 1.0, 1.0))
    set_input(bsdf, "Roughness", 0.012)
    set_input(bsdf, "IOR", 1.376)
    set_input(bsdf, "Transmission Weight", 1.0)
    set_input(bsdf, "Specular IOR Level", 0.85)
    set_input(bsdf, "Coat Weight", 1.0)
    set_input(bsdf, "Coat Roughness", 0.008)
    return mat


def make_eye_iris_material(name="EyeIrisCycles"):
    """Íris monumental âmbar-ocre (#C29152) + anel azul-ardósia (#32475A) com estrias radiais reais."""
    mat, nt, bsdf, _ = _new_material(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")

    # Coordenadas locais da íris (plano XZ, eixo Y = profundidade!) -> projeta no plano XZ
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    comb_xz = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(sep.outputs["X"], comb_xz.inputs["X"])
    nt.links.new(sep.outputs["Z"], comb_xz.inputs["Y"])

    # Raio real no plano XZ da íris (0 no centro da pupila -> 1.28 na borda externa)
    len_node = nt.nodes.new("ShaderNodeVectorMath")
    len_node.operation = "LENGTH"
    nt.links.new(comb_xz.outputs["Vector"], len_node.inputs[0])

    # Direção angular normalizada (para estrias radiais verdadeiras saindo da pupila!)
    norm_vec = nt.nodes.new("ShaderNodeVectorMath")
    norm_vec.operation = "NORMALIZE"
    nt.links.new(comb_xz.outputs["Vector"], norm_vec.inputs[0])

    fiber_noise = nt.nodes.new("ShaderNodeTexNoise")
    fiber_noise.inputs["Scale"].default_value = 34.0
    fiber_noise.inputs["Detail"].default_value = 10.0
    fiber_noise.inputs["Roughness"].default_value = 0.72
    nt.links.new(norm_vec.outputs["Vector"], fiber_noise.inputs["Vector"])

    # Gradiente radial da íris (r_inner ~0.35 -> r_outer ~1.28)
    rad_map = nt.nodes.new("ShaderNodeMapRange")
    rad_map.clamp = True
    rad_map.inputs["From Min"].default_value = 0.30
    rad_map.inputs["From Max"].default_value = 1.28
    nt.links.new(len_node.outputs["Value"], rad_map.inputs["Value"])

    # Mistura fibras radiais no gradiente de cor
    rad_var = nt.nodes.new("ShaderNodeMath")
    rad_var.operation = "MULTIPLY_ADD"
    rad_var.inputs[1].default_value = 0.24
    nt.links.new(fiber_noise.outputs["Fac"], rad_var.inputs[0])
    nt.links.new(rad_map.outputs["Result"], rad_var.inputs[2])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.08
    ramp.color_ramp.elements[0].color = (0.72, 0.42, 0.12, 1.0)  # colarette âmbar-ouro quente (estilo.md)
    e1 = ramp.color_ramp.elements.new(0.38)
    e1.color = (0.38, 0.24, 0.09, 1.0)  # ocre antigo profundo
    e2 = ramp.color_ramp.elements.new(0.72)
    e2.color = (0.07, 0.12, 0.18, 1.0)  # borda azul-ardósia (#4B627A escuro)
    ramp.color_ramp.elements[3].position = 0.94
    ramp.color_ramp.elements[3].color = (0.015, 0.022, 0.032, 1.0)  # anel limbal escuro
    nt.links.new(rad_var.outputs["Value"], ramp.inputs["Fac"])

    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    set_input(bsdf, "Roughness", 0.38)
    set_input(bsdf, "Subsurface Weight", 0.15)
    set_input(bsdf, "Subsurface Scale", 0.05)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.65
    bump.inputs["Distance"].default_value = 0.04
    nt.links.new(fiber_noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_sclera_material(name="EyeScleraCycles"):
    mat, nt, bsdf, _ = _new_material(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vein = nt.nodes.new("ShaderNodeTexNoise")
    vein.inputs["Scale"].default_value = 4.5
    vein.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], vein.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[0].color = (0.28, 0.21, 0.18, 1.0)
    ramp.color_ramp.elements[1].position = 0.72
    ramp.color_ramp.elements[1].color = (0.48, 0.45, 0.41, 1.0)
    nt.links.new(vein.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    set_input(bsdf, "Roughness", 0.10)
    set_input(bsdf, "Coat Weight", 1.0)
    set_input(bsdf, "Coat Roughness", 0.03)
    set_input(bsdf, "Subsurface Weight", 0.22)
    set_input(bsdf, "Subsurface Scale", 0.08)
    return mat


def make_ocean_material(name="OceanCycles"):
    """Oceano físico em Cycles (IOR 1.333, reflexo real do céu + espuma celular controlada por atributo)."""
    mat, nt, water_bsdf, out = _new_material(name)

    # Água profunda azul-ardósia escura (estilo.md #0F1B29 / #1D354A)
    set_input(water_bsdf, "Base Color", (0.015, 0.038, 0.058, 1.0))
    set_input(water_bsdf, "Roughness", 0.065)
    set_input(water_bsdf, "IOR", 1.333)
    set_input(water_bsdf, "Specular IOR Level", 0.65)
    set_input(water_bsdf, "Coat Weight", 0.85)
    set_input(water_bsdf, "Coat Roughness", 0.035)

    # Micro-ondulações realistas (capillary ripples em 2 escalas para reflexos cinematográficos!)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 0.85
    n1.inputs["Detail"].default_value = 8.0
    n1.inputs["Roughness"].default_value = 0.58
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])

    n2 = nt.nodes.new("ShaderNodeTexNoise")
    n2.inputs["Scale"].default_value = 5.5
    n2.inputs["Detail"].default_value = 6.0
    n2.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])

    b2 = nt.nodes.new("ShaderNodeBump")
    b2.inputs["Strength"].default_value = 0.16
    b2.inputs["Distance"].default_value = 0.06
    nt.links.new(n2.outputs["Fac"], b2.inputs["Height"])

    b1 = nt.nodes.new("ShaderNodeBump")
    b1.inputs["Strength"].default_value = 0.34
    b1.inputs["Distance"].default_value = 0.25
    nt.links.new(n1.outputs["Fac"], b1.inputs["Height"])
    nt.links.new(b2.outputs["Normal"], b1.inputs["Normal"])
    nt.links.new(b1.outputs["Normal"], water_bsdf.inputs["Normal"])

    # Shader de Espuma Marinha Física (misturado via atributo de vértice 'foam_mask')
    foam_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_input(foam_bsdf, "Base Color", (0.74, 0.72, 0.68, 1.0))  # branco-pergaminho (estilo.md)
    set_input(foam_bsdf, "Roughness", 0.78)
    set_input(foam_bsdf, "Subsurface Weight", 0.30)
    set_input(foam_bsdf, "Subsurface Scale", 0.08)

    foam_tex = nt.nodes.new("ShaderNodeTexVoronoi")
    foam_tex.inputs["Scale"].default_value = 6.5
    nt.links.new(tc.outputs["Object"], foam_tex.inputs["Vector"])

    foam_bump = nt.nodes.new("ShaderNodeBump")
    foam_bump.inputs["Strength"].default_value = 0.5
    foam_bump.inputs["Distance"].default_value = 0.08
    nt.links.new(foam_tex.outputs["Distance"], foam_bump.inputs["Height"])
    nt.links.new(foam_bump.outputs["Normal"], foam_bsdf.inputs["Normal"])

    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "foam_mask"

    foam_noise = nt.nodes.new("ShaderNodeTexNoise")
    foam_noise.inputs["Scale"].default_value = 1.6
    foam_noise.inputs["Detail"].default_value = 7.0
    foam_noise.inputs["Roughness"].default_value = 0.68
    nt.links.new(tc.outputs["Object"], foam_noise.inputs["Vector"])

    foam_mod = nt.nodes.new("ShaderNodeMath")
    foam_mod.operation = "MULTIPLY"
    nt.links.new(attr.outputs["Fac"], foam_mod.inputs[0])
    nt.links.new(foam_noise.outputs["Fac"], foam_mod.inputs[1])

    foam_ramp = nt.nodes.new("ShaderNodeMapRange")
    foam_ramp.clamp = True
    foam_ramp.inputs["From Min"].default_value = 0.14
    foam_ramp.inputs["From Max"].default_value = 0.52
    nt.links.new(foam_mod.outputs["Value"], foam_ramp.inputs["Value"])

    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(foam_ramp.outputs["Result"], mix_sh.inputs["Fac"])
    nt.links.new(water_bsdf.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(foam_bsdf.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_water_curtain_material(name="WaterCurtainCycles"):
    """Cortina d'água translúcida e espumosa caindo da criatura (10-18s)."""
    mat, nt, bsdf, _ = _new_material(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")

    # Estrias verticais de queda d'água
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (4.5, 1.0, 0.25)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    streaks = nt.nodes.new("ShaderNodeTexNoise")
    streaks.inputs["Scale"].default_value = 6.5
    streaks.inputs["Detail"].default_value = 6.0
    streaks.inputs["Roughness"].default_value = 0.65
    nt.links.new(mp.outputs["Vector"], streaks.inputs["Vector"])

    # Fade nas bordas (UV X e Y) para nunca mostrar retângulo duro
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])

    # Edge fade em X: 4 * u * (1 - u)
    one_m_u = nt.nodes.new("ShaderNodeMath")
    one_m_u.operation = "SUBTRACT"
    one_m_u.inputs[0].default_value = 1.0
    nt.links.new(sep.outputs["X"], one_m_u.inputs[1])

    u_fade = nt.nodes.new("ShaderNodeMath")
    u_fade.operation = "MULTIPLY"
    nt.links.new(sep.outputs["X"], u_fade.inputs[0])
    nt.links.new(one_m_u.outputs["Value"], u_fade.inputs[1])

    # Edge fade em Y: 4 * v * (1 - v)
    one_m_v = nt.nodes.new("ShaderNodeMath")
    one_m_v.operation = "SUBTRACT"
    one_m_v.inputs[0].default_value = 1.0
    nt.links.new(sep.outputs["Y"], one_m_v.inputs[1])

    v_fade = nt.nodes.new("ShaderNodeMath")
    v_fade.operation = "MULTIPLY"
    nt.links.new(sep.outputs["Y"], v_fade.inputs[0])
    nt.links.new(one_m_v.outputs["Value"], v_fade.inputs[1])

    uv_fade = nt.nodes.new("ShaderNodeMath")
    uv_fade.operation = "MULTIPLY"
    nt.links.new(u_fade.outputs["Value"], uv_fade.inputs[0])
    nt.links.new(v_fade.outputs["Value"], uv_fade.inputs[1])

    alpha_mul = nt.nodes.new("ShaderNodeMath")
    alpha_mul.operation = "MULTIPLY"
    nt.links.new(uv_fade.outputs["Value"], alpha_mul.inputs[0])
    nt.links.new(streaks.outputs["Fac"], alpha_mul.inputs[1])

    alpha_map = nt.nodes.new("ShaderNodeMapRange")
    alpha_map.clamp = True
    alpha_map.inputs["From Min"].default_value = 0.015
    alpha_map.inputs["From Max"].default_value = 0.055
    alpha_map.inputs["To Min"].default_value = 0.0
    alpha_map.inputs["To Max"].default_value = 0.72
    nt.links.new(alpha_mul.outputs["Value"], alpha_map.inputs["Value"])

    set_input(bsdf, "Base Color", (0.80, 0.84, 0.88, 1.0))
    set_input(bsdf, "Roughness", 0.14)
    set_input(bsdf, "IOR", 1.333)
    set_input(bsdf, "Transmission Weight", 0.45)
    set_input(bsdf, "Coat Weight", 0.9)
    nt.links.new(alpha_map.outputs["Result"], bsdf.inputs["Alpha"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.45
    bump.inputs["Distance"].default_value = 0.06
    nt.links.new(streaks.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_raft_materials():
    # 1. Madeira envelhecida e encharcada na linha d'água
    wood_mat, nt, bsdf, _ = _new_material("RaftWeatheredWood")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (6.0, 0.8, 6.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    grain = nt.nodes.new("ShaderNodeTexWave")
    grain.inputs["Scale"].default_value = 3.2
    grain.inputs["Distortion"].default_value = 7.5
    grain.inputs["Detail"].default_value = 6.0
    nt.links.new(mp.outputs["Vector"], grain.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.06, 0.036, 0.022, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.20, 0.13, 0.075, 1.0)
    nt.links.new(grain.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    set_input(bsdf, "Roughness", 0.56)
    set_input(bsdf, "Coat Weight", 0.35)
    set_input(bsdf, "Coat Roughness", 0.15)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.75
    bump.inputs["Distance"].default_value = 0.03
    nt.links.new(grain.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # 2. Corda fibrosa
    rope_mat, rnt, rbsdf, _ = _new_material("RaftRope")
    set_input(rbsdf, "Base Color", (0.34, 0.26, 0.16, 1.0))
    set_input(rbsdf, "Roughness", 0.92)

    # 3. Vela de linho envelhecido com translucidez ao sol rasante
    sail_mat, snt, sbsdf, _ = _new_material("RaftCanvasSail")
    stc = snt.nodes.new("ShaderNodeTexCoord")
    sn = snt.nodes.new("ShaderNodeTexNoise")
    sn.inputs["Scale"].default_value = 6.0
    sn.inputs["Detail"].default_value = 6.0
    snt.links.new(stc.outputs["Object"], sn.inputs["Vector"])
    sramp = snt.nodes.new("ShaderNodeValToRGB")
    sramp.color_ramp.elements[0].color = (0.44, 0.37, 0.28, 1.0)
    sramp.color_ramp.elements[1].color = (0.68, 0.61, 0.50, 1.0)
    snt.links.new(sn.outputs["Fac"], sramp.inputs["Fac"])
    snt.links.new(sramp.outputs["Color"], sbsdf.inputs["Base Color"])
    set_input(sbsdf, "Roughness", 0.86)
    set_input(sbsdf, "Subsurface Weight", 0.32)
    set_input(sbsdf, "Subsurface Scale", 0.04)

    # 4. Lanterna quente (emissão âmbar)
    lantern_mat, _, lbsdf, _ = _new_material("RaftLanternGlow")
    set_input(lbsdf, "Base Color", (1.0, 0.72, 0.34, 1.0))
    set_input(lbsdf, "Emission Color", (1.0, 0.68, 0.28, 1.0))
    set_input(lbsdf, "Emission Strength", 18.0)

    # 5. Manto escuro do náufrago
    cloak_mat, _, cbsdf, _ = _new_material("CastawayCloak")
    set_input(cbsdf, "Base Color", (0.09, 0.065, 0.048, 1.0))
    set_input(cbsdf, "Roughness", 0.88)

    return {
        "wood": wood_mat,
        "rope": rope_mat,
        "sail": sail_mat,
        "lantern": lantern_mat,
        "cloak": cloak_mat,
    }

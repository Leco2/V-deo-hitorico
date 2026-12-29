"""
Shaders PBR físicos em Cycles para o universo do Império de Ọ̀yọ́ (ZERO cara de plástico!):
Consulta o estilo.md antes de criar: paleta bipolar quente terroso/laterita/ocre (#261B16,
#624F40, #856B56, #DECAB3) x azul-ardósia (#0F1B29, #4B627A), compatível com luz neutra
5500K nas fichas e luz rasante 21° (~4076K) nas cenas finais.

Todos seguem a regra dos 3 tamanhos (macro + meso + micro) + imperfeições reais:
1. Pele negra/retinta africana calibrada para Cycles (SSS quente + poros + suor/oleosidade em Coat)
2. Laterita vermelha compactada (muralhas Odì e palácio Ààfin — ruína e intacta)
3. Madeira Iroko esculpida envelhecida (pilares Opón e Oṣé Ṣàngó)
4. Granito erodido das colinas de Old Oyo (Òkè Ajaka)
5. Solo de savana / terra vermelha + capim seco / palha de cobertura
6. Tecido Aṣọ Òkè trançado + couro envelhecido + ferro batido + livro antigo
"""
import bpy
from pathlib import Path
from cycles_utils import find_node, set_input

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
_SKINS_ROOT = _PROJECT_ROOT / "assets_3d" / "mpfb2_skins"


def _load_skin_image(path: Path, colorspace="sRGB"):
    abs_p = str(path.resolve())
    for img in bpy.data.images:
        if img.filepath == abs_p:
            return img
    img = bpy.data.images.load(abs_p, check_existing=True)
    try:
        img.colorspace_settings.name = colorspace
    except Exception:
        pass
    return img


def _new_mat(name):
    mat = bpy.data.materials.new(name)
    if hasattr(mat, "use_nodes"):
        mat.use_nodes = True
    nt = mat.node_tree
    bsdf = find_node(nt.nodes, "BSDF_PRINCIPLED")
    out = find_node(nt.nodes, "OUTPUT_MATERIAL")
    return mat, nt, bsdf, out


def make_african_skin_material(name="AfricanSkinCycles", sweat_level=0.20, dust_level=0.10, variant_age="young", char_key="sango"):
    """
    Shader Cycles VFX HIPER-REALISTA para pele negra africana de Ọ̀yọ́ (ZERO boneco / ZERO plástico!):
    - Albedo 4K fotográfico projetado pixel-a-pixel (`{char_key}_skin_oyo_diff.png`) com poros reais,
      lábios detalhados, sobrancelhas naturais e escarificações Àbàjà curadas na cor real da pele!
    - Subsurface Scattering físico `RANDOM_WALK_SKIN` (translucidez quente em narinas, orelhas e lábios)
    - Roughness fisiológico Zona-T 4K (`{char_key}_skin_oyo_rough.png`): leve brilho vivo natural na ponte do nariz,
      testa, maçãs e lábios x bochechas/mandíbula foscas!
    - Micro-relevo 4K (`{char_key}_skin_oyo_bump.png`): poros reais + sulcos dérmicos Àbàjà + vincos labiais!
    """
    mat, nt, bsdf, _ = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")

    custom_dir = _PROJECT_ROOT / "assets_3d" / "textures_custom"
    custom_diff = custom_dir / f"{char_key}_skin_oyo_diff.png"
    custom_bump = custom_dir / f"{char_key}_skin_oyo_bump.png"
    custom_rough = custom_dir / f"{char_key}_skin_oyo_rough.png"
    mid_diff = _SKINS_ROOT / "skins02" / "skins" / "mindfront_skin_male_african_middleage" / "skin_male_african_middleage.png"
    mid_nrm = _SKINS_ROOT / "skins02" / "skins" / "mindfront_skin_male_african_middleage" / "skin_male_african_middleage_NRM.png"

    diff_path = custom_diff if custom_diff.exists() else mid_diff
    use_photo_skin = diff_path.exists()

    if use_photo_skin:
        t_diff = nt.nodes.new("ShaderNodeTexImage")
        t_diff.image = _load_skin_image(diff_path, "sRGB")
        nt.links.new(tc.outputs["UV"], t_diff.inputs["Vector"])

        # Preserva a melanina fotográfica fiel do retrato cross-polarized (sem lavar nem escurecer demais!)
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.inputs["Saturation"].default_value = 1.02
        hsv.inputs["Value"].default_value = 0.94
        nt.links.new(t_diff.outputs["Color"], hsv.inputs["Color"])
        base_col_sock = hsv.outputs["Color"]
    else:
        tone_n = nt.nodes.new("ShaderNodeTexNoise")
        tone_n.inputs["Scale"].default_value = 4.5
        tone_n.inputs["Detail"].default_value = 6.0
        nt.links.new(tc.outputs["Object"], tone_n.inputs["Vector"])
        tone_ramp = nt.nodes.new("ShaderNodeValToRGB")
        tone_ramp.color_ramp.elements[0].color = (0.025, 0.011, 0.006, 1.0)
        tone_ramp.color_ramp.elements[1].color = (0.062, 0.030, 0.017, 1.0)
        nt.links.new(tone_n.outputs["Fac"], tone_ramp.inputs["Fac"])
        base_col_sock = tone_ramp.outputs["Color"]

    # Poeira fina laterítica bem sutil (concentrada no corpo sem sujar os poros do rosto) + AO anatômico!
    dust_n = nt.nodes.new("ShaderNodeTexNoise")
    dust_n.inputs["Scale"].default_value = 9.0
    dust_n.inputs["Detail"].default_value = 7.0
    nt.links.new(tc.outputs["Object"], dust_n.inputs["Vector"])

    dust_fac = nt.nodes.new("ShaderNodeMath")
    dust_fac.operation = "MULTIPLY"
    dust_fac.inputs[1].default_value = dust_level * 0.45
    nt.links.new(dust_n.outputs["Fac"], dust_fac.inputs[0])

    col_mix = nt.nodes.new("ShaderNodeMix")
    col_mix.data_type = "RGBA"
    nt.links.new(dust_fac.outputs["Value"], col_mix.inputs["Factor"])
    nt.links.new(base_col_sock, col_mix.inputs[6])
    col_mix.inputs[7].default_value = (0.20, 0.075, 0.038, 1.0)

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.09
    col_ao = nt.nodes.new("ShaderNodeMix")
    col_ao.data_type = "RGBA"
    col_ao.blend_type = "MULTIPLY"
    col_ao.inputs["Factor"].default_value = 0.48
    nt.links.new(col_mix.outputs[2], col_ao.inputs[6])
    nt.links.new(ao.outputs["AO"], col_ao.inputs[7])
    nt.links.new(col_ao.outputs[2], bsdf.inputs["Base Color"])

    # Subsurface Scattering físico REAL de pele humana (Random Walk Skin)!
    try:
        bsdf.subsurface_method = "RANDOM_WALK_SKIN"
    except Exception:
        pass
    set_input(bsdf, "Subsurface Weight", 0.14)
    set_input(bsdf, "Subsurface Scale", 0.008)
    set_input(bsdf, "Subsurface Radius", (0.78, 0.24, 0.09))
    set_input(bsdf, "Specular IOR Level", 0.36)

    # Roughness fisiológico Zona-T 4K + micro-oleosidade viva APENAS na Zona-T (Coat 0.0 -> 0.11)!
    if custom_rough.exists():
        t_rg = nt.nodes.new("ShaderNodeTexImage")
        t_rg.image = _load_skin_image(custom_rough, "Non-Color")
        nt.links.new(tc.outputs["UV"], t_rg.inputs["Vector"])
        nt.links.new(t_rg.outputs["Color"], bsdf.inputs["Roughness"])

        coat_map = nt.nodes.new("ShaderNodeMapRange")
        coat_map.clamp = True
        coat_map.inputs["From Min"].default_value = 0.40
        coat_map.inputs["From Max"].default_value = 0.62
        coat_map.inputs["To Min"].default_value = 0.12
        coat_map.inputs["To Max"].default_value = 0.0
        nt.links.new(t_rg.outputs["Color"], coat_map.inputs["Value"])
        if "Coat Weight" in bsdf.inputs:
            nt.links.new(coat_map.outputs["Result"], bsdf.inputs["Coat Weight"])
        set_input(bsdf, "Coat Roughness", 0.30)
    else:
        set_input(bsdf, "Roughness", 0.68)
        set_input(bsdf, "Coat Weight", 0.0)

    # Cadeia de relevo VFX em 3 escalas:
    # 1) Normal Map base do corpo em baixa força (0.35 para não borrar os poros 4K do rosto!)
    # 2) Micro-relevo 4K fotográfico real de poros, rugas, vincos labiais e cicatrizes Àbàjà curadas!
    # 3) Micro-grão dermal sub-milimétrico para close extremo!
    cur_norm = None
    if use_photo_skin and mid_nrm.exists():
        t_nrm = nt.nodes.new("ShaderNodeTexImage")
        t_nrm.image = _load_skin_image(mid_nrm, "Non-Color")
        nt.links.new(tc.outputs["UV"], t_nrm.inputs["Vector"])
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = 0.35
        nt.links.new(t_nrm.outputs["Color"], nm.inputs["Color"])
        cur_norm = nm.outputs["Normal"]

    if custom_bump.exists():
        t_sc = nt.nodes.new("ShaderNodeTexImage")
        t_sc.image = _load_skin_image(custom_bump, "Non-Color")
        nt.links.new(tc.outputs["UV"], t_sc.inputs["Vector"])
        b_scar = nt.nodes.new("ShaderNodeBump")
        b_scar.inputs["Strength"].default_value = 0.85
        b_scar.inputs["Distance"].default_value = 0.0028
        nt.links.new(t_sc.outputs["Color"], b_scar.inputs["Height"])
        if cur_norm is not None:
            nt.links.new(cur_norm, b_scar.inputs["Normal"])
        cur_norm = b_scar.outputs["Normal"]

    pores = nt.nodes.new("ShaderNodeTexVoronoi")
    pores.feature = "F1"
    pores.inputs["Scale"].default_value = 820.0
    nt.links.new(tc.outputs["Object"], pores.inputs["Vector"])

    b_pore = nt.nodes.new("ShaderNodeBump")
    b_pore.inputs["Strength"].default_value = 0.09
    b_pore.inputs["Distance"].default_value = 0.0005
    nt.links.new(pores.outputs["Distance"], b_pore.inputs["Height"])
    if cur_norm is not None:
        nt.links.new(cur_norm, b_pore.inputs["Normal"])

    nt.links.new(b_pore.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_laterite_mud_material(name="LateriteMudCycles", ruined=False):
    """
    Barro vermelho laterítico realista de Ọ̀yọ́-Ilé (casado com ficha-arquitetura-4-angulos.png):
    - Nível 1 (Macro): fiadas horizontais compactadas de barro + variação de erosão
    - Nível 2 (Meso): sulcos verticais suaves de chuva + fissuras ESPARSAS e tortuosas (nunca grade Voronoi!)
    - Nível 3 (Micro): granulação arenosa fina, grãos e poros da argila laterítica
    """
    mat, nt, bsdf, out = _new_mat(name)
    try:
        mat.displacement_method = "BOTH"
    except Exception:
        pass

    tc = nt.nodes.new("ShaderNodeTexCoord")

    # Distorção orgânica das coordenadas para eliminar qualquer padrão geométrico
    warp_n = nt.nodes.new("ShaderNodeTexNoise")
    warp_n.inputs["Scale"].default_value = 2.8
    warp_n.inputs["Detail"].default_value = 8.0
    warp_n.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], warp_n.inputs["Vector"])

    warped_co = nt.nodes.new("ShaderNodeMix")
    warped_co.data_type = "VECTOR"
    warped_co.inputs["Factor"].default_value = 0.28
    nt.links.new(tc.outputs["Object"], warped_co.inputs[4])
    nt.links.new(warp_n.outputs["Color"], warped_co.inputs[5])

    # Nível 1: Fiadas horizontais de barro compactado (eixo Z)
    courses = nt.nodes.new("ShaderNodeTexWave")
    courses.wave_type = "BANDS"
    courses.bands_direction = "Z"
    courses.inputs["Scale"].default_value = 0.72
    courses.inputs["Distortion"].default_value = 5.5
    courses.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], courses.inputs["Vector"])

    # Nível 2: Sulcos verticais de chuva + reboco irregular de mão
    rain_mp = nt.nodes.new("ShaderNodeMapping")
    rain_mp.inputs["Scale"].default_value = (2.8, 2.8, 0.28)
    nt.links.new(tc.outputs["Object"], rain_mp.inputs["Vector"])

    rain_erosion = nt.nodes.new("ShaderNodeTexNoise")
    rain_erosion.inputs["Scale"].default_value = 1.4
    rain_erosion.inputs["Detail"].default_value = 10.0
    rain_erosion.inputs["Roughness"].default_value = 0.72
    nt.links.new(rain_mp.outputs["Vector"], rain_erosion.inputs["Vector"])

    # Fissuras FINAS e ESPARSAS (Voronoi muito distorcido + mascarado para aparecer só em 20% da parede!)
    cracks_vor = nt.nodes.new("ShaderNodeTexVoronoi")
    cracks_vor.feature = "DISTANCE_TO_EDGE"
    cracks_vor.inputs["Scale"].default_value = 1.35 if ruined else 0.95
    nt.links.new(warped_co.outputs[1], cracks_vor.inputs["Vector"])

    cracks_thin = nt.nodes.new("ShaderNodeMapRange")
    cracks_thin.clamp = True
    cracks_thin.inputs["From Min"].default_value = 0.0
    cracks_thin.inputs["From Max"].default_value = 0.014 if ruined else 0.008
    cracks_thin.inputs["To Min"].default_value = 1.0  # 1 = dentro da fissura fina
    cracks_thin.inputs["To Max"].default_value = 0.0  # 0 = parede intacta
    nt.links.new(cracks_vor.outputs["Distance"], cracks_thin.inputs["Value"])

    crack_mask_n = nt.nodes.new("ShaderNodeTexNoise")
    crack_mask_n.inputs["Scale"].default_value = 0.65
    crack_mask_n.inputs["Detail"].default_value = 4.0
    nt.links.new(tc.outputs["Object"], crack_mask_n.inputs["Vector"])

    crack_mask = nt.nodes.new("ShaderNodeMapRange")
    crack_mask.clamp = True
    crack_mask.inputs["From Min"].default_value = 0.48 if ruined else 0.56
    crack_mask.inputs["From Max"].default_value = 0.66
    nt.links.new(crack_mask_n.outputs["Fac"], crack_mask.inputs["Value"])

    crack_final = nt.nodes.new("ShaderNodeMath")
    crack_final.operation = "MULTIPLY"
    nt.links.new(cracks_thin.outputs["Result"], crack_final.inputs[0])
    nt.links.new(crack_mask.outputs["Result"], crack_final.inputs[1])

    # Nível 3: Granulação arenosa fina, pedrinhas e poros da laterita
    grit = nt.nodes.new("ShaderNodeTexNoise")
    grit.inputs["Scale"].default_value = 55.0
    grit.inputs["Detail"].default_value = 12.0
    grit.inputs["Roughness"].default_value = 0.82
    nt.links.new(tc.outputs["Object"], grit.inputs["Vector"])

    # Cor laterítica quente autêntica (#7D4730 -> #A46546)
    color_n = nt.nodes.new("ShaderNodeTexNoise")
    color_n.inputs["Scale"].default_value = 0.48
    color_n.inputs["Detail"].default_value = 8.0
    color_n.inputs["Roughness"].default_value = 0.68
    nt.links.new(tc.outputs["Object"], color_n.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.22
    ramp.color_ramp.elements[0].color = (0.16, 0.056, 0.028, 1.0) if ruined else (0.20, 0.072, 0.036, 1.0)
    e_mid = ramp.color_ramp.elements.new(0.55)
    e_mid.color = (0.27, 0.110, 0.055, 1.0) if ruined else (0.31, 0.128, 0.064, 1.0)
    ramp.color_ramp.elements[2].position = 0.86
    ramp.color_ramp.elements[2].color = (0.38, 0.185, 0.102, 1.0)
    nt.links.new(color_n.outputs["Fac"], ramp.inputs["Fac"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 1.4

    # Escurece sutilmente apenas dentro das fissuras finas (nunca preto caricato!)
    crack_inv = nt.nodes.new("ShaderNodeMapRange")
    crack_inv.clamp = True
    crack_inv.inputs["From Min"].default_value = 0.0
    crack_inv.inputs["From Max"].default_value = 1.0
    crack_inv.inputs["To Min"].default_value = 1.0
    crack_inv.inputs["To Max"].default_value = 0.42
    nt.links.new(crack_final.outputs["Value"], crack_inv.inputs["Value"])

    ao_crack = nt.nodes.new("ShaderNodeMath")
    ao_crack.operation = "MULTIPLY"
    nt.links.new(ao.outputs["AO"], ao_crack.inputs[0])
    nt.links.new(crack_inv.outputs["Result"], ao_crack.inputs[1])

    col_ao = nt.nodes.new("ShaderNodeMix")
    col_ao.data_type = "RGBA"
    col_ao.blend_type = "MULTIPLY"
    col_ao.inputs["Factor"].default_value = 0.78
    nt.links.new(ramp.outputs["Color"], col_ao.inputs[6])
    nt.links.new(ao_crack.outputs["Value"], col_ao.inputs[7])
    nt.links.new(col_ao.outputs[2], bsdf.inputs["Base Color"])

    set_input(bsdf, "Roughness", 0.93 if ruined else 0.88)
    set_input(bsdf, "Specular IOR Level", 0.24)

    # Cadeia de Bump 3 escalas (grão fino + fissuras esparsas + sulcos de reboco/chuva)
    b_micro = nt.nodes.new("ShaderNodeBump")
    b_micro.inputs["Strength"].default_value = 0.72
    b_micro.inputs["Distance"].default_value = 0.015
    nt.links.new(grit.outputs["Fac"], b_micro.inputs["Height"])

    b_crack = nt.nodes.new("ShaderNodeBump")
    b_crack.inputs["Strength"].default_value = 0.65
    b_crack.inputs["Distance"].default_value = 0.035
    nt.links.new(crack_inv.outputs["Result"], b_crack.inputs["Height"])
    nt.links.new(b_micro.outputs["Normal"], b_crack.inputs["Normal"])

    b_rain = nt.nodes.new("ShaderNodeBump")
    b_rain.inputs["Strength"].default_value = 0.58
    b_rain.inputs["Distance"].default_value = 0.09
    nt.links.new(rain_erosion.outputs["Fac"], b_rain.inputs["Height"])
    nt.links.new(b_crack.outputs["Normal"], b_rain.inputs["Normal"])
    nt.links.new(b_rain.outputs["Normal"], bsdf.inputs["Normal"])

    disp_h = nt.nodes.new("ShaderNodeMath")
    disp_h.operation = "MULTIPLY_ADD"
    disp_h.inputs[1].default_value = 0.45
    nt.links.new(courses.outputs["Fac"], disp_h.inputs[0])
    nt.links.new(rain_erosion.outputs["Fac"], disp_h.inputs[2])

    disp = nt.nodes.new("ShaderNodeDisplacement")
    disp.inputs["Midlevel"].default_value = 0.7
    disp.inputs["Scale"].default_value = 0.14 if ruined else 0.055
    nt.links.new(disp_h.outputs["Value"], disp.inputs["Height"])
    nt.links.new(disp.outputs["Displacement"], out.inputs["Displacement"])
    return mat


def make_carved_iroko_wood_material(name="CarvedIrokoWoodCycles", polished_patina=False):
    """Madeira dura africana Iroko envelhecida (sem brilho plástico — textura fibrosa real!)."""
    mat, nt, bsdf, _ = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (9.0, 9.0, 1.1)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    grain = nt.nodes.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value = 3.2
    grain.inputs["Detail"].default_value = 10.0
    grain.inputs["Roughness"].default_value = 0.72
    nt.links.new(mp.outputs["Vector"], grain.inputs["Vector"])

    fine = nt.nodes.new("ShaderNodeTexNoise")
    fine.inputs["Scale"].default_value = 42.0
    fine.inputs["Detail"].default_value = 8.0
    nt.links.new(mp.outputs["Vector"], fine.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.045, 0.024, 0.013, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.145, 0.088, 0.048, 1.0)
    nt.links.new(grain.outputs["Fac"], ramp.inputs["Fac"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.28

    col_ao = nt.nodes.new("ShaderNodeMix")
    col_ao.data_type = "RGBA"
    col_ao.blend_type = "MULTIPLY"
    col_ao.inputs["Factor"].default_value = 0.85
    nt.links.new(ramp.outputs["Color"], col_ao.inputs[6])
    nt.links.new(ao.outputs["AO"], col_ao.inputs[7])
    nt.links.new(col_ao.outputs[2], bsdf.inputs["Base Color"])

    set_input(bsdf, "Roughness", 0.56 if polished_patina else 0.78)
    set_input(bsdf, "Coat Weight", 0.14 if polished_patina else 0.02)
    set_input(bsdf, "Coat Roughness", 0.34)

    b1 = nt.nodes.new("ShaderNodeBump")
    b1.inputs["Strength"].default_value = 0.55
    b1.inputs["Distance"].default_value = 0.005
    nt.links.new(fine.outputs["Fac"], b1.inputs["Height"])

    b2 = nt.nodes.new("ShaderNodeBump")
    b2.inputs["Strength"].default_value = 0.78
    b2.inputs["Distance"].default_value = 0.016
    nt.links.new(grain.outputs["Fac"], b2.inputs["Height"])
    nt.links.new(b1.outputs["Normal"], b2.inputs["Normal"])
    nt.links.new(b2.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_granite_hill_material(name="OldOyoGraniteCycles"):
    """Domos de granito pré-cambriano (inselbergs de Old Oyo / Òkè Ajaka): manchas orgânicas sem listras."""
    mat, nt, bsdf, out = _new_mat(name)
    try:
        mat.displacement_method = "BOTH"
    except Exception:
        pass
    tc = nt.nodes.new("ShaderNodeTexCoord")

    # Ruído mineral em 3 escalas (macro manchas de água/líquen escuro + meso rocha + micro grão)
    macro_n = nt.nodes.new("ShaderNodeTexNoise")
    macro_n.inputs["Scale"].default_value = 0.16
    macro_n.inputs["Detail"].default_value = 8.0
    macro_n.inputs["Roughness"].default_value = 0.62
    macro_n.inputs["Distortion"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], macro_n.inputs["Vector"])

    # Escorrimento vertical escuro típico de inselbergs africanos (chuva tropical no granito!)
    streak_mp = nt.nodes.new("ShaderNodeMapping")
    streak_mp.inputs["Scale"].default_value = (1.6, 1.6, 0.22)
    nt.links.new(tc.outputs["Object"], streak_mp.inputs["Vector"])

    streaks = nt.nodes.new("ShaderNodeTexNoise")
    streaks.inputs["Scale"].default_value = 0.55
    streaks.inputs["Detail"].default_value = 8.0
    streaks.inputs["Roughness"].default_value = 0.68
    nt.links.new(streak_mp.outputs["Vector"], streaks.inputs["Vector"])

    meso = nt.nodes.new("ShaderNodeTexNoise")
    meso.inputs["Scale"].default_value = 1.45
    meso.inputs["Detail"].default_value = 12.0
    meso.inputs["Roughness"].default_value = 0.78
    nt.links.new(tc.outputs["Object"], meso.inputs["Vector"])

    fine = nt.nodes.new("ShaderNodeTexNoise")
    fine.inputs["Scale"].default_value = 18.0
    fine.inputs["Detail"].default_value = 10.0
    fine.inputs["Roughness"].default_value = 0.82
    nt.links.new(tc.outputs["Object"], fine.inputs["Vector"])

    col_mix = nt.nodes.new("ShaderNodeMath")
    col_mix.operation = "MULTIPLY_ADD"
    col_mix.inputs[1].default_value = 0.48
    nt.links.new(streaks.outputs["Fac"], col_mix.inputs[0])
    nt.links.new(macro_n.outputs["Fac"], col_mix.inputs[2])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.30
    ramp.color_ramp.elements[0].color = (0.048, 0.044, 0.040, 1.0)  # granito úmido/escuro de escorrimento
    e1 = ramp.color_ramp.elements.new(0.62)
    e1.color = (0.125, 0.112, 0.098, 1.0)  # cinza-terroso pré-cambriano
    ramp.color_ramp.elements[2].position = 0.94
    ramp.color_ramp.elements[2].color = (0.215, 0.158, 0.115, 1.0)  # poeira ocre/laterita nos topos
    nt.links.new(col_mix.outputs["Value"], ramp.inputs["Fac"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 4.0

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.72
    nt.links.new(ramp.outputs["Color"], mix_ao.inputs[6])
    nt.links.new(ao.outputs["AO"], mix_ao.inputs[7])
    nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])
    set_input(bsdf, "Roughness", 0.89)

    b1 = nt.nodes.new("ShaderNodeBump")
    b1.inputs["Strength"].default_value = 0.50
    b1.inputs["Distance"].default_value = 0.06
    nt.links.new(fine.outputs["Fac"], b1.inputs["Height"])

    b2 = nt.nodes.new("ShaderNodeBump")
    b2.inputs["Strength"].default_value = 0.62
    b2.inputs["Distance"].default_value = 0.22
    nt.links.new(meso.outputs["Fac"], b2.inputs["Height"])
    nt.links.new(b1.outputs["Normal"], b2.inputs["Normal"])
    nt.links.new(b2.outputs["Normal"], bsdf.inputs["Normal"])

    disp = nt.nodes.new("ShaderNodeDisplacement")
    disp.inputs["Midlevel"].default_value = 0.5
    disp.inputs["Scale"].default_value = 0.30
    nt.links.new(macro_n.outputs["Fac"], disp.inputs["Height"])
    nt.links.new(disp.outputs["Displacement"], out.inputs["Displacement"])
    return mat


def make_savannah_earth_material(name="SavannahLateriteEarth"):
    mat, nt, bsdf, _ = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 0.35
    n1.inputs["Detail"].default_value = 8.0
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])

    n2 = nt.nodes.new("ShaderNodeTexNoise")
    n2.inputs["Scale"].default_value = 18.0
    n2.inputs["Detail"].default_value = 8.0
    nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.17, 0.060, 0.028, 1.0)  # terra vermelha laterítica
    e1 = ramp.color_ramp.elements.new(0.60)
    e1.color = (0.26, 0.115, 0.052, 1.0)
    ramp.color_ramp.elements[2].position = 0.85
    ramp.color_ramp.elements[2].color = (0.24, 0.175, 0.088, 1.0)  # capim seco / poeira ocre
    nt.links.new(n1.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    set_input(bsdf, "Roughness", 0.92)

    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = 0.80
    b.inputs["Distance"].default_value = 0.08
    nt.links.new(n2.outputs["Fac"], b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_thatch_or_grass_material(name="SavannahGrassThatch", dry=True):
    """Capim seco/oliva da savana ou palha — fibras verticais naturais (ZERO listras zebra horizontais!)."""
    mat, nt, bsdf, _ = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")

    # Estica o ruído verticalmente (fibras longitudinais de folha/capim!)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (6.0, 6.0, 0.55)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 0.85
    n_macro.inputs["Detail"].default_value = 6.0
    n_macro.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], n_macro.inputs["Vector"])

    n_fiber = nt.nodes.new("ShaderNodeTexNoise")
    n_fiber.inputs["Scale"].default_value = 18.0
    n_fiber.inputs["Detail"].default_value = 8.0
    n_fiber.inputs["Roughness"].default_value = 0.72
    nt.links.new(mp.outputs["Vector"], n_fiber.inputs["Vector"])

    mix_f = nt.nodes.new("ShaderNodeMath")
    mix_f.operation = "MULTIPLY_ADD"
    mix_f.inputs[1].default_value = 0.45
    nt.links.new(n_fiber.outputs["Fac"], mix_f.inputs[0])
    nt.links.new(n_macro.outputs["Fac"], mix_f.inputs[2])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    if dry:
        # Palha/capim alto seco da savana de Old Oyo (ocre-palha-âmbar, < 1% verde puro — estilo.md)
        ramp.color_ramp.elements[0].position = 0.30
        ramp.color_ramp.elements[0].color = (0.115, 0.082, 0.036, 1.0)
        e1 = ramp.color_ramp.elements.new(0.65)
        e1.color = (0.245, 0.180, 0.078, 1.0)
        ramp.color_ramp.elements[2].position = 0.95
        ramp.color_ramp.elements[2].color = (0.37, 0.275, 0.130, 1.0)
    else:
        # Folhagem seca de acácia da savana (oliva-acinzentado queimado de sol — nunca verde saturado!)
        ramp.color_ramp.elements[0].position = 0.28
        ramp.color_ramp.elements[0].color = (0.055, 0.062, 0.028, 1.0)
        e1 = ramp.color_ramp.elements.new(0.65)
        e1.color = (0.115, 0.118, 0.052, 1.0)
        ramp.color_ramp.elements[2].position = 0.95
        ramp.color_ramp.elements[2].color = (0.195, 0.175, 0.082, 1.0)
    nt.links.new(mix_f.outputs["Value"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    set_input(bsdf, "Roughness", 0.86)
    set_input(bsdf, "Subsurface Weight", 0.22)
    set_input(bsdf, "Subsurface Scale", 0.015)

    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = 0.38
    b.inputs["Distance"].default_value = 0.012
    nt.links.new(n_fiber.outputs["Fac"], b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_gnarled_root_bark_material(name="GnarledRootBarkCycles"):
    """Casca retorcida de raízes gigantes de figueira/baobá tomadas por poeira laterítica vermelha."""
    mat, nt, bsdf, out = _new_mat(name)
    try:
        mat.displacement_method = "BOTH"
    except Exception:
        pass
    tc = nt.nodes.new("ShaderNodeTexCoord")

    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (4.5, 4.5, 1.2)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    bark = nt.nodes.new("ShaderNodeTexNoise")
    bark.inputs["Scale"].default_value = 3.8
    bark.inputs["Detail"].default_value = 12.0
    bark.inputs["Roughness"].default_value = 0.78
    bark.inputs["Distortion"].default_value = 1.6
    nt.links.new(mp.outputs["Vector"], bark.inputs["Vector"])

    crevice = nt.nodes.new("ShaderNodeTexVoronoi")
    crevice.feature = "DISTANCE_TO_EDGE"
    crevice.inputs["Scale"].default_value = 4.2
    nt.links.new(mp.outputs["Vector"], crevice.inputs["Vector"])

    # Mistura casca marrom-acinzentada seca + poeira vermelha laterítica entranhada nas fendas!
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.22
    ramp.color_ramp.elements[0].color = (0.048, 0.028, 0.018, 1.0)  # casca escura nas ranhuras
    e1 = ramp.color_ramp.elements.new(0.55)
    e1.color = (0.145, 0.095, 0.062, 1.0)  # madeira/casca envelhecida
    ramp.color_ramp.elements[2].position = 0.84
    ramp.color_ramp.elements[2].color = (0.24, 0.115, 0.062, 1.0)  # poeira vermelha laterítica
    nt.links.new(bark.outputs["Fac"], ramp.inputs["Fac"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.45

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.82
    nt.links.new(ramp.outputs["Color"], mix_ao.inputs[6])
    nt.links.new(ao.outputs["AO"], mix_ao.inputs[7])
    nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])

    set_input(bsdf, "Roughness", 0.90)
    set_input(bsdf, "Specular IOR Level", 0.25)

    b1 = nt.nodes.new("ShaderNodeBump")
    b1.inputs["Strength"].default_value = 0.85
    b1.inputs["Distance"].default_value = 0.025
    nt.links.new(bark.outputs["Fac"], b1.inputs["Height"])

    b2 = nt.nodes.new("ShaderNodeBump")
    b2.inputs["Strength"].default_value = 0.55
    b2.inputs["Distance"].default_value = 0.018
    nt.links.new(crevice.outputs["Distance"], b2.inputs["Height"])
    nt.links.new(b1.outputs["Normal"], b2.inputs["Normal"])
    nt.links.new(b2.outputs["Normal"], bsdf.inputs["Normal"])

    disp = nt.nodes.new("ShaderNodeDisplacement")
    disp.inputs["Midlevel"].default_value = 0.5
    disp.inputs["Scale"].default_value = 0.045
    nt.links.new(bark.outputs["Fac"], disp.inputs["Height"])
    nt.links.new(disp.outputs["Displacement"], out.inputs["Displacement"])
    return mat


def make_forged_iron_material(name="ForgedIronCycles"):
    mat, nt, bsdf, _ = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 28.0
    n.inputs["Detail"].default_value = 8.0
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
    set_input(bsdf, "Base Color", (0.16, 0.14, 0.13, 1.0))
    set_input(bsdf, "Metallic", 0.88)
    set_input(bsdf, "Roughness", 0.44)
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = 0.45
    b.inputs["Distance"].default_value = 0.008
    nt.links.new(n.outputs["Fac"], b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_antique_book_materials():
    leather, lnt, lbsdf, _ = _new_mat("AntiqueBookLeather")
    set_input(lbsdf, "Base Color", (0.10, 0.042, 0.025, 1.0))
    set_input(lbsdf, "Roughness", 0.58)
    set_input(lbsdf, "Coat Weight", 0.18)

    paper, pnt, pbsdf, _ = _new_mat("AntiqueParchmentPaper")
    tc = pnt.nodes.new("ShaderNodeTexCoord")

    age = pnt.nodes.new("ShaderNodeTexNoise")
    age.inputs["Scale"].default_value = 7.5
    age.inputs["Detail"].default_value = 8.0
    age.inputs["Roughness"].default_value = 0.7
    pnt.links.new(tc.outputs["Object"], age.inputs["Vector"])

    # Texto impresso fino e suave em blocos (com margens limpas — nunca listras zebra!)
    lines = pnt.nodes.new("ShaderNodeTexWave")
    lines.wave_type = "BANDS"
    lines.bands_direction = "Y"
    lines.inputs["Scale"].default_value = 44.0
    lines.inputs["Distortion"].default_value = 1.6
    pnt.links.new(tc.outputs["Object"], lines.inputs["Vector"])

    sep = pnt.nodes.new("ShaderNodeSeparateXYZ")
    pnt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    # Mistura papel envelhecido (#DECAB3) com textura sutil de tinta sépia
    ink_mix = pnt.nodes.new("ShaderNodeMath")
    ink_mix.operation = "MULTIPLY_ADD"
    ink_mix.inputs[1].default_value = 0.25
    pnt.links.new(lines.outputs["Fac"], ink_mix.inputs[0])
    pnt.links.new(age.outputs["Fac"], ink_mix.inputs[2])

    pramp = pnt.nodes.new("ShaderNodeValToRGB")
    pramp.color_ramp.elements[0].position = 0.22
    pramp.color_ramp.elements[0].color = (0.36, 0.28, 0.19, 1.0)
    pramp.color_ramp.elements[1].position = 0.68
    pramp.color_ramp.elements[1].color = (0.66, 0.56, 0.42, 1.0)
    pnt.links.new(ink_mix.outputs["Value"], pramp.inputs["Fac"])
    pnt.links.new(pramp.outputs["Color"], pbsdf.inputs["Base Color"])
    set_input(pbsdf, "Roughness", 0.90)

    b = pnt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = 0.18
    b.inputs["Distance"].default_value = 0.002
    pnt.links.new(age.outputs["Fac"], b.inputs["Height"])
    pnt.links.new(b.outputs["Normal"], pbsdf.inputs["Normal"])
    return leather, paper

"""
Cena 01 Oficial — NÍVEL DOCUMENTÁRIO FOTOGRAMÉTRICO em Blender + Cycles: As Ruínas de Ọ̀yọ́-Ilé (0 s -> 18 s).
Consulta o estilo.md antes de criar:
- Paleta bipolar quente laterita/savana (#7A442E, #856B56, #F2CFA8 a ~4.076 K) x azul-ardósia (#4B627A)
- Ativos fotogramétricos CC0 2K reais (Poly Haven — coleção africana Namaqualand):
  * Terreno em solo laterítico vermelho 2K real (red_laterite_soil_stones) com anti-tiling
  * Muralhas Odì e ruínas Ààfin em barro rachado 2K real (cracked_red_ground) + Normal + Displacement
  * Raízes gigantes com casca 2K real (bark_brown_02) + raízes fotogramétricas pine_roots (41k verts)
  * Cordilheira Òkè Ajaka construída com penhascos africanos escaneados (namaqualand_cliff_01/02) + matacões!
  * Árvores reais da savana africana (searsia_burchellii, 287k verts) + arbustos (wild_rooibos_bush) + capim escaneado!
  * HDRI solar africano real (goegap_road_2k.exr) + sol rasante 20° (azimute 124°) + poeira volumétrica
  * DOF real de lente por plano + partículas de poeira iluminadas + pós-produção de estilo.md (glare + vinheta 19%)

Uso:
  blender --factory-startup -b -P blender/render_cena01_oyo.py -- \
    --camera scenes/cena01_oyo_ile/camera.json \
    --out-dir output/cena01_oyo_final_test \
    --quality final \
    --samples 48 \
    --frames 60,204,372
"""
import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bmesh
import bpy
from mathutils import Euler, Vector

from assets_oyo import (
    build_carved_opon_pillar,
    build_ruined_odi_wall,
)
from cycles_utils import aim_camera, apply_estilo_md_world, configure_cycles, reset_scene
from materials_oyo import (
    make_carved_iroko_wood_material,
    make_gnarled_root_bark_material,
    make_granite_hill_material,
    make_laterite_mud_material,
    make_savannah_earth_material,
    make_thatch_or_grass_material,
)
from polyhaven_oyo import (
    apply_estilo_md_compositor,
    apply_estilo_md_hdri_world,
    load_ph_model_prototypes,
    make_multilayer_oyo_stone_mud_material,
    make_ph_pbr_material,
    make_weathered_wood_ph_material,
    polyhaven_ready,
    spawn_instance,
)


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--camera", default="scenes/cena01_oyo_ile/camera.json")
    p.add_argument("--out-dir", default="output/cena01_oyo_frames")
    p.add_argument("--quality", choices=["still-low", "video-low", "final", "final-1080p"], default="still-low")
    p.add_argument("--samples", type=int, default=None)
    p.add_argument("--frames", default=None)
    p.add_argument("--start-frame", type=int, default=None)
    p.add_argument("--end-frame", type=int, default=None)
    return p.parse_args(argv)


def _eval_terrain_z(x, y):
    base = math.sin(x * 0.055) * 0.45 + math.cos(y * 0.048) * 0.42 + math.sin((x - y) * 0.14) * 0.16
    flat_mask = 1.0 - 0.72 * math.exp(-((x / 18.0) ** 2 + (y / 14.0) ** 2))
    hill_rise = max(0.0, (y - 44.0) * 0.20)
    return base * flat_mask + hill_rise


def _scatter_floating_dust_motes():
    """Pequenos grãos de poeira dourada suspensos na contraluz rasante (Planos 1 e 2)."""
    bm = bmesh.new()
    for i in range(180):
        h1 = ((i * 73 + 17) % 1000) / 1000.0
        h2 = ((i * 199 + 43) % 1000) / 1000.0
        h3 = ((i * 313 + 71) % 1000) / 1000.0
        x = (h1 - 0.5) * 14.0
        y = -17.0 + h2 * 19.0
        z = 0.45 + h3 * 3.6
        r = 0.006 + (i % 4) * 0.003
        ret = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r)
        bmesh.ops.translate(bm, vec=(x, y, z), verts=ret["verts"])
    m = bpy.data.meshes.new("SavannahDustMotesMesh")
    bm.to_mesh(m)
    bm.free()
    obj = bpy.data.objects.new("SavannahDustMotes", m)
    bpy.context.scene.collection.objects.link(obj)
    mat = bpy.data.materials.new("DustMotesMat")
    if hasattr(mat, "use_nodes"):
        mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.86, 0.72, 0.54, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.85
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.95, 0.78, 0.56, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 0.25
    obj.data.materials.append(mat)
    obj.visible_shadow = False


def build_oyo_ile_photoreal_world(scene):
    use_ph = polyhaven_ready()
    print(f"[Cena 01] Modo fotogramétrico Poly Haven 2K: {'ATIVO' if use_ph else 'FALLBACK PROCEDURAL'}", flush=True)

    # 1. MATERIAIS PBR 2K FOTOGRÁFICOS REAIS (ou fallback procedural)
    if use_ph:
        earth_mat = make_ph_pbr_material(
            "red_laterite_soil_stones",
            name="OyoTerrainLateritePH2K",
            uv_scale=(1.0, 1.0, 1.0),
            tint_rgb=(0.98, 0.72, 0.56),
            tint_fac=0.25,
            normal_strength=1.35,
            disp_scale=0.08,
            use_uv=True,
            anti_tile=True,
        )
        # MURALHA EM 5 CAMADAS REAIS: Pedra bruta (stone_wall 2K) + barro vermelho rachado descascando + chuva + poeira base + AO!
        mud_ruin = make_multilayer_oyo_stone_mud_material("OyoRuinedWall5LayerStoneLaterite")
        aafin_mud = mud_ruin
        root_bark = make_ph_pbr_material(
            "bark_brown_02",
            name="OyoGiantRootBarkPH2K",
            uv_scale=(1.6, 1.6, 1.6),
            tint_rgb=(0.76, 0.58, 0.45),
            tint_fac=0.38,
            normal_strength=1.55,
            disp_scale=0.050,
            rough_add=0.05,
            use_uv=True,
            anti_tile=False,
        )
    else:
        earth_mat = make_savannah_earth_material("OyoSceneLateriteEarth")
        mud_ruin = make_laterite_mud_material("OyoSceneRuinMud", ruined=True)
        aafin_mud = mud_ruin
        root_bark = make_gnarled_root_bark_material("OyoSceneRootBark")

    wood_mat = make_weathered_wood_ph_material("OyoSceneOponWoodPH2K") if use_ph else make_carved_iroko_wood_material("OyoSceneOponWood", polished_patina=False)
    grass_mat_fallback = make_thatch_or_grass_material("OyoSceneDryGrass", dry=True)

    # 2. TERRENO EXTENSO DE SAVANA E TERRA VERMELHA LATERÍTICA (320 m x 320 m, leve na RAM + NormalMap 2K!)
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=120, y_segments=120, size=160.0)
    for v in bm.verts:
        wx = v.co.x
        wy = v.co.y + 30.0
        v.co = Vector((wx, wy, _eval_terrain_z(wx, wy)))
    tm = bpy.data.meshes.new("OyoSavannahTerrainMesh")
    bm.to_mesh(tm)
    bm.free()
    uv_t = tm.uv_layers.new(name="UVMap")
    for poly in tm.polygons:
        for li in poly.loop_indices:
            co = tm.vertices[tm.loops[li].vertex_index].co
            uv_t.data[li].uv = (co.x / 4.2, co.y / 4.2)
    terr = bpy.data.objects.new("OyoSavannahTerrain", tm)
    bpy.context.scene.collection.objects.link(terr)
    terr.data.materials.append(earth_mat)
    for p in terr.data.polygons:
        p.use_smooth = True

    # 3. MURALHA PRINCIPAL ODÌ EM RUÍNAS + RAÍZES GIGANTES (com PBR 2K real!)
    build_ruined_odi_wall(
        location=(0.0, 0.0, _eval_terrain_z(0.0, 0.0) - 0.15),
        with_roots=True,
        seed=0,
        mud_mat=mud_ruin,
        root_mat=root_bark,
        grass_mat=grass_mat_fallback,
        include_procedural_grass=not use_ph,
    )

    # 4. EXTENSÕES CONCÊNTRICAS DAS MURALHAS ODÌ (únicas por seed, SEM clones de raízes!)
    extra_walls = [
        ((-15.5, 4.5, 0.0), 16.0, 0.92),
        ((15.5, 3.8, 0.0), -18.0, 0.88),
        ((-26.0, 15.0, 0.0), 68.0, 0.85),
        ((26.5, 14.0, 0.0), -64.0, 0.85),
        ((-14.0, 26.5, 0.0), 12.0, 0.95),
        ((12.5, 27.2, 0.0), -10.0, 0.90),
        ((0.0, 34.0, 0.0), 4.0, 1.05),
    ]
    for idx, (loc, rz_deg, sc) in enumerate(extra_walls):
        z0 = _eval_terrain_z(loc[0], loc[1]) - 0.20
        w = build_ruined_odi_wall(
            location=(loc[0], loc[1], z0),
            with_roots=False,
            seed=idx + 1,
            mud_mat=mud_ruin,
            root_mat=root_bark,
            grass_mat=grass_mat_fallback,
            include_procedural_grass=not use_ph,
        )
        w.name = f"OdiPerimeter_{idx}"
        w.rotation_euler = Euler((0.0, 0.0, math.radians(rz_deg)), "XYZ")
        w.scale = (sc, sc, sc * 0.92)

    # 5. RUÍNAS DO PÁTIO DO PALÁCIO REAL ÀÀFIN (pilares Opón + paredes lateríticas erodidas com UV!)
    aafin_z = _eval_terrain_z(0.0, 16.0) - 0.1
    for px, py, rot_x, rot_y in (
        (-5.2, 14.2, 0.0, 0.06),
        (-1.8, 14.2, 0.0, -0.04),
        (1.9, 14.2, 0.08, 0.05),
        (5.1, 14.5, 1.48, 0.35),
    ):
        p = build_carved_opon_pillar(f"RuinedOpon_{px:.1f}", height=3.1, mat=wood_mat, loc=(px, py, aafin_z))
        p.rotation_euler = Euler((rot_x, rot_y, 0.4), "XYZ")

    for idx, (fx, fy, sx, sy, sz) in enumerate((
        (0.0, 17.8, 14.0, 1.1, 2.8),
        (-7.2, 13.8, 1.1, 8.8, 2.2),
        (7.2, 13.8, 1.1, 8.8, 1.9),
        (-3.5, 9.6, 5.5, 0.9, 1.2),
        (3.8, 9.6, 5.2, 0.9, 1.4),
    )):
        bm_f = bmesh.new()
        bmesh.ops.create_cube(bm_f, size=1.0)
        bmesh.ops.subdivide_edges(bm_f, edges=bm_f.edges[:], cuts=5, use_grid_fill=True)
        for v in bm_f.verts:
            eros = math.sin(v.co.x * 7.0 + idx) * 0.16 if v.co.z > 0 else 0.0
            v.co = Vector((v.co.x * sx, v.co.y * sy, (v.co.z + 0.5) * (sz + eros)))
        fm = bpy.data.meshes.new(f"AafinRuinWall_{idx}")
        bm_f.to_mesh(fm)
        bm_f.free()
        uv_a = fm.uv_layers.new(name="UVMap")
        for poly in fm.polygons:
            for li in poly.loop_indices:
                co = fm.vertices[fm.loops[li].vertex_index].co
                uv_a.data[li].uv = ((co.x + co.y) / 3.0, co.z / 3.0)
        fo = bpy.data.objects.new(f"AafinRuinWall_{idx}", fm)
        bpy.context.scene.collection.objects.link(fo)
        fo.location = Vector((fx, fy, _eval_terrain_z(fx, fy) - 0.15))
        fo.data.materials.append(aafin_mud)
        for p in fo.data.polygons:
            p.use_smooth = True

    if not use_ph:
        return

    # =========================================================================
    # 6. ATIVOS FOTOGRAMÉTRICOS REAIS 2K (POLY HAVEN — COLEÇÃO AFRICANA!)
    # =========================================================================
    print("[Cena 01] Carregando protótipos 3D fotogramétricos (Namaqualand + Savana)...", flush=True)

    cliffs_01 = load_ph_model_prototypes("namaqualand_cliff_01", name_filter=lambda n: n.endswith("_LOD2"))
    cliffs_02 = load_ph_model_prototypes("namaqualand_cliff_02", name_filter=lambda n: n.endswith("_LOD2"))
    boulders_02 = load_ph_model_prototypes("namaqualand_boulder_02", name_filter=lambda n: n.endswith("_LOD2"))
    boulders_03 = load_ph_model_prototypes("namaqualand_boulder_03", name_filter=lambda n: n.endswith("_LOD2"))
    # Pedras com musgo harmonizadas para tom laterítico/seco de Old Oyo (incrustadas na muralha e talude!)
    moss_rocks = load_ph_model_prototypes(
        "rock_moss_set_01",
        dry_savannah_tint=(0.45, 0.55, 0.88),
    )
    roots_ph = load_ph_model_prototypes("pine_roots")
    dead_trunks = load_ph_model_prototypes("dead_tree_trunk")
    dry_branches = load_ph_model_prototypes("dry_branches_medium_01")
    bark_debris = load_ph_model_prototypes("bark_debris_01", name_filter=lambda n: n.endswith("_LOD3"))

    # Árvores africanas reais da savana (Searsia burchellii LOD2: medium + small -> ultra detalhadas e leves na RAM!)
    trees_ph = load_ph_model_prototypes(
        "searsia_burchellii",
        name_filter=lambda n: n.endswith("_LOD2") and ("medium" in n or "small" in n),
        dry_savannah_tint=(0.44, 0.52, 0.90),
    )
    # Arbustos secos africanos (Wild Rooibos Bush!)
    bushes_ph = load_ph_model_prototypes(
        "wild_rooibos_bush",
        name_filter=lambda n: n.endswith("_LOD2"),
        dry_savannah_tint=(0.41, 0.58, 1.05),
    )
    # Capim alto real escaneado em 2 tons quentes da savana (dourado palha seco — ZERO verde escuro!)
    grass_tall_ph = load_ph_model_prototypes(
        "grass_medium_01",
        name_filter=lambda n: ("tall_" in n or "med_" in n) and n.endswith("_LOD1") and "geonodes" not in n,
        dry_savannah_tint=(0.37, 0.54, 1.45),
    )
    if not grass_tall_ph:
        grass_tall_ph = load_ph_model_prototypes(
            "grass_medium_01",
            name_filter=lambda n: "tall_" in n and n.endswith("_LOD1"),
            dry_savannah_tint=(0.37, 0.54, 1.45),
        )

    # 6A. CORDILHEIRA DE GRANITO ÒKÈ AJAKA (PENHASCOS ESCANEADOS AFRICANOS — ZERO ESFERAS PROCEDURAIS!)
    cliff_specs = [
        # (proto_list, (x, y), rot_z, scale_xyz, sink)
        (cliffs_02, (0.0, 74.0), 8.0, (2.6, 2.8, 3.0), 2.5),
        (cliffs_02, (-38.0, 68.0), 24.0, (2.4, 2.4, 2.5), 2.2),
        (cliffs_02, (39.0, 71.0), -18.0, (2.5, 2.5, 2.7), 2.2),
        (cliffs_01, (-18.0, 60.0), 14.0, (2.8, 2.6, 2.4), 1.8),
        (cliffs_01, (20.0, 62.0), -26.0, (2.7, 2.6, 2.5), 1.8),
        (cliffs_02, (74.0, 82.0), -8.0, (2.8, 2.6, 2.4), 2.4),
        (cliffs_02, (-72.0, 80.0), 18.0, (2.7, 2.5, 2.3), 2.4),
        (cliffs_01, (4.0, 56.0), 172.0, (2.2, 2.1, 1.7), 1.4),
    ]
    for ci, (plist, (cx, cy), rz, sc, sink) in enumerate(cliff_specs):
        if plist:
            spawn_instance(
                f"OkeAjakaCliffPH_{ci}", plist[0], (cx, cy, _eval_terrain_z(cx, cy)),
                rot_deg=(0, 0, rz), scale=sc, sink_z=sink
            )

    # 6B. PEDRAS FOTOGRAMÉTRICAS INCRUSTADAS NA MURALHA PRINCIPAL + TALUDE REAL DE ESCOMBROS NA BASE!
    # Quebra 100% qualquer borda lisa e funda a muralha de pedra+barro organicamente no solo vermelho!
    all_boulders = boulders_02 + boulders_03
    wall_stones_pool = moss_rocks + all_boulders
    if wall_stones_pool:
        # 1) Pedras reais saindo da base/talude de escombros ao longo de toda a frente da muralha principal (-7..+7 m)
        for si in range(28):
            sx = -6.8 + (si / 27.0) * 13.6 + math.sin(si * 3.7) * 0.25
            sy = -1.35 - ((si * 17) % 10) * 0.14
            ssc = 0.22 + ((si * 13) % 7) * 0.065
            proto = wall_stones_pool[si % len(wall_stones_pool)]
            spawn_instance(
                f"WallBaseStonePH_{si}", proto, (sx, sy, _eval_terrain_z(sx, sy)),
                rot_deg=((si * 19) % 25, (si * 23) % 25, (si * 67) % 360),
                scale=(ssc * 1.15, ssc, ssc * 0.72), sink_z=0.12 * ssc
            )
        # 2) Blocos de pedra reais incrustados nas BRECHAS e no TOPO QUEBRADO da muralha principal!
        breach_stones = [
            (-5.8, -0.4, 3.6, 0.34), (-4.2, -0.5, 2.9, 0.38), (-3.1, -0.6, 3.3, 0.32),
            (-1.8, -0.5, 3.7, 0.30), (1.7, -0.5, 2.5, 0.42), (2.6, -0.6, 1.9, 0.46),
            (3.4, -0.5, 2.1, 0.40), (4.5, -0.4, 3.1, 0.36), (5.6, -0.4, 3.9, 0.34),
            # Pedras salientes na alvenaria exposta da face frontal (Plano 1 e Plano 2 — bem encaixadas na parede!)
            (-4.8, -0.82, 1.4, 0.24), (-2.4, -0.88, 1.8, 0.22), (2.2, -0.85, 1.2, 0.26),
            (4.1, -0.76, 1.9, 0.24), (-0.7, -0.96, 0.85, 0.26), (1.2, -0.94, 0.90, 0.24),
        ]
        for bi, (bx, by, bz, bsc) in enumerate(breach_stones):
            proto = wall_stones_pool[(bi + 3) % len(wall_stones_pool)]
            spawn_instance(
                f"WallMasonryStonePH_{bi}", proto, (bx, by, _eval_terrain_z(bx, by) + bz),
                rot_deg=((bi * 31) % 45, (bi * 17) % 35, (bi * 83) % 360),
                scale=(bsc * 1.15, bsc * 0.85, bsc * 0.78), sink_z=0.15 * bsc
            )

    # Matacões maiores ao pé das colinas e nas laterais
    boulder_spots = [
        (-9.5, -3.5, 0.55, 25), (8.8, -2.8, 0.62, -40), (-18.0, 12.0, 0.95, 15),
        (19.5, 15.0, 1.05, -75), (-28.0, 42.0, 2.2, 42), (24.0, 45.0, 2.4, -30),
        (-6.0, 46.0, 2.1, 88), (10.0, 48.0, 1.9, -15), (-40.0, 48.0, 2.6, 12), (42.0, 47.0, 2.5, -55),
    ]
    for bi, (bx, by, bsc, brz) in enumerate(boulder_spots):
        if all_boulders:
            spawn_instance(
                f"OyoBoulderPH_{bi}", all_boulders[bi % len(all_boulders)],
                (bx, by, _eval_terrain_z(bx, by)), rot_deg=(0, 0, brz), scale=bsc, sink_z=0.18 * bsc
            )

    # 6B-2. COPA AFRICANA REAL NASCENDO DIRETAMENTE DO TRONCO DAS RAÍZES GIGANTES NO TOPO DA MURALHA!
    # Acaba com o toco cortado artificial — agora é uma árvore centenária real engolindo a muralha!
    if trees_ph:
        hero_tree_z = _eval_terrain_z(0.2, 0.0) + 3.95
        # Escolhe a variante grande/média de Searsia burchellii (galhos retorcidos + folhas reais!)
        spawn_instance(
            "WallRootHeroCanopy_Main", trees_ph[-1], (0.25, 0.15, hero_tree_z),
            rot_deg=(4, -6, 32), scale=(1.45, 1.35, 1.25), sink_z=0.25
        )
        spawn_instance(
            "WallRootHeroCanopy_Side", trees_ph[0], (-0.45, 0.30, hero_tree_z + 0.15),
            rot_deg=(-5, 8, 155), scale=(1.15, 1.10, 1.05), sink_z=0.20
        )

    # 6B-3. ESTRATO 1 DO SOLO: DETRITOS FOTOGRAMÉTRICOS REAIS (CASCAS, GRAVETOS SECOS E PEDRINHAS NA TRILHA!)
    debris_pool = bark_debris + dry_branches
    if debris_pool:
        for di in range(180):
            r1 = ((di * 83 + 23) % 1000) / 1000.0
            r2 = ((di * 173 + 59) % 1000) / 1000.0
            dx = (r1 - 0.5) * 14.0
            dy = -19.5 + r2 * 18.5
            dsc = 0.85 + ((di * 11) % 8) * 0.18
            spawn_instance(
                f"GroundDebrisPH_{di}", debris_pool[di % len(debris_pool)],
                (dx, dy, _eval_terrain_z(dx, dy)),
                rot_deg=(((di % 5) - 2) * 4.0, ((di % 3) - 1) * 4.0, (di * 71) % 360),
                scale=dsc, sink_z=0.015
            )
    if moss_rocks:
        # Pedrinhas lateríticas espalhadas pela trilha vermelha (quebra qualquer aspecto de plano liso!)
        for pi in range(65):
            r1 = ((pi * 97 + 11) % 1000) / 1000.0
            r2 = ((pi * 211 + 31) % 1000) / 1000.0
            px = (r1 - 0.5) * 13.0
            py = -19.0 + r2 * 17.5
            psc = 0.055 + ((pi * 7) % 6) * 0.022
            spawn_instance(
                f"TrailPebblePH_{pi}", moss_rocks[pi % len(moss_rocks)],
                (px, py, _eval_terrain_z(px, py)),
                rot_deg=((pi * 17) % 30, (pi * 29) % 30, (pi * 53) % 360),
                scale=(psc * 1.2, psc, psc * 0.55), sink_z=0.02 * psc
            )

    # 6C. RAÍZES FOTOGRAMÉTRICAS ESCANEADAS (41k verts!) SOMENTE RENTE AO CHÃO (sem inclinar a placa de base na parede!)
    if roots_ph:
        root_placements = [
            ((-1.9, -2.0, 0.0), (4, 3, 28), 1.75, 0.05),
            ((1.8, -2.1, 0.0), (4, -4, -35), 1.85, 0.05),
            ((0.1, -2.35, 0.0), (2, 2, 8), 1.65, 0.04),
            ((-3.6, -1.85, 0.0), (5, 4, 55), 1.55, 0.04),
            ((3.5, -1.95, 0.0), (4, -3, -60), 1.50, 0.04),
        ]
        for ri, ((rx, ry, rz_off), rdeg, rsc, rsink) in enumerate(root_placements):
            tz = _eval_terrain_z(rx, ry) + rz_off
            spawn_instance(
                f"ScannedRootsPH_{ri}", roots_ph[ri % len(roots_ph)],
                (rx, ry, tz), rot_deg=rdeg, scale=rsc, sink_z=rsink
            )

    # Troncos mortos caídos escaneados nas ruínas
    if dead_trunks:
        for di, (dx, dy, drz, dsc) in enumerate((
            (-5.8, -3.2, 32, 0.95), (6.4, 8.5, -48, 1.10), (-9.2, 18.0, 14, 1.15), (2.2, -10.5, 118, 0.72)
        )):
            spawn_instance(
                f"DeadTrunkPH_{di}", dead_trunks[0], (dx, dy, _eval_terrain_z(dx, dy)),
                rot_deg=(0, 0, drz), scale=dsc, sink_z=0.05
            )

    # 6D. ÁRVORES REAIS DA SAVANA AFRICANA (SEARSIA BURCHELLII — 287k VERTS CADA, INSTANCIADAS!)
    if trees_ph:
        tree_spots = [
            (-12.5, -7.2, 1.55, 18), (12.2, -6.2, 1.45, -62), (-21.5, 8.5, 1.95, 85),
            (20.5, 11.2, 1.85, -120), (-8.5, 22.5, 1.65, 40), (13.2, 21.5, 1.80, -25),
            (-28.0, 29.0, 2.15, 145), (27.5, 31.0, 2.05, -80), (4.0, 41.0, 1.90, 12),
            (-16.0, 36.0, 1.85, 65), (22.0, 40.0, 1.75, -150), (-34.0, 14.0, 1.95, 102),
            (33.0, 16.0, 1.90, -35), (-14.5, -17.5, 1.60, 210), (15.5, -16.0, 1.50, -95),
        ]
        for ti, (tx, ty, tsc, trz) in enumerate(tree_spots):
            proto = trees_ph[ti % len(trees_ph)]
            spawn_instance(
                f"AfricanSavannahTreePH_{ti}", proto, (tx, ty, _eval_terrain_z(tx, ty)),
                rot_deg=(0, 0, trz), scale=tsc, sink_z=0.10
            )

    # 6E. ARBUSTOS SECOS AFRICANOS (WILD ROOIBOS BUSH) CERCANDO TRILHA, MURALHAS E RUÍNAS!
    if bushes_ph:
        for bi in range(135):
            r1 = ((bi * 73 + 29) % 1000) / 1000.0
            r2 = ((bi * 197 + 61) % 1000) / 1000.0
            if bi < 55:
                bx = (r1 - 0.5) * 26.0
                by = -21.0 + r2 * 23.0
            else:
                bx = (r1 - 0.5) * 62.0
                by = -16.0 + r2 * 60.0
            trail_x = math.sin(by * 0.25) * 0.55
            if abs(bx - trail_x) < 1.65 and -19.0 < by < -2.2:
                bx += 1.9 if (bx - trail_x) >= 0 else -1.9
            bsc = 1.15 + ((bi * 17) % 10) * 0.14
            spawn_instance(
                f"AfricanBushPH_{bi}", bushes_ph[bi % len(bushes_ph)],
                (bx, by, _eval_terrain_z(bx, by)), rot_deg=(0, 0, (bi * 47) % 360), scale=bsc, sink_z=0.04
            )

    # 6F. CAMPO DENSO DE CAPIM ALTO FOTOGRAMÉTRICO REAL ("engolida pelo mato alto" — 920 TOUCEIRAS ESCANEADAS!)
    if grass_tall_ph:
        for gi in range(920):
            r1 = ((gi * 67 + 13) % 1000) / 1000.0
            r2 = ((gi * 181 + 37) % 1000) / 1000.0
            # Alta densidade no corredor frontal (Plano 1!) e ao pé da muralha principal (Plano 2!)
            if gi < 540:
                gx = (r1 - 0.5) * 18.0
                gy = -21.0 + r2 * 19.5
            elif gi < 680:
                gx = (r1 - 0.5) * 14.0
                gy = -3.8 + r2 * 2.8
            else:
                gx = (r1 - 0.5) * 56.0
                gy = -12.0 + r2 * 52.0
            trail_x = math.sin(gy * 0.25) * 0.55
            if abs(gx - trail_x) < 0.85 and -18.5 < gy < -2.5:
                gx += 1.15 if (gx - trail_x) >= 0 else -1.15
            # Escala realista 3.0x..4.8x (~1.0..1.55 m de capim alto exuberante de savana!)
            gsc_xy = 2.8 + ((gi * 19) % 10) * 0.20
            gsc_z = 3.0 + ((gi * 23) % 11) * 0.18
            spawn_instance(
                f"SavannahGrassPH_{gi}", grass_tall_ph[gi % len(grass_tall_ph)],
                (gx, gy, _eval_terrain_z(gx, gy)),
                rot_deg=(((gi % 5) - 2) * 3.0, ((gi % 7) - 3) * 2.5, (gi * 53) % 360),
                scale=(gsc_xy, gsc_xy, gsc_z),
                sink_z=0.05,
            )


def _configure_shot_dof(cam_obj, shot_name, pos_bl, tgt_bl):
    """Profundidade de campo cinematográfica real (DOF) calibrada por plano."""
    cam_data = cam_obj.data
    cam_data.dof.use_dof = True
    dist = (Vector(tgt_bl) - Vector(pos_bl)).length
    if "shot_01" in shot_name:
        # Foco exato na muralha e raízes -> capim no 1º plano ganha bokeh suave real de cinema!
        cam_data.dof.focus_distance = max(8.0, dist)
        cam_data.dof.aperture_fstop = 2.4
    elif "shot_02" in shot_name:
        # Macro dramático 65mm f/2.8 nas raízes e fissuras do barro
        cam_data.dof.focus_distance = max(2.2, dist)
        cam_data.dof.aperture_fstop = 2.8
    else:
        # Sobrevoo aéreo 35mm f/6.3 (grande nitidez do complexo + leve suavidade no horizonte)
        cam_data.dof.focus_distance = max(20.0, dist)
        cam_data.dof.aperture_fstop = 6.3


def _animate_savannah_wind(wind_items, t_sec):
    """Brisa determinística da savana de Old Oyo sobre capim alto, arbustos e copas (100% idêntica em todos os chunks na nuvem!)."""
    for obj, base_rx, base_ry, base_rz, amp_deg, freq, phase in wind_items:
        sway = math.sin(t_sec * freq + phase) + 0.35 * math.sin(t_sec * freq * 1.73 + phase * 1.9)
        obj.rotation_euler = Euler(
            (base_rx + math.radians(amp_deg * sway), base_ry + math.radians(amp_deg * 0.55 * sway), base_rz),
            "XYZ",
        )


def main():
    args = parse_args()
    cam_path = Path(args.camera).resolve()
    cam_json = json.loads(cam_path.read_text(encoding="utf-8"))
    frames_by_num = {f["frame"]: f for f in cam_json["frames"]}

    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.frames:
        target_frames = [int(x.strip()) for x in args.frames.split(",") if x.strip()]
    elif args.start_frame is not None and args.end_frame is not None:
        target_frames = list(range(args.start_frame, args.end_frame + 1))
    else:
        target_frames = [60, 204, 372]

    scene = reset_scene()
    configure_cycles(scene, quality=args.quality, samples=args.samples, exposure=0.28)
    # Render em tiles 512px -> evita OOM no OIDN mantendo qualidade máxima local e no GitHub Actions!
    scene.cycles.use_auto_tile = True
    scene.cycles.tile_size = 512
    if hasattr(scene.cycles, "texture_limit_render"):
        scene.cycles.texture_limit_render = "2048"
    # Otimização Cycles para cenas fotogramétricas com folhagem + poeira volumétrica
    scene.cycles.volume_bounces = 0
    scene.cycles.volume_step_rate = 2.5
    scene.cycles.volume_max_steps = 48
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.transparent_max_bounces = 8

    if polyhaven_ready():
        # LUZ CONTRA A LUZ RASANTE (Rim / Contraluz lateral-traseira a 17,5°, azimute 62°) +
        # HDRI africano dourado preenchendo as faces frontais de pedra/barro com contraste cinematográfico!
        apply_estilo_md_hdri_world(
            scene,
            hdri_id="goegap_road",
            hdri_rot_z_deg=245.0,
            hdri_strength=0.82,
            sun_elev_deg=17.5,
            sun_azim_deg=62.0,
            sun_energy=4.8,
            add_volumetric_fog=True,
        )
        # Luz rasante lateral quente complementar (~4.076 K, fraca 0,85) para esculpir as juntas das pedras e arranhaduras
        # sem matar o drama da contraluz principal!
        rim_fill_d = bpy.data.lights.new("SideRakingStoneLight", type="SUN")
        rim_fill_d.energy = 0.85
        rim_fill_d.color = (1.0, 0.78, 0.56)
        rim_fill_d.angle = math.radians(6.0)
        rim_fill_o = bpy.data.objects.new("SideRakingStoneLight", rim_fill_d)
        scene.collection.objects.link(rim_fill_o)
        e2, a2 = math.radians(16.0), math.radians(118.0)
        d2 = Vector((math.cos(e2) * math.sin(a2), math.cos(e2) * math.cos(a2), math.sin(e2)))
        rim_fill_o.rotation_euler = (-d2).to_track_quat("-Z", "Y").to_euler()
    else:
        apply_estilo_md_world(scene, sun_elev_deg=20.0, sun_azim_deg=124.0, add_volumetric_fog=True)

    build_oyo_ile_photoreal_world(scene)
    apply_estilo_md_compositor(scene, vignette_strength=0.19)

    # Coleta vegetação animável pelo vento da savana (capim, arbustos e copas)
    wind_items = []
    for o in bpy.data.objects:
        n = o.name
        if n.startswith("SavannahGrassPH_"):
            h = hash(n) % 1000
            wind_items.append((o, o.rotation_euler.x, o.rotation_euler.y, o.rotation_euler.z, 3.2, 1.55, h * 0.02))
        elif n.startswith("AfricanBushPH_"):
            h = hash(n) % 1000
            wind_items.append((o, o.rotation_euler.x, o.rotation_euler.y, o.rotation_euler.z, 1.5, 1.15, h * 0.03))
        elif n.startswith("WallRootHeroCanopy_") or n.startswith("AfricanSavannahTreePH_"):
            h = hash(n) % 1000
            wind_items.append((o, o.rotation_euler.x, o.rotation_euler.y, o.rotation_euler.z, 0.65, 0.75, h * 0.05))

    cam_data = bpy.data.cameras.new("OyoScene01Cam")
    cam_obj = bpy.data.objects.new("OyoScene01Cam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    for fnum in target_frames:
        if fnum not in frames_by_num:
            raise ValueError(f"Frame {fnum} não existe em {cam_path}")
        fd = frames_by_num[fnum]
        _animate_savannah_wind(wind_items, float(fd.get("t", 0.0)))
        aim_camera(
            cam_obj,
            location=fd["pos_blender"],
            target=fd["target_blender"],
            focal_mm=fd["focal_mm"],
            sensor_width=36.0,
            roll_deg=fd.get("roll_deg", 0.0),
        )
        _configure_shot_dof(cam_obj, fd["shot"], fd["pos_blender"], fd["target_blender"])
        out_file = out_dir / f"frame_{fnum:06d}.png"
        print(f"[Cycles:{args.quality}] Cena 01 Photoreal frame {fnum} (t={fd['t']:.2f}s, {fd['shot']}) -> {out_file}", flush=True)
        scene.render.filepath = str(out_file)
        bpy.ops.render.render(write_still=True)
        print(f"[Cycles] OK frame {fnum}", flush=True)


if __name__ == "__main__":
    main()

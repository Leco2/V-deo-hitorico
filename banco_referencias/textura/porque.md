# Banco de Referências — TEXTURA (`banco_referencias/textura/`)

## Por que estas referências estão aqui
O que separa um render com cara de plástico de um material que o olho acredita como filmado é a **regra dos 3 tamanhos + imperfeições reais** no **Blender Cycles**:

1. **Hierarquia obrigatória em 3 escalas (Grande + Médio + Pequeno):**
   - Só grande = parece massinha; só pequeno = parece lixa. O realismo nasce quando **dobras grandes** (deslocamento real `BOTH`), **rugas médias** (ondas anisotrópicas) e **poros pequenos** (`Voronoi F1` denso + grão fino) coexistem na mesma superfície.
2. **Imperfeições obrigatórias (anti-computador):**
   - **Cicatrizes** (linhas `Voronoi DISTANCE_TO_EDGE` mascaradas com albedo mais claro);
   - **Manchas e desgaste** (variação orgânica de cor + `Ambient Occlusion` escurecendo cavidades);
   - **Variação real de molhado vs. seco** (`Roughness` irregular `0,22–0,66` + `Coat Weight` escorrendo em estrias verticais com `IOR 1,333` — nunca brilho uniforme!).
   - **Subsurface Scattering (`0,12`)** para pele orgânica e vela de linho (`0,32`).

## Ativos aprovados prontos para reutilização em novas cenas
- **Pele negra/retinta africana calibrada para Cycles (SSS quente + suor + poeira laterítica):** `blender/materials_oyo.py → make_african_skin_material()`
- **Laterita vermelha compactada de Ọ̀yọ́-Ilé (ruína e intacta, com displacement `BOTH` + rachaduras + AO):** `blender/materials_oyo.py → make_laterite_mud_material()`
- **Madeira dura Iroko esculpida (pilares *Opón* e *Oṣé Ṣàngó*):** `blender/materials_oyo.py → make_carved_iroko_wood_material()`
- **Granito de Old Oyo (*Òkè Ajaka*), solo de savana, palha seca, ferro batido e livro antigo:** `blender/materials_oyo.py` + `blender/assets_oyo.py`
- **Pele de criatura cinza clara 3 escalas + imperfeições:** `blender/materials.py → make_creature_skin_material()`
- **Olho físico com córnea refrativa (`IOR 1,376`) + íris fibrosa:** `blender/materials.py → make_eye_cornea_material() / make_eye_iris_material()`
- **Oceano físico + espuma celular dinâmica:** `blender/materials.py → make_ocean_material()` + `blender/assets.py → build_ocean()`
- **Madeira envelhecida molhada + vela + corda:** `blender/materials.py → make_raft_materials()`

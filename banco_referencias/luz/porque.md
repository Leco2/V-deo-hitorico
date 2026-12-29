# Banco de Referências — LUZ (`banco_referencias/luz/`)

## Por que estas referências estão aqui
A iluminação separa uma cena com cara de "computador" de uma cena com peso de cinema documental. Estas referências foram extraídas numericamente dos 3 documentários históricos (`p16jrOQSq3A`, `oepc-ZoBlWo`, `cmGmJLC-CNo` — 32.883 quadros) e definem como a luz deve se comportar no **Blender Cycles**:

1. **Luz rasante baixa (`18°–28°`, alvo `21°`) e lateral (`azimute 48°`):** cria sombras longas e esculpe relevo real em pedra, argila, madeira e pele (dobras grandes, rugas médias e poros).
2. **Contraste Bipolar (`~4.076 K` × `#4B627A`):** sol/fogo quente (`#F2CFA8`) contra céu/mar/sombras frias em azul-ardósia (`#0F1B29` / `#4B627A`). Verdes puros e neons são proibidos (`< 1,5%`).
3. **Exposição controlada (`Low/Mid-Key`, `93,9%` dos planos):** luminância média alvo `33,5%` (`85/255`), apenas `3,2%` de highlights acima de `220`, usando `AgX` no Cycles.
4. **Fundo luminoso com neblina volumétrica real (`VolumeScatter`):** o horizonte nebuloso separa a silhueta monumental (criatura/monumento mais escuro que o céu claro com névoa).
5. **Vinheta natural (`16%–22%`):** conduz o olho ao centro sem fechar demais as bordas.

## Referências cadastradas nesta pasta
- **Documentário Épico Histórico (`estilo.md`):** `blender/cycles_utils.py → apply_estilo_md_world(sun_elev_deg=21, sun_azim_deg=48, add_volumetric_fog=True)`
- **Estúdio Neutro Lookdev (`5.500 K`):** `blender/cycles_utils.py → apply_neutral_studio_world()` — usado exclusivamente nas fichas de 4 ângulos para validar albedo e microtextura sem viés cromático.

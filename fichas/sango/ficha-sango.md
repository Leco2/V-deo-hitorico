# Ficha Técnica 01 — Aláàfin Ṣàngó (Olúfìràn)

> **Regra aplicada:** **Consulta o [estilo.md](../../estilo.md) antes de criar.**
> Prancha em **luz neutra 5.500 K** para validação pura de anatomia, pele negra retinta, trajes e *Oṣé Ṣàngó*, calibrada para a paleta bipolar de [estilo.md](../../estilo.md) (quente `~4.076 K` terracota/ocre `#6E2A1E` / `#A67C46` × azul-ardósia `#2F3E4E` / `#4B627A`, `Low/Mid-Key`, luz rasante `21°`).

---

## 1. Pranchas de Referência e Ativo 3D (4 Ângulos + Luz Neutra 5.500 K)
- **Prancha Conceitual 4 Ângulos (Referência de Lookdev):** [ficha-sango-4-angulos.png](./ficha-sango-4-angulos.png)
- **Prancha 3D Real em Cycles (4 Ângulos + Rig 53 Ossos MPFB2):** [ficha-sango-cycles.png](./ficha-sango-cycles.png)
- **Ativo 3D Reutilizável (`.blend` pronto para cenas):** [alaafin_sango.blend](../../assets_3d/alaafin_sango.blend) (`blender/character_oyo.py → build_alaafin_sango()`)
- **Close-up *Oṣé Ṣàngó* (Pedras talhadas *Ẹdun Àrá* + Inscrições/Símbolos Yorùbá no cabo):** [ficha-ose-sango-pedra-yoruba.png](./ficha-ose-sango-pedra-yoruba.png) (`blender/assets_oyo.py → build_ose_sango()`)
- **Relíquia & Paisagem 3D Cycles:** [ficha-paisagem-reliquias-cycles.png](../oyo_ile/ficha-paisagem-reliquias-cycles.png)

---

## 2. Base Histórica e Dimensões Reais (Escala 1:1)
- **Identidade:** Quarto Aláàfin (soberano máximo) do Império de Ọ̀yọ́, também chamado **Olúfìràn** (relato clássico de Samuel Johnson, *The History of the Yorubas*, 1921). Jovem rei guerreiro (final dos 20 anos), porte atlético, imponente e temperamento intenso.
- **Altura total:** **`1,84 m`** | **Largura de ombros:** **`0,52 m`**
- **Objeto de poder:** **Oṣé Ṣàngó** (machado duplo cerimonial em madeira dura Iroko + anéis de ferro forjado, **`0,62 m`** de altura).
- **Traje real Yorùbá (*Aṣọ Òkè*):** manto/túnica pesada tecida em tear manual em terracota envelhecida (`#6E2A1E`), faixas tecidas ocre-dourado (`#A67C46`) e acabamento azul-ardósia/índigo escuro (`#2F3E4E`); fios reais de contas de coral/jaspe vermelho (*ìlẹ̀kẹ̀*); braçadeiras de couro/latão e sandálias de couro com poeira de terra vermelha laterítica.

---

## 3. Shader Cycles Calibrado para Pele Negra / Retinta (`blender/materials_oyo.py`)
Função reutilizável: `make_african_skin_material(sweat_level=0.55, dust_level=0.20)`

| Camada | Parâmetro Cycles | Objetivo Visual sob `estilo.md` (`21°`, `Low-Key`) |
|---|---|---|
| **Albedo base (linear)** | `(0.028, 0.013, 0.008)` a `(0.068, 0.034, 0.020)` | Ébano profundo quente com variação orgânica — nunca acinzentado nem preto chapado |
| **Subsurface Scattering** | `Weight = 0.16`, `Scale = 0.022`, `Radius = (0.85, 0.28, 0.12)` | Translucidez marrom-avermelhada quente sob sol baixo e luz de tochas |
| **3 Níveis de Relevo** | Macro (estrutura óssea/dobras) + Meso (rugas/linhas `Noise 24`) + Micro (poros `Voronoi F1 180`) | Leitura fotográfica em close-ups e planos médios |
| **Imperfeições** | `Coat Weight 0.12–0.72` (suor/oleosidade), `Roughness 0.30–0.56`, cicatrizes sutis e poeira vermelha laterítica (`20%`) | Brilho quente recortando músculos e rosto na contraluz rasante de `21°` |

## 4. Diretriz de Enquadramento em Cena (Referência `V3 #08, #11, #12, #20, #25`)
- Priorizar planos 3/4, contraluz de pórticos do *Ààfin*, luz lateral de tochas (*chiaroscuro*) e detalhes de mãos segurando o *Oṣé Ṣàngó* — valorizando presença régia e reduzindo risco de artificialidade em close frontal estático.

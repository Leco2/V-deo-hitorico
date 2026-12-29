# Ficha Técnica 04 — Paisagem de Old Oyo (*Òkè Ajaka*) + Relíquias (*Oṣé Ṣàngó* e Livro)

> **Regra aplicada:** **Consulta o [estilo.md](../../estilo.md) antes de criar.**
> Cobre o bioma real do norte da Nigéria (savana guineana + colinas de granito pré-cambriano + terra vermelha laterítica) e os dois objetos-chave de close-up da Parte 1 (*Oṣé Ṣàngó* e o registro histórico de Samuel Johnson).

---

## 1. Prancha 3D Real no Blender Cycles (4 Ângulos + Luz Neutra 5.500 K)
- **Prancha Cycles (Savana/*Òkè Ajaka* • *Oṣé Ṣàngó* • Livro Samuel Johnson • Bem de Perto):** [ficha-paisagem-reliquias-cycles.png](./ficha-paisagem-reliquias-cycles.png)
- **Código 3D Reutilizável:** `blender/assets_oyo.py` (`build_old_oyo_savannah_patch`, `build_ose_sango`, `build_samuel_johnson_book`) + `blender/materials_oyo.py`

---

## 2. Especificação dos Ativos (Escala 1:1)

| Ativo | Escala Real | Características Visuais (3 Tamanhos + Imperfeições) | Uso na Parte 1 |
|---|---|---|---|
| **Savana de Old Oyo + Colina *Òkè Ajaka*** | Terreno extensível (`60 m+`), colina granítica `12–45 m` | **Macro:** ondulação da savana + matacões empilhados de granito (`displacement BOTH`); **Meso:** trilhas de terra vermelha laterítica e tufos densos de capim alto seco (`0,7–1,5 m`); **Micro:** poeira fina, cascalho laterítico e fendas rochosas empoeiradas | Planos 1, 2 (ruínas/savana) e fundo do incêndio sob *Òkè Ajaka* |
| **Oṣé Ṣàngó (Machado Duplo Cerimonial)** | Altura **`0,62 m`**, envergadura das lâminas **`0,38 m`** | Madeira dura Iroko envelhecida com pátina polida no cabo (`Roughness 0.38`, `Coat 0.38`), duas lâminas simétricas em arco (*ẹdun àrá*), anéis de ferro batido forjado (`Metallic 0.88`, micro-martelado) e AO nas ranhuras | Plano 7 (*"Káwòó! Kábíyèsí!"* à luz de chama) e mão de Ṣàngó |
| **Volume Histórico (Samuel Johnson, 1921)** | Aberto **`0,46 m × 0,31 m`** | Capa de couro escuro gasto (`#261B16`), páginas curvas em pergaminho envelhecido (`#DECAB3`), linhas de texto sépia e marcas de manuseio sob luz rasante de lamparina | Plano 11 (referência direta a `V3 #01/#09/#24`) |

---

## 3. Integração com Atmosfera de `estilo.md`
- Sob o sol baixo a **`21°`** (`~4.076 K`) + **`VolumeScatter`** de poeira dourada da savana, o granito escuro de *Òkè Ajaka* recorta contra o horizonte neblinado enquanto o capim seco e a terra vermelha laterítica mantêm **~80%** do quadro na faixa terracota/ocre exata dos 3 documentários de referência.

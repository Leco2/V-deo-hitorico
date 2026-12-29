# Ficha Técnica 03 — Arquitetura de Ọ̀yọ́-Ilé (*Odì* e Palácio Real *Ààfin*)

> **Regra aplicada:** **Consulta o [estilo.md](../../estilo.md) antes de criar.**
> Arquitetura historicamente ancorada na arqueologia de **Old Oyo (Ọ̀yọ́-Ilé, norte do Estado de Oyo, Nigéria)** — muralhas concêntricas de barro laterítico vermelho (*odì*) e complexo do palácio real (*Ààfin*) com pátios abertos (*impluvium*) e pilares de madeira esculpida (*opón*).

---

## 1. Pranchas de Referência (4 Ângulos + Luz Neutra 5.500 K)
- **Prancha Conceitual Lookdev (Intacto vs. Ruína + Pátio *Impluvium* + Close-up Laterita/Madeira):** [ficha-arquitetura-4-angulos.png](./ficha-arquitetura-4-angulos.png)
- **Prancha 3D Real no Blender Cycles (Luz Neutra 5.500 K, 4 ângulos):** [ficha-arquitetura-cycles.png](./ficha-arquitetura-cycles.png)
- **Código 3D Reutilizável:** `blender/assets_oyo.py` (`build_aafin_portico`, `build_ruined_odi_wall`, `build_carved_opon_pillar`) + `blender/materials_oyo.py` (`make_laterite_mud_material`, `make_carved_iroko_wood_material`, `make_thatch_or_grass_material`)

---

## 2. Dimensões e Estrutura Arquitetônica (Escala 1:1)

| Elemento | Dimensões Reais | Detalhe Construtivo |
|---|---|---|
| **Muralha defensiva (*Odì*) — Intacta** | Altura **`5,5–6,0 m`**, base **`2,6 m`**, crista **`1,1 m`** | Perfil trapezoidal em fiadas horizontais compactadas de barro vermelho laterítico (impermeabilizado com óleo de palma/karité) |
| **Muralha defensiva (*Odì*) — Ruína (hoje)** | Altura irregular **`1,8–4,6 m`** com brechas de desabamento | Erosão vertical de chuva tropical, escombros na base, **raízes gigantes** retorcidas abraçando o barro e capim alto da savana (`0,8–1,6 m`) |
| **Pórtico do Palácio (*Ààfin*)** | Altura total **`5,5 m`** (parede `3,8 m` + telhado de palha) | Plataforma elevada (`0,45 m`), varanda sombreada sobre pátio aberto com *impluvium* central de captação de chuva |
| **Pilares Esculpidos (*Opón*)** | Altura **`3,15 m`**, diâmetro **`0,32–0,42 m`** | Madeira dura Iroko entalhada à mão (figuras reais/equestres e anéis rituais), sustentando vigas e beiral profundo de palha seca |

---

## 3. Regra dos 3 Tamanhos + Imperfeições (Shaders Cycles)
- **Laterita Vermelha (`#7A442E` a `#9A5C40`):**
  - **Macro:** fiadas horizontais compactadas + *true displacement* (`BOTH`, `scale 0.09–0.18 m`);
  - **Meso:** sulcos verticais de escorrimento de chuva + rachaduras de secagem (`Voronoi DISTANCE_TO_EDGE`);
  - **Micro:** granulação arenosa fina, poros de argila + `Ambient Occlusion` escurecendo fissuras e cantos.
- **Madeira Iroko Esculpida (*Opón*):** veios anelares profundos, marcas de goiva/entalhe, rachaduras verticais de secagem e pátina mais polida nos relevos tocados.
- **Cobertura de Palha:** camadas fibrosas secas em ocre-cinza (`#7A633C`), sem verde artificial (`estilo.md` < 1% verde).

# Ficha Técnica da Criatura — Leviatã Pelágico Colossal (40 m)

> **Regra aplicada:** *Consulta o [estilo.md](../../estilo.md) antes de criar.*
> Embora esta ficha de referência utilize **luz neutra de estúdio (5.500 K)** para validação pura de proporção, albedo e microtextura, todas as escalas, relevos e tonalidades foram calibrados para responder de forma cinematográfica à iluminação rasante (`18°–28°`, `~4.076 K` vs. preenchimento frio `#4B627A`) e à exposição `Low/Mid-Key` (`33,5%` luma média) definidas em [estilo.md](../../estilo.md).

---

## 1. Pranchas de Referência (4 Ângulos + Luz Neutra)

- **Prancha Visual Conceitual (4 ângulos, luz neutra 5500 K):** [ficha-criatura-4-angulos.png](./ficha-criatura-4-angulos.png)
- **Turnaround 3D Interativo / Renderizável em Three.js (4 câmeras neutras simultâneas):** [ficha-criatura-4-angulos.html](../../src/ficha-criatura-4-angulos.html)
- **Render 4 Ângulos Three.js (Luz Neutra):** [ficha-criatura-3d-4angulos.png](./ficha-criatura-3d-4angulos.png)

---

## 2. Dimensões e Proporções Anatômicas (Escala 1:1 em Metros)

| Parâmetro | Medida Exata | Referência em Cena (Prompt 5) |
|---|---:|---|
| **Largura máxima do corpo (envergadura dorsal/flancos)** | **`40,0 m`** | `11,4×` a largura da balsa (`3,5 m`) |
| **Altura total do dorso (ventre à crista dorsal)** | **`18,5 m`** | Emerge **`13,0 m`** acima da linha d'água entre `4 s` e `10 s` |
| **Comprimento total estimado (cabeça à cauda)** | **`68,0 m`** | Parte principal submersa; dorso + cabeça dominam o quadro |
| **Largura da cabeça / arco supraorbital** | **`22,0 m`** | Arcada pesada com dobras macro acima da órbita ocular |
| **Diâmetro da abertura ocular (olho)** | **`2,8 m`** | Quase do tamanho da balsa inteira (`3,5 m`) no corte de `18–30 s` |
| **Espessura das pálpebras superior/inferior** | **`0,65 m`** | Pálpebra pesada em 2 camadas com rugas radiais |
| **Diâmetro da íris / pupila** | **`2,1 m` / `0,65–1,10 m`** | Dilatação/contração dinâmica ao localizar a balsa (`26–30 s`) |
| **Referência de escala humana / balsa** | **Balsa `3,5 m × 2,4 m`** | Ocupa ~`8,7%` da largura da criatura |

---

## 3. Anatomia da Pele (Cinza Clara em 3 Níveis de Detalhe)

### 3.1 Albedo Base (Sob Luz Neutra 5.500 K)

| Região | HEX Neutro | RGB | Roughness (Seca → Molhada) | Observação de Compatibilidade com `estilo.md` |
|---|---|---|---|---|
| **Pele cinza clara base** | **`#BCC2C7`** | `(188, 194, 199)` | `0,68` → **`0,24`** *(molhada)* | Sob luz Low-Key de `estilo.md` (`#4B627A` + `#F2CFA8`), cai exatamente nos meios-tons (`L ≈ 95–145`) sem estourar highlights (`< 3,2%`) |
| **Fundo das dobras grandes (oclusão)** | **`#7B8289`** | `(123, 130, 137)` | `0,82` → `0,42` | Cria contraste natural nas cavidades profundas |
| **Cristas desgastadas / calosidades** | **`#D1D6DA`** | `(209, 214, 218)` | `0,55` → `0,18` | Capta o *rim light* rasante (`#DECAB3`) na emersão |
| **Borda interna da pálpebra** | **`#6E6966`** | `(110, 105, 102)` | `0,30` | Transição úmida orgânica para o globo ocular |
| **Íris do olho** | **`#8F744E`** / **`#263440`** | Âmbar antigo + borda ardósia | `0,06` *(córnea)* | Harmoniza com o eixo bipolar de `estilo.md` (`#856B56` × `#4B627A`) |

### 3.2 Hierarquia de Relevo em 3 Escalas (Shader / Displacement / Bump)

| Nível | Elemento | Comprimento de Onda (Escala Real) | Profundidade de Relevo | Função Óptica (Luz Neutra & Cena Final) |
|---|---|---:|---:|---|
| **Nível 1 (Macro)** | **Dobras grandes** | `1,8 m – 4,8 m` | `0,35 m – 0,90 m` | Esculpem a silhueta colossal de 40 m; geram sombras longas sob luz rasante (`18°–28°`) e canalizam as cortinas de água (`10–18 s`) |
| **Nível 2 (Meso)** | **Rugas médias** | `0,15 m – 0,55 m` | `0,025 m – 0,075 m` | Enrugamento secundário transversal ao longo dos flancos, pescoço e pálpebras; dá sensação tátil de massa e idade milenar |
| **Nível 3 (Micro)** | **Poros pequenos** | `0,01 m – 0,04 m` | `0,003 m – 0,009 m` | Micro-porosidade densa, pequenas depressões foliculares e grão dérmico; essencial para fotorrealismo no close-up extremo do olho (`18–30 s`) |

---

## 4. Configuração dos 4 Ângulos com Luz Neutra (Turnaround Lookdev)

| Quadrante | Câmera | Posição / Enquadramento | Objetivo de Validação |
|---|---|---|---|
| **1. Frente (Front)** | Ortográfica / Tele `24°` | Eixo `+Z` olhando `(0, 5, 0)`, largura útil `52 m` | Comprovar exatamente os **`40 m` de largura**, simetria do dorso, proporção frente à balsa de `3,5 m` |
| **2. Lateral (Side Profile)** | Ortográfica / Tele `24°` | Eixo `+X` olhando `(0, 5, 0)` | Mostrar curvatura dorsal, altura de emersão (`13 m`), posição da órbita ocular e pálpebra |
| **3. Costas (Back)** | Ortográfica / Tele `24°` | Eixo `-Z` olhando `(0, 5, 0)` | Validar massa traseira de `40 m`, continuidade das dobras grandes e afunilamento hidrodinâmico |
| **4. 3/4 Superior (Hero)** | Perspectiva `35°` | `(38, 22, 42)` olhando `(0, 4, 0)` | Avaliar leitura volumétrica geral + textura de dobras grandes, rugas médias e poros pequenos |

**Rig de Luz Neutra (Lookdev — exclusivamente para a ficha):**
- **Fundo:** Cinza neutro `18%–50%` (`#7E8287`), sem névoa colorida nem vinheta.
- **Temperatura:** `5.500 K` puro (`#FFFFFF`), saturação `0%` em todas as luzes.
- **Key Light neutra:** Direcional suave em elevação `42°`, azimute `35°`, intensidade `1,65`.
- **Fill Light oposta:** Direcional suave em azimute `-45°`, intensidade `0,95` (razão baixa `~1,7 : 1` para revelar todos os detalhes sem esmagar sombras).
- **Hemisphere / Ambient neutro:** `#F2F2F2` (topo) / `#9E9E9E` (base), intensidade `0,90`.
- **Tone Mapping:** `ACESFilmicToneMapping`, exposição `1,00` (fidelidade cromática pura da pele cinza clara `#BCC2C7`).

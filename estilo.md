# Estilo Visual Consolidado — Documentário Épico Cinematográfico

> **Regra de uso:** Toda cena nova deve começar consultando este arquivo (`estilo.md`) antes de definir paleta, iluminação, câmera, atmosfera ou duração de planos.

Análise quantitativa e visual extraída integralmente de **3 documentários completos** (137 minutos totais, **32.883 quadros amostrados a 4 fps**, **1.891 planos detectados** e **75 quadros-chave inspecionados em 3 folhas de contato 5×5**).

---

## 1. Corpus Analisado

| Código | Vídeo / Canal | Duração | Resolução / FPS | Planos | Folha de Contato |
|---|---|---|---|---:|---|
| **V1** (`p16jrOQSq3A`) | *Alienígenas e Sumérios* (Canal History Brasil) | 40m 22s (`2.422,4 s`) | 1280×720 • 29,97 fps | 474 | [p16jrOQSq3A_sheet_5x5.jpg](file:///e:/teste%202%20d/analysis/frames/p16jrOQSq3A/p16jrOQSq3A_sheet_5x5.jpg) |
| **V2** (`oepc-ZoBlWo`) | *Invenções Lendárias: Egito* (Canal History Brasil) | 41m 21s (`2.480,6 s`) | 1280×720 • 29,97 fps | 668 | [oepc-ZoBlWo_sheet_5x5.jpg](file:///e:/teste%202%20d/analysis/frames/oepc-ZoBlWo/oepc-ZoBlWo_sheet_5x5.jpg) |
| **V3** (`cmGmJLC-CNo`) | *Os Sumérios: A Primeira Civilização* (Um Documentário) | 55m 18s (`3.317,9 s`) | 1280×720 • 30,00 fps | 749 | [cmGmJLC-CNo_sheet_5x5.jpg](file:///e:/teste%202%20d/analysis/frames/cmGmJLC-CNo/cmGmJLC-CNo_sheet_5x5.jpg) |
| **Total / Consenso** | **3 documentários históricos/épicos** | **2h 17m 01s (`8.220,9 s`)** | **16:9 • 30 fps** | **1.891** | Dados brutos: `analysis/metrics_*.json` |

---

## 2. O Que os Três Vídeos Têm em Comum (DNA Visual)

1. **Paleta Bipolar Quente-Terroso × Azul-Ardósia (Teal/Slate & Ochre):** Em todos os três vídeos, **79% a 83%** (média **80,3%**) dos pixels cromáticos concentram-se entre `0°` e `60°` (terracota, bronze, ocre, areia, âmbar), contrapostos por **12% a 18%** (média **14,2%**) no eixo complementar frio `180°–240°` (azul-ardósia, ciano noturno, mar profundo e céu crepuscular). Verdes puros (`90°–180°`) e magentas/violetas (`270°–330°`) são praticamente ausentes (**< 1,5%**).
2. **Exposição Controlada (Low/Mid-Key Cinematográfico):** **93,9%** de todos os planos mantêm luminância baixa ou média (média global **85,4 / 255 = 33,5%**). Quase **60%** dos pixels de cada quadro vivem nas sombras e médios-escuros (`0–95`), e apenas **3,2%** atingem altas luzes acima de `220` — preservando peso dramático e evitando imagens "lavadas".
3. **Luz Rasante Lateral + Atmosfera Volumétrica + Vinheta:** Os três usam luz oblíqua/baixa (sol rasante, tochas ou key light lateral de estúdio) com **assimetria lateral de 13%–26%** (média **17,8%**) para esculpir relevo, rugas e microtexturas, somada a **queda de luz nas bordas (vinheta) de 13%–38%** (alvo **16%–22%**) e neblina/poeira atmosférica (dark channel `P25 ≈ 25/255`).
4. **Câmera Metade Estática, Metade em Movimento Lento Unidirecional:** Convergência quase idêntica nos três vídeos — **53,0% (±1,1%)** dos planos possuem movimento de câmera lento e contínuo e **47,0% (±1,1%)** são travados/estáticos. Quando a câmera se move, ela **avança (Push-in/Dolly-in) `7,4×` mais vezes do que recua (Pull-out)** (`14,1%` vs. `1,9%`), sempre com horizonte nivelado (`roll < 0,9°/s`).
5. **Montagem por Corte Seco em Ritmo de 4 segundos:** **92,8%** das transições são cortes secos (*hard cuts*). A duração mediana do plano é **4,17 s** (média **4,42 s**), com ritmo mais ágil na abertura (**14,9 cortes/min**) e planos mais longos (**8–14 s**) reservados para revelações monumentais de escala ou momentos de tensão.

---

## 3. Análise Numérica de Cores

### 3.1 Temperatura, Saturação e CIE Lab

| Métrica | V1 (`p16jrOQSq3A`) | V2 (`oepc-ZoBlWo`) | V3 (`cmGmJLC-CNo`) | **Consenso (Alvo)** |
|---|---:|---:|---:|---:|
| Temperatura mediana (CCT) | `4.466 K` | `3.852 K` | `3.910 K` | **`4.076 K`** *(faixa `3.850–4.470 K`)* |
| Faixa interquartil CCT (`P25–P75`) | `3.938–5.699 K` | `3.267–4.816 K` | `3.029–5.479 K` | **`3.410–5.330 K`** |
| Planos Quentes (`b* > +4`) | `69,1%` | `77,6%` | `75,4%` | **`74,0%`** |
| Planos Neutros (`-4 ≤ b* ≤ +4`) | `23,1%` | `17,0%` | `10,1%` | **`16,7%`** |
| Planos Frios (`b* < -4`, noite/mar) | `7,8%` | `5,4%` | `14,5%` | **`9,2%`** |
| Saturação HSV média | `38,9%` | `59,4%` | `46,8%` | **`48,4%`** *(alvo 3D: `38%–50%`)* |
| Saturação HSV `P90` | `61,3%` | `86,3%` | `68,5%` | **`72,0%`** |
| CIE Lab `a*` (verde ↔ magenta) | `+4,44` | `+5,56` | `+8,67` | **`+6,22`** *(leve calor avermelhado)* |
| CIE Lab `b*` (azul ↔ amarelo) | `+8,17` | `+9,06` | `+12,42` | **`+9,88`** *(dominância âmbar/ocre)* |

### 3.2 Distribuição de Matizes (Setores do Círculo Cromático)

| Faixa de Matiz | V1 | V2 | V3 | **Média Comum** | Função Visual |
|---|---:|---:|---:|---:|---|
| Vermelho / Terracota (`0°–30°`) | `46,0%` | `44,0%` | `60,6%` | **`50,2%`** | Sombras quentes, pedra escura, bronze, pele |
| Laranja / Âmbar / Areia (`30°–60°`) | `33,1%` | `38,8%` | `18,4%` | **`30,1%`** | Luz solar rasante, monumentos, fogo/tochas |
| Azul-Ardósia / Mar (`210°–240°`) | `8,2%` | `9,4%` | `14,8%` | **`10,8%`** | Céu, mar, cenas noturnas, contraste frio |
| Ciano / Teal (`180°–210°`) | `4,6%` | `2,8%` | `2,8%` | **`3,4%`** | Névoa fria, profundidade oceânica, luar |
| Demais cores (`60°–180°`, `240°–360°`) | `8,1%` | `5,0%` | `3,4%` | **`5,5%`** | Quase inexistentes (paleta altamente disciplinada) |

### 3.3 Paleta HEX Consolidada e Split-Toning

**Split-Toning (média real dos 3 vídeos):**

| Faixa Tonal | V1 | V2 | V3 | **HEX Consenso** | RGB Consenso | Uso |
|---|---|---|---|---|---|---|
| **Sombras (`L < 60`)** | `#271E1B` | `#211610` | `#311F18` | **`#261B16`** | `(38, 27, 22)` | Sombras quentes densas (terrestre/interior) |
| **Sombras Frias (noite/mar)** | `#111C28` | `#0B1A26` | `#121E2E` | **`#0F1B29`** | `(15, 27, 41)` | Cenas oceânicas / noturnas / crepúsculo |
| **Meios-Tons (`75–165`)** | `#817060` | `#856852` | `#896C57` | **`#856B56`** | `(133, 107, 86)` | Superfícies minerais, madeira, tecido, névoa |
| **Altas Luzes (`L > 180`)** | `#D5C8B9` | `#DAC7B0` | `#E4CEB4` | **`#DECAB3`** | `(222, 202, 179)` | Sol baixo, espuma iluminada, brilho especular |
| **Acento Frio (Céu/Água)** | `#437095` | `#4B5A72` | `#535B69` | **`#4B627A`** | `(75, 98, 122)` | Horizonte, mar aberto, preenchimento frio |
| **Névoa / Cinza Atmosférico** | `#C2B5A9` | `#AE9984` | `#919BA8` | **`#9BA4AE`** | `(155, 164, 174)` | Neblina de horizonte, spray, luz difusa |

---

## 4. Análise Numérica de Luz e Atmosfera

| Métrica de Iluminação | V1 (`p16jrOQSq3A`) | V2 (`oepc-ZoBlWo`) | V3 (`cmGmJLC-CNo`) | **Consenso (Alvo)** |
|---|---:|---:|---:|---:|
| Luminância média (`0–255` / `%`) | `94,5` (`37,1%`) | `63,3` (`24,8%`) | `98,4` (`38,6%`) | **`85,4` (`33,5%`)** |
| Contraste RMS (desvio padrão luma) | `46,6` | `44,9` | `55,3` | **`48,9 / 255`** *(alto contraste controlado)* |
| Faixa dinâmica efetiva (`P95 − P05`) | `144,8` | `137,9` | `166,3` | **`149,7 / 255`** *(~58,7% da escala)* |
| Planos **Low-Key** (`L < 75`) | `32,8%` | `60,7%` | `23,1%` | **`38,9%`** |
| Planos **Mid-Key** (`75 ≤ L ≤ 140`) | `56,7%` | `38,5%` | `69,8%` | **`55,0%`** |
| Planos **High-Key** (`L > 140`) | `10,4%` | `0,8%` | `7,1%` | **`6,1%`** |
| Zona 1 — Sombras profundas (`0–40`) | `23,8%` | `41,9%` | `20,9%` | **`28,9%`** |
| Zona 2 — Médios-escuros (`40–95`) | `27,8%` | `30,1%` | `33,2%` | **`30,4%`** |
| Zona 3 — Meios-tons (`95–165`) | `33,9%` | `22,8%` | `28,6%` | **`28,4%`** |
| Zona 4 — Médios-claros (`165–220`) | `11,6%` | `4,5%` | `11,4%` | **`9,2%`** |
| Zona 5 — Altas luzes (`220–255`) | `2,8%` | `0,7%` | `6,0%` | **`3,2%`** |
| **Vinheta** (queda de luz borda/centro) | `15,5%` (`0,845`) | `38,3%` (`0,617`) | `13,3%` (`0,867`) | **`22,4%`** *(mediana `15,5%`; alvo `16%–22%`)* |
| **Razão Topo / Base** (`L_top / L_bot`) | `1,093` | `0,956` | `1,352` | **`1,134`** *(céu ~13% mais claro em externas)* |
| **Assimetria lateral** (`|E−D| / L`) | `13,1%` | `26,0%` | `14,3%` | **`17,8%`** *(key light lateral pronunciada)* |
| **Neblina / Haze** (`dark channel P25`) | `38,0` | `10,0` | `27,0` | **`25,0 / 255`** *(profundidade atmosférica visível)* |

**Assinatura de Direção de Luz observada nos quadros:**
- **Elevação da Key Light:** `18°–28°` acima do horizonte (luz baixa/rasante em externas e interiores — cria sombras longas e revela dobras, relevos e poros).
- **Azimute da Key Light:** `35°–65°` fora do eixo da câmera (modelagem lateral *Rembrandt/chiaroscuro*).
- **Razão Key : Fill:** aproximadamente **`3,5 : 1` a `4,5 : 1`** (preenchimento frio do céu/ambiente mantendo detalhes legíveis nas sombras sem achatar o volume).
- **Rim Light (luz de recorte):** presente em sujeitos monumentais e rostos/criaturas para separar a silhueta do fundo escuro ou nebuloso.

---

## 5. Análise Numérica de Movimentos de Câmera

Medidos por fluxo óptico denso (Farneback) com decomposição afim 4-DOF (`pan`, `tilt`, `zoom/dolly`, `roll`) sobre todos os 1.891 planos:

| Tipo / Métrica de Câmera | V1 (`p16jrOQSq3A`) | V2 (`oepc-ZoBlWo`) | V3 (`cmGmJLC-CNo`) | **Consenso (Alvo)** |
|---|---:|---:|---:|---:|
| **Planos em movimento** | `54,2%` | `52,1%` | `52,6%` | **`53,0%`** |
| **Planos estáticos / tripé** | `45,8%` | `47,9%` | `47,4%` | **`47,0%`** |
| Travellings compostos / Órbita / Drone / Parallax | `24,5%` | `20,8%` | `25,9%` | **`23,7%`** |
| **Push-in / Dolly-in / Zoom-in** | `12,2%` | `11,5%` | `18,7%` | **`14,1%`** |
| **Pull-out / Dolly-out / Zoom-out** | `2,7%` | `1,6%` | `1,3%` | **`1,9%`** *(razão In/Out = **`7,4 : 1`**)* |
| Tilt vertical (subir/descer monumento) | `9,7%` | `8,5%` | `2,3%` | **`6,8%`** |
| Pan horizontal | `5,1%` | `9,6%` | `4,4%` | **`6,4%`** |
| **Velocidade mediana de Push-in** | `4,57 %/s` | `3,00 %/s` | `4,88 %/s` | **`4,15 %/s`** *(lento e hipnótico)* |
| **Velocidade mediana de Pan** | `3,25 %/s` | `2,51 %/s` | `2,39 %/s` | **`2,72 %/s`** *(`P75 = 4,54 %/s`)* |
| **Velocidade mediana de Tilt** | `3,39 %/s` | `3,68 %/s` | `2,31 %/s` | **`3,13 %/s`** |
| **Velocidade mediana de Roll** | `0,78 °/s` | `0,87 °/s` | `0,52 °/s` | **`0,72 °/s`** *(horizonte estável = `0°`)* |

**Regras práticas de câmera extraídas:**
- **Alternância Estática ↔ Movimento:** Nunca mexer a câmera sem motivo; usar planos estáticos (~47%) para estabelecer escala ou suspense (ex.: mar vazio, foco no alvo) e movimentos contínuos suaves (~53%) — principalmente **dolly-in lento** (~`1,2–1,8 m/s` ou `3%–5%/s`) — para amplificar a sensação de grandeza.
- **Lente / FOV equivalente:** `35–50 mm` (em Three.js: `FOV vertical = 34°–42°`) para externas épicas e `75–100 mm` (`FOV = 22°–28°`) para close-ups dramáticos (ex.: olho / artefato), minimizando distorção de grande-angular.
- **Curva de aceleração:** Movimento constante ou *ease-in-out* suave (`cubic-bezier(0.35, 0, 0.25, 1)`), sem trancos bruscos nem *camera shake* excessivo (exceto micro-vibração sutil em impactos colossais, `< 0,3°`).

---

## 6. Análise Numérica de Duração de Planos e Montagem

| Métrica de Duração / Ritmo | V1 (`p16jrOQSq3A`) | V2 (`oepc-ZoBlWo`) | V3 (`cmGmJLC-CNo`) | **Consenso (Alvo)** |
|---|---:|---:|---:|---:|
| Total de planos medidos | `474` | `668` | `749` | **`1.891`** *(amostra total)* |
| **Cortes por minuto (CPM)** | `11,74` | `16,16` | `13,54` | **`13,81 cortes/min`** |
| **Duração média do plano** | `5,11 s` | `3,71 s` | `4,43 s` | **`4,42 s`** |
| **Duração mediana do plano** | `4,75 s` | `3,25 s` | `4,50 s` | **`4,17 s`** |
| Desvio padrão | `3,20 s` | `2,42 s` | `1,82 s` | **`2,48 s`** |
| Percentis `P10 / P25 / P75 / P90` | `1,1 / 2,8 / 7,0 / 9,5 s` | `1,3 / 2,0 / 4,8 / 7,0 s` | `2,0 / 3,0 / 5,8 / 6,8 s` | **`1,4 / 2,6 / 5,8 / 7,8 s`** |
| Mínimo / Máximo | `0,50 s / 16,25 s` | `0,50 s / 14,50 s` | `0,50 s / 12,25 s` | **`0,50 s / 14,3 s`** |
| Planos `< 2 s` | `16,2%` | `22,0%` | `2,3%` | **`13,5%`** *(inserts/transições)* |
| Planos `2–4 s` | `22,6%` | `40,4%` | `37,0%` | **`33,3%`** *(ritmo dinâmico)* |
| Planos `4–6 s` | `24,9%` | `21,6%` | `38,3%` | **`28,3%`** *(estabelecimento/ação)* |
| Planos `6–10 s` | `27,6%` | `13,3%` | `21,5%` | **`20,8%`** *(revelação/escala)* |
| Planos `> 10 s` | `8,6%` | `2,7%` | `0,9%` | **`4,1%`** *(clímax contemplativo)* |
| **Corte seco (Hard Cut)** | `81,6%` | `97,0%` | `99,7%` | **`92,8%`** |
| **Fade para preto (Dip-to-Black)** | `18,4%` | `3,0%` | `0,3%` | **`7,2%`** *(apenas mudança de ato)* |
| Ritmo Abertura (`0–25%`) | `13,1 CPM` (`4,64 s`) | `17,6 CPM` (`3,44 s`) | `13,9 CPM` (`4,34 s`) | **`14,9 CPM` (`4,14 s`)** *(mais ágil)* |
| Ritmo Meio (`25–75%`) | `11,0 CPM` (`5,41 s`) | `15,4 CPM` (`3,89 s`) | `13,5 CPM` (`4,45 s`) | **`13,3 CPM` (`4,58 s`)** |
| Ritmo Final (`75–100%`) | `11,8 CPM` (`5,08 s`) | `16,3 CPM` (`3,67 s`) | `13,4 CPM` (`4,48 s`) | **`13,8 CPM` (`4,41 s`)** |

---

## 7. Receita Direta para Cenas em Three.js

Sempre que criar uma cena nova seguindo este `estilo.md`, aplique estes parâmetros-base:

```js
// 1. Renderer e Tone Mapping (preserva 59% de sombras/médios-escuros e ~3% de highlights)
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.05; // faixa alvo: 0.95–1.15

// 2. Paleta e Atmosfera (Bipolar: Quente ~4076K vs. Azul-Ardósia #4B627A)
const PALETTE = {
  shadowWarm:   '#261B16',
  shadowOcean:  '#0F1B29',
  slateSky:     '#4B627A',
  hazeMist:     '#8E9BA8',
  keyWarmSun:   '#F2CFA8', // ~4100 K (sol baixo rasante)
  fillCoolSky:  '#607C99', // preenchimento frio 3.5:1 a 4.5:1 abaixo da key
  rimAccent:    '#DECAB3', // recorte de silhueta
};
scene.fog = new THREE.FogExp2('#1C2836', 0.011); // haze atmosférico (dark channel ~25)

// 3. Iluminação Direcional Rasante (elevação 22°, azimute lateral 48°)
keyLight.intensity = 2.8;        // Key : Fill ~ 3.8 : 1
hemiLight.intensity = 0.72;      // Sky #607C99 / Ground #1D1714
rimLight.intensity = 1.25;       // Recorte lateral/traseiro para volume monumental

// 4. Câmera e Pós-Processamento Overlay
// FOV: 36°–40° (wide/establishing) | 24°–28° (tele close-up dramático)
// Vinheta CSS/Shader: queda radial de 18%–22% nas bordas
// Velocidade de Dolly-in / Push-in: ~3%–5% por segundo (1,2–1,6 m/s)
// Transições: Corte seco (93%) | Duração típica: 4–8 s (revelação/clímax até 12 s)
```

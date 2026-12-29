# Cena 01 — A Emersão da Criatura (30 segundos)

> **Regra aplicada:** **Consulta o [estilo.md](../estilo.md) antes de criar.**

---

## 1. Parâmetros Herdades de `estilo.md` e `ficha-criatura.md`

| Parâmetro | Valor Aplicado | Origem |
|---|---|---|
| **Paleta Bipolar** | Sol rasante `#F2CFA8` (`~4.076 K`) + Altas luzes `#DECAB3` × Mar/Céu frio `#4B627A` / Sombras oceânicas `#0F1B29` | `estilo.md` §3.1–3.3 |
| **Exposição / Key** | `ACESFilmicToneMapping`, `exposure = 1.04` (Low/Mid-Key, luma alvo `33–38%`, highlights `< 3,5%`) | `estilo.md` §4 |
| **Iluminação Direcional** | Sol rasante elevação **`21°`**, azimute **`48°`**, intensidade `2,9`; Fill Hemisphere `#607C99/#171412` (`0,72` → Key:Fill `~4,0:1`); Rim `#DECAB3` (`1,35`) | `estilo.md` §4 & §7 |
| **Atmosfera & Vinheta** | `FogExp2('#1C2A38', 0.0095)` + queda radial de vinheta **`19%`** nas bordas | `estilo.md` §4 & §7 |
| **Lentes & Horizonte** | Plano aberto: **`FOV 38°`**; Close-up olho: **`FOV 25°`**; Roll travado em **`0°`** | `estilo.md` §5 |
| **Transição** | **Corte seco (*Hard Cut*)** exato em `t = 18,00 s` (padrão `92,8%` de `estilo.md`) | `estilo.md` §6 |
| **Sujeito** | Criatura de **`40,0 m`** de largura, pele cinza clara (`#BCC2C7`) com dobras grandes, rugas médias e poros pequenos; balsa de **`3,5 m`** | `fichas/criatura/ficha-criatura.md` |

---

## 2. Decupagem Segundo a Segundo (0 s → 30 s)

### Bloco 1 — `0,0 s` a `4,0 s` (4,0 s): Mar Vazio, Balsa no Centro, Câmera Parada na Altura da Água
- **Ação visual:** Oceano vasto de ondas lentas em azul-ardósia escuro (`#1A2E42` / `#0F1B29`), névoa atmosférica no horizonte (`#354B60`), sol baixo lateral dourando apenas as cristas das ondas (`#DECAB3`). A pequena balsa de madeira (`3,5 m`) repousa centralizada em `(0, yOnda, 14,5 m)`, com sua lanterna quente (`#FFBD6B`) criando um único ponto de calor no centro do quadro.
- **Câmera (`estilo.md` — plano estático, 47% do estilo):** **Completamente parada** na altura da água — posição `(0, 1,15 m, 34,0 m)`, mirando `(0, 1,5 m, 0)`, `FOV = 38°`, `roll = 0°`.
  - `0–2 s`: Silêncio visual, balanço calmo das ondas (`±0,18 m`).
  - `2–4 s`: Sutil aumento da frequência das ondulações ao fundo (`z ≈ -6 m`), prenunciando o deslocamento de massa submersa; balsa permanece no centro exato.

### Bloco 2 — `4,0 s` a `10,0 s` (6,0 s): A Água Sobe e a Criatura se Ergue 13 Metros
- **Ação visual:**
  - `4,0–5,5 s`: A superfície do mar atrás da balsa (`z = -5 m`, raio de `26 m`) **sobe em um domo hidráulico denso (`+3,4 m`)**, cercado por anéis crescentes de espuma clara (`#D8CFC2`). A balsa balança para trás/cima sentindo a onda de deslocamento.
  - `5,5–10,0 s`: Rompendo o domo de água, o corpo colossal de **`40 m` de largura** da criatura de pele cinza clara molhada (`roughness 0,20`, dobras grandes esculpidas) **se ergue exatamente `13,0 metros`** (`y_base: -13,0 m → 0,0 m`, levando a crista dorsal de `0 m` até **`+13,0 m` acima da linha d'água** em `t = 10,0 s`).
- **Luz:** A luz rasante lateral (`21°`, `#F2CFA8`) corta diagonalmente as dobras grandes molhadas enquanto o preenchimento frio do céu (`#607C99`) mantém as sombras azul-ardósia profundas — escala monumental instantânea frente à balsa minúscula de `3,5 m`.
- **Câmera:** Permanece na posição de linha d'água (`z = 34,0 m`, `y = 1,15 m`) com leve *tilt* vertical de enquadramento (`lookAt.y: 1,5 m → 6,2 m`, `~2,6%/s` conforme `estilo.md`) acompanhando a elevação de 13 metros sem perder a balsa em primeiro plano.

### Bloco 3 — `10,0 s` a `18,0 s` (8,0 s): A Água Cai em Cortina e a Câmera Avança 12 Metros
- **Ação visual:**
  - `10,0–14,0 s`: No ápice dos `13 m`, a água acumulada sobre o dorso e as dobras grandes da criatura **desaba em dezenas de cortinas contínuas e filetes verticais de água e névoa** ao longo de toda a largura de `40 m`, formando um anel turbulento de spray e espuma branca na base onde a água volta ao mar.
  - `14,0–18,0 s`: As cortinas vão se afinando em fios brilhantes contra a contraluz dourada (`#DECAB3`), deixando a pele cinza clara molhada, enrugada e porosa cintilando sob o sol baixo.
- **Câmera (`estilo.md` — Push-in/Dolly-in lento, assinatura `7,4:1`):**
  - Avança **exatamente `12,0 metros`** em linha reta sobre o mar (`z: 34,0 m → 22,0 m`, velocidade média `1,50 m/s` ≈ `4,2%/s`, casando diretamente com a mediana `4,15%/s` de `estilo.md`!).
  - Altura sobe discretamente de `1,15 m` para `2,3 m`, deslizando em direção à balsa e à lateral da cabeça colossal da criatura enquanto o `lookAt` converge para a região da órbita ocular.

### Bloco 4 — `18,0 s` a `30,0 s` (12,0 s): Corte Seco para o Olho — Abre, Procura e Encontra a Balsa
- **Transição em `t = 18,00 s`:** **Corte seco (*Hard Cut*)** instantâneo para close-up extremo do olho colossal (`2,8 m` de diâmetro), `FOV = 25°` (tele cinematográfica de `estilo.md`), exibindo claramente a pele cinza clara em 3 escalas (**dobras grandes orbitais, rugas médias radiais e milhares de poros pequenos úmidos**) com gotas d'água escorrendo.
- **Coreografia segundo a segundo:**
  - `18,0–18,8 s`: Pálpebras pesadas totalmente cerradas (`open = 0%`), pele cinza clara enrugada respirando em micro-tensão sob luz lateral rasante (`21°`).
  - `18,8–21,5 s` (**Abre**): A pálpebra superior pesada e a inferior abrem lentamente (`0% → 96%`), expondo a íris monumental âmbar-ardósia (`#C69A5E` / `#3E5163`) e a córnea molhada reluzente.
  - `21,5–23,3 s` (**Procura — varredura 1**): Globo ocular gira pesadamente para a esquerda (`yaw: 0° → -22°`, `pitch: +3°`), perscrutando o horizonte vazio.
  - `23,3–25,2 s` (**Procura — varredura 2**): Varredura firme para a direita e levemente acima (`yaw: -22° → +20°`, `pitch: +6°`), breve pausa de busca.
  - `25,2–26,6 s` (**Procura — descida**): O olhar desce varrendo a linha d'água próxima (`yaw: +20° → -4°`, `pitch: +6° → -11°`).
  - `26,6–30,0 s` (**Encontra a balsa**): Trava ocular precisa (`yaw → +1°`, `pitch → -12°`) diretamente sobre a balsa; **a pupila contrai em foco** (`escala 1,00 → 0,72`) enquanto o **reflexo nítido da pequena balsa e de sua lanterna âmbar brilha na superfície úmida da córnea**, acompanhado por um micro *push-in* tenso de câmera (`z: 8,6 m → 7,4 m`).

---

## 3. Arquivo de Cena 3D e Render

- **Cena 3D executável:** [cena-criatura-30s.html](../src/cena-criatura-30s.html)
- **Preview ao vivo:** `npm run dev` → `http://127.0.0.1:3000/src/cena-criatura-30s.html`
- **Render distribuído em 6 partes (Prompt 3):**
  ```powershell
  node scripts/cloud-orchestrator.mjs --scene src/cena-criatura-30s.html --out output/cena-criatura-30s.mp4 --duration 30 --fps 30 --width 1280 --height 720 --chunks 6 --concurrency 2
  ```

# Estilo — Estúdio Neutro Lookdev (Fichas Técnicas / 4 Ângulos)

> **Uso:** Exclusivo para validação anatômica, escala métrica, materiais PBR e microtexturas (dobras, rugas, poros, relevos, artefatos) antes de levar o modelo para uma cena cinematográfica.

## Parâmetros Numéricos Obrigatórios

- **Temperatura de cor:** `5.500 K` puro (`#FFFFFF`, saturação de iluminação `0%`).
- **Fundo de estúdio:** Cinza neutro `50%` (`#7E8287`), piso `#74787D` com grade métrica (`1 célula = 5 m` ou `1 m` conforme escala do objeto).
- **Exposição / Tone Mapping:** `ACESFilmicToneMapping`, `exposure = 1.00`, sem vinheta (`0%`) e sem névoa (`fog = null`).
- **Rig de Luz (Razão `Key:Fill = 1,7 : 1`):**
  - `HemisphereLight('#F5F5F5', '#A0A0A0', 0.92)`
  - `DirectionalLight` Key (`#FFFFFF`, intensidade `1.65`, elevação `42°`, azimute `35°`)
  - `DirectionalLight` Fill (`#FFFFFF`, intensidade `0.95`, azimute `-45°`)
  - `DirectionalLight` Back/Recorte neutro (`#FFFFFF`, intensidade `0.55`, azimute `180°`)
- **4 Ângulos Obrigatórios (Grid 2×2):**
  1. **Frente (Ortográfica)** + barra de escala em metros + objeto de referência (ex.: humano `1,75 m` ou balsa `3,5 m`)
  2. **Lateral / Perfil (Ortográfica)**
  3. **Costas (Ortográfica)**
  4. **Perspectiva 3/4 Superior (`FOV 35°`)** + zoom de detalhe de superfície quando aplicável

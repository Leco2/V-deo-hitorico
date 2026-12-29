# Banco de Referências — CÂMERA (`banco_referencias/camera/`)

## Por que estas referências estão aqui
Em vez de pedir "câmera devagar" ou "cinematográfica" (adjetivos vagos), estas referências travam **números exatos de lente, posição, distância e duração** extraídos dos 1.891 planos analisados, além da regra do **arquivo de câmera único (`camera.json`)** compartilhado entre Three.js (animatic) e Blender Cycles (render final):

1. **Proporção Estática vs. Movimento (`47%` / `53%`):** câmera travada (`0–4 s`) estabelece escala e tensão; câmera em movimento contínuo lento (`10–18 s`) amplifica a imersão.
2. **Direção dominante (`Push-in / Dolly-in = 7,4× Pull-out`):** a câmera quase sempre avança lentamente (`4,15 %/s`, ex.: `12 m` em `8 s` = `1,5 m/s`), raramente recua.
3. **Altura e Lente (escala monumental):** câmera baixa próxima à linha d'água (`1,15 m`) com lente `35 mm` (`FOV 37,8°`) para externas monumentais; lente tele `65–85 mm` (`FOV 22°–26°`) para close-ups dramáticos sem distorção. Horizonte sempre nivelado (`roll = 0°`).
4. **Ritmo de montagem:** corte seco (`92,8%`), mediana `4,17 s` (planos típicos `3–6 s`; revelações/clímax `8–12 s`).

## Arquivos e ativos compartilhados
- **Câmera validada (30 s @ 24 fps):** [scenes/cena_criatura_30s/camera.json](../../scenes/cena_criatura_30s/camera.json)
- **Exportador Three.js → Blender:** [scripts/export-camera.mjs](../../scripts/export-camera.mjs)

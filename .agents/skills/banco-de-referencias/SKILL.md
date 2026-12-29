---
name: banco-de-referencias
description: >-
  Gerencia o banco de referências visuais e sonoras do usuário (organizado em luz/,
  camera/, textura/, som/ e catalogo.json). Sempre que o usuário chamar o banco de
  referências, pedir para criar um vídeo ou nova cena, ou quiser cadastrar/escolher
  um estilo visual, esta skill lista todas as opções existentes, pergunta
  explicitamente qual estilo usar e bloqueia qualquer execução até que o usuário escolha.
---

# Banco de Referências de Vídeo (Three.js Animatic → Blender Cycles)

Skill oficial para seleção obrigatória de estilo visual e condução da esteira de produção completa:
**Escolha do Estilo → Consulta `estilo.md` → Validar Roteiro → Buscar Evidências de Imagens → Fichas 3D em Luz Neutra (Cycles) → Animatic Three.js (`camera.json`) → 1 Foto em Baixa no Cycles → Vídeo em Baixa → Render Final Cycles na Nuvem (GitHub Actions)**.

---

## REGRA INQUEBRÁVEL (PORTÃO DE BLOQUEIO)

**NUNCA** comece a validar roteiro, buscar referências, criar fichas, escrever código Three.js/Blender ou renderizar vídeo **ANTES** de o usuário escolher explicitamente o estilo do vídeo.

Ao ser ativada, siga **rigorosamente** os passos abaixo nesta ordem:

### Passo 1 — Carregar todo o banco existente
Leia obrigatoriamente:
- [catalogo.json](../../../banco_referencias/catalogo.json)
- As 4 pastas temáticas com o porquê de cada referência:
  - [luz/porque.md](../../../banco_referencias/luz/porque.md)
  - [camera/porque.md](../../../banco_referencias/camera/porque.md)
  - [textura/porque.md](../../../banco_referencias/textura/porque.md)
  - [som/porque.md](../../../banco_referencias/som/porque.md)

### Passo 2 — Mostrar todas as opções ao usuário e perguntar
Apresente a lista numerada de **todos os estilos disponíveis** (com resumo numérico de paleta, luz, câmera e ritmo) + as bibliotecas de ativos reutilizáveis (`luz/`, `camera/`, `textura/`, `som/`) + a opção:
- **`[+]` Cadastrar um novo estilo no banco** (a partir de 1–3 vídeos de referência).

Pergunte explicitamente (usando `ask_question` ou lista numerada clara):
> **"Qual é o estilo do vídeo que você quer usar?"**

Quando o pedido do usuário deixar decisões abertas (ex.: câmera na água ou de cima? luz de manhã ou fim de tarde?), **pergunte junto** usando opções já validadas no banco — nunca adivinhe nem use adjetivos genéricos como *"cinematográfico"*.

### Passo 3 — Aguardar confirmação explícita (HARD STOP)
**PARE AQUI.** Não avance para o Passo 4 nem crie nenhum arquivo até o usuário escolher explicitamente.

---

## Passo 4 — Fluxo Após a Escolha do Usuário

### Caso A: Estilo existente selecionado
1. **Regra obrigatória — Consultar o `estilo.md` antes de criar:**
   - Leia integralmente o `estilo.md` do estilo escolhido + `luz/porque.md`, `camera/porque.md`, `textura/porque.md` e `som/porque.md`.
   - Declare os números exatos herdados (Kelvin, HEX, ângulo da luz, Key:Fill, FOV/mm, velocidade de câmera, duração de planos).
2. **Validar roteiro e decupar por segundos:**
   - Quebre o roteiro em lugar, tempo e distância (sem palavras vagas). Valide ritmo contra a duração mediana do estilo escolhido.
3. **Buscar evidências de imagens & criar Fichas 3D em Luz Neutra (Cycles):**
   - Para cenários, objetos históricos ou criaturas, busque primeiro evidências visuais reais (domínio público: `archive.org`, Wikimedia Commons, museus ou referências do usuário).
   - Gere as **fichas 3D em Blender Cycles com luz neutra (`5.500 K`)** em **4 ângulos (Frente, Lateral, Costas, Bem de Perto)** aplicando a **regra dos 3 tamanhos (grande + médio + pequeno) + imperfeições (cicatrizes, manchas, variação molhado/seco)** via `blender/render_ficha.py`.
4. **Animatic leve em Three.js + `camera.json` compartilhado:**
   - Aprove câmera, escala e ritmo em blocos simples no Three.js e exporte `camera.json` (`scripts/export-camera.mjs`).
5. **Renderização progressiva no Blender Cycles (sem queimar minutos na nuvem):**
   - **1º:** Renderize **1 foto parada em baixa qualidade** (`--quality still-low`) e inspecione visualmente luz, textura, escala e neblina. Se algo estiver errado, corrija o número no código e repita só a foto.
   - **2º:** Renderize o **vídeo em baixa** (`--quality video-low`) para validar movimento e cortes.
   - **3º:** Só após aprovação, rode o **render final em alta** dividido em máquinas no **GitHub Actions** ([cloud-render.yml](../../../.github/workflows/cloud-render.yml)), onde qualquer parte com falha é refeita isoladamente.
6. **Retroalimentar o banco:**
   - Todo shader, modelo, luz ou câmera aprovado deve ser registrado de volta nas pastas `banco_referencias/{luz,camera,textura,som}/` e versionado no GitHub.

### Caso B: Cadastrar novo estilo
1. Peça 1 a 3 vídeos de referência e o nome do estilo.
2. Analise com `analysis/analyze_videos.py`, inspecione as folhas de contato, salve em `banco_referencias/estilos/<id>/estilo.md`, atualize `catalogo.json` e documente o porquê em `luz/`, `camera/`, `textura/` e `som/`.

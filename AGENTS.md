# Regras do Projeto Three.js / Blender Cycles → MP4

## Regra Obrigatória para Novas Cenas

**Consulta o `estilo.md` antes de criar.**

Antes de escrever, projetar, modificar ou renderizar qualquer nova cena, ficha visual ou animação neste workspace:
1. Leia obrigatoriamente [estilo.md](./estilo.md) primeiro.
2. Aplique explicitamente os números de paleta HEX, temperatura de cor (`~4.076 K` / acento frio `#4B627A`), exposição/iluminação (`Low/Mid-Key`, razão Key:Fill `~3.8:1`, luz rasante `18°–28°`, vinheta `16%–22%`), câmera (FOV `34°–42°` externas / `22°–28°` close-ups, roll `0°`, dolly lento `3%–5%/s`) e ritmo de planos (`hard cuts` ~93%, planos de `4–12s` conforme ato).
3. Se houver um estilo escolhido no banco de referências (`banco_referencias/`), respeite o `estilo.md` do estilo selecionado.

---

## Regras Permanentes de Produção Documental (Obrigatórias da Parte 2 em Diante)

1. **ZERO livro ou objeto anacrônico em cena:**
   - Nunca mostrar livros impressos em cenas históricas da África Ocidental pré-colonial (ex.: *The History of the Yorubas* de Samuel Johnson é citado apenas na narração ou legenda discreta — **jamais** aparece um livro em tela).
2. **Duração real das cenas calculada pela leitura pausada (`~2,4 palavras/segundo`):**
   - Sempre contar as palavras exatas de cada parágrafo do roteiro e dimensionar a duração de cada cena/plano por `palavras / 2,4` (com folga limpa para respiração narrativa e eventuais entradas do apresentador em câmera, sem nunca acelerar a voz nem faltar imagem).
3. **Realismo Visual Cinematográfico (ZERO aspecto "plástico / jogo antigo"):**
   - **Cavalos e pessoas 3D (REGRA RÍGIDA DE CÂMERA E SOMBRA — DE COSTAS, LONGE E SEMPRE NAS SOMBRAS/CONTRALUZ):**
     - **NUNCA filmar personagens 3D (malhas do Blender) de frente nem perto da câmera!**
     - Sempre enquadrar personagens e cavaleiros 3D **DE COSTAS (ou 3/4 traseiro / *over-the-shoulder*)**, **MAIS LONGE da câmera** e **SEMPRE NAS SOMBRAS / EM CONTRALUZ** (silhueta escura cinematográfica projetando sombras longas no solo, mesmo mantendo suas texturas PBR 2K de pele/couro aplicadas), envoltos em poeira e neblina volumétrica!
     - Reservar closes frontais de rosto **exclusivamente** para retratos/key-arts hiper-realistas 2.5D já com o **color grading envelhecido `estilo.md`** (pátina ocre-âmbar antiga, grão 35 mm, zero cor digital saturada).
     - Para cavalos 3D: sempre textura real de pelo/couro com UV cúbico métrico + **3 escalas de relevo**, sempre em perfil ou distância atmosférica (nunca cavalo parado de frente para a câmera nem câmera girando ao redor).
   - **Raios e faíscas:** Proibido linhas brancas grossas ou traços sólidos parecendo desenho 2D — usar ramificações fractais finíssimas com brilho volumétrico real (glare/bloom) e clarão iluminando nuvens volumétricas reais no céu.
   - **Fogo e arquitetura:** Proibido telhados/degraus lisos e chamas repetidas em bloco borrado — usar palha, madeira e barro com **deslocamento físico real** (`Displace` + subdivisão + Normal 2K) e fumaça/brasas irregulares e finas.
   - **ZERO "poeira dourada" / partículas cintilantes com cara de IA:** Proibido colocar pontinhos dourados ou brilhos flutuando na frente da câmera ou de retratos. Manter atmosfera natural, realista e sóbria de documentário cinematográfico.
4. **Preparação para Entradas do Apresentador em Câmera (Master Limpo + Stems de Áudio):**
   - Renderizar **100% do roteiro em 3D** continuamente, **SEM texto grande queimado na tela** e **SEM fade-out brusco** no fim dos parágrafos de virada.
   - Manter **cortes secos limpos** (*hard cuts*) entre parágrafos/planos.
   - Entregar sempre os **stems de áudio 48 kHz separados** (`*_trilha_musica.wav` + `*_sfx_ambiente.wav` + `*_mix_sem_narracao.wav`) além do MP4 limpo, permitindo encaixar a narração e as entradas do apresentador em câmera sem corte brusco no áudio.

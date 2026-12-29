# Ficha Técnica 02 — Cavalaria de Elite *Ẹṣọ́* + Cavalo de Guerra de Ọ̀yọ́

> **Regra aplicada:** **Consulta o [estilo.md](../../estilo.md) antes de criar.**
> Prancha em **luz neutra 5.500 K** calibrada para a paleta bipolar de [estilo.md](../../estilo.md) (armadura ocre/couro `#856B56` / `#3D281D`, manta terracota × faixa índigo-ardósia `#324457`, poeira dourada contraluz `#F2CFA8`).

---

## 1. Prancha de Referência (4 Ângulos + Luz Neutra 5.500 K)
- **Prancha 4 Ângulos (Frente montado `2,35 m`, Perfil `2,6 m`, Costas, Bem de Perto):** [ficha-cavalaria-eso-4-angulos.png](./ficha-cavalaria-eso-4-angulos.png)

---

## 2. Base Histórica e Dimensões Reais (Escala 1:1)
- **Unidade histórica:** **Ẹṣọ́** — corpo de elite de chefes guerreiros montados do Império de Ọ̀yọ́, cuja mobilidade na savana norte-nigeriana garantiu a hegemonia sobre reinos vizinhos (sécs. XV–XVIII).
- **Dimensões:**
  - **Altura total montado (cabeça do guerreiro):** **`2,35 m`**
  - **Altura do cavalo (cernelha):** **`1,48 m`** | **Comprimento do cavalo:** **`2,60 m`** *(raça resistente da savana/Sahel — porte ágil e seco, pelagem baia/castanha empoeirada de laterita vermelha)*
  - **Lança de carga (*ọ̀kọ̀*):** **`3,0–3,2 m`** (haste de madeira dura + ponta longa de ferro batido forjado)
  - **Escudo circular de couro cru endurecido:** diâmetro **`0,72 m`**
- **Equipamento (zero armadura de placa medieval europeia):**
  - **Armadura acolchoada (*lifidi*):** túnica espessa de algodão matelassado (`#856B56`) + colete/cintos de couro curtido (`#3D281D`) + faixa abdominal em índigo-ardósia (`#324457`);
  - **Montaria:** manta acolchoada protetora de peito/flancos em terracota/índigo, arreios de couro trançado, argolas de latão/ferro, estribos e adornos sutis de penas;
  - **Armas secundárias:** espada curta de ferro na cintura + aljava nas costas.

---

## 3. Regra dos 3 Tamanhos + Imperfeições (PBR Cycles)
- **Macro:** gomos da armadura acolchoada (*lifidi*), caimento da manta do cavalo, silhueta da lança e do escudo.
- **Meso:** costuras do matelassado, tiras de couro trançado, veias/músculos do cavalo, arranhões de combate no escudo e bainha.
- **Micro:** trama grossa do algodão, poros do couro curtido, granulação do ferro batido na ponta da lança (`make_forged_iron_material`), suor do cavalo e poeira fina vermelha laterítica acumulada nos cascos, pernas e barras da túnica.

## 4. Diretriz de Filmagem em Cena (Referência `V3 #21` e `#22`)
- **Plano de impacto (cascos):** câmera rente ao chão (`0,35 m` de altura), lente `65–85 mm`, cascos golpeando a terra vermelha levantando jatos de poeira.
- **Plano de carga (esquadrão):** câmera baixa (`1,1 m`), lente `35 mm`, cavaleiros *Ẹṣọ́* instanciados avançando em diagonal sob **sol baixo `21°` em contraluz** com nuvem densa de **poeira volumétrica (`VolumeScatter`)** dourada (`#F2CFA8`) — máxima escala épica e leitura impecável das silhuetas e lanças.

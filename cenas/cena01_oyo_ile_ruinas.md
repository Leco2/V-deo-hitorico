# Cena 01 — As Ruínas de Ọ̀yọ́-Ilé (0 s → 18 s)

> **Regra aplicada:** **Consulta o [estilo.md](../estilo.md) antes de criar.**

---

## 1. Narração Coberta (Parte 1 — Parágrafo 1)
> *"No norte da atual Nigéria, cercada pela savana e engolida pelo mato alto, existe uma cidade fantasma onde quase ninguém pisa hoje em dia. Debaixo da terra vermelha e das raízes gigantes, ainda repousam os vestígios das muralhas de barro de uma das capitais mais poderosas que a África Ocidental já conheceu: Ọ̀yọ́-Ilé, o coração do antigo Império de Ọ̀yọ́."*

---

## 2. Parâmetros Numéricos Herdades de `estilo.md`
- **Paleta:** Terracota/Laterita (`#7A442E` / `#9C5D3E`), capim seco ocre (`#856B56`), granito escuro (`#382D28`), luz solar rasante (`#F2CFA8` a **`~4.076 K`**) × horizonte neblinado azul-ardósia (`#4B627A` / `#9BA4AE`). Zero verde artificial (`< 1%`).
- **Iluminação Cycles:** `MULTIPLE_SCATTERING` sky (`Strength = 0.095`), sol rasante a **`20°` de elevação** e **`124°` de azimute** (`~56°` fora do eixo da câmera — modelagem lateral *Rembrandt* de `estilo.md`), `VolumeScatter` de poeira/neblina quente-fria (`density = 0.0022 → 0.0002`), `AgX Medium High Contrast`, exposição `-0.35` (`Low/Mid-Key`).
- **Câmera & Ritmo:** 24 fps (`432 frames`), **3 planos em corte seco (`100%` hard cuts)** com duração de **`5,5 s`, `6,0 s` e `6,5 s`**, movimento lento contínuo (*push-in* `~3,8–4,2 %/s` + sobrevoo aéreo estilo `V1 #05` e `V1 #23`), `roll = 0°`.

---

## 3. Decupagem Segundo a Segundo

### Plano 1 — `0,0 s` a `5,5 s` (`5,5 s` | Frames `1–132`): A Savana e o Mato Alto
- **Trecho:** *"No norte da atual Nigéria, cercada pela savana e engolida pelo mato alto, existe uma cidade fantasma onde quase ninguém pisa hoje em dia."*
- **Câmera:** Lente **`35 mm`** (`FOV 37,8°`), câmera baixa rente ao capim alto (`altura 0,95 m → 1,45 m`), avançando lentamente **`4,8 metros`** em linha reta (`y_bl: -18,5 m → -13,7 m`, velocidade `0,87 m/s` ≈ `4,0 %/s`) em direção à brecha da muralha laterítica em ruínas.
- **Visual:** Capim seco alto em primeiro plano cortando a borda inferior da lente, trilha de terra vermelha laterítica, muralha *Odì* erodida ao centro e silhueta das colinas de granito (*Òkè Ajaka*) na névoa ao fundo.

### Plano 2 — `5,5 s` a `11,5 s` (`6,0 s` | Frames `133–276`): Terra Vermelha e Raízes Gigantes
- **Trecho:** *"Debaixo da terra vermelha e das raízes gigantes, ainda repousam os vestígios das muralhas de barro..."*
- **Transição:** **Corte seco** em `t = 5,50 s`.
- **Câmera:** Lente **`65 mm`** (`FOV 22,6°`), travelling diagonal fechado e lento (`2,8 %/s`, deslocando `2,4 m` lateralmente e `0,9 m` para frente) rente às **raízes gigantes retorcidas** que envolvem e racham a muralha de barro vermelho, com escombros de laterita e capim seco.
- **Referência direta:** `V1 #07/#25` e `V3 #23/#24` — luz rasante lateral de `21°` esculpindo cada fiada horizontal do barro e fissura das raízes.

### Plano 3 — `11,5 s` a `18,0 s` (`6,5 s` | Frames `277–432`): Revelação Aérea de Ọ̀yọ́-Ilé
- **Trecho:** *"...de uma das capitais mais poderosas que a África Ocidental já conheceu: Ọ̀yọ́-Ilé, o coração do antigo Império de Ọ̀yọ́."*
- **Transição:** **Corte seco** em `t = 11,50 s`.
- **Câmera:** Lente **`35 mm`** (`FOV 37,8°`), sobrevoo documental ascendente lento (referência direta a `V1 #05`, `V1 #18` e `V1 #23`): sobe de `z = 7,5 m` para `15,5 m` enquanto avança **`12,0 metros`** (`y_bl: -38,0 m → -26,0 m`), `roll = 0°`, mirando o coração do complexo arruinado.
- **Visual:** Muralhas concêntricas *Odì* rasgadas pelo tempo cercando as fundações de terra vermelha e restos de pórtico do antigo palácio *Ààfin*, cercadas por árvores secas de savana, trilhas vermelhas e a cordilheira de granito *Òkè Ajaka* sob o sol baixo e neblina dourada-ardósia.

---

## 4. Arquivos Vinculados e Stills de Controle Validados em Cycles
- **Animatic Three.js:** [animatic-cena01-oyo.html](../src/animatic-cena01-oyo.html)
- **Câmera Compartilhada (`432 frames @ 24 fps`):** [scenes/cena01_oyo_ile/camera.json](../scenes/cena01_oyo_ile/camera.json)
- **Motor Cycles:** [blender/render_cena01_oyo.py](../blender/render_cena01_oyo.py)
- **Still Controle Plano 1 (`frame 60` — Savana e Mato Alto):** [plano01_savana.png](./cena01_stills/plano01_savana.png)
- **Still Controle Plano 2 (`frame 204` — Raízes Gigantes e Laterita):** [plano02_raizes.png](./cena01_stills/plano02_raizes.png)
- **Still Controle Plano 3 (`frame 372` — Revelação Aérea de Ọ̀yọ́-Ilé):** [plano03_aereo_oyo.png](./cena01_stills/plano03_aereo_oyo.png)

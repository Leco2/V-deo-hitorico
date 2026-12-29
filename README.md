# Estúdio 3D por Código — Three.js Animatic → Blender Cycles → GitHub Actions

Pipeline completo fiel ao fluxo profissional de pré-visualização e acabamento em ray tracing físico:
1. **Animatic leve em Three.js** ([src/animatic-criatura-30s.html](./src/animatic-criatura-30s.html)) para aprovar câmera, distância e tempo em segundos;
2. **Arquivo de câmera compartilhado** ([scenes/cena_criatura_30s/camera.json](./scenes/cena_criatura_30s/camera.json)) exportado pelo Three.js ([scripts/export-camera.mjs](./scripts/export-camera.mjs)) e lido quadro a quadro pelo Blender;
3. **Estilo em números** ([estilo.md](./estilo.md) + regra automática em [AGENTS.md](./AGENTS.md));
4. **Motor de acabamento em Blender + Cycles** ([blender/](./blender/)) com *true displacement*, pele em 3 escalas (dobras grandes, rugas médias, poros pequenos) + imperfeições (cicatrizes, manchas, variação molhado/seco, SSS e Ambient Occlusion), oceano físico + espuma e neblina volumétrica real (`VolumeScatter`);
5. **3 Fichas 3D em luz neutra 5500 K** ([blender/render_ficha.py](./blender/render_ficha.py)): Criatura, Balsa e Mar (Frente, Lateral, Costas e Bem de Perto);
6. **Render distribuído na nuvem (GitHub Actions)** ([.github/workflows/cloud-render.yml](./.github/workflows/cloud-render.yml)) nos 3 estágios: `still-low` → `video-low` → `final` dividido em máquinas (`fail-fast: false`, refaz só a parte que falhar);
7. **Banco de referências em 4 pastas** (`banco_referencias/luz/`, `camera/`, `textura/`, `som/`) + **Skill com portão de escolha obrigatória** ([.agents/skills/banco-de-referencias/SKILL.md](./.agents/skills/banco-de-referencias/SKILL.md)).

---

## Comandos Principais

### 1. Pré-visualizar Animatic no navegador e exportar câmera
```powershell
npm run dev
# Abra http://127.0.0.1:3000/src/animatic-criatura-30s.html

# Exporta camera.json (24 fps) para o Blender Cycles
node scripts/export-camera.mjs --scene src/animatic-criatura-30s.html --out scenes/cena_criatura_30s/camera.json --duration 30 --fps 24
```

### 2. Renderizar foto parada de teste no Blender Cycles local (antes de rodar na nuvem)
```powershell
& "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" --factory-startup -b -P blender/render_scene_cycles.py -- --camera scenes/cena_criatura_30s/camera.json --out-dir output/cycles_still_test --quality still-low --frames 240,684
```

### 3. Gerar as 3 fichas técnicas em luz neutra no Cycles (4 ângulos: Frente, Lateral, Costas, Bem de Perto)
```powershell
& "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" --factory-startup -b -P blender/render_ficha.py -- --asset creature --quality still-low --out fichas/criatura/ficha-criatura-cycles.png
& "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" --factory-startup -b -P blender/render_ficha.py -- --asset raft     --quality still-low --out fichas/balsa/ficha-balsa-cycles.png
& "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" --factory-startup -b -P blender/render_ficha.py -- --asset ocean    --quality still-low --out fichas/mar/ficha-mar-cycles.png
```

### 4. Renderizar na Nuvem (GitHub Actions — `https://github.com/Leco2/V-deo-hitorico.git`)
1. Abra **Actions → Cloud Blender Cycles Render → Run workflow**.
2. Siga sempre a ordem econômica do vídeo:
   - `mode = still-low` (1–2 fotos paradas em baixa para aprovar luz/neblina/textura)
   - `mode = video-low` (vídeo inteiro em baixa dividido em `chunks` máquinas)
   - `mode = final` (render final de cinema dividido em `10` máquinas; se alguma parte falhar, clique em **Re-run failed jobs** para refazer apenas aquela parte).

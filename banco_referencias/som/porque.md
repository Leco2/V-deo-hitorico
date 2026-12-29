# Banco de Referências — SOM (`banco_referencias/som/`)

## Por que estas referências estão aqui
O som é metade do filme e exige a mesma precisão numérica da câmera — nunca adjetivos vagos como *"voz emocionada"* ou *"som épico"*, mas **segundos exatos, pausas medidas e níveis controlados**:

1. **Sincronia por segundos e respiração:** marcar exatamente em qual segundo cada fala/efeito entra, quanto tempo dura e pausas medidas (ex.: *"pausa de 0,5 s antes da palavra final"*; *"silêncio de 1,25 s no corte para o olho aos 18,0 s"*).
2. **Camadas separadas por evento físico (modelo cena 30 s):**
   - `0–4 s`: ambiência oceânica baixa e vento fino (sem música pesada — suspense puro).
   - `4–10 s`: sub-grave profundo (`35–65 Hz`) acompanhando o domo de água subindo + massa deslocada (13 m).
   - `10–18 s`: cascata densa de água caindo em cortina (ruído filtrado em queda) sincronizada ao avanço de 12 m.
   - `18–30 s`: queda abrupta para quase silêncio no corte seco (`18,0 s`), som úmido pesado da pálpebra abrindo (`18,8–21,5 s`), batimento sub-grave tenso no travamento na balsa (`26,7–30,0 s`).
3. **Padrão técnico de mixagem:** `-26 LUFS` integrado (documental/cinematográfico) ou `-16 LUFS` (YouTube), *true peak* `≤ -2 dBFS`, sem cliques e sem cortes bruscos para silêncio digital absoluto (`room tone` contínuo).
4. **Mux sem re-renderizar vídeo:** usar `scripts/merge-chunks.mjs --audio <arquivo.wav>` ou FFmpeg `-c:v copy -c:a aac -b:a 192k`.

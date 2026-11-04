# Portões automáticos da edição (lugar previsto, a preencher)

Hoje os portões são conferidos no olho, na folha (`doutrina-edicao.md`, fim). Quando os achados do item 1 (motionmaxxing: portões medidos) chegarem, cada portão abaixo ganha uma checagem por script que falha o render se não passar.

| Portão | Como medir (proposta) | Script |
|---|---|---|
| Nada de buraco mudo | `silencedetect` (-35 dB, 0,6 s) dentro de cada corte da edição, com a sugestão de onde partir | **feito:** `MD/motor/hf/qa/buracos.py <id>` (sai com código 1 se achar) |
| Ação na palavra (±3 frames) | comparar os tempos nomeados do `video.json` com `v.W` da pauta | a criar |
| Trilha abaixo da voz | `ffmpeg ebur128` na voz e na trilha, diferença ≥17 dB | a criar |
| Câmera até o fim | último frame não é preto / composição e áudio têm a mesma duração | a criar |
| Legenda na área segura | caixas da legenda dentro de 90..990px no `hyperframes check` | a criar |

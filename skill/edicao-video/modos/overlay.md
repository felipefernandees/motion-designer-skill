# Modo overlay (vídeo já editado por outra pessoa, só falta o motion)

1. `python3 motor/transcrever.py "<video>"` (tempo por palavra).
2. Pauta (etapa 05): pontos de motion por palavra. OK do criador.
3. `python3 motor/novo.py modelo-overlay <topico>/<slug>`; `Video(formato="overlay", duracao=<exata>, palavras=<json>, preset=...)`, `v.trocas(...)`.
4. Motion (etapa 06) e revisão (etapa 08).
5. `python3 motor/render.py <slug> <saida>` sai `.mov` ProRes 4444 com alfa. Sem legenda, sem som, sem trilha: o editor do criador mixa.

No vídeo muito longo, o mesmo vale pra gerar só as faixas de motion e compor por cima do exportado (`doutrina/horizontal.md`, "Vídeo muito longo").

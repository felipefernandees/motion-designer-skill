# Etapa 08 · Revisão (PORTÃO do criador)

**Entra:** vídeo montado. **Sai:** prévia aprovada.
**Ler antes:** o fim de `doutrina/edicao.md` (portões da edição) e `doutrina/portoes-edicao.md`.

1. **Portões medidos:** `montar.py --checar`, `qa/buracos.py <id>`, `qa/cor_camera.py` (a câmera não mudou de cor onde o motion toca), `qa/grade.py` no vídeo longo (grade do vídeo inteiro).
2. **Olhar:** folha nos cortes, trocas de modo e CTA. Câmera até o último quadro, legenda na área segura, nada colado na borda.
3. **Dado sensível:** varrer a tela gravada (senha, chave, IP, e-mail, número) e avisar com o tempo.
4. **Prévia pro criador:** render de rascunho (`motor/render.py <slug> <saida> --rascunho`) ou `motor/previa.py <slug>`. Mandar o arquivo e a lista do que conferir.
5. Ajustes pedidos voltam pra etapa certa (o estado marca as seguintes como velhas). Com o OK: `python3 motor/estado.py <id> aprovar revisao`.

**Portão:** OK do criador na prévia.

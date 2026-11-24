# Etapa 08 · Revisão (PORTÃO do criador)

**Entra:** vídeo montado. **Sai:** prévia aprovada.
**Ler antes:** o fim de `doutrina/edicao.md` (portões da edição) e `doutrina/portoes-edicao.md`.

1. **Portões medidos:** `montar.py --checar`, `qa/buracos.py <id>`, `qa/cor_camera.py` (a câmera não mudou de cor onde o motion toca), `qa/grade.py` no vídeo longo (grade do vídeo inteiro).
2. **Olhar:** folha nos cortes, trocas de modo e CTA. Câmera até o último quadro, legenda na área segura, nada colado na borda.
3. **Dado sensível:** varrer a tela gravada (senha, chave, IP, e-mail, número) e avisar com o tempo.
4. **Prévia pro criador:** render de rascunho. Reels (em pé): `motor/render.py <slug> <saida> --rascunho` (navegador; a raea ainda NÃO faz reels, ver `maquina/LEIA.md`). 16:9 no PC com NVIDIA: `motor/render_raea.py <slug> <saida> --rascunho`. Ou `motor/previa.py <slug>`. Os dois renders entram na fila `render` (`motor/fila.py`): com vários terminais, um render por vez. Mandar o arquivo e a lista do que conferir.
5. Ajustes pedidos voltam pra etapa certa (o estado marca as seguintes como velhas). Com o OK: `python3 motor/estado.py <id> aprovar revisao`.

**Portão:** OK do criador na prévia.

# Etapa 09 · Export e aprendizado

**Entra:** revisão aprovada. **Sai:** arquivo final na pasta do vídeo + o aprendizado gravado.

1. **Render final:** `python3 motor/render.py <slug> "<pasta final>/<nome>"` (resolução e quadros por segundo do preset; `--4k`, `--fps`, `--workers` sobrescrevem). O script recusa se houver portão aberto.
2. **Conferir o arquivo:** duração, resolução, áudio presente, um quadro do começo, do meio e do fim.
3. **Mais de um vídeo = esteira:** solta o render do A em segundo plano e já escreve o B. Dois renders ao mesmo tempo só quando `motor/maquina.py` disser que a máquina aguenta.
4. **Acervo:** ficha e catálogo no lugar que o `perfil.md` definir.
5. **Gravar no preset (obrigatório):** tudo que foi corrigido ou aprovado nesta edição e deveria sair assim de primeira na próxima. Número vai no `preset.json`, peça em `componentes.py`, regra em `estilo.md`, o resto em `memoria.md` com data. O que vale pra qualquer estilo sobe pra `doutrina/`.
6. `python3 motor/estado.py <id> ok export --prova "<arquivo final>"`.

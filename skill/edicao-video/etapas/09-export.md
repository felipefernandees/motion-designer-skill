# Etapa 09 · Export e aprendizado

**Entra:** revisão aprovada. **Sai:** arquivo final na pasta do vídeo + o aprendizado gravado.

1. **Render final:** `python3 motor/render.py <slug> "<pasta final>/<nome>"` (resolução e quadros por segundo do preset; `--4k`, `--fps`, `--workers` sobrescrevem). O script recusa se houver portão aberto. Vídeo longo (16:9) no PC com NVIDIA: `motor/render_raea.py <slug> "<pasta final>/<nome>" --4k` (antes, medir 2, 4 e 6 processos num trecho), mesmo portão, sem navegador (detalhes em `maquina/LEIA.md`). **Reels: sempre `render.py`** (reels na raea foi abandonado em 2026-11-24: o motion do reels é GSAP no `anima.js`; o `render_raea.py` recusa vídeo em pé). No PC o `render.py` faz 8 s de reels em 11 s.
2. **Conferir o arquivo:** duração, resolução, áudio presente, um quadro do começo, do meio e do fim.
3. **Mais de um vídeo = esteira:** solta o render do A em segundo plano e já escreve o B. Lote inteiro: `modos/lote.md`. A fila (`motor/fila.py`) segura um render por vez na máquina mesmo com vários terminais, então pode mandar render de qualquer terminal sem medo.
4. **Acervo:** ficha e catálogo no lugar que o `perfil.md` definir.
5. **Gravar no preset (obrigatório):** tudo que foi corrigido ou aprovado nesta edição e deveria sair assim de primeira na próxima. Número vai no `preset.json`, peça em `componentes.py`, regra em `estilo.md`, o resto em `memoria.md` com data. O que vale pra qualquer estilo sobe pra `doutrina/`.
6. `python3 motor/estado.py <id> ok export --prova "<arquivo final>"`.

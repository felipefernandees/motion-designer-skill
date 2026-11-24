# Modo lote · vários vídeos de uma vez

Escrito em 2026-11-24 pra edição de 7 reels gravados na mesma noite. Vale pra qualquer lote de 2 ou mais vídeos.
Máquina de referência: PC Ryzen 7 7800X3D + RTX 5070 + 32 GB (`python3 motor/maquina.py` mostra o perfil da máquina atual).

## A ideia
O que é trabalho de cabeça (escolher take, escrever pauta, escrever motion) roda em PARALELO, um terminal por vídeo.
O que é peso de máquina (proxy, cor, transcrição, render) passa pela FILA (`motor/fila.py`), que segura sozinha quantos rodam
juntos, não importa quantos terminais estejam abertos. Ninguém precisa combinar nada: é só rodar o script e ele espera a vez.
Os dois portões do criador (pauta e prévia) acontecem EM BLOCO: ele aprova as 7 pautas de uma vez e assiste às 7 prévias de uma vez.

| Fila | Quantos juntos | Quem entra |
|---|---|---|
| `render` | 1 | `render.py` e `render_raea.py` (já usam a máquina inteira) |
| `gpu` | 2 | `preparar.py` (proxy) e `cor.py aplicar` |
| `whisper` | 2 | `takes.py` |
`python3 motor/fila.py` mostra quem está ocupando cada uma. `FILA_GPU=1` (etc.) muda o limite numa máquina fraca.

## Ordem
**0 · Maestro, antes de recrutar (5 min):**
1. Brutos inteiros: nenhum `~syncthing~*.tmp` na `1 Entrada` e nenhum arquivo com 0 byte. Arquivo pela metade quebra o `preparar.py`.
2. Lista do lote: um id por vídeo (ex.: `120` a `126`), o bruto de cada um e o roteiro do Notion que ele grava.
3. **Trilhas já distribuídas:** uma por vídeo, sem repetir dentro do lote nem da semana (`grep -h 'trilha=' studio-hf/acervo/pessoal/*/montar.py`
   e `public/trilhas/CATALOGO.md`). Distribuir antes evita dois terminais pegando a mesma.
4. Mover cada bruto pra `2 Editando/<pasta do vídeo>/Bruto/` e abrir o estado: `estado.py <id> abrir --preset reels-tambara --bruto ... --pasta ...`.

**1 · Recrutas, um por vídeo (até 4 terminais ao mesmo tempo; o 5º vídeo entra quando um acabar):**
`maestri recruit` com a tarefa: "edite o vídeo <id> pela skill edicao-video, etapas 02 a 05, trilha <slug>; pare na pauta".
Cada recruta faz: `takes.py` → `cortes.json` → `preparar.py` → `qa/buracos.py` → `voz.py` → `cor.py aplicar <id> --cenario-conhecido` → pauta.
A cor só pode levar `--cenario-conhecido` quando o `igualar` disser `luz igual` ou `sala <nome>` (sala conhecida). Sala NOVA: sem a flag, e a folha vai pro criador.

**2 · Portão da pauta, em bloco:** o maestro junta as pautas e o criador aprova todas numa conversa só. Pauta reprovada volta só pro terminal dela.

**3 · Recrutas de novo:** motion (etapa 06) e som (07) → `render.py <slug> <saida> --rascunho` (entra na fila `render`).

**4 · Portão da prévia, em bloco:** as prévias vão juntas pra `Vídeos/Prévias` (o Syncthing leva pro Mac). Ajuste pedido volta pro terminal do vídeo.

**5 · Export:** `render.py` final de cada um (a fila põe em ordem). Etapa 09 de cada vídeo grava o aprendizado no preset.

## Não fazer
- Dois renders ao mesmo tempo fora da fila (ex.: um `ffmpeg` pesado na mão): a fila só segura quem passa por ela.
- Abrir mais de 4 recrutas: o gargalo vira a fila e o criador, não a escrita.
- Raea em reels: abandonado (decisão do Felipe, 2026-11-24). Reels vão sempre pelo `render.py`.
- Aprovar cor de sala NOVA sem mostrar a folha ao criador.

## Tempos medidos (2026-11-24, bruto 0139, PC acima)
`takes.py` 5 s · `preparar.py` 16 s · `voz.py` 14 s · `cor.py aplicar` 41 s (133 s de bruto, 4,9x o tempo real, com o igualar) ·
`render.py --rascunho` 11 s para 8 s de reels. O tempo do lote é a escrita do motion e os dois portões do criador, não a máquina.

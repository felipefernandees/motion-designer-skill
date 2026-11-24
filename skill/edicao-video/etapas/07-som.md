# Etapa 07 · Som e trilha

**Entra:** composição com motion. **Sai:** trilha e sons no lugar.
**Ler antes:** `doutrina/som.md`. A regra de trilha (sempre, opcional, nunca; volume) vem do preset.

0. **Trilha é inegociável** quando o preset diz `som.trilha: "sempre"` (o `reels-tambara` diz): o `Video(...)` sem `trilha=` FALHA antes de montar (`kit/video.py`, desde 2026-11-24). Ela é um detalhe: volume do preset (0,14, cerca de 19 dB abaixo da voz), nunca disputa com a fala.
1. **Trilha:** do acervo pessoal (`studio-hf/public/trilhas/CATALOGO.md`); entrar nova com `python3 motor/trilha.py <arquivo> <slug> "<clima>"`. Clima é sugestão, não trava; ver as trilhas dos últimos vídeos e NÃO repetir dentro do lote ou da semana. No `Video(...)`: `trilha="<slug>"`, `trilha_inicio=`.
2. **Com trilha de pulso marcado:** `R = v.batidas()` e as trocas de bloco caem no tempo forte (`doutrina/modulos/batida.md`).
3. **Sons:** os que o preset definir (transição, entrada de gráfico) + som de interface que nasce na peça (clique, check). Volume baixo (até 0,3). Laser, whoosh genérico, impacto e riser só se o preset pedir.
4. **Overlay** sai sem trilha e sem som: `estado.py <id> pular som --motivo overlay`.

**Portão:** trilha 17 dB ou mais abaixo da voz; nenhum som fora do banco do preset. `python3 motor/estado.py <id> ok som`.

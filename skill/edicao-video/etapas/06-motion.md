# Etapa 06 · Motion

**Entra:** pauta aprovada. **Sai:** a composição montada (`montar.py` + `estilo.css` + `anima.js`), conferida.
**Ler antes:** `MAPA.md` (peças e pegadinhas), `doutrina/movimento.md` (obrigatório), `doutrina/anti-ia.md`, `doutrina/estetica-premium.md`, `doutrina/portoes.md`, e de novo o `estilo.md` do preset. Dúvida de HyperFrames: skills `hyperframes-core` e `hyperframes-cli`.

1. **Esqueleto:** `python3 motor/novo.py <modelo> <topico>/<slug>` (`modelo-editado`, `modelo-editado-horizontal`, `modelo-overlay`, `modelo-horizontal`, `modelo-mascote`). No `montar.py`: `Video(__file__, preset="<nome>", edicao="<id>", ...)`, os tempos nomeados (`v.tempos`) e cada `v.cena` / `v.tela_cheia` com `de` e `ate` da pauta.
2. **Construir:** primeiro as peças do preset (`v.C.<peca>`), depois as do kit (`P.<peca>`), depois o acervo; só então criar. Peça nova que serve em outro vídeo do mesmo estilo nasce em `presets/<nome>/componentes.py`; a que serve em qualquer estilo, no kit (`studio-hf/kit/`).
3. **Um arquivo por gráfico quando o vídeo é longo:** cada tela cheia pode ser uma composição própria renderizada em paralelo (`motor/maquina.py` diz quantas ao mesmo tempo) e composta depois; um render único e longo é o último recurso.
4. **Conferir:** `python3 motor/montar.py <slug> --checar` (0 erros) + folha nos segundos da pauta (`motor/folha.py`) + loop de crítica do `doutrina/portoes.md` (nota por critério, 3 piores problemas, corrigir, repetir até 8+, registro em `review_log.md`), comparando com `presets/<nome>/exemplos/`.
5. **Quadro parado:** render de rascunho + `python3 motor/qa/quadro_parado.py`. Cada trecho apontado ganha motivo ou ação, nunca flutuação de enfeite.
6. `python3 motor/estado.py <id> ok motion --prova <folha>`.

**Portão:** 0 erros no check, crítica 8+ em todos os critérios, ação na palavra (±3 quadros).

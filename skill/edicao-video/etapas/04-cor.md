# Etapa 04 · Cor

**Entra:** o bruto original (10 bits) + o proxy da etapa 02/03. **Sai:** o proxy com a cor tratada UMA vez, antes de qualquer motion; o proxy sem cor guardado em `brutos/<id>.sem-cor.mp4`; a folha de prova `bruto | tratado`.
A receita vem do preset: `preset.json` bloco `cor` (`look`, `intensidade`, `vinheta`) + `cor.json` (curvas, máscara da luz colorida) + `look.cube` (gerado do `cor.json`). Preset com `cor.look: null` não trata cor (a etapa fica pulada).

1. **Look em dia:** mexeu no `cor.json` ou na intensidade? `python3 motor/cor.py look <preset>`. (O `aplicar` refaz sozinho se o `look.cube` estiver mais velho que o `cor.json` ou o `preset.json`.)
2. **Cena ou luz nova** (primeira vez desse cenário, luz trocada, câmera nova): antes de tratar o vídeo inteiro, tire um quadro e mostre ao criador: `python3 motor/cor.py quadro "<bruto>" <segundo> <saida.png> --preset <preset>`.
3. **Aplicar:** `python3 motor/cor.py aplicar <id>`. O bruto vem do estado (ou `--bruto`). A entrada é detectada pelo preto do quadro (D-Log M tem preto em ~25/255, perfil Normal em 1 a 4); force com `--entrada dlog|normal` se errar. Refaz o vídeo do proxy a partir do bruto de 10 bits (mesmos quadros, mesmos keyframes, áudio do proxy atual copiado sem mexer), roda o portão e grava a folha na pasta do vídeo (ou `--prova <pasta>`).
4. **Só conferir de novo:** `python3 motor/cor.py conferir <id>`.
5. **Reprovou?** Ajuste o `cor.json` (curva alta pra estouro, pé da curva pra preto esmagado), `cor.py look <preset>` e `aplicar` de novo: ele parte sempre do bruto, nunca trata em cima do já tratado.

Bruto em perfil Normal não leva a curva de log: leva só a parte criativa do look, na intensidade de `cor.json` → `normal.intensidade` (0 = não trata). Bruto HDR (iPhone em HLG) é recusado.

**Portão:** `aplicar`/`conferir` saem com código 0 (12 quadros: brilho médio 30 a 65, saturação 0,15 a 0,60, preto até 12/255, estourado até 1 % e esmagado até 5 % no pior quadro; números e de onde vieram no topo do `cor.py`). Por padrão a etapa fica esperando o **OK do criador na folha de prova** (`python3 motor/estado.py <id> aprovar cor`) e o render final recusa sem ele. Cenário e luz já aprovados antes neste preset (anotado no `memoria.md` dele): rode com `--cenario-conhecido` e o portão automático basta. Aprovou um cenário novo? Anote no `memoria.md` do preset.

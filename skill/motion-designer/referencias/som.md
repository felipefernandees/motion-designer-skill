# Efeitos sonoros

- **Regra:** só som de INTERFACE (clique, pop, "colocar algo", digitação, notificação), baixinho (volume ≤ 0,3), colado no frame exato da ação. Laser, whoosh de arrasto, impacto, riser e brilho brigam com a trilha de fundo: não usar em reels.
- Banco aprovado `ui-*` em `studio-hf/public/sfx/ui/` (sons gravados; baixados pelo `instalar.sh`): `ui-pop`, `ui-clique`, `ui-notificacao`, `ui-mensagem`, `ui-digitando`, `ui-clique-suave`, `ui-pop-grave`, `ui-tecla`.
- Uso: `v.som("ui-pop", segundo, volume)` no `montar.py`. `P.cursor` (clique) e `P.check` já declaram o próprio som. No modo editado inteiro o som vem ligado; no overlay, desligado (o criador mixa no editor dele); no 16:9 liga com `Video(..., som=True)`. O kit corta o volume em 0,3.
- Nomes antigos (banco sintetizado, reprovado por soar artificial) são redirecionados sozinhos: clique→ui-clique, tecla→ui-tecla, ding→ui-notificacao; whoosh/swoosh/impacto/riser ficam mudos.
## Trilha sonora (fundo)
Mudou para a edicao-video: `../edicao-video/referencias/doutrina-edicao.md` (seção Som e trilha). O script `motor/hf/trilha.py` continua aqui (motor compartilhado).

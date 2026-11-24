# Mudanças na skill (o mais novo em cima)

Cada entrada diz quem mexeu, o que mudou, como foi testado e o que ficou pendente. Quem for mexer no motor lê isto antes.
Tudo abaixo foi commitado em 2026-11-24 no branch `felipe/skill-unica-v4` (worktree `motion-designer-skill-v4`, PC), sem push.

## 2026-11-24 · terminal do YouTube (Short Drama) · resposta à pendência 1 do lote

**A raea não faz reels por um motivo maior que a linha 136 do `exportar.py`.** O motion de cada reels mora no `anima.js` do
próprio vídeo, escrito em GSAP (de 38 a 255 linhas nos reels do acervo). A raea desenha TSX quadro a quadro e não roda GSAP.
O YouTube funciona porque o `motor.tsx` refaz, em TSX, as peças do preset `youtube-premium` (legenda dupla, gráfico, capítulos,
glitch, câmera cheia/canto/dividida) a partir dos `data-*` que o kit escreve. Consertar a câmera e o `#panel` deixaria o reels
com o enquadramento certo e SEM o motion. Fazer reels na raea pede uma de duas coisas: escrever o TSX de cada reels à mão (como
`raea/exemplos/publi-mcp-v4.tsx`) ou trocar o `anima.js` dos reels por peças com `data-*` que o motor saiba desenhar. As duas são
projeto, não conserto, e dependem do Felipe.

### O que mudou
| Arquivo | Mudança |
|---|---|
| `motor/render_raea.py` | Recusa vídeo em pé antes de montar, com a mensagem mandando pro `render.py`. Ninguém sai com reels quebrado sem perceber. |

### Testado
- `render_raea.py pessoal/fila1611-tripo ... --rascunho`: recusou com a mensagem, sem montar nem renderizar.
- `render_raea.py pessoal/yt-short-drama-v3 ... --quadros 4406`: o YouTube continua renderizando.

### O que isso muda no lote
Nada. As etapas 08 e 09 já mandam reels pro `render.py`, e assim fica. **Não trocar as etapas nem o `modos/lote.md`.**

### Decisões do Felipe (2026-11-24, depois do diagnóstico)
- **Reels na raea: abandonado.** Reels seguem pelo `render.py`. Pendência 1 encerrada.
- **YouTube sem trilha** (pendência 2 encerrada): registrado no `presets/pessoais/youtube-premium/estilo.md`. O `preset.json` segue com `"opcional"`.
- **Cada vídeo ilustra do seu jeito, YouTube e Instagram:** referência e preset dão o gosto, não as cenas; não repetir a cena marcante de outro
  vídeo (ex.: a linha do tempo de editor com zoom). Virou o passo 0 da `etapas/05-pauta.md` e regra no `estilo.md` do youtube-premium.
- **4K na raea com 4 processos** por padrão (`render_raea.py`) e medição de 2, 4 e 6 antes de cada render 4K inteiro (`maquina/LEIA.md`).
- Do Short Drama, só os cantos arredondados da câmera viram padrão (já estão no `motor.tsx`). Mockup de celular reprovado.
- Commit: feito em 2026-11-24, sem push (pendência 4 encerrada).

## 2026-11-24 · terminal da publi MCP (reels) · preparação do lote de 7 reels

Pedido do Felipe: deixar na skill tudo o que a publi MCP ensinou (cor, voz, trilha, raea, ordem do lote), pra editar 7 reels
gravados em D-Log na noite de 23/11 sem medo. O terminal que fez o Short Drama do YouTube vai revisar e completar depois.

### O que mudou
| Arquivo | Mudança |
|---|---|
| `motor/cor.py` | **Igualar a luz da sala** (`igualar`, `assinatura`, `salas`, `_cube_sala`): mede pele, fundo escuro e fundo claro do vídeo já tratado, compara com o alvo do `cor.json`; fora da tolerância usa uma sala conhecida (`presets/<p>/salas/*.cube` + `.json`) ou calibra e grava uma nova (pede OK do criador). A LUT de sala entra DEPOIS da vinheta (`cadeia(..., sala=)`). **Entrada forçada pelo preset** (`cor.entrada`). **`ajuste_final`** (curva 1D do `cor.json`, assada no `look.cube` por `look()`). O encode do `aplicar` entra na fila `gpu`. Preset sem `igualar` (o `youtube-premium` hoje) não muda nada. |
| `motor/fila.py` (novo) | Fila entre terminais por trava do sistema: `render` 1, `gpu` 2, `whisper` 2. `python3 motor/fila.py` mostra quem ocupa. |
| `motor/preparar.py`, `takes.py`, `render.py`, `render_raea.py` | Entram na fila (`gpu`, `whisper`, `render`, `render`). Mudança de 2 a 4 linhas em cada, sem mexer na lógica. |
| `motor/voz.py` | Limpeza nova `sala` = `leve` + expansor (`agate`, até 9 dB a menos no que fica 14 dB abaixo da fala). Sem atraso: o portão de sincronia passa. |
| `studio-hf/kit/video.py` | Preset com `som.trilha: "sempre"` + `Video(...)` sem `trilha=` = falha antes de montar. |
| `presets/pessoais/reels-tambara/` | `preset.json`: `voz.limpeza: sala`, `cor.entrada: dlog`. `cor.json`: `ajuste_final` e `igualar` (alvo medido no 0138 com a sala noite). Novos: `ajuste-final.cube`, `salas/noite-2026-11-23.cube` + `.json`. `estilo.md` reescrito (exceção da câmera em janela, trilha, cor, voz). `memoria.md` com as aprovações. |
| `etapas/04, 07, 08, 09`, `SKILL.md`, `presets/LEIA.md`, `maquina/LEIA.md` | Documentação do que está acima. |
| `modos/lote.md` (novo) | Ordem do lote: o que roda em paralelo (um terminal por vídeo, até 4), o que passa pela fila e os dois portões do criador em bloco. |
| `motor/raea/exemplos/publi-mcp-v4.tsx` (novo) | TSX à mão que a raea renderizou na publi MCP v4 (reels em pé). Só referência. |

### Testado (2026-11-24, PC, bruto real 0139)
- Fila: 3 processos disputando `render` entraram com 0, 6 e 12 s de espera (um por vez).
- Fluxo inteiro `estado abrir` → `takes` (5 s) → `preparar` (16 s) → `voz` com `sala` (14 s, aprovado no portão) → `cor aplicar` (41 s):
  detecção disse "normal" e o preset forçou `dlog`; igualar escolheu a sala noite (distância 17,0 → 3,7, tolerância 4); portão de cor aprovado.
- Kit: sem trilha falhou com a mensagem certa; com trilha, `montar --checar` passou.
- `render.py --rascunho` do reels de teste: certo, 11 s para 7,85 s. `render_raea.py --rascunho` do mesmo reels: **ERRADO** (abaixo).
- Os arquivos de teste (`teste-lote`, `acervo/teste/lote`) foram apagados.

### Pendente (pro terminal do YouTube)
1. **Raea não faz reels pelo kit.** Câmera sai no tamanho do 16:9 e o painel de motion some (`raea/exportar.py` fixa 1920x1080 na linha 136 e não exporta `#panel` nem `--cam-y`/`--topo`). Até consertar, as etapas 08 e 09 mandam reels pro `render.py`. Consertado, trocar as duas etapas e o `modos/lote.md`.
2. **`youtube-premium`:** está com `som.trilha: "opcional"` e `voz.limpeza: "leve"`. O Felipe disse que trilha é inegociável; decidir com ele se vale pro YouTube também. Se gravar o YouTube na mesma sala, dá pra copiar o `igualar` (medir o alvo com `cor.assinatura` num vídeo aprovado).
3. O `look.cube` se refaz sozinho quando `cor.json` ou `preset.json` muda. Com vários terminais rodando `cor.py` ao mesmo tempo, rodar `cor.py look <preset>` UMA vez antes do lote, pra ninguém reescrever o arquivo no meio.
4. Commit: nada commitado. O `render_raea.py` e a pasta `motor/raea/` ainda são arquivos novos do seu trabalho.

# Módulo explica (explainer de interface escuro)

Código: `studio-hf/kit/modulos/explica/` (`__init__.py` peças e verbos, `explica.css`, `explica.js`). Espelho na raea:
função `axEstado` em `motor/raea/motor.tsx`. Nasceu do preset `canal-dark-ai-labs` (2026-11-26), mas é genérico: as cores
vêm do branding (`--bg`, `--sup`, `--agr`, `--fg`, `--mut`, `--dest`, `--dest-esc`) e das variáveis `--ex-*`, que o
preset troca no `#root`.

## Quando usar
Explainer sem câmera em que a ideia é contada por interface: cards com texto falso, agente pixel andando num caminho,
número grande, gráfico simples, print com grifo, tela gravada com zoom, terminal recriado. Para o estilo Apple (vidro,
mola, celular), use as peças `P.*` do kit.

## Como liga
`explica.liga(v)` injeta o CSS e o JS uma vez (o `ao_abrir` do preset já chama). Num vídeo sem o preset:
`from kit.modulos import explica as X; X.liga(v)`.

## Verbos (`data-ax`)
Cada peça aceita `verbos=[...]` (ou o próprio `em=`). Um verbo é uma lista `[nome, t, ...]` em segundos do vídeo inteiro.
O `explica.js` traduz pra GSAP e o `motor.tsx` refaz a MESMA conta quadro a quadro. Mudou um, muda o outro.

| Verbo | Faz |
|---|---|
| `surge(t, dur=.2, dy=10)` | entra subindo 10 px com fade (power2.out) |
| `some(t, dur=.15)` | sai com fade |
| `liga_em(t)` · `janela(t0, t1)` | aparece seco em t · visível só entre t0 e t1 |
| `move(t, dur, de, para, ease)` | translada (px) |
| `escala(t, dur, de, para, ease, eixo="" / "x" / "y")` | escala inteira, só largura (grifo) ou só altura (barra) |
| `traca(t, dur, de, para, ease)` | desenha traço (`strokeDashoffset`) |
| `rota(t, dur, pontos, ease)` | anda por pontos já reamostrados por comprimento (`amostra()`) |
| `gira(t, dur, de, para)` · `marca(t)` · `desfoca(...)` | rotação · estalo de escala · desfoque |
| verbo `cam` (interno da `gravacao`) | zoom de câmera: translada + escala com origem 0 0 |

Curvas aceitas: `none`, `power1..power4` com `.in/.out/.inOut` e as molas do kit (`padrao`, `entrada`, `chegada`, `estalo`,
`lento`).

## Peças
Lista completa com a regra de uso no `presets/pessoais/canal-dark-ai-labs/estilo.md`. Resumo: `card`, `linha`,
`texto_falso`, `chip`, `selo`, `barras`, `grade_pessoas`, `alvo`, `bandeira`, `cronometro`, `caminho` (+ `trajeto`,
`amostra`, `fracao`), `agente`, `icone`, `rotulo`, `logo_solto`, `numero`, `donut`, `navegador`, `gravacao`,
`terminal_claude`, `tela_final`, `mundo`. Acrescentadas pelos editores do vídeo 1 do canal dark (2026-11-26): ver o bloco "Peças do explainer escuro" no `MAPA.md` (`moldura`, `contador`, `arvore`, `interruptor`, `pixel`, `desenho`, `seta_cursor`, `risco`, `cursor`, `gravacao(exato=True)`).

## Armadilhas (todas resolvidas no módulo; não desfazer)
- O usvg da raea não entende `pathLength`: `_conserta` troca as frações por px em todo `<path pathLength="1">` de M/L.
  Arco (donut) já escreve em px.
- Tracejado, `fill` e `stroke` com `var()` precisam ir no `style` inline (a raea não lê do CSS de classe).
- Traço de comprimento zero some no usvg: pontilhado é "0.5 26.5", não "0 27".
- `gravacao(v, ...)` não vai dentro de `v.cena`: ela se põe como camada solta (`v.solto`), porque o HyperFrames proíbe
  `<video>` dentro de elemento com `data-start`. O exportador da raea promove a camada a clipe pelo tempo do vídeo.
- Nada de `transform` no CSS de elemento com `data-ax` (o movimento é dele). Dentro de `.stage`, só o filho direto aceita
  `position:absolute` do kit; as peças já trazem `left/top` em px.
- Glifo que a fonte não tem vira quadrado na raea: desenhar em CSS (ex.: a estrela do "pensando").

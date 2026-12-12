# Mapa do kit e princípios

> Uma skill só desde 2026-11-22 (edição + motion). Scripts em `motor/`, QA em `motor/qa/`, estado de cada vídeo em `motor/estado.py`, gosto em `presets/`. Este arquivo é o mapa do KIT (peças, movimento, pegadinhas).

## Onde mora cada coisa (motor HyperFrames)
| O quê | Onde |
|---|---|
| Motor (kit, modelos, acervo, node_modules) | `studio-hf/` na raiz do repositório (ou o caminho em `MOTION_STUDIO_HF`) |
| Linguagem de movimento (mola física, curvas, verbos, peças animadas) | `studio-hf/kit/kit.js` |
| Visual base (camadas do reels, vidro, janela, cursor, celular, legenda) | `studio-hf/kit/kit.css` |
| Peças prontas (HTML) | `studio-hf/kit/pecas.py` (importadas como `P`) |
| Módulos (estilos, tres, luz, fisica, blender, batida, receitas, pixel, personagem, explica) | `studio-hf/kit/modulos/<nome>/` (código + `NOTICE` da licença de terceiros); doc de cada um em `doutrina/modulos/<nome>.md`; quem escolhe é o `doutrina/modulos/seletor.md` |
| Montador (formatos, câmera, legenda, som, trilha, assets) | `studio-hf/kit/video.py` (classe `Video`) |
| Brandings + qual é o padrão | `studio-hf/kit/brandings/apple.json` (neutro, no Git); os do criador em `kit/brandings/pessoais/<nome>.json` (fora do Git, carregados sozinhos); o padrão fica no `perfil.md` |
| Vídeos feitos (código) | `studio-hf/acervo/<topico>/<slug>/` (`montar.py` + `estilo.css` + `anima.js` + `midia/`); pessoais em `acervo/pessoal/` (fora do Git) |
| Modelos pra copiar | `studio-hf/acervo/_modelos/` (`modelo-editado` reels, `modelo-editado-horizontal` vídeo longo 16:9 com câmera, `modelo-overlay`, `modelo-horizontal` motion 16:9 sem câmera, `modelo-mascote`) |
| Formato mascote (100% animado, mascote pixel com boca na voz, contador, manchete, grade) | `studio-hf/kit/mascote.py` + `mascote.css` + `mascote.js` (camada fixa e ajudantes de card, entra pelo `v.extra`); receita em `modos/mascote.md`; sprites com `motor/mascote_sprites.py`, áudio solto com `motor/bruto_de_audio.py` |
| Vídeos feitos (arquivo + ficha) | pasta de acervo definida no `perfil.md` (+ catálogo) |
| Logos de apps e IAs (950) | `studio-hf/public/logos/*.svg` |
| Sons aprovados | `studio-hf/public/sfx/ui/` (Mixkit, licença em `LICENCA.txt`) |
| Trilhas de fundo (pessoal, fora do Git) | `studio-hf/public/trilhas/<slug>.mp3` + `CATALOGO.md`; entrar com `motor/trilha.py` |
| Brutos (proxy) e edições | `studio-hf/public/brutos/<id>.mp4`, `studio-hf/public/edicoes/<id>.json` |
| Scripts | `motor/` desta skill: `takes.py`, `preparar.py`, `transcrever.py`, `novo.py`, `montar.py`, `folha.py`, `previa.py`, `render.py`, `render_raea.py` (render na placa pela raea, com `raea/exportar.py` e `raea/motor.tsx`), `trilha.py`, `demo.py` (`--horizontal` pra demo deitada), `bruto_de_audio.py`, `mascote_sprites.py`, `voz.py` (etapa 03), `cor.py` (etapa 04), `estado.py` (estado e portões de cada vídeo), `maquina.py` (o que este computador aguenta); QA em `motor/qa/` (`grade.py`, `cor_camera.py`, `quadro_parado.py`, `buracos.py`, `testar_maquina.py`) |
| Perfil do criador (pessoal) | `perfil.md` (questionário em `modos/perfil.md`) |
| Memória do criador (pessoal) | `MEMORY.md` (modelo em `MEMORY.exemplo.md`) |
| Retomada | `HANDOFF.md` (pessoal) |
| Colaboração com o time | `COLABORACAO.md` na raiz do repositório |
| O que depende de macOS e o que falta pro Windows | `PORTABILIDADE.md` na raiz |
| Motor legado (Remotion) | `studio/` + `motor/*.sh` + `motor/preparar.py` (ver o fim do `SKILL.md`) |

O kit procura brutos, edições, trilhas, logos e sons primeiro em `studio-hf/public/` e depois em `studio/public/` (legado): o que já existe lá serve sem copiar.

## Como um vídeo é feito
Um vídeo é uma pasta. `python3 montar.py` (ou `motor/montar.py <slug>`) gera o `index.html` (a composição HyperFrames), copia pra `assets/` só o que o vídeo usa e grava `video.json`. Nunca edite o `index.html` na mão: ele é refeito a cada montagem.

```python
from kit import Video, P
v = Video(__file__, formato="editado", edicao="<id>", branding="apple", destaque="#D97757",
          modos=["div", "peito", "cheio"], manter=["CTA"], trilha="<slug>")
S, W = v.S, v.W                        # S[i] = (início, fim) da fala i; W("palavra", fala) = segundo em que ela é dita
T = v.tempos(clique=W("exportar", 1))  # nomes que chegam no anima.js como T.clique
v.cena("s1", S[0][0], S[1][0], P.janela(...) + P.cursor(...), zoom=("62% 30%", T["clique"], None, 1.15))
v.tela_cheia("f1", S[2][0], S[3][0], P.cena_texto("Só duas coisas.", 1, em=S[2][0] + .1, destaque_em=W("duas", 2)))
v.som("ui-clique", T["clique"])
v.montar()
```

## Arquitetura em 2 camadas
1. **Linguagem de movimento (fixa):** é o que dá a "fluidez" premium. Mola física no padrão Apple (resposta + amortecimento), texto palavra por palavra com desfoque, câmera que dá zoom no ponto da ação, números que rolam, check que se desenha, saída com desfoque (o kit aplica em toda cena sozinho). Nunca muda por branding.
2. **Branding (troca):** cor, fonte, raio, sombra. Um arquivo por branding, que vira variáveis CSS no `#root` (`--bg`, `--sup`, `--agr`, `--fg`, `--mut`, `--sep`, `--dest`, `--dest-esc`, `--ok`, `--f-texto`, `--f-display`, `--f-num`, `--f-mono`, `--r-card`, `--sombra-card`, `--sombra-flut`). O CSS do vídeo usa as variáveis, nunca cor fixa.

## Movimento (`kit.js`, disponível no `anima.js` de todo vídeo)
| Nome | Faz |
|---|---|
| `M.padrao / entrada / chegada / estalo / lento` | presets da mola física (`{dur, ease}`), os mesmos números do motor antigo |
| `mola(sel, de, para, t, M.x)` | `fromTo` com mola, no segundo `t` |
| `entra(sel, t)` · `chega(sel, t)` | entrada padrão (sobe + desembaça) · coisa que chega (escala com quique leve) |
| `zoom(stage, origem, t, volta, escala)` | câmera no ponto da ação (1,14 a 1,2) e volta a 1 |
| `rola(sel, k, t, dur)` · `degraus(sel, ini, fim)` | número rola até o k-ésimo valor · em trecho curto, cada valor entra e para |
| `flutua(sel, t0, dur)` · `pisca(sel, t)` · `digita(sel, t0, t1)` | flutuação leve · piscada do Clawd · texto digitado letra a letra |
| `suave`, `inOut` | curvas (cubic-bezier) pra usar em `ease:` |
| `tl`, `S`, `T`, `DUR`, `fr(n)` | a timeline única, as falas, os momentos nomeados, a duração, frames → segundos |

## Peças prontas (`from kit import P`)
| Peça | Faz |
|---|---|
| `P.cena_texto(frase, destaque, em=, destaque_em=)` | frase curta palavra por palavra, 1 palavra na cor de destaque (entra junto da voz) |
| `P.palco(conteudo, em, ...)` | círculo da marca + aparelho subindo com mola e flutuando |
| `P.celular(conteudo, ilha=...)` | iPhone genérico 390x844 com Dynamic Island que abre (conteúdo livre) |
| `P.cursor(pontos, cliques, etiqueta=)` | percorre pontos, aperta no clique, solta onda; etiqueta de vidro opcional; toca clique |
| `P.check(em)` | sucesso com quique + traço desenhado |
| `P.janela(titulo, corpo, direita)` · `P.barra(...)` | janela de app com barra de vidro (editor, Claude Code, Finder) |
| `P.roll(cls, itens, passos=)` | número que rola (degrau ou contínuo) |
| `P.logo(nome, tamanho, cor)` | logo de app/IA (colorida, ou mono pintada na cor pedida) |
| `P.icone_app(logo, tamanho, em, legenda, sel)` | ícone estilo Icon Composer (vidro, especular), com anel de seleção |
| `P.clawd(...)` | mascote pixel do Claude Code (tchau, anda, pisca, arma). SÓ no gancho |
| `P.marca(palavra, em, frase)` | encerramento: círculo cobre a tela, palavra sobe letra a letra, ponto estala |
| `P.notificacao(...)` · `P.digitando(texto)` | notificação de vidro · texto pra `digita()` |

## Peças do explainer escuro (módulo `explica`, `from kit.modulos import explica as X` ou `v.C` no preset `canal-dark-ai-labs`)
| Peça | Faz |
|---|---|
| `X.card(...)` · `X.linha(...)` · `X.texto_falso(...)` | card de interface com cabeçalho (logo + título), linhas numeradas, barras no lugar de texto |
| `X.chip(...)` · `X.selo(...)` | arquivo/pasta em pílula · status colorido (ok, velho, erro, agente, neutro) |
| `X.barras(...)` · `X.donut(...)` · `X.numero(...)` | gráfico de barras que cresce · anel que fecha · número grande em degraus |
| `X.caminho(...)` + `X.agente()` + `X.alvo()` + `X.bandeira()` + `X.cronometro()` | agente pixel andando num trajeto, trilha laranja se desenhando, pontilhado do plano |
| `X.grade_pessoas(...)` · `X.rotulo(...)` · `X.logo_solto(...)` · `X.icone(...)` | grade de pessoas · texto solto · logo com movimento · ícone de traço |
| `X.navegador(...)` | print real numa janela escura com grifo salmão crescendo |
| `X.gravacao(v, ...)` | tela gravada em janela sobre fundo colorido, com zoom e caixas (camada solta, fora do `v.cena`); `sobre=` põe HTML fixo por cima (selo, contador), `fundo_esc=` a cor dos cantos |
| `X.moldura(imagens, tamanho, ...)` | PRINT parado (ou sequência de prints trocando seco) na mesma janela da gravação, com a mesma câmera e caixas, em px da IMAGEM; vai DENTRO do `v.cena`; `prende=True` não deixa o zoom mostrar fundo além da borda |
| `X.contador(...)` · `X.arvore(...)` | relógio m:ss contando em degraus (timelapse, "abriu em 6 s") · árvore de pasta e arquivos com recuo |
| `X.risco(x, y, largura, t)` · `X.cursor(x, y, movs, cliques)` | risco vermelho que cresce por cima de um chip ("sem X") · seta do mouse que anda por pontos e aperta no clique (classe `.ex-mouse`; a `seta_cursor` é a seta parada do Editor 2) |
| `X.gravacao(..., exato=True)` | zoom que centra o ponto de verdade e encosta na borda da janela (a conta padrão erra `x0*(s-1)`; ficou como estava pra não mexer em vídeo já ajustado). Use `exato=True` em vídeo novo |
| `X.interruptor(x, y, liga=)` · `X.pixel(linhas, px, cor)` · `X.desenho(tracos)` · `X.seta_cursor(x, y)` | toggle que liga (bolinha anda, trilho fica verde) · sprite de pixel art a partir de strings (bichinho genérico) · traços M/L que se desenham (planta, esquema, fio) · cursor de seta grande; ícones novos no `X.icone`: cadeado, menu, seta_baixo, seta_dir, terminal, engrenagem, lixeira, estrela, imagem, video, calendario, email |
| ícones do Editor 5 (S1B) no `X.icone` | painel, apresentacao, caixa, wifi, monitor, cadeado_aberto, documento, conversa · logos novos em `public/logos`: `windows-color`, `gmail-color`, `googlecalendar-color` (simple-icons CC0, cor da marca), `anthropic-claro`, `apple-claro` (versão clara pra fundo escuro: o original usa currentColor e some no preto) |
| ícones do Editor 4 (S4) no `X.icone` | navegador, celular, pinguim, cartao, app, loja, pessoa, sino, polegar, link, plugue, codigo, teclado, camadas, barra_menu · `estilo.css` do vídeo pode puxar fonte/imagem de `midia/` (a raea reescreve o caminho) |
| `X.terminal_claude(...)` · `X.tela_final(...)` | Claude Code recriado com pedido digitado · tela final (versão Core) |
| `X.surge/some/move/escala/traca/rota/gira/janela/liga_em` | verbos `data-ax`, iguais no navegador e na raea (doc em `doutrina/modulos/explica.md`) |
| `v.tela_cheia(...)` | trecho em que o motion cobre a câmera (até 2 por reels) |
| `v.trocas([...])` | overlay: painel troca entre topo (810px) e cheio com mola; fora dele é transparente |
| Atalhos no HTML | `data-entra="t"`, `data-chega="t"`, `data-flutua="t0,dur"` em qualquer elemento |
| Dentro do acervo | editor de vídeo com faixas, planos com preço rolando, Claude Code renderizando, Finder + arraste, folha de comentários do Instagram, notificação de DM (vídeo 59, `acervo/pessoal/`) |

Peça boa que nasceu dentro de um vídeo e serviria em outro: promover pro kit (`pecas.py` + `kit.css` + `kit.js`) e registrar aqui.

## Pegadinhas
- **Tempo é em SEGUNDOS do vídeo inteiro**, não em frames locais da cena (era assim no Remotion). `fr(4)` converte 4 frames em segundos.
- **Uma timeline só** (`tl`), pausada, que o kit registra no fim. Nada de `setTimeout`, `Date.now()`, `Math.random()` sem semente, `repeat: -1` nem animação CSS com relógio próprio: o render busca quadro a quadro e isso quebra.
- **Estado inicial vai no `fromTo`**, nunca num `transform` do CSS no mesmo elemento que o GSAP anima (o lint acusa `gsap_css_transform_conflict`). Pra centralizar, use flex.
- **Não anime o `.clip`** (a cena) com `opacity/visibility`: anime o `.stage` ou um filho. O HyperFrames é quem mostra e esconde a cena pelo `data-start` e `data-duration`.
- Animar `margin`, `left`, `top` trava (arredonda em pixel): mova com `x`, `y`, `scale`. `width`/`height` só quando a peça precisa mesmo crescer.
- `querySelector` com crase e `${}` quebra o lint do HyperFrames: monte o seletor com string normal.
- Coordenadas dentro do `celular` são do aparelho (tela começa no offset 10). O `palco` escala o aparelho (`escala=`): no painel de 900px, 1,5 mostra a metade de cima do celular bem grande.
- Overlay: a folha usa fundo cinza pra mostrar o que é transparente. O `.mov` ProRes 4444 fica grande (~9 MB por segundo); é o esperado.
- Fonte SF Pro e SF Symbols não podem sair de app Apple (e a da Nomad é paga): texto e legenda em **Geist**, números em **Inter Tight**, código em **Geist Mono**, todas instaladas pelo `npm install` (`@fontsource/*`). Fonte nova: `npm install @fontsource/<nome>` em `studio-hf/`.
- Bruto de câmera (DJI, iPhone) é HEVC 4K: sempre usar o proxy do `preparar.py`, nunca o original na composição.
- A fonte de título de marca real é licenciada: nunca baixar da LP de referência, achar equivalente livre.
- Mídia só deste vídeo (foto de perfil, print, thumb) vai em `midia/` na pasta do vídeo e é referenciada como `midia/arquivo.jpg`.
- O `check` do HyperFrames avisa "nested_structure_needs_subcomposition" e "container_overflow" nas cenas: são avisos de organização do Studio e do zoom que passa da borda do painel (recortado de propósito). Erro é o que não pode sobrar.
- **Nome repetido com o kit quebra o vídeo inteiro:** o `anima.js` roda no mesmo escopo do `kit.js`, então declarar `const chega`, `entra`, `mola`, `zoom`... dá "Identifier has already been declared" e nada anima (a folha mostra tudo empilhado e parado). Verbo próprio do vídeo ganha nome que o kit não usa (ex.: `vem`). O `check` acusa como `invalid_inline_script_syntax`.
- **`position:absolute` só vale pros filhos diretos do `.stage`.** Elemento dentro de um container seu (ex.: `#cam > #forma`) precisa de `position:absolute` explícito no CSS, senão `left`/`top` são ignorados e ele nasce no canto de cima.
- **`fromTo` com `autoAlpha` só no "de":** repita o `autoAlpha: 1` no "para", senão o elemento pode continuar invisível depois de um `set` de esconder no começo.
- Node 22 é obrigatório pro HyperFrames; os scripts `motor/*.py` procuram sozinhos (PATH, nvm, fnm). Pra rodar a CLI na mão: `source ~/.nvm/nvm.sh && nvm use 22`.
- **`transformOrigin` em px num grupo SVG é medido a partir da caixa do PRÓPRIO elemento**, não da tela: "960px 290px" numa boca faz ela voar pra fora do rosto quando escala. Em SVG use porcentagem ("50% 50%"). Achado na prévia do canal dark (2026-12-02).

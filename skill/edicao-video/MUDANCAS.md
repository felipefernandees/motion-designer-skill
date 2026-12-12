# Mudanças na skill (o mais novo em cima)

Cada entrada diz quem mexeu, o que mudou, como foi testado e o que ficou pendente. Quem for mexer no motor lê isto antes.
Tudo abaixo foi commitado em 2026-11-24 no branch `felipe/skill-unica-v4` (worktree `motion-designer-skill-v4`, PC), sem push.

## 2026-12-08 · Neon P (recruta do maestro "Edição", lote 07/12) · preset novo `reels-neon` (Neon 3D)
Gatilho: "formato Neon", "estilo Neon", "Neon 3D", "igual ao 133". Pedido do Felipe revendo os 4 testes do 133: do teste D (referência Dej1816qpPv) "Esse daí ficou muito bom. Salva esse preset de edição, porque ficou top. Salva como é que você fez, porque a gente vai melhorando ele depois."

| Arquivo | Mudança |
|---|---|
| `presets/pessoais/reels-neon/` (novo) | `preset.json` (branding tambara, destaque #D97757, fontes Inter Tight/Geist, legenda do kit desligada, voz sala, cor desligada, trilha sempre 0,14, 60 fps), `estilo.md` (o formato em regras), `memoria.md` (referência, os 4 testes do 133, o veredito, decisões do preset, o teste), `componentes.py` (`palco`, `legenda`, `cta`, `sons`, `fechar`) + `estilo.css` (classes `nx-`), `cena/` (`motor3d.js`, `bonecos.js`, `telaclaude.js`, copiados pra `assets/neon/` do vídeo), `exemplos/` (6 quadros 133 x teste, grade a cada 0,5 s, `mundo-133-cena3d.js` pra consulta). |
| `SKILL.md`, `perfil.md`, `presets/LEIA.md` | O preset e os gatilhos listados. `perfil.md`: em pé continua `reels-3d`; `reels-neon` só quando ele pedir o formato. |
| `presets/pessoais/reels-3d/memoria.md` | Linha apontando pro preset novo. |
| `studio-hf/acervo/pessoal/teste-reels-neon` + `public/edicoes/neon-teste.json` (novos) | O teste (falas 0 e 1 do 133, no mesmo tempo), que também serve de modelo. |

Peças extraídas do 133 (copiadas, nada movido: `acervo/pessoal/reels-133-prova-final-ambiente3d` segue com o código dele): motor (palco sem o pós do kit, peças com contorno, cel shading, `feixe` e `mancha` aditivos nítidos, pool fixo de luzes, câmera por chaves com balanço, fusão por render target, billboard depois da câmera), elenco 2D com rig (7 tipos + `tipo()` pra elenco do vídeo, expressões, `vivo`, `anda`, `tapaOlhos` novo), réplica do Claude Desktop em canvas (saudação, projeto e modelo como opção), neon em canvas. O preset não depende do `reels-3d` (palco, CSS e trava `cena3d` próprios).

### Regras que entraram no preset
- `fechar(v)` no lugar de `v.montar()`: tira o desfoque que o kit embute e recusa `blur(` ou travessão longo no index.html, e `Math.random`, `Date.now`, `shadowBlur`, bloom ou bokeh no `cena3d.js`. O kit não foi tocado.
- Zero bloom, motion blur, desfoque, profundidade de campo e color grading; fusão de 0,3 s entre ambientes e corte seco dentro do mesmo lugar; legenda de 1 a 2 palavras com "Claude" em laranja; CTA em texto no alto com a cena viva embaixo.
- Correção do pendente do 133: `tapaOlhos()` (no "nunca viu" a mão parava do lado da cabeça).

### Testado
- `montar.py pessoal/teste-reels-neon --checar`: 0 erros. `render.py ... --rascunho --workers 3` (fila `render`, 21 s): `C:/Users/Feeli/Videos/Testes/preset-reels-neon/teste-neon.mp4` (9,27 s). Quadros a cada 0,5 s iguais ao 133 ambiente3d, com a mão tapando os olhos. `quadro_parado` PASSA. Projeto do 133 conferido sem mudança (md5 dos 4 .js iguais).

### Pendente
- Felipe ainda não viu um vídeo novo saindo do preset. Com rosto nunca foi feito neste formato. `render.py` não lê o fps do preset: final com `--fps 60`. Nada commitado.

## 2026-12-08 · Arena P (recruta do maestro "Edição", lote 07/12) · preset novo `reels-jake` (formato Opus Jake)
Gatilho: "formato Opus Jake", "estilo Jake", "igual ao 144" (ou "igual ao 120"). Pedido do Felipe vendo o 144 v2: "usa tudo que você usou para editar esse vídeo para melhorar o nosso formato de edição do Opus Jake".

| Arquivo | Mudança |
|---|---|
| `presets/pessoais/reels-jake/` (novo) | `preset.json` (branding tambara, destaque #D97757, fontes VT323/Inter/Geist Mono, legenda do kit desligada, voz sala, cor desligada, trilha sempre 0,14, 30 fps), `estilo.md` (o formato em regras), `memoria.md` (120, 125 jake, 144, decisões do preset), `componentes.py` + `componentes.js` + `estilo.css` (peças `v.C.*`, verbos `jk*`, classes `jk-`), `midia/felipe-avatar.jpg` (CTA), `exemplos/` (10 quadros lado a lado com o 144 v2 + grades). |
| `SKILL.md`, `perfil.md`, `presets/LEIA.md` | O preset e os gatilhos listados. `perfil.md`: em pé continua `reels-3d`; `reels-jake` só quando ele pedir o formato. |
| `presets/pessoais/reels-tambara/memoria.md` | Linha apontando pro preset novo. |
| `studio-hf/acervo/pessoal/teste-reels-jake-a`, `-b` + `public/edicoes/jake-teste-a.json`, `-b.json` (novos) | Os dois testes (recortes do 144), que também servem de modelo. |

Peças extraídas (copiadas, nada movido: o 144, o 120 e a 125 seguem com o código deles): estrutura (`base`, `card` com e sem vídeo dentro, `tela` com corte seco, `divididas`, `legenda` tarja, `fechar`), pixel (`spr`, `rects`, `disco`, `clawd` com objeto/espada/escudo, `robo`, `etq`, `balao`, `carimbo`), luta (`arena`, `hp`, `banner`), número (`digitos` + `jkNum`/`jkConta`), `placar` + `lista` com veredito, Claude Desktop (`desktop`, `saudacao`, `composer`, `prompt`, `bolha`, `resposta`, `grifo` + `jkDigitaPrompt`/`jkEnvia`), Claude Code (`claude_code` com `[Pasted text: ...]` + `jkColaLink`/`jkEnter`), `github`, `chip_link`, `flecha`, `cta` + `jkCta`.

### Regras que entraram no preset
- `fechar(v)` substitui `v.montar()`: monta, tira o desfoque que o kit embute no index.html (como o 133 fazia na mão) e recusa se sobrar blur ou travessão longo (U+2014) no texto da tela. O kit não foi tocado.
- `tela()` sempre `sem_saida=True` (a saída padrão do kit esmaece e desfoca; aparecia no 144 v2 em 4,0 s).
- `jkMontado`/`jkCta`: conteúdo do card entra 0,2 s antes do data-start; card em t = 0 nasce visível.

### Testado
- `montar.py pessoal/teste-reels-jake-a --checar` e `-b --checar`: 0 erros. `render.py ... --rascunho` (fila `render`) dos dois: `C:/Users/Feeli/Videos/Testes/preset-reels-jake/teste-jake-a.mp4` (7,6 s) e `teste-jake-b.mp4` (9,1 s). Quadros conferidos contra o 144 v2 (iguais; arena sem desfoque e placar sem quadro branco no lugar dos 2 defeitos da v2). `grep blur index.html` = 0 nos dois.

### Pendente
- Felipe ainda não viu um vídeo novo saindo do preset. Nada commitado.

## 2026-12-04 · felipe · cor desligada por padrão
- `cor.py aplicar` não trata quando o preset tem `cor.ligada: false` (reels-3d, reels-tambara e youtube-premium): marca a etapa como pulada e, se o proxy já tinha cor, volta pro `brutos/<id>.sem-cor.mp4` com o áudio atual. `--forcar` trata. Motivo: o Felipe passou a gravar com a cor original da DJI (perfil Normal) e a curva de D-Log forçada saturava e escurecia (Frame 1 da Higgsfield: saturação 0,81, brilho 25).

## 2026-11-27 · Sessão do PC (publi Hostinger, funcionário de IA) · verbo `gira3d`

| Arquivo | Mudança |
|---|---|
| `studio-hf/kit/modulos/explica/__init__.py` | Verbo novo `gira3d(t, dur, rx, ry, ease)`: inclinação 3D em X e Y com perspectiva de 1600 px (o celular do gancho entra inclinado e assenta reto). Só acréscimo. |
| `studio-hf/kit/modulos/explica/explica.js` | Mesmo verbo na timeline GSAP (`rotationX`, `rotationY`, `transformPerspective: 1600`). |
| `motor/raea/motor.tsx` | `axEstado` entende `gira3d` (chaves `rx`, `ry`); quando há rx ou ry, o transform vira `perspective(1600px) translate rotateX rotateY rotate scale`. Sem rx/ry, o transform é o de antes. |
| `studio-hf/public/logos/` | `hostinger-color.svg` (#673DE6) e `whatsapp-color.svg` (#25D366), simple-icons 13.21, CC0. |

### Testado
- `montar.py pessoal/publi-hostinger-funcionario --checar`: 0 erros. raea `--quadros` em 1080p: celular entrando inclinado, assentando e saindo.

### Pegadinhas que achei
- **A raea ignora `pathLength`.** `<path pathLength="1" stroke-dasharray="1 1">` desenha um tracejado de 1 px (parece linha cheia e fina) e o `traca` não esconde nada antes da hora. Pra traço que se desenha na raea, meça o comprimento do caminho e use `stroke-dasharray="L L"` + `traca(t, dur, L, 0)` (o grifo do explica já faz assim).
- **Camada solta (`v.solto`) sem `data-start` e sem `<video>` dentro some na raea**: o `exportar.py` só leva camada que tem tempo próprio ou vídeo. Embrulhe num `<div class="clip" data-start data-duration data-track-index>` do tamanho do quadro.
- O Screen Studio exporta na ordem em que foi GRAVADO quando o gancho foi gravado por último: conferir a ordem do export contra o mapa do corte antes de tudo (aqui o gancho estava nos últimos 62 s).

## 2026-11-26 · Editor 4 (canal dark, vídeo 1, S4) · ícones novos e fonte própria do vídeo na raea

| Arquivo | Mudança |
|---|---|
| `studio-hf/kit/modulos/explica/__init__.py` | Só acréscimo no fim: 15 ícones (`navegador`, `celular`, `pinguim`, `cartao`, `app`, `loja`, `pessoa`, `sino`, `polegar`, `link`, `plugue`, `codigo`, `teclado`, `camadas`, `barra_menu`), com `if k not in ICONES`. Nenhum verbo novo: `explica.js` e `axEstado` não mudaram. |
| `motor/raea/exportar.py` | Em `_css()`, depois da troca de `url(assets/`: `url(midia/` vira `url(media/midia/)`. Sem isso, fonte ou imagem que o `estilo.css` do vídeo puxa de `midia/` (ex.: a Dotemp da Core) não carregava na raea (aviso de fonte e cai no fallback). |

### Testado
- `montar.py pessoal/dark-core-01-s4 --checar`: 0 erros. raea 1080p: 3 rascunhos + master (4861 quadros em ~30 s), Dotemp carregando sem aviso.

### Pegadinhas que achei
- A raea arredonda a duração do `video.json` (2 casas) pra baixo: 162,0333 s vira 4860 quadros. Pra duração exata, declare um pouco a mais (162,04) e corte o arquivo final no quadro (`-c:v copy -frames:v N`, áudio com `atrim`).
- `data-layout-allow-overlap` não cala o `content_overlap` do `hyperframes check` quando um realce traz texto por cima do texto base. Troca seca: base com `janela(-1, t0)` + `liga_em(t1)`, realce com `janela(t0, t1)`.

## 2026-11-26 · Editor 5 (canal dark, vídeo 1, S1B) · ícones e logos novos

| Arquivo | Mudança |
|---|---|
| `studio-hf/kit/modulos/explica/__init__.py` | Só acréscimo no fim: 8 ícones (`painel`, `apresentacao`, `caixa`, `wifi`, `monitor`, `cadeado_aberto`, `documento`, `conversa`), com `if k not in ICONES` (não sobrescreve ícone de outro editor). Nenhum verbo novo: nada no `explica.js` nem no `axEstado`. |
| `studio-hf/public/logos/` | `windows-color.svg` (4 quadrados #0078D4), `gmail-color.svg` e `googlecalendar-color.svg` (simple-icons 16.38, CC0, uma cor só: a da marca), `anthropic-claro.svg` e `apple-claro.svg` (fill claro; o original é currentColor e vira preto no `<img>`). |

### Testado
- `montar.py pessoal/dark-core-01-s1b --checar`: 0 erros. Render raea 1080p (4757 quadros em 30 s), 3 renders, folhas olhadas.

### Pegadinhas que achei
- `X.caminho(..., agente_tam=0)` sem `desenho=` deixa a trilha LARANJA inteira visível desde o quadro 0 (offset inicial 0). Pra fio só pontilhado: `cor="rgba(0,0,0,0)"`.
- Num mesmo elemento, `janela(-1, t)` + `surge(depois)`: o surge religa a opacidade. Põe a janela num pai e o surge no filho.
- Lista que rola dentro do `card`: o `ex-card-corpo` não recorta, ela passa por cima do cabeçalho. Envolva num `div` com `overflow:hidden`.

## 2026-11-26 · Editor da S1 (canal dark, vídeo 1, S1) · `risco`, `cursor` e zoom exato na `gravacao`
| Arquivo | Mudança |
|---|---|
| `explica/__init__.py` | **Novas (acrescentadas antes do acabamento):** `risco()` (traço vermelho crescendo por cima de chip) e `cursor()` (seta do mouse que anda por `movs` e aperta nos `cliques`). **`gravacao()`** ganhou `exato=False`: com `True`, o zoom usa `960 - (x0 + cx)*s` (o ponto cai no centro) e encosta na borda da janela como o `prende` da `moldura`. Padrão = conta antiga, nada muda pra quem já usa. Só verbos que já existem: `explica.js` e `axEstado` não mudaram. |
| `explica/explica.css` | `.ex-risco` e `.ex-mouse*` no fim (o nome `.ex-cursor` já era da `seta_cursor` do Editor 2; a primeira versão minha usava o mesmo nome e foi trocada antes de qualquer render final). |
- Testado: `montar.py pessoal/dark-core-01-s1 --checar` (0 erros) e 4 rodadas de rascunho na raea; o tracejado (`border: dashed`) e o `calc()` de largura saem certos na raea.
- Lição: no 01f o zoom de 2x no ícone do Dock caía 170 px fora com a conta antiga. Em vídeo novo, `exato=True`.

## 2026-11-26 · Editor 2 (canal dark, vídeo 1, S2) · peças novas no `explica`
| Arquivo | Mudança |
|---|---|
| `explica/__init__.py` | **Novas (acrescentadas no fim, nada existente mudou):** `interruptor()`, `pixel()`, `desenho()`, `seta_cursor()` e 12 ícones no `ICONES` (cadeado, menu, seta_baixo, seta_dir, terminal, engrenagem, lixeira, estrela, imagem, video, calendario, email). Só verbos que já existem (`surge`, `move`, `traca`): `explica.js` e `axEstado` não mudaram. |
| `explica/explica.css` | Classes `.ex-int*`, `.ex-pix`, `.ex-cursor` no fim. |
- **Pegadinha achada:** `surge(t)` + `janela(-1, fim)` no MESMO elemento nasce visível (o `ax` ordena por tempo e a janela de -1 grava opacidade 1 antes do surge). Pra entrar e sair, use `surge(t)` + `some(fim)`.
- Testado: `montar.py pessoal/dark-core-01-s2 --checar` e render na raea (ver `review-s2.md` no vault).

## 2026-11-26 · Editor 3 (canal dark, vídeo 1, S3) · peças novas no `explica`
| Arquivo | Mudança |
|---|---|
| `explica/__init__.py` | **Novas:** `moldura()` (print parado na janela da gravação, dentro do `v.cena`, câmera `cam` com a conta certa e `prende`, caixas em px da imagem, `janela` pra trocar quadro), `contador()` (m:ss em degraus), `arvore()` (pasta e arquivos). **`gravacao()`** ganhou `sobre=` e `fundo_esc=` (padrão igual ao de antes: nada muda pra quem já usa). Só verbos que já existem: `explica.js` e `axEstado` não mudaram. |
| `explica/explica.css` | Classes `.ex-mold-i`, `.ex-cont*`, `.ex-arv*` no fim do arquivo. |
- **Achado (não mexi, pra não deslocar o enquadramento de quem já está ajustando):** o zoom da `gravacao()` centra o ponto com `960 - (x0 + cx*s)`, mas a câmera escala com origem 0 0, então o ponto cai `x0*(s-1)` px fora do centro (136 px em 1,8x; no y, `topo*(s-1)`). A `moldura()` usa a conta certa `960 - (x0 + cx)*s`. Na `gravacao`, compensar com `cx + x0*(s-1)/s` até alguém consertar.
- Testado: `montar.py pessoal/dark-core-01-s3 --checar` e render de rascunho na raea (ver review-s3.md no vault).

## 2026-11-26 · Raio-X (canal dark) · módulo `explica` + preset `canal-dark-ai-labs` + 2 consertos na raea

### O que mudou
| Arquivo | Mudança |
|---|---|
| `studio-hf/kit/modulos/explica/` (novo) | Peças do explainer escuro (card, linha, texto falso, chip, selo, barras, donut, número, caminho com agente pixel, alvo, cronômetro, grade de pessoas, navegador com grifo, tela gravada com zoom, terminal do Claude Code, tela final) + verbos `data-ax`. Doc em `doutrina/modulos/explica.md`. |
| `motor/raea/motor.tsx` | Função `axEstado`: lê o `data-ax` e refaz a mesma conta do `explica.js` (opacidade, translada, escala, rotação, traço, desfoque, câmera). |
| `motor/raea/exportar.py` | (1) `ax` entra em `JSON_DATA`. (2) **Cenas do motion 16:9 sem câmera moram dentro do `#panel` e não eram exportadas (0 clipes)**: agora sobem pro mesmo nível. (3) Camada solta com `<video>` temporizado dentro vira clipe pelo tempo do vídeo. |
| `studio-hf/kit/brandings/pessoais/canal-dark-ai-labs.json` (novo) | Cores medidas do AI LABS. |
| `presets/pessoais/canal-dark-ai-labs/` (novo) | preset.json, estilo.md (regra de uso de cada peça), memoria.md, componentes.py, estilo.css, review_log.md, `exemplos/referencia/` (10 quadros). |
| `MAPA.md` | Tabela das peças do `explica`. |

### Testado
- `montar.py pessoal/canal-dark/prova-gancho --checar` e `pessoal/canal-dark/vitrine-pecas --checar`: check passou (0 erros).
- `render_raea.py ... --rascunho`: prova (20,5 s, 615 quadros em ~25 s) e vitrine (35 s, 1050 quadros em ~30 s).
- Prova de fidelidade contra o original em 5 rodadas, lado a lado: todos os critérios em 8 ou mais (`review_log.md` do preset).
- **Efeito do conserto do `#panel` em outros vídeos**: só afeta vídeo `formato="horizontal"` sem câmera, que antes saía vazio na raea.

### Pendente
- `explica.js` (GSAP) e `axEstado` (TSX) têm que andar juntos: verbo novo entra nos dois.
- A tela gravada foi testada na vitrine, não contra o original.
- Nada commitado (o `motor/cor.py` tem mudança de outro terminal; não mexi nele).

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

## 2026-11-30 · preset `reels-3d`
- Novo preset pessoal com a base 3D (`base3d.js`) e as peças `camera`, `palcos`, `preso`, `presos`, `cta` e `legenda`. O motor e o kit não mudaram. Testado no 122.

## 2026-12-01 · peças `mascote` e `retrato` no `reels-3d`
- `base3d.js`: entraram `f.mascote()`, `f.retrato(im, w, h, cor)` e `COR.claude`. Antes só existiam dentro dos vídeos. Testado com a cena do BOLSA (SSIM 0,998 contra a prévia aprovada). Vídeo já montado não muda.
- `estilo.md`: regra do mascote no gancho e da foto de pessoa real (aprovadas em 2026-11-30). `exemplos/`: quadros do CALL e do BOLSA.
- **Padrão trocado (OK do Felipe em 2026-12-01):** vídeo em pé usa `reels-3d` no `perfil.md`, na descrição da `SKILL.md`, no `modos/lote.md`, no CLAUDE.md do vault, nos dois presets e na memória. O `reels-tambara` (2D) fica disponível, só quando ele pedir.
- **Mac:** o pacote com o preset foi enviado do PC em 2026-12-01. Instalação e estado: `projetos/setup-mac-pc.md`, no vault.

## 2026-12-11 · preset `reels-tela` (sem aprovação do Felipe, em teste)
- Novo preset pessoal minimalista de tela, criado pelo editor do 152 (lote 11/12) a partir do reel Dg0efl_o-E1 (@willfrancis): Felipe embaixo, card 16:9 em cima com o take REAL recortado só na tela, cursor simulado, zoom que mira e para e prompt digitado numa réplica do composer do ChatGPT. Tarja, CTA e `fechar` vêm do `reels-jake` (carregados no `ao_abrir`). O motor e o kit não mudaram. Testado no 152. O padrão do vídeo em pé continua `reels-3d`.

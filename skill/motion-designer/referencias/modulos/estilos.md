# Módulo ESTILOS (estilo de filme travado + componentes de interface)

Pra o Claude parar de inventar um visual genérico a cada motion: antes de animar, **escolha UM estilo do catálogo e siga a receita dele até o fim**. Cada estilo tem motor (fundo, textura, materiais, movimento), peças em Python e regras do que entrega IA. Mais os componentes de interface que os pacotes de prompt de motion consagraram (toggle, pílula de status, botão com estado, progresso, toast, player, cursor).

Origem: repo 1 do vídeo do Matt Penny (lemo-opuscar, 66 estilos de filme, MIT no código) e repo 5 (os pacotes awesome-opus5-5-videos e opus-video-prompts, só a gramática; nenhum prompt copiado). Ver `studio-hf/kit/modulos/estilos/NOTICE`.

Código: `studio-hf/kit/modulos/estilos/<estilo>/{estilo.css, estilo.js, pecas.py}` + `base.{css,js}` + `ui/`.
Testes: `studio-hf/acervo/_testes/estilos-{isometrico,papel,terminal,catalogo,ui}/`.

## A regra
1. **Um estilo por peça.** Escolha na tabela abaixo ANTES do primeiro quadro. Dois estilos só numa transição de um pro outro (ex.: blueprint vira produto em vidro).
2. **A receita manda.** Paleta, tipografia, textura e curva de movimento vêm do estilo, não do gosto do dia. Se a peça pede algo que o estilo proíbe, troque de estilo, não quebre a receita.
3. **A marca entra pela variável.** Todo estilo deriva a paleta de `--dest`, `--dest-esc`, `--bg`, `--fg` do branding. Nada fixo de criador.
4. Os estilos convivem com o kit: `tl`, `M` (molas), `mola()`, `$`, `$$` continuam valendo. O módulo só soma.

## Qual estilo
| A peça é... | Estilo | Por quê |
|---|---|---|
| Explicar um processo, um mapa, "como funciona" | **isometrico** | diorama lê como sistema; as etapas viram lugares |
| História, jornada, emoção, marca pessoal | **papel** | profundidade real, luz quente, feito à mão |
| Reflexão, calma, frase de autoridade, bem-estar | **nanquim** | vazio, gesto, pausa |
| Dev, automação, IA, bastidor técnico | **terminal** | o comando É a história |
| Cultura, comida, viagem, artesanal, Portugal/Brasil | **azulejo** | padrão, cor, ofício |
| Lançamento de produto, número, preço, premium | **vidro** | keynote: luz, escuro, foco no produto |
| Abertura, vinheta, fundo vivo atrás de frase | **pontos** | textura procedural que nunca repete |
| Dado, manifesto, lista, tese editorial | **suico** | tipografia faz todo o trabalho |
| Plano, método, arquitetura, "como foi construído" | **blueprint** | prancha técnica = rigor |
| Nostalgia, hype, evento, música, chamada de festa | **synthwave** | neon e velocidade |

Demo de app ou SaaS: use os **componentes de `ui/`** por cima de qualquer estilo (vidro e suíço combinam melhor).

## Como chamar
```python
from kit import Video
from kit.modulos.estilos import usar, ui           # ui = peças de interface (precisa de usar(v, ..., "ui"))

v = Video(__file__, formato="horizontal", duracao=6, branding="apple")
E = usar(v, "papel")                               # injeta base + fontes + CSS + JS do estilo, devolve as peças
v.cena("c1", 0, 6, E.palco("w", E.faixa("tit", "Do zero ao **primeiro cliente**")), sem_saida=True)
```
`usar(v, "vidro", "ui")` liga dois (estilo + componentes). `estilo("nome")` devolve as peças sem injetar de novo.
No `anima.js` cada estilo expõe um objeto global: `ISO`, `PAPEL`, `NANQUIM`, `TERM`, `AZULEJO`, `VIDRO`, `PONTOS`, `SUICO`, `BLUEPRINT`, `SYNTH`, `UI`, e a base `EST`.

Base comum (`EST`): `EST.tela(sel, (g, t, W, H) => ..., {de, ate})` (canvas guiado pela timeline), `EST.quadro(fn, t0, t1)` (qualquer coisa por quadro), `EST.rng(seed)`, `EST.fbm`, `EST.mol(t, t0, M.chegada)` (a mola do kit dentro do canvas), `EST.bezier(...)`, `EST.grao()` (grão vivo em `.e-grao`), `EST.papel(sel)` (fibra), `EST.mascara(sel, t)` (texto sobe do recorte), `EST.mix/rgb/css` (cor de branding vira número).

---

## 1. isometrico (diorama isométrico explicativo)
- **Quando:** processo em etapas, mapa de jornada, "como funciona". **Não:** frase emocional, close de rosto, número sozinho.
- **Paleta:** chão = `--bg` puxado pra creme; a marca em 3 tons por face (topo claro, lado médio, lado escuro); natureza e pedra dessaturadas. A marca só no que é a etapa.
- **Tipo:** Geist; pins com título em caixa alta 32 px e número 70 px; legenda de mapa embaixo.
- **Textura:** treliça de pontos isométrica + poço de luz + sombra macia da placa + grão leve.
- **Movimento:** objeto CAI e amassa (`ISO.cai`), rota tracejada se desenha, pessoa anda a 12 qps, câmera com zoom log (`camera: [{t, x, y, k}]`). Acúmulo acelera (Isotype).
- **Entrega IA:** título brigando com os pins; placa chapada sem estrato; tudo entrando junto; ícone flutuando sem chão.
- **API:** `ISO.palco("#w-c", (iso, t, g, P) => {...}, {camera, sobre, de, ate})`, `ISO.placa`, `ISO.cai`, `ISO.rota`, `iso.box/roof/cyl/cone/flat/bill`, `ISO.pin`, `ISO.ring`, `ISO.person`. Peças: `palco(pid, titulo, legenda)`.

## 2. papel (papel recortado em camadas com luz)
- **Quando:** jornada, história de cliente, marca pessoal. **Não:** dado preciso, interface, tom frio corporativo.
- **Paleta:** escada de 5 camadas da marca até o fundo (`PAPEL.paleta("noite"|"dia")`); luz âmbar atrás das camadas; creme pro papel claro.
- **Tipo:** Instrument Serif (itálico na palavra-chave, na cor da marca) em faixas e placas de papel.
- **Textura:** fibra (soft-light) em toda folha, borda cortada à mão com luz e sombra de corte, sombra que cresce com a profundidade.
- **Movimento:** camadas sobem com mola; coisas que nascem andam em degraus de 12 qps (`degrau`); placas abrem na dobradiça (`PAPEL.abre`); câmera com paralaxe.
- **Entrega IA:** canto arredondado onde devia ser reto (use `reto`); luz chapada sem cintilar; placas que aparecem por fade.
- **API:** `PAPEL.palco(sel, montar(P,W,H) => sprites, desenha(g,t,P,S,W,H), {modo, de, ate})`, `folha`, `poe`, `luz`, `corta`, `reto`, `morros`, `camera`, `paralaxe`, `segue`, `abre`. Peças: `palco`, `camada`, `placa`, `faixa`.

## 3. nanquim (nanquim e aguada oriental)
- **Quando:** reflexão, frase de autoridade, calma. **Não:** lista, dado, interface, energia alta.
- **Paleta:** papel `#F2ECDE` puxado do `--bg`; tinta em 5 tons (.96 / .82 / .60 / .34 / .16); **a marca só no selo** (nunca aguada vermelha, nunca texto vermelho).
- **Tipo:** Instrument Serif itálico, cor de tinta, no vazio.
- **Textura:** fibra de papel; 60 a 80 % do quadro vazio.
- **Movimento:** as coisas são PINTADAS na ordem do desenho (`traco` com p 0..1); aguada em 3 passadas; névoa subindo; selo entra carimbado (`carimba`). Nunca dissolve.
- **Entrega IA:** traço de largura constante (vetor); montanha recortada sem aguada; quadro cheio; selo em toda cena.
- **API:** `NANQUIM.palco(sel, (g,t,W,H) => {...}, {de, ate})`, `traco(g, pts, p, {larg, tom, perfil: cheio|agulha|lamina, cerdas})`, `aguada(g, poly, a, {forca, tremor})`, `nevoa`, `montanha`, `carimba`. Peças: `palco`, `titulo`, `vertical`, `selo`.

## 4. terminal (terminal retrô CRT)
- **Quando:** automação, IA, código, bastidor técnico, "rodei e deu isso". **Não:** público leigo sem contexto, emoção, produto físico.
- **Paleta:** UM fósforo derivado de `--dest` (ou `data-fosforo="ambar"|"verde"`) carrega tudo; segunda cor no máximo uma vez (a linha invertida).
- **Tipo:** VT323 grande (96 a 120 px). Texto pequeno em tela grande é o erro número 1.
- **Textura:** scanline, bloom por text-shadow, cintilação por quadro, faixa de varredura, vidro curvo.
- **Movimento:** tubo liga (ponto, linha, tela); digita em cps; linhas aparecem SECO; barras ASCII enchem em células; troca de tela é corte seco (`limpa`). Nunca crossfade.
- **Entrega IA:** fonte mono moderna em vez de fósforo; fade entre linhas; cursor piscando sem ninguém digitando; duas cores brigando.
- **API:** `TERM.liga(sel, t)`, `TERM.tubo(sel)`, `TERM.linhas()`, `TERM.limpa(sel, t)`, `TERM.desliga`. Peças: `tela`, `comando(lid, texto, de, cps)`, `linha(lid, html, em)`, `barra(bid, rotulo, de, ate, largura, fim)`, `gigante`.

## 5. azulejo (azulejo e mosaico)
- **Quando:** cultura, comida, viagem, artesanal, abertura com padrão. **Não:** tecnologia, dado, interface.
- **Paleta:** vidrado branco `#F3EFE6`; o padrão pintado na cor da marca (o "cobalto" dela); rejunte puxado do `--bg`; texto da cartela na marca escurecida.
- **Tipo:** Instrument Serif dentro da cartela lisa, subtítulo Geist espaçado.
- **Textura:** cada peça diferente (espessura ±9 %, matiz), grisalha na borda, craquelê, faixa de brilho de até 20 % do quadro.
- **Movimento:** as peças ACENDEM por distância de um ponto (barro vira vidrado com lampejo); moldura da cartela pintada em volta; faixa de brilho cruza no fim.
- **Entrega IA:** padrão vetorial idêntico em todas as peças; aparecer por fade; brilho em tudo.
- **API:** `AZULEJO.parede(sel, {tam, origem:[x,y], t0, passo, cartela:[c0,r0,c1,r1], faixa:[t0,t1], biscoito, de, ate})`. Peças: `palco`, `cartela(cid, titulo, x, y, w, h, sub)` (alinhe a cartela às peças: com `tam` 180 em 1920x1080, coluna c começa em `-120 + c*180` e linha r em `-90 + r*180`).

## 6. vidro (vidro escuro premium, keynote)
- **Quando:** lançamento, preço, número-herói, produto. **Não:** história afetiva, tutorial longo.
- **Paleta:** base `#0A0B0F` com 3 % da marca; uma luz fria a 8 %; grade de 48 px a 3,2 %; vinheta 55 %. **A cor da marca SÓ no que é o produto** (número, palavra-produto, orbe atrás dele).
- **Tipo:** Inter Tight 800 cromado (degradê de metal) no título; Geist Mono espaçado nos rótulos; número tabular.
- **Textura:** painel de vidro (borda 1 px a 8 %, fio de luz em cima a 7 %), grão 6 a 8 %.
- **Movimento:** revela POR LUZ (`VIDRO.luz`: sai do escuro), entradas de 0,2 a 0,3 s, número embaralha e trava com estalo, brilho de vidro cruza uma vez, a luz do fundo passeia.
- **Entrega IA:** glassmorphism colorido em tudo; neon roxo; acento em cinco lugares; fade de opacidade solto.
- **API:** `VIDRO.luz(sel, t)`, `VIDRO.embaralha(sel, "R$ 1.500", t0, t1)`, `VIDRO.brilho(sel, t)`, `VIDRO.anda(sel, de, ate, t0, t1)`. Peças: `palco`, `orbe`, `painel(pid, html, x, y, w, h)` (filhos posicionados por left/top), `titulo` (**palavra** = produto).

## 7. pontos (pontos procedurais)
- **Quando:** abertura, vinheta, fundo vivo atrás de uma frase, transição de bloco. **Não:** explicar processo (o fundo vira ruído), cena com muito texto.
- **Paleta:** rampa quantizada de 6 faixas derivada de `--dest` (quase preto tingido, marca escura, marca, realce quase branco). Rampa contínua parece software.
- **Tipo:** Geist 500 grande e nítido por cima; mono pra linha de apoio; letreiro em matriz de pontos pro número.
- **Textura:** canvas 320x180 esticado com máscara de pontos de 6 px; véu escuro no centro pra o texto ler.
- **Movimento:** relevo voando / ondas / campo (`modo`), profundidade de campo (`PONTOS.foco`), tranco no tempo forte (`PONTOS.tranco`). Base: `acervo/pessoal/core-dots`.
- **Entrega IA:** texto pequeno no meio do campo; rampa suave; fundo parado.
- **API:** `PONTOS.fundo("#<pid>-bgc", {modo, velocidade, inicio, de, ate})`, `foco`, `tranco`, `letreiro`. Peças: `palco`, `titulo` (**palavra**), `letreiro`.

## 8. suico (editorial suíço)
- **Quando:** dado, tese, manifesto, lista, comparação. **Não:** emoção quente, produto físico, cena sem texto.
- **Paleta:** papel `#EAE9E5`, tinta `#111`, **a marca como único sinal** (uma palavra, um bloco).
- **Tipo:** Inter Tight 800 enorme, entrelinha apertada, alinhado à esquerda na grade de 12 colunas (margem 96, calha 24). Numeral gigante 900.
- **Textura:** nenhuma. Proibido degradê, brilho, sombra, grão, mola e fade.
- **Movimento:** só duas curvas: `SUICO.corte` = cubic-bezier(.7,0,.2,1) e linear. Texto sobe de baixo da linha de base (`revela`), a faca corta a página, o numeral sobe em degraus (`degraus`), bloco de cor abre de um canto.
- **Entrega IA:** centralizar tudo; mola elástica; sombra no texto; três cores de destaque.
- **API:** `SUICO.revela(".l", t)`, `some`, `faca`, `bloco`, `degraus(sel, ["0","1"], t0, passo)`. Peças: `palco(pid, html, guias)`, `texto(tid, linhas, col, span, top, "g"|""|"p")`, `numero`, `faca`, `bloco`, `col(c)`, `larg(n)`. A grade assume 1920 de largura (vertical: ajuste `LARGURA`, `MARGEM`).

## 9. blueprint (prancha técnica)
- **Quando:** método, arquitetura, plano, "como foi construído", antes do produto pronto. **Não:** emoção, lifestyle.
- **Paleta:** só azul e branco (azul de cópia; se a marca já é azul, puxa dela). **A marca entra UMA vez, no carimbo.**
- **Tipo:** Geist Mono nos rótulos e cotas; Geist no título; legenda técnica no canto.
- **Textura:** fbm de cópia heliográfica, grade 24/120 px, marcas de dobra, vinheta.
- **Movimento:** desenha NA ORDEM DE PRANCHETA: eixo, contorno, detalhe, hachura, cota, balão, rótulo (o motor ordena sozinho). Espessura `lw = w * zoom^0.65` (não engorda com zoom). Carimbo estala no fim.
- **Entrega IA:** linhas todas da mesma espessura; tudo aparecendo junto; cor fora do azul; cota sem seta.
- **API:** `BLUEPRINT.desenho(sel, itens, {inicio, fim, de, ate, camera, seed})` (inicio/fim = quando o desenho acontece; de/ate = janela do canvas) com itens `eixo{a,b}`, `contorno|linha{pts}`, `retangulo{x,y,w,h}`, `circulo{x,y,r}`, `detalhe{pts}`, `hachura{x,y,w,h,ang,passo}`, `cota{a,b,off,texto}`, `balao{x,y,n,de}`, `rotulo{x,y,texto,tam,alinha}` (t0/t1 opcionais), `BLUEPRINT.carimba`. Peças: `palco`, `titulo`, `legenda`, `carimbo`.

## 10. synthwave (neon anos 80)
- **Quando:** evento, música, hype, nostalgia, chamada de festa/lançamento barulhento. **Não:** tema sério, finanças, saúde, B2B sóbrio.
- **Paleta:** céu índigo puxado da matiz da marca; DOIS neons (a marca saturada e o complemento girado 150 a 180°); sol amarelo, marca, magenta.
- **Tipo:** Inter Tight 800 itálico cromado (degradê `#e8f6ff → #7fc8ff → #fff | #3a2a7a → #ff6aa0 → #ffd08a`); letreiro neon em Instrument Serif itálico.
- **Textura:** scanline leve, grão, brilho do horizonte, estrelas com semente.
- **Movimento:** grade corre (linhas em `y = HZ + f*h/z`), sol nasce listrado, neon LIGA em degraus de 12 qps piscando (`SYNTH.liga`), varredura de luz ~1 s no cromado (`SYNTH.varre`).
- **Entrega IA:** roxo e rosa genéricos ignorando a marca; neon que só faz fade; título chapado sem cromo.
- **API:** `SYNTH.cena(sel, {horizonte, velocidade, sol:[x,y,r], nasce:[t0,t1], montanhas, giro, de, ate})`, `liga`, `varre`. Peças: `palco`, `titulo`, `neon`, `mono`.

---

## Componentes de interface (`ui/`)
Os que mais aparecem nos pacotes de prompt de motion de UI, com a animação que já é padrão de mercado. Tamanho de vídeo (1080p). Tema claro; `tema="escuro"` (ou `.ui-escuro` num pai) troca a pele. Acento = `--dest`.

| Peça | HTML (Python) | Animação (anima.js) | O que faz |
|---|---|---|---|
| toggle | `ui.toggle(id, x, y, rotulo)` | `UI.toggle("#id", t, {desliga})` | a ponta da frente estica, anda esticada, a de trás alcança (duas molas); trilho vira a marca |
| pílula de status | `ui.pilula(id, x, y, meta="main · 42s")` | `UI.pilula("#id", [[t, "construindo"], [t2, "no-ar"]])` | Na fila / Construindo (anel pulsa) / No ar (estouro) / Erro; texto troca com desfoque de 12 px |
| botão com estado | `ui.botao(id, x, y, texto, final, largura)` | `UI.botao("#id", t_clique, t_sucesso)` | aperta, vira círculo (morph .45,0,.15,1), spinner, verde + check riscado, volta com o texto final |
| progresso | `ui.progresso(id, x, y, rotulo, final)` | `UI.progresso("#id", t0, t1)` | enche com hesitação realista, brilho correndo, % tabular, no 100 % troca rótulo e fica verde |
| toast | `ui.toast(id, x, y, titulo, texto, icone)` | `UI.toast("#id", t, {de: "cima"|"baixo", sai})` | entra com mola, ícone estala 0,12 s depois, check risca; o fechamento clássico de cena |
| player | `ui.player(id, x, y, titulo, artista, total)` | `UI.player("#id", {play, pausa, de, vel, scrub: [t, destino]})` | play vira pause (polígonos que se transformam), barra corre, equalizador na capa, arraste com mola |
| cursor | `ui.cursor(id)` | `UI.cursor("#id", [{t, x, y, clique}])` | anda por transform com ease de mão, clique encolhe e solta + anel |

Mais: `UI.entra(sels, t)` (sobe 40 px com mola, escalonado em 3 quadros), `UI.troca(sai, entra, t)` (troca de conteúdo padrão).
Números de mercado: mola de forma = `M.estalo` (amortecimento ~0,72, assenta em 0,35 s), câmera = sem overshoot, troca de conteúdo = 12 px de desfoque + 0,15 s, morph = 0,8 s em cubic-bezier(.45,0,.15,1), escalonamento 2 a 4 quadros.
Ícones de toast: `check`, `sino`, `dinheiro`, `raio` (ou SVG próprio).
**Cursor dentro do mesmo contêiner que leva zoom** (ex.: `#mesa`): assim ele herda a escala e as coordenadas batem.

## Pegadinhas
- **Canvas só desenha na própria janela:** passe `{de, ate}` em todo `palco/tela/fundo/parede/cena/desenho` quando houver várias cenas. Sem isso, cada canvas desenha no vídeo inteiro (render lento).
- **Nada de CSS transition, `requestAnimationFrame`, `Math.random` ou `Date.now`.** Tudo pela timeline (`EST.quadro`), acaso com semente.
- **Posição animada por transform** (`x`, `y`, `scale`), nunca `left/top` (trava no pixel; o checador acusa).
- **Máscara de texto:** com entrelinha apertada, comece em `yPercent: 130` (105 deixa ascendente vazando).
- **Texto empilhado escondido** (estados que trocam no mesmo lugar): esconda com `autoAlpha: 0`, senão o checador acusa sobreposição.
- **Cor de texto sobre papel claro:** a marca pura raramente passa 3:1; escureça 10 a 15 % (o suíço já faz).
- Filhos de painel/componente precisam de contêiner posicionado (`position: relative`), senão o `%` mede o avô.
- `hyperframes check` precisa terminar sem ✗. Rode `montar.py --checar` antes de qualquer render.

## Custo de render (rascunho 1080p num Mac M-series, aprox.)
| Estilo | Peso | Por quê |
|---|---|---|
| suico, vidro, ui | leve | DOM + CSS |
| terminal, synthwave, azulejo, nanquim | médio | canvas simples ou muito text-shadow |
| papel, blueprint | médio | sprites com fibra (montados uma vez) + composição por quadro |
| isometrico, pontos | pesado | ordenação isométrica / 57 mil pixels por quadro |
Catálogo de 20 s com os 10: ~3 a 4 min em rascunho.

## Testes que provam
- `estilos-isometrico`, `estilos-papel`, `estilos-terminal`: a MESMA micro cena de 6 s ("do zero ao primeiro cliente") em 3 estilos.
- `estilos-catalogo`: os 10 estilos, 2 s cada; `estilos-folha.jpg` = um quadro de cada.
- `estilos-ui`: os 7 componentes contando a mesma história (9 s).
Vídeos em `~/Movies/testes-motion/modulos/estilos/`. Crítica em `review_log.md` de cada teste.

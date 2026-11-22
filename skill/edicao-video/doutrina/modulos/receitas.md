# Módulo RECEITAS (vídeo de lançamento e promo)

Receita fechada em vez de inventar a estrutura a cada pedido. Cada receita é cena a cena, com duração em BATIDAS
(liga com o módulo batida: `R.plano(...)`). Origem: repo 10 do vídeo do Matt Penny (video-shotcraft, Apache-2.0:
cartas de plano, arco de energia, regras de ritmo), reescrito pro kit. Ver `studio-hf/kit/modulos/receitas/NOTICE`.

## Quando usar
Motion solto com começo, meio e fim: promo, lançamento, publi sem fala, vinheta, peça de produto. Também como
"esqueleto" de um trecho dentro de um vídeo maior (só a receita `trio-recursos` ou `prova-numeros`).

## Quando NÃO usar
- Cena encomendada pela edicao-video (pauta com fala): lá quem manda é a fala; receita só se a pauta pedir a estrutura.
- Pra empilhar receitas sem arco: um vídeo é UM arco de energia (baixo → herói → alternando → pico/assinatura).

## Como chamar
```python
from kit.modulos.batida.ritmo import Ritmo
from kit.modulos.receitas.catalogo import RECEITAS, plano
from kit.modulos.receitas import modelos as RC
R = Ritmo.do_video(v); RC.usar(v)                       # CSS + JS dos modelos
cenas = plano("revelacao-heroi", R, de=R.forte(0))       # {papel: (de, ate)} nas batidas
v.cena("heroi", 0, fim, RC.revelacao_heroi(meu_html, cenas, largura=1240, altura=720, R=R, macros=[(38, 27, 2.5), (86, 47, 2.2)],
                                            linha="Seu caixa, <em>em tempo real.</em>")
                        + RC.trio_recursos([(RC.icone("sync"), "Concilia sozinho"), ...], em=R.entre(a, b), fecha=t), sem_saida=True)
```
`python3 studio-hf/kit/modulos/receitas/catalogo.py` lista; `--md` gera o catálogo abaixo (a fonte é o `catalogo.py`).

Modelos prontos (`studio-hf/kit/modulos/receitas/modelos.py`):
- `ambiente()`: luz antes do objeto (poço de luz, atmosfera desfocada na cor de destaque, vinheta, grão animado sem relógio).
- `revelacao_heroi(heroi, cenas, ...)`: macro no escuro com puxão de foco por tempo forte → revelação no drop (recua com um quique, flash curto, borda de luz, sombra de contato) → brilho especular uma vez + linha por máscara.
- `trio_recursos(itens, em, fecha, ...)`: cards sólidos nascem do herói (um por batida), herói recua e desfoca (profundidade), um aceso por vez, voltam pro herói.
- `icone(nome)`: ícones de traço genéricos (check, grafico, sino, raio, cadeado, relogio, sync, estrela). Ferramenta real = `P.logo` oficial.

## Regras que valem pra toda receita
- **Um protagonista no começo.** A primeira cena tem UM objeto e uma ação completa.
- **Uma técnica protagonista só uma vez** por vídeo (o recuo de macro, o flash, a contagem): repetir vira tique.
- **Segurar depois de resolver:** marca resolvida ≥1 s; informação lida = 0,3 s por palavra + 1 s.
- **Um brilho especular por herói, uma vez.** Nada de glow em loop.
- **Texto lido ≥5% da altura do quadro** (54 px em 1080p; 96 px no reels 1920). Interface do produto pode ser menor (é cenário).
- **Comprimir sem mudar a ordem:** num promo de 10 s as fases encolhem (8 → 2 batidas), mas o drop continua na revelação e a marca continua no fim com hold.
- Energia: alternar trecho cheio e trecho calmo; o mais denso (prova, demo) antes do fim, nunca no começo.

## Pegadinhas
- O `rc-cam` escala pela origem do último macro até a revelação assentar; depois volta pro centro sozinho. Se animar a câmera do herói no `anima.js`, anime DEPOIS de `revelacao + 0,45 s`.
- Texto que entra por máscara fica invisível fora da vez (`autoAlpha`), senão o `check` acusa texto escondido.
- Cards por cima do herói: o texto do card leva `data-layout-allow-overlap` (o modelo já põe; o check exige no próprio bloco de texto).
- Fundo escuro do teste: tokens trocados no `estilo.css` (`#root { --bg ... }`). Pra branding claro, `ambiente()` continua funcionando (a luz é branca a 16%, quase invisível no claro: aí use o `glow` do kit).
- Com o módulo `luz` ligado (`luz.liga(v)`), use `ambiente(grao=False)` e `revelacao_heroi(..., grao=False)`: o grão e a vinheta já vêm da luz (dobrar suja a imagem).
- Classe do `P.roll` não pode repetir a classe do contêiner (o CSS do contêiner quebra o rolo).

## Custo
HTML/CSS/GSAP puro: render de 10 s em 1080p ~20 s de rascunho. Os `filter: blur` grandes (atmosfera, puxão de foco) são o que pesa; não empilhe mais que 3 por quadro.

## Catálogo
### 1. Revelação do herói (`revelacao-heroi`, 16 batidas) · **implementada:** `modelos.revelacao_heroi()`
Quando: lançamento de UM produto, recurso ou tela; trilha com drop ou subida clara. Não: lista de recursos (use trio-recursos); vídeo sem trilha forte; fala contínua por cima.

| cena | batidas | energia | o que se vê | ação herói | na música | módulos |
|---|---|---|---|---|---|---|
| antecipacao | 8 | baixa | macro do herói no escuro, luz de recorte varrendo; 2 detalhes diferentes | o detalhe que só o produto tem (o número, a curva, o botão) | troca de detalhe no tempo forte; nada no contratempo | luz, estilos |
| revelacao | 4 | pico | câmera recua do macro pro herói inteiro, que assenta com um único quique | o herói inteiro, grande, no centro | impacto NO drop (único impacto de quadro inteiro da receita) | luz, tres |
| segura | 4 | alta | herói parado e legível, um brilho especular passa uma vez; nome entra por máscara | ler o produto | nome no 3º tempo; nada pulsando | luz |
- A antecipação nunca mostra o herói inteiro: o drop é a primeira vez.
- Sem drop na trilha: Ritmo.inicio_para(trilha, alvo, 'forte', n) e o impacto vai num tempo forte de energia alta.
- Cartas do shotcraft: spotlight-hero-card, crash-zoom-punch, light-play-moves (sheen).

### 2. Trio de recursos (`trio-recursos`, 8 batidas) · **implementada:** `modelos.trio_recursos()`
Quando: mostrar 3 recursos de um produto já apresentado, rápido e com hierarquia. Não: mais de 3 recursos (use grade-recursos); recurso que precisa de demonstração (use demo-fluxo).

| cena | batidas | energia | o que se vê | ação herói | na música | módulos |
|---|---|---|---|---|---|---|
| nascem | 3 | alta | os 3 recursos saem do herói, um por batida, cada um com ícone real e 2 a 3 palavras | o recurso da vez (os outros já assentados, menores) | um por batida a partir do tempo forte | estilos |
| destaque | 3 | alta | câmera passeia: cada recurso cresce e acende quando é o da vez | um recurso aceso por vez | troca de destaque na batida | - |
| fecha | 2 | alta | os 3 voltam pro herói (ou viram a próxima cena) | o herói de novo | volta no tempo forte seguinte | - |
- Entradas diferentes por recurso ou a mesma nascendo do herói: nunca 3 fades iguais (A2).
- Texto do recurso ≥ 5% da altura do quadro (54 px em 1080p).
- Cartas do shotcraft: doc-park-left-pill-deal, card-stack, list-reveal.

### 3. Antes e depois (`antes-depois`, 12 batidas)
Quando: transformação visível: foto, layout, código, planilha, áudio. Não: quando a diferença não aparece em 1 quadro parado.

| cena | batidas | energia | o que se vê | ação herói | na música | módulos |
|---|---|---|---|---|---|---|
| antes | 4 | media | o ANTES inteiro, cru, um pouco sem cor | o problema legível | entra no tempo forte | estilos |
| varredura | 4 | alta | o divisor cruza a tela: rápido no começo, devagar no fim; o DEPOIS revela por trás | a linha do divisor | começa no tempo forte, assenta no próximo | luz |
| depois | 4 | alta | o DEPOIS inteiro, com um detalhe aproximado | o ganho | zoom no detalhe no 3º tempo | - |
- Cartas do shotcraft: before-after-slider-scrub.

### 4. Contagem regressiva (`contagem`, 12 batidas)
Quando: lançamento com data, abertura de evento, vinheta de estreia. Não: promo de produto sem data (vira enfeite).

| cena | batidas | energia | o que se vê | ação herói | na música | módulos |
|---|---|---|---|---|---|---|
| numeros | 6 | media | 3, 2, 1 gigantes, um por batida (ou um por compasso em trilha lenta), cada um saindo diferente | o número da vez | um número por batida; o último puxa a respiração | estilos, fisica |
| respira | 2 | baixa | meio segundo de quase nada: luz apagando | o vazio antes | no respiro da trilha, se houver | luz |
| estreia | 4 | pico | o produto ou a data explode na tela | o que estreia | impacto no drop | luz, fisica |
- Cartas do shotcraft: countdown-arc-scatter, trailer-grammar-moves.

### 5. Prova em números (`prova-numeros`, 12 batidas)
Quando: resultado mensurável: usuários, faturamento, tempo economizado, estrelas. Não: número inventado ou sem fonte (V2 do anti-IA).

| cena | batidas | energia | o que se vê | ação herói | na música | módulos |
|---|---|---|---|---|---|---|
| numero-1 | 4 | alta | número gigante rolando até o valor, com o rótulo de 2 palavras embaixo | o número | termina de rolar no tempo forte | tres, estilos |
| numero-2 | 4 | alta | segundo número nasce do primeiro (mesmo lugar, outro valor) | o número | idem | - |
| numero-3 | 4 | pico | o maior número por último, com o objeto 3D que ele mede (pilha de notas, barra) | o maior número | impacto no tempo forte de energia mais alta | tres, fisica |
- Número rola, não troca (doutrina). Em trecho curto, degraus.
- Valor e fonte reais; mostre onde o número vive (painel, print).
- Cartas do shotcraft: chart-live-moves, gauge-readout-moves, score-slam.

### 6. Depoimento (`depoimento`, 12 batidas)
Quando: prova social: frase de cliente, aluno, review de loja. Não: trecho de energia alta da trilha (depoimento pede leitura); frase com mais de 14 palavras.

| cena | batidas | energia | o que se vê | ação herói | na música | módulos |
|---|---|---|---|---|---|---|
| foto | 2 | media | avatar real + nome + cargo chegam | a pessoa | no tempo forte | - |
| frase | 8 | media | a frase entra inteira por máscara (nunca letra a letra) e fica parada pra leitura | a frase, 1 trecho em destaque | entra no forte; o destaque acende 2 batidas depois | estilos |
| selo | 2 | media | estrelas ou logo da empresa assentam | a prova | na batida | - |
- Tempo de leitura: 0,3 s por palavra + 1 s; se não couber nas batidas, a frase encolhe, não o tempo.
- Cartas do shotcraft: paper-title-card, marker-underline-title.

### 7. Demo de fluxo (`demo-fluxo`, 14 batidas)
Quando: mostrar o produto sendo usado: 3 passos de um app com cursor real. Não: app que não existe ou interface inventada (use print real).

| cena | batidas | energia | o que se vê | ação herói | na música | módulos |
|---|---|---|---|---|---|---|
| passo-1 | 4 | media | janela do app, cursor vai ao primeiro controle e clica | o controle | clique na batida; câmera aproxima no 3º tempo | - |
| passo-2 | 4 | alta | a tela reage (lista filtra, card abre) | a reação | a reação cai no tempo forte | - |
| passo-3 | 4 | alta | resultado final com check | o resultado | check na batida | - |
| respiro | 2 | media | zoom volta, tela inteira legível | ler o resultado | segura | - |
- Ação de arrastar ≥1,2 s (doutrina). Cursor anda entre batidas; o CLIQUE é que cai nela.
- Cartas do shotcraft: cursor-flyover, type-and-filter, segmented-thumb-hero.

### 8. Logo final (assinatura) (`logo-final`, 8 batidas)
Quando: fim de todo promo, vinheta e publi. Não: meio do vídeo.

| cena | batidas | energia | o que se vê | ação herói | na música | módulos |
|---|---|---|---|---|---|---|
| chega | 4 | alta | o último objeto do vídeo vira a marca (transição por portador) | a marca | a marca assenta no tempo forte | luz |
| assina | 4 | media | nome + frase curta; hold parado ≥1 s; luz respira uma vez | ler a marca | frase no 3º tempo; fim no último tempo forte antes do fade da trilha | - |
- Hold mínimo de 1 s com a marca resolvida (shotcraft R1).
- A trilha fecha junto: corte o vídeo no tempo forte.
- Cartas do shotcraft: logo-shrink-wordmark-lockup, ui-to-brand-morph, outro-group-photo-launch.

### 9. Abertura de marca (`abertura-marca`, 8 batidas)
Quando: vinheta de canal, começo de publi, abertura de série. Não: reels com fala no primeiro segundo (o gancho é a fala).

| cena | batidas | energia | o que se vê | ação herói | na música | módulos |
|---|---|---|---|---|---|---|
| desenha | 4 | baixa | a marca se desenha (traço, máscara ou partes que se encaixam) | a marca nascendo | termina de desenhar no tempo forte | estilos, luz |
| segura | 4 | media | marca parada, luz passa uma vez; sai entregando pro primeiro objeto do vídeo | a marca | sai no tempo forte | - |
- Cartas do shotcraft: brand-ink-open, letterspace-materialize, stroke-segment-build.

### 10. Problema → solução (`problema-solucao`, 16 batidas)
Quando: produto que resolve uma dor clara (bagunça, demora, erro). Não: quando a dor não dá pra mostrar em imagem.

| cena | batidas | energia | o que se vê | ação herói | na música | módulos |
|---|---|---|---|---|---|---|
| caos | 8 | media | a dor em imagem: abas demais, notificações empilhando, planilha quebrada | o acúmulo | elementos entram no CONTRATEMPO (incômodo de propósito) | fisica |
| silencio | 2 | baixa | tudo congela e escurece | o vazio | no respiro/quebra da trilha | luz |
| solucao | 6 | pico | o produto limpa a tela (o caos é varrido ou vira o produto) | o produto | impacto no drop; daí em diante tudo no tempo forte | luz, fisica |
- Única receita em que se usa o contratempo de propósito: o caos não respeita a batida; a solução sim.
- Cartas do shotcraft: rhythm-interrupt-moves, transition-hidden-cut.

### 11. Grade de recursos (bento) (`grade-recursos`, 12 batidas)
Quando: produto com 4 a 9 recursos; visão geral antes de aprofundar em um. Não: quando cada recurso precisa ser lido (vira lista de slides).

| cena | batidas | energia | o que se vê | ação herói | na música | módulos |
|---|---|---|---|---|---|---|
| acende | 8 | alta | grade bento: cada célula acende numa batida, da maior pra menor | a célula da vez | uma por batida; a maior no tempo forte | estilos |
| mergulho | 4 | pico | câmera mergulha numa célula, que vira a próxima cena | a célula escolhida | mergulho no tempo forte | tres |
- Cartas do shotcraft: wall-reveal-moves, icon-field-colorize, mosaic-reframe.

### 12. Integrações (hub) (`integracoes`, 12 batidas)
Quando: produto que conecta outros apps. Não: menos de 3 integrações.

| cena | batidas | energia | o que se vê | ação herói | na música | módulos |
|---|---|---|---|---|---|---|
| centro | 2 | media | o produto no centro | o produto | no tempo forte | - |
| conecta | 8 | alta | logos oficiais chegam em volta, um por batida; a linha nasce DEPOIS do logo | o logo da vez | logo na batida, linha no contratempo seguinte | luz |
| pulso | 2 | pico | um pulso de luz corre por todas as linhas ao mesmo tempo | a rede viva | no tempo forte (impacto se for o drop) | luz |
- Logo oficial na cor original (doutrina). Fio só depois do que ele liga.
- Cartas do shotcraft: integration-hub-map, bezier-source-converge-merge, glow-flyline-moves.

### 13. Oferta e preço (`oferta-preco`, 12 batidas)
Quando: fim de publi com preço, plano, cupom, CTA. Não: vídeo de marca sem venda.

| cena | batidas | energia | o que se vê | ação herói | na música | módulos |
|---|---|---|---|---|---|---|
| plano | 4 | alta | o card do plano chega; o preço antigo risca | o preço | risco no tempo forte | - |
| preco | 4 | pico | o preço novo rola até o valor e estala | o número | estala no tempo forte | fisica |
| cta | 4 | media | botão + endereço, parados pra leitura | o CTA | entra no forte, segura | - |
- CTA ≤ 25% da peça (portões); preço real.
- Cartas do shotcraft: product-card-progressive-assemble, chip-grid-single-select-blackout.

### 14. Comparativo (`comparativo`, 16 batidas)
Quando: nós contra o jeito antigo / concorrente genérico. Não: citar concorrente real pelo nome sem autorização.

| cena | batidas | energia | o que se vê | ação herói | na música | módulos |
|---|---|---|---|---|---|---|
| colunas | 4 | media | duas colunas: o jeito antigo (apagado) e o produto (aceso) | as duas colunas | no tempo forte | - |
| linhas | 8 | alta | cada linha entra numa batida: x cinza de um lado, check do outro | o check da vez | check na batida | - |
| vence | 4 | pico | a coluna do produto cresce e a outra some | o produto | impacto no tempo forte | - |
- Cartas do shotcraft: card-flip-reveal, list-stack-press.

### 15. Montagem rápida (`montagem-rapida`, 12 batidas)
Quando: mostrar volume (muitas telas, muitos clientes, muitos templates) no trecho mais forte da trilha. Não: trilha calma; telas que precisam ser lidas.

| cena | batidas | energia | o que se vê | ação herói | na música | módulos |
|---|---|---|---|---|---|---|
| rajada | 8 | pico | uma tela por batida (ou por meia batida no fim), mesma moldura, conteúdo trocando | o volume | troca na batida; acelera pra meia batida nas 2 últimas | - |
| para | 4 | alta | a última tela fica e assenta; respiração | a tela final | assenta no tempo forte | - |
- Única receita em que quase tudo cai na batida; por isso dura no máximo 2 compassos.
- Cartas do shotcraft: beat-cut-moves, trailer-grammar-moves, page-waterfall-wall.

### 16. Lançamento de 15 s (sequência) (`lancamento-15s`, 28 batidas)
Quando: promo curto completo: abre, revela, prova, assina. Não: vídeo com fala (vira pauta da edicao-video).

| cena | batidas | energia | o que se vê | ação herói | na música | módulos |
|---|---|---|---|---|---|---|
| abertura | 4 | baixa | abertura-marca curta ou antecipação do herói | a promessa | - | - |
| heroi | 8 | pico | revelacao-heroi (revelação no drop) | o herói | drop | - |
| recursos | 8 | alta | trio-recursos | os 3 recursos | - | - |
| assinatura | 8 | media | logo-final | a marca | - | - |
- Arco de energia do shotcraft: baixo → herói → recursos alternando → pico/assinatura.
- Uma técnica só é protagonista UMA vez no vídeo (sem repetir o mesmo truque).

### 17. Lançamento de 30 s (sequência) (`lancamento-30s`, 58 batidas)
Quando: promo completo de produto com vários recursos. Não: produto com 1 recurso só (use lancamento-15s).

| cena | batidas | energia | o que se vê | ação herói | na música | módulos |
|---|---|---|---|---|---|---|
| abertura | 8 | baixa | abertura-marca | a marca | - | - |
| heroi | 12 | pico | revelacao-heroi | o herói | drop | - |
| demo | 14 | alta | demo-fluxo | o produto em uso | - | - |
| respiro | 4 | media | frase-chave sozinha (uma linha), sem efeito | a frase | no respiro da trilha | - |
| prova | 12 | alta | prova-numeros ou trio-recursos | a prova | - | - |
| assinatura | 8 | media | logo-final | a marca | - | - |
- Entre 2 trechos de energia alta, uma cena calma: alternar é o ritmo.


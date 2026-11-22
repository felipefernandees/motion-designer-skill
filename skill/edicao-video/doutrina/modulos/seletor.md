# Seletor: o que o criador pediu → estilo + módulos + receita

Antes de escrever roteiro, decidir aqui o **estilo** (um por vídeo), os **módulos** e a **receita**. Ideia do
"Skill Selector" do vídeo do Matt Penny: escolher material pronto em vez de inventar a cada pedido. Os docs de cada
módulo estão nesta pasta (`estilos.md`, `tres.md`, `luz.md`, `fisica.md`, `blender.md`, `pixel.md`, `personagem.md`,
`batida.md`, `receitas.md`).

## Passo 0: é desta skill?
- Tem vídeo GRAVADO com fala? → `edicao-video` (ela encomenda as cenas; aqui só o conteúdo delas, linha "Encomenda" no fim da tabela).
- Vídeo realista gerado por IA, thumbnail, carrossel → fora desta skill.

## As 5 perguntas (nesta ordem)
1. **Destino e formato:** 16:9 (YouTube, publi, site), vertical (reels), overlay. Muda o tamanho do texto, não a escolha.
2. **Tem trilha com pulso?** Sim → `batida` sempre (cortes no tempo forte, clímax no drop). Não → ritmo da fala ou 0,5 s por "batida".
3. **O que é o herói?** Interface real (app, site) → receitas de produto; número/resultado → `tres` (+ `fisica` na virada); objeto físico → `blender` (peça herói) ou `tres`; marca → abertura/assinatura; conceito → estilo ilustrado.
4. **Tom da marca:** decide o ESTILO (tabela de estilos abaixo). Um estilo por vídeo; série inteira no mesmo (style_guide).
5. **Onde está o impacto?** Um a três momentos no vídeo (o drop, a virada). Só ali entra o módulo caro (física, 3D herói, flash).

`luz` entra em TODO motion (preset pelo fundo): é o ganho mais barato contra o "plano, sem luz, sem textura".

## Tabela de decisão
| O criador pediu | Estilo | Módulos | Receita | Evite |
|---|---|---|---|---|
| "promo / lançamento do meu app", "vídeo do produto" | `vidro` (escuro) ou o branding claro | luz `cinema` · batida · receitas | `lancamento-15s` / `lancamento-30s` (revelacao-heroi → trio-recursos → logo-final) | herói inventado: use print/interface real |
| "anuncia esse recurso novo" | o da série do produto | luz · batida | `revelacao-heroi` + `logo-final` | lista de 5 recursos num lançamento de 1 |
| "mostra o app funcionando", "demo passo a passo" | branding claro (Apple) + `ui` do estilos | luz `sutil` · batida (se tiver trilha) | `demo-fluxo` | cursor andando na batida (o CLIQUE cai nela, o caminho não) |
| "motion de faturamento", "mostra o resultado", "cresceu de X pra Y" | `pontos` ou `vidro` | tres `barras` (`tipo: "nota" \| "moeda" \| "bloco"`, até ~8 barras) · luz `3d` · fisica `F.chuva` na virada (opcional) · batida | `prova-numeros` (3D só no maior número) | número sem fonte; gráfico com muito dado em 3D (use DOM) |
| "revela o número / a palavra grande", "1 milhão de..." | `vidro` ou `synthwave` | tres `particulas` (galáxia que vira o texto) · luz `3d` · batida (forma assenta no drop) | trecho `revelacao` da `revelacao-heroi` | partícula de enfeite (A3): só quando a palavra É o herói |
| "logo em 3D", "apresenta a marca como produto" | escuro com poço na cor do logo | tres `logo` (SVG extrudado, um brilho só) · luz `3d` · batida | `logo-final` ou `abertura-marca` | fundo claro com logo claro; texto do SVG sem virar contorno |
| "jornada", "etapas", "do zero ao lançamento" | `vidro`, `isometrico` | tres `galeria` (voo por cards) · luz · batida (um card por tempo forte) | trecho de qualquer receita | card com texto longo dentro do 3D |
| "antes e depois", "transformação" | o da marca | luz · batida | `antes-depois` | diferença que não aparece num quadro parado |
| "depoimento", "print de cliente", "review" | `papel` ou `suico` | luz `papel`/`sutil` | `depoimento` | trecho de energia alta da trilha (depoimento pede leitura) |
| "comparativo", "nós x o jeito antigo" | `suico` | luz · batida | `comparativo` | concorrente real pelo nome |
| "integra com X, Y, Z" | `vidro` | luz · batida | `integracoes` | fio antes do logo; logo fora da cor original |
| "preço", "oferta", "cupom", "CTA no fim" | o da peça | luz · fisica (estalo do preço, opcional) | `oferta-preco` | CTA > 25% da peça |
| "vinheta do canal", "abertura", "intro" | o da marca: `suico`, `papel`, `nanquim`, `synthwave` | batida · luz | `abertura-marca` (+ `logo-final`) | título centralizado sobre degradê (A1) |
| "mostra que tem MUITO" (templates, clientes, telas) | o da peça | batida (meia batida no fim) | `montagem-rapida` | mais de 2 compassos de rajada |
| "dor → solução", "acabou a bagunça" | o da marca | fisica (o caos cai/empilha) · luz · batida | `problema-solucao` | caos que não dá pra ler como dor |
| "contagem regressiva", "estreia dia X" | `synthwave`, `suico` | batida · luz `noite` · fisica (opcional) | `contagem` | contagem sem data (vira enfeite) |
| "visão geral dos recursos" (4 a 9) | `isometrico` ou `vidro` | luz · tres (mergulho, opcional) · batida | `grade-recursos` | ler cada célula (vira slide) |
| "explica esse conceito / processo" (aula, YouTube) | `nanquim`, `blueprint`, `isometrico`, `papel` | luz `sutil`/`papel` | sem receita de promo: 1 ação herói por cena (doutrina) | trilha mandando no corte de uma explicação |
| "coisa de dev", "terminal", "código rodando" | `terminal` | luz `noite` · batida | `demo-fluxo` com terminal | cursor piscando em toda frase (tique) |
| "uma coisa leva à outra", "tudo desmorona", "chove dinheiro", "o acaso vira padrão" (CAUSA E EFEITO) | o do vídeo | fisica: `F.dominos`, `F.torre`, `F.chuva` (moedas/ícones), `F.galton` · luz · batida (impacto no drop) | o trecho da virada de qualquer receita (4 a 8 s) | física pra enfeitar; mais de uma cena de física por vídeo curto; Galton como gráfico de dados |
| "abre com o nome da marca caindo", revelação do nome | o da marca | fisica `F.dominos(v, "NOME")` (até 8 letras, sem acento) · batida | `abertura-marca` | nome longo ou com acento |
| "peça herói de publi", "produto explodido", "maquete", "prédio comparando números" | `vidro`/neutro | blender: `B.heroi` (objeto com logo/texto), `B.explodido` (peças abrindo + `B.rotulos`), `B.comparacao` (colunas 3D) e `B.camada(v, r, de=...)` por cima da cena · luz · batida | `revelacao-heroi` com o render como herói | Blender em cena comum (lento); rótulo do 3D fora do `B.rotulos` (não acompanha o objeto) |
| "explica como acontece" um FENÔMENO (raio, vulcão, chuva, cometa) | pixel puro | pixel (cenário + efeito + `passo()` preso ao objeto) · batida se tiver trilha | sem receita de promo: um passo por leitura, golpe de 0,2 s e nome segurando 1,5 s | número fino, tabela, interface real em pixel |
| "retrô", "gamer", "subiu de fase", "conquista", fogos/clima de estreia | pixel puro ou `synthwave` | pixel (fogos, aurora, explosão com semente) · personagem (se houver mascote) · batida | `abertura-marca`, `contagem` ou cena de clima | pixel e UI vetorial no MESMO quadro; marca sóbria sem perguntar |
| "com o meu mascote", "personagem reagindo ao resultado", "vinheta fofa", capítulo com reação | cenário de papel do personagem (ou `papel`) | personagem (emoção com antecipação, olhar no alvo, reage a card/gráfico; modo sprite com o mascote do criador) · batida | `antes-depois` com sentimento, `abertura-marca` fofa, ou cena de dado com reação | peça premium sóbria; personagem segurando placa com texto; 2+ personagens atuando no mesmo plano; Clawd fora do gancho |
| **Encomenda** (pauta da edicao-video) | o do `style_guide.md` da série | luz (só no painel/tela cheia, nunca na câmera) · batida só nas trocas em pausa da fala | nenhuma: a pauta manda | mexer em tempo da pauta; motion onde a fala não pede |

## Os estilos em uma linha (receita completa em `estilos.md`)
Chamada: `from kit.modulos.estilos import usar, ui` · `E = usar(v, "vidro")` (CSS, JS e fontes do estilo; paleta do branding) · `ui.pilula`, toggle, botão, progresso, notificação, player pros componentes de interface.
| Estilo | Cara | Bom pra |
|---|---|---|
| `isometrico` | blocos em 45° com luz e sombra | processo, sistema, visão geral |
| `papel` | papel recortado, sombra de camada | depoimento, humano, educação leve |
| `nanquim` | traço de tinta, serifa | explicação, conceito, aula |
| `terminal` | tela de terminal, fonte de pixel | dev, automação, código |
| `azulejo` | ladrilho, serifa, cor chapada | marca brasileira, editorial |
| `vidro` | escuro com vidro e luz | produto tech, SaaS, lançamento |
| `pontos` | malha de pontos, dado | número, resultado, dados |
| `suico` | grid suíço, tipo pesado | marca, vinheta, comparativo |
| `blueprint` | planta técnica azul | arquitetura de sistema, como funciona |
| `synthwave` | neon, horizonte | retrô, evento, contagem |

## Regras de combinação
- **Um estilo por vídeo.** Misturar linguagens (traço + card de vidro) não passa de 6 na crítica (`portoes.md`).
- **Um módulo caro protagonista por vídeo** (3D herói, física, Blender), no momento de impacto; o resto é DOM com luz.
- **Uma técnica protagonista só uma vez** (o recuo de macro, a chuva de moedas, o flash).
- **`batida` sempre que houver trilha com pulso**; sem trilha, as receitas valem com 1 batida = 0,5 s.
- **`luz` em tudo, preset pelo fundo:** escuro `cinema`/`noite`, claro `sutil`/`papel`, cena Three.js `3d`. Grão uma vez só: com `luz.liga(v)`, passe `grao=False` em `receitas.ambiente()` e em `revelacao_heroi()`. Onde as receitas já põem `ambiente()` (poço de luz, atmosfera, vinheta), a luz soma pouco (teste `batida-promo10 --luz`): ali ela é opcional.
- **Câmera do criador intocada (A7):** luz e estilos só no painel/tela cheia num vídeo editado.
- Pedido que não está na tabela: escolha pelo herói (pergunta 3) e pelo tom (pergunta 4), e diga ao criador qual linha usou.

## Custo de render (pra escolher com a máquina em mente)
| Camada | Custo |
|---|---|
| DOM + GSAP (estilos, receitas, batida) | baixo: 10 s em 1080p, ~20 s de rascunho |
| luz (filtro SVG + camadas) | +20 a 30% sobre o mesmo vídeo em DOM (no promo de 10 s com receitas, o rascunho nem mudou: 6,6 s) |
| fisica (Rapier assado no carregamento + three) | médio: 0,3 a 2,5 s pra assar; 6 s de dominós em 1080p ~14 s |
| tres (WebGL, 1080p entrega) | médio: barras 8 s ~21 s · logo 5 s ~10 s · partículas 6 s ~15 s · galeria 6 s ~13 s |
| pixel (canvas 320x180 ampliado) | baixo |
| personagem (Canvas 2D em resolução cheia) | médio: 6 s em 1080p ~40 s de CPU |
| blender (bpy headless → PNG com alfa → .webm VP9, cache em `assets/blender/`) | alto: minutos na 1ª vez; depois sai do cache. Só peça herói |

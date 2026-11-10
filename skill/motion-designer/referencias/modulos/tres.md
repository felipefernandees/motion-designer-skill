# Módulo TRES (3D com Three.js dentro do HyperFrames)

Cena 3D de verdade (luz de estúdio, reflexo, sombra, profundidade) dentro da composição, renderizada quadro a quadro
pela timeline pausada. Origem: repo 2 do vídeo do Matt Penny (three.js, MIT). Código em `studio-hf/kit/modulos/tres/`
(ver `NOTICE`). O pós (bloom, foco, grão) é do módulo LUZ: `referencias/modulos/luz.md`.

## Quando usar
- O objeto É o assunto e ganha com volume: número que cresce em pilhas (faturamento, alunos, vendas), logo/ícone
  apresentado como produto, revelação de número/palavra grande (galáxia que vira texto), "jornada" em etapas (voo por cards).
- Um plano 3D por vídeo, no momento herói. Em volta, o resto do motion continua DOM.

## Quando NÃO usar
- Interface, print, card de texto, lista: DOM fica mais nítido, mais leve e mais fácil de mexer.
- Gráfico com muito dado (mais de ~8 barras) ou valores que precisam de leitura fina: use o gráfico DOM.
- Fundo claro com objeto claro: o 3D vive de luz e sombra; em branco sobre branco some.
- Vídeo editado com câmera: só em tela cheia (.full), nunca sobre a pessoa.

## Como chamar
No `montar.py` (depois das cenas, antes de `v.montar()`):
```python
from kit.modulos import tres, luz
v.cena("graf", 0, 8, tres.tela("palco") + '<div class="t3-rotulos"></div>', sem_saida=True)
tres.liga(v, "cena3d.js")       # copia three + addons + presets pra assets/ e carrega o ES module da cena
luz.liga(v, "3d")               # grão DOM por cima; brilho/foco/vinheta vêm do luz3d no cena3d.js
```
`cena3d.js` (na pasta do vídeo):
```js
import { palco, fontes, THREE } from "tres";
import { barras } from "tres/barras.js";        // ou logo.js, particulas.js, galeria.js
import { pos } from "luz3d";
const p = palco("#palco", { fundo: { cor: "#07090b", poco: .13, luz: "#d8ffe9" }, fov: 30 });
p.luzEstudio({ chave: 1.5, recorte: 1.3 }); p.chao();
await fontes();                                  // SEMPRE antes de texto em canvas/rótulo
const b = barras(p, { valores: [12e3, 18e3, 27e3, 41e3, 63e3, 98e3], rotulos: ["jan","fev","mar","abr","mai","jun"] });
pos(p, "cinema", { foco: { alvo: t => b.focoEm(t) } });
p.pronto();                                      // ou p.pronto(promessa) se algo carrega assíncrono
```

**Duas ou mais cenas 3D no mesmo vídeo:** um `tres.liga(v, "cena.js", chave="nome")` por cena (o importmap sai uma vez só)
e, no js, `palco("#tela", { chave: "nome", janela: [de, ate] })`: fora da janela o canvas não redesenha (custo zero).
Fundo transparente (`fundo: null`) compõe por cima de fundo DOM, com sombra (`chao`) caindo nele. Declare a cena 3D ANTES das
cenas de texto no montar.py (camada de baixo). Exemplo: `acervo/_testes/v2-pilhas` e `v2-simbolo` (core-dots v2).

## Núcleo (`tres.js`)
- `palco(sel, o)`: renderer com `preserveDrawingBuffer`, densidade = devicePixelRatio (4K sai nítido), tom Neutral (segura a
  cor do branding), sombra macia, **luz de estúdio sem arquivo HDR** (RoomEnvironment + PMREM). `o.fundo`: cor, `{cor, poco, luz}`
  (poço de luz do estetica-premium) ou `null` (transparente). `o.ambiente` = força do reflexo.
- `p.aCada(t => ...)` move tudo em função de t; `p.depois(t => ...)` roda depois (projeção de rótulo DOM); `p.prende(el, v3)`
  prende um elemento DOM nítido num ponto 3D; `p.naTela(v3)`.
- `luzEstudio`, `chao` (só sombra + sombra de contato), `voo(p, pontos, t0, t1, olhar)`, `texturaCanvas`, `fontes`, `corCSS`,
  `MOLA` (mesmos presets M da doutrina), `mola(t, t0, M)`, `prog`, `semente` (acaso com semente).

## Presets
| preset | chamada | o que faz |
|---|---|---|
| barras | `barras(p, {valores, rotulos, tipo: "nota"\|"moeda"\|"bloco"})` | pilhas caindo com mola, uma unidade por vez; eixo, grade e valores DOM contando; herói com pop; voo + órbita lenta no fim. `focoEm(t)` pro DOF |
| logo | `logo(p, {svg, altura, cor, metal, pose})` | SVG extrudado com chanfro, verniz, luz rasante, giro de entrada com mola, UM brilho que passa, reflexo que some com a profundidade |
| partículas | `await particulas(p, {texto \| svg \| pontos, n, galaxia, t0, dur, cores})` | galáxia girando (rotação diferencial) que se monta na forma, da esquerda pra direita, em arco |
| (opções novas) | barras: `eixo:false, valoresRotulo:false, ate, corPapel, fonteNota, margem, orbita` · partículas: `origem(i,R)`, `ordem:"acaso"`, `coresPontos`, `surge` | pilhas como gancho (sem gráfico); pontos que saem de um lugar dado (ex.: o fundo) em vez da galáxia |
| galeria (voo) | `await galeria(p, {cards: [{imagem} \| {numero, titulo, texto}], cores})` | cards em profundidade, câmera costura o corredor e pousa de frente no último; `focoEm()` pro DOF |

## Receitas
- **Faturamento em pilhas** (8 s): `acervo/_testes/tres-faturamento/`. Notas verde-escuras, base emissiva no destaque,
  foco na pilha que enche, valor herói 76 px na cor de destaque.
- **Logo como produto** (5 s): `acervo/_testes/tres-logo/`. Fundo quase preto com poço na cor do logo, câmera de baixo
  aproximando, nome em DOM preso ao mundo entrando depois que o logo assenta.
- **Número grande** (6 s): `acervo/_testes/tres-particulas/`. 34 mil partículas, bloom forte (limiar .5), vinheta .5.
- **Jornada em etapas** (6 s): `acervo/_testes/tres-voo/`. 5 cards, foco com faixa 2.2, bloom suave (limiar .93) pro texto não amolecer.

## Pegadinhas
- O render NÃO dispara callbacks do GSAP: o desenho vem do `hf-seek` (com `waitUntil`), já ligado pelo `tres.js`.
  Nada de `requestAnimationFrame`, relógio ou `Math.random`: use `semente()` e funções de t.
- `InstancedMesh` e `Points` com posição calculada depois: `frustumCulled = false`, senão somem.
- Rótulo DOM: projete em `p.depois` e o `naTela` chama `camera.updateMatrixWorld()` (o Three só atualiza a câmera no render;
  sem isso o rótulo pula quando o render troca de processo).
- Texto em canvas (cards, partículas, cédulas): o canvas só usa o PESO de fonte já carregado; sem `fontes()` cai pra serifada.
- SVG do logo: texto tem que virar contorno; ponto repetido no contorno tampa o furo (o preset já limpa). Use `fill-rule="evenodd"` pra furo.
- De frente, face plana de cor única fica chapada: deixe a pose 3/4 (`pose`) e a luz rasante ligadas.
- Brilho que passa com ponto de luz forte demais lava a face: `forcaBrilho` ≤ 1 (cor clara: .7).
- Galeria: card de trás com a borda colada na do card da frente, à mesma altura, lê como UM card cortado ao meio. O preset
  calcula folga lateral mínima (20% da largura), alterna a altura e o espaço em profundidade mínimo pela rotação; material
  opaco com alphaTest (transparência ordenada por objeto pode desenhar o card de trás por cima).
- Voo com inOut cúbico deixa ~1 s parado em cada ponta: a galeria usa curva de cruzeiro e começa antes do vídeo (t0 = -.6).
- Câmera que aproxima depois do voo empurra rótulo pra fora da área segura: no barras o fim é órbita (`orbita`) + `margem`.
- Pontos aditivos em canvas TRANSPARENTE: com `AdditiveBlending` o alfa satura e cada ponto vira um quadrado preto. Use
  `CustomBlending` (One, One) e alfa = intensidade (ver `v2-simbolo/c3d_simbolo.js`).
- Vidro escuro: reflexo da sala (`envMapIntensity` alto) deixa a face cinza; fica em .1 a .4 e o volume vem de luz de ponto perto.
- Partículas aditivas somam pra branco: forma colorida pede `cores.forma` na cor e `brilhoForma` < 1.

## Custo de render (Mac desta máquina, 1080p, delivery)
barras 8 s ≈ 21 s · logo 5 s ≈ 10 s · partículas 6 s (34 mil) ≈ 15 s · galeria 6 s ≈ 13 s · logo em 4K (`--resolution 4k`) ≈ 31 s.
WebGL desliga o dedup de quadro estático: o custo é por quadro, mesmo parado. Itere com `--rascunho` e cenas de 4 a 8 s.

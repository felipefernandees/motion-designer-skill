# Módulo PIXEL (pixel art de verdade)

Palco de pixel art em canvas com grade real: resolução lógica pequena (320x180) escalada por inteiro (6x em 1080p), sem
serrilhado borrado. Paleta derivada do branding, fonte pixel com acento, cenário em camadas com paralaxe e uma biblioteca
de 244 efeitos determinísticos com semente (pixelfx, MIT). Tudo é função do tempo da timeline: o render busca quadro a
quadro e o resultado é sempre o mesmo. Origem: repo 3 do vídeo do Matt Penny (pixelfx). Ver `studio-hf/kit/modulos/pixel/NOTICE`.

## Quando usar
- **Explicação de fenômeno** (como se forma um raio, como funciona um vulcão, o que acontece num cometa): cenário +
  efeito + passos numerados presos ao objeto. É o caso mais forte do módulo.
- **Cena artística ou de clima**: abertura, vinheta, virada de capítulo, "noite de estreia", fogos de ano novo, inverno.
- **Tom de jogo**: conquista, nível, recompensa, "subiu de fase", criador com estética retrô/gamer.
- Quando o criador tem **mascote pixel** (o kit tem `mascote.*`): o cenário pixel é a casa natural dele.

## Quando NÃO usar
- Interface real de app, dado preciso, tabela, texto longo: isso é peça do kit (UI real, Apple). Pixel art não lê número fino.
- Branding sóbrio/corporativo que pediu "premium limpo": pixel muda o tom do vídeo inteiro. Pergunte antes.
- Misturado no mesmo quadro com UI vetorial nítida: escolha um mundo por cena (pode alternar entre cenas).
- Cena com mais de ~3 leituras: a grade é pequena (320x180), cabe pouca coisa legível ao mesmo tempo.

## Como chamar
`montar.py` (a cena NÃO usa a saída com blur do kit: a saída é em pixel, pelo próprio palco):
```python
from kit.modulos import pixel
v.cena("raio", 0, 6.0, pixel.tela("tela"), sem_saida=True)   # horizontal 320x180 | formato="vertical" 180x320 | "quadrado" 240x240
pixel.liga(v, "cena_pixel.js")                                 # esbuild empacota cena + motor + SÓ os efeitos importados
v.montar()
```
`cena_pixel.js` (na pasta do vídeo, ES module):
```js
import { palco, K, rand, seg, ease, bolt, forks, Rng } from "pixel";
import * as chuva from "pixelfx/fx/weather/rain.js";
const P = palco("#tela", { vinheta: 0.3 });           // P.M = cores da marca e céus tingidos por ela
P.camera([[0, 0, 0], [6, 10, 0]]);                     // [t, x, y] em px de mundo; camada com fator < 1 anda menos
P.ceu("tempestade", { horizonte: 150 });               // noite | entardecer | dia | tempestade (estrelas, lua:[x,y,r])
P.camada("montanhas", { fator: .12, base: 150, altura: 70 }).camada("chao", { fator: 1, base: 180, altura: 24 });
P.nuvem({ x: -40, y: 25, largura: 400, altura: 58, tempestade: true, cheia: true, deriva: 1.2 });
P.efeito(chuva, { x: 160, y: 190, tela: true, z: 70, zTras: 14, opcoes: { density: .4 } });
P.passo(1, "CARGAS SE SEPARAM", { de: .4, ate: 1.9, alvo: [150, 44], em: [10, 68] });
P.flash(3.8, .2, "#eef4ff", .85).tremor(3.8, 2, .35).entrada({ dur: .22 }).saida({ de: 5.6, dur: .4 });
```

## API do palco (`P`)
| Método | O que faz |
|---|---|
| `ceu(tipo, {horizonte, estrelas, lua, fator})` | céu em faixas com dither Bayer, estrelas que piscam em 12 fps, lua |
| `camada(tipo, {fator, base, altura, cor, neve, linhaNeve, janelas, grama, semente, z})` | `montanhas` (duas faces de luz + neve nos picos), `colinas`, `cidade` (janelas), `floresta`, `chao` (grama ao vento). Cor de distância puxada do céu posto antes |
| `nuvem({x, y, largura, altura, tempestade, cheia, deriva, fator, fiapos})` | cúmulo de bolhas com luz de cima, barriga escura, fiapos embaixo |
| `efeito(mod, {x, y, tela, de, ate, inicio, velocidade, semente, paleta, luz, flip, angulo, surge, opcoes, z, zTras, tras})` | qualquer efeito do pixelfx. `x,y` = origem do efeito (pé). `tela:true` = preso à tela (clima). `paleta:"marca"` ou `"sucesso"` tinge com o branding. `zTras` põe o fundo do efeito atrás de outras camadas |
| `desenho(fn(p, t, cam, P), {z, de, ate})` | desenho livre com o Painter do pixelfx (`p.px, line, rect, disc, glow, glowLine, sprite, shade, light`), em coordenada de MUNDO |
| `texto(str, {x, y, escala, fonte, alinhar, cor, contorno, sombra, de, ate, entrada})` | fonte pixel com acento (big 5x7, mini 3x5); `entrada:"letra"` digita |
| `passo(n, texto, {de, ate, alvo, em, cor})` | caixa numerada que abre em degraus, linha pontilhada até `alvo` (mundo) e mira pulsando. `em` fixa o lugar de leitura na tela |
| `camera(keys)` · `tremor(t, amp, dur)` · `flash(t, dur, cor, k)` · `escurece(t0, t1, k)` | câmera e golpes de quadro inteiro |
| `entrada / saida({tipo, de, dur, cor})` | `dissolve` (Bayer 8x8), `iris`, `persiana`. Trocam a saída com blur do kit |

Helpers exportados: `K` (core do pixelfx), `cor, rampa, marca, mix, hex, rgb, ease, seg, clamp, lerp, smooth, rand, fbm` (‑1..1), `fbm01`, `noise, Rng, bolt, forks, passo12` (tempo quantizado em 12 fps), `bayer, largura`.

## Efeitos pedidos (id do pixelfx)
| Quer | Importe | Tipo |
|---|---|---|
| fogo | `fx/fire/campfire.js`, `torch.js`, `brazier.js`, `candle.js`, `fireball.js` | loop |
| explosão | `fx/explosions/small-explosion.js`, `big-explosion.js`, `cartoon-pow.js` | uma vez (simulado) |
| faíscas | `fx/impacts/hit-spark.js`, `crit-hit.js`; ou faísca própria com `K.fly` (forma fechada) | uma vez |
| fogos de artifício | `fx/explosions/firework-rocket.js` + `firework-burst.js` (`paleta:"marca"`) | uma vez |
| chuva / neve | `fx/weather/rain.js`, `snow.js`, `blizzard.js` (`tela:true`) | loop |
| raio | `fx/lightning/lightning-strike.js`, `storm-cloud.js`; raio explicado: `bolt()+forks()` com `Rng(semente)` | uma vez / loop |
| aurora / estrelas | `fx/weather/aurora.js`, `shooting-stars.js`; estrelas fixas: `ceu("noite")` | loop |
| nuvem | `P.nuvem()` (cúmulo do motor) ou `fx/weather/clouds.js` (céu com lua) | loop |
| portal | `fx/arcane/portal.js` (`paleta:"marca"`) | loop |
Catálogo completo (23 categorias, 244 efeitos): `studio-hf/kit/modulos/pixel/vendor/pixelfx/CATALOG.md`. Prova de que todos
os pedidos rodam: `studio-hf/acervo/_testes/pixel-checagem/`.

## Receita: explicação em passos (o teste A)
1. **Uma leitura por vez.** Cada passo tem o seu fenômeno visível (cargas, líder, descarga) e só ele se mexe forte.
2. **O número fica preso ao objeto** (C3 do anti-ia): `passo()` com `alvo` no fenômeno e `em` fixo, pra o olho saber onde ler.
3. **Ação rápida, significado lento:** o golpe dura 0,2 s, o nome do passo segura 1,5 s depois.
4. **Antes do golpe, prenda a respiração:** `escurece()` 0,5 s antes, depois `flash` + `tremor` no mesmo quadro.
5. **Gancho no quadro 0:** cena já visível (entrada ≤ 0,25 s) e algo acendendo (clarão interno, faísca, estrela).
6. Cores de explicação (+ amarelo, − da marca) com **contorno escuro de 1 px**: em cima de nuvem/céu dithered, sem contorno some.

## Pegadinhas
- `fbm` do pixelfx devolve **-1..1** (não 0..1). Pra 0..1 use `fbm01`.
- **Sem a saída com blur do kit:** sempre `sem_saida=True` e `P.saida()`. Blur em pixel art borra a grade (é o "amador" na hora).
- Escala inteira: 1920/320 = 6. Outra resolução lógica precisa dividir a tela por inteiro (`res=(w, h)`).
- Texto: fonte big 5x7 = 42 px de altura em 1080p, o mínimo pra 16:9. No vertical prefira `escala: 2`. Acento precisa de 3 px livres acima.
- Efeito simulado (`create`) é recalculado do zero quando o render volta no tempo; é determinístico, mas efeito longo com
  `inicio` alto custa CPU no primeiro quadro. Use `inicio` só pra pular aquecimento (ex.: chuva já caindo, `inicio: 2`).
- Efeitos de clima foram desenhados em 320x180: no vertical, use `tela:true` e confira se cobrem os 320 px de altura.
- A barra de arte do pixelfx é alta; desenho próprio (`P.desenho`) precisa de luz (rampa com matiz deslocada via `rampa()`),
  aro e sombra. Silhueta chapada ao lado de efeito do pixelfx denuncia na hora.
- Nada de `Math.random`/`Date.now`/`requestAnimationFrame`: use `rand(i, j, semente)` e `Rng(semente)`.

## Custo de render
- Leve. Canvas 320x180 escalado pelo CSS; o render sabe que é canvas e não deduplica quadros.
- Teste A (6 s, 1080p): ~7 s de render na máquina do Felipe. `index.html` de 118 KB (só os efeitos importados entram).
- Empacotar todos os 244 efeitos daria 1,1 MB: importe só o que usa.

# Módulo LUZ (pós-processamento: tira o "chapado")

Grão, vinheta, brilho nos destaques, halation, poço de luz, luz que passa e profundidade de campo. Duas partes:
**DOM** (qualquer motion do kit, uma linha) e **3D** (cenas do módulo TRES, via `postprocessing`). Origem: repo 8 do vídeo do
Matt Penny (react-postprocessing, MIT, só gramática) + lib vanilla `postprocessing` (zlib). Ver `studio-hf/kit/modulos/luz/NOTICE`.

## Quando usar
- Motion em fundo escuro ou de cor média (interface dark, vinheta, abertura, número herói): `luz.liga(v)` quase sempre.
- Fundo claro: só textura (`"papel"`, ou qualquer preset com o branding claro: o brilho é zerado sozinho).
- Cena Three.js: `pos(p, "cinema")` no `cena3d.js` + `luz.liga(v, "3d")` no montar.py.

## Quando NÃO usar
- Sobre a câmera do criador (anti-ia A7): o módulo já protege (no reels só o painel de motion; no 16:9 com câmera só `.full`).
- Overlay (.mov transparente): só grão e vinheta; brilho somaria alfa (o módulo já faz isso).
- Pra "salvar" motion fraco: luz é acabamento, não conceito. Um brilho por objeto, uma vez.

## Como chamar (DOM)
No `montar.py`, DEPOIS das cenas e ANTES de `v.montar()`:
```python
from kit.modulos import luz
luz.liga(v)                         # "cinema": grão .07, vinheta .28, brilho .6, halation .32, poço .05
luz.liga(v, "noite", grao=.06)      # preset + ajuste fino
```
Presets: `sutil` · `cinema` · `noite` (UI escura, brilho mais largo) · `3d` (só grão: o resto é do luz3d) · `papel` (fundo claro).
Ajustes: `grao`, `vinheta`, `bloom`, `halation`, `poco`, `limiar` (0 a 1), `bloom_raio`, `hal_raio`, `hal_cor`, `protege`,
`grao_tam`, `cadencia`, `grao_cor`, `poco_cor`, `semente`.
Cena a cena: `cls = luz.filtro_cls(v, "noite")` na `v.cena(..., cls=cls)` e `luz.camada()` como último filho da cena (com `luz.so_codigo(v)`).

No `anima.js`:
```js
luzPassa(5.05, "#win", { dur: .85, angulo: 22, largura: .32, forca: .8 });   // faixa que atravessa UMA vez
const prof = luzProfundidade({ "#fundo": 2, "#cards": 0 }, { px: 5 });       // desfoque por camada (em WRAPPERS)
prof.foco(3.2, 2);                                                            // puxa o foco pra camada 2
```

## Como chamar (3D)
```js
import { pos } from "luz3d";
pos(p, "cinema", { foco: { alvo: t => b.focoEm(t), escala: 3.4, faixa: 2.6 }, bloom: { intensidade: .9, limiar: .82 } });
```
Presets 3D: `cinema` (bloom HDR, foco, aberração mínima, vinheta, cor de lente, grão) · `sutil` (sem foco) · `sonho` (bloom largo, foco raso).
`foco: null` desliga a profundidade de campo; `grao: 0` se o grão DOM (`luz.liga(v, "3d")`) já estiver ligado.

## Receita: o que cada coisa faz
- **Brilho/halation (DOM)** = filtro SVG no container: só acende o que passa do `limiar` de luminância; o `protege` atenua onde a
  vizinhança já é clara (card branco brilha pra fora, o texto preto dentro dele não acinzenta).
- **Grão** = ladrilho de ruído com média neutra (overlay), pulando de lugar a cada quadro por hash do nº do quadro.
- **Vinheta** e **poço** = gradientes radiais por cima (multiplica as bordas, soma luz no centro de cima).
- **Luz que passa** = faixa soft-light (padrão) que acende interface escura e colorida sem estourar.

## Pegadinhas
- `backdrop-filter` + `mix-blend-mode: screen` NÃO soma luz no Chrome (mistura e lava tudo). Por isso o brilho é filtro SVG.
- O container `.luz` não pode ter `z-index`, `opacity`, `filter` nem `transform` (cria contexto de empilhamento e quebra os blends).
- `luzProfundidade` usa `filter`: não aplique em elemento que já anima `filter` (o `entra()` usa blur). Use um wrapper.
- `luzPassa` em card BRANCO quase não aparece (soft-light); lá use `modo: "screen"` com `forca` .15 a .25.
- Grão DOM + grão WebGL = grão dobrado. Em cena 3D, deixe um só.
- Com blend no documento o HyperFrames cai pra captura por screenshot: render ~30% mais lento (core-dots 8 s: 10,8 s → 13,9 s).
- O ganho é de propósito sutil no quadro inteiro e claro no 1:1 (textura, halo nos títulos e no cursor). Se aparecer como
  "efeito", baixe um preset.

## Prova
`acervo/_testes/luz-coredots/` (8 s do core-dots sem e com `"noite"`): `~/Movies/testes-motion/modulos/luz/coredots-lado-a-lado.mp4`
e `coredots-detalhe-1x1.mp4`. Cenas 3D: os testes do módulo TRES (`tres-faturamento`, `tres-logo`, `tres-particulas`, `tres-voo`).

## Custo de render
DOM: +20 a 30% sobre o mesmo vídeo sem luz. 3D: o composer (HalfFloat + MSAA 4 + DOF) cabe nos números do `tres.md`.

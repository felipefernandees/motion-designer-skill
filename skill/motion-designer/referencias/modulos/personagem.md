# Módulo PERSONAGEM (personagem fofo que atua)

Personagem vetorial genérico (corpo simples, olhos, sobrancelhas, boca, braços de macarrão, pernas curtas) que ATUA:
emoções com antecipação e take, squash e stretch, piscada com semente, olhar que segue um alvo, pulo. Mora num cenário
de papel (céu em aguada, nuvens, morro com grama) e interage com cartão e gráfico de pizza. Tudo em Canvas 2D em
resolução cheia, função pura do tempo. Origem: repo 6 do vídeo do Matt Penny (ClaudeAnimationBase, MIT), ver
`studio-hf/kit/modulos/personagem/NOTICE`. Cor vem do branding; aceita o mascote do criador (modo sprite).

**Não duplica o kit:** `P.clawd` continua sendo o mascote pixel do Claude Code (só no gancho, junto da logo) e
`kit/mascote.py` continua sendo o FORMATO mascote (reels narrado com o mascote do criador no canto). Este módulo é o
personagem que atua dentro de uma cena; no modo sprite ele usa os mesmos sprites que o formato mascote gera.

## Quando usar
- Explicar um dado ou um resultado com emoção: o personagem reage ao gráfico (o teste B), ao número, ao card.
- Vinheta ou abertura fofa de canal, transição de capítulo com reação, "antes e depois" com sentimento.
- O criador tem mascote (sprites em `public/pessoal/mascotes/<nome>/`): ele vira o ator da cena.

## Quando NÃO usar
- Peça premium sóbria (Apple, produto, interface real): o papel e o boneco mudam o tom do vídeo inteiro.
- Pra repetir o que a legenda já diz: o personagem MOSTRA a reação, não segura placa com texto.
- Mais de 2 personagens atuando ao mesmo tempo no mesmo plano (o olho não acompanha; ver "uma leitura por vez").

## Como chamar
`montar.py`:
```python
from kit.modulos import personagem
v.cena("p1", 0, 6, personagem.tela("tela", "horizontal"), sem_saida=True)   # 1920x1080 | "vertical" 1080x1920
personagem.liga(v, "cena_personagem.js")
# com o mascote do criador:
m = personagem.mascote(v, "nome", poses={"neutro": "ok", "feliz": "joinha", "triste": "ombros", "surpreso": "aponta"})
personagem.liga(v, "cena_personagem.js", mascotes={"nome": m})        # na cena: window.PERSONAGEM_MASCOTES.nome
```
`cena_personagem.js`:
```js
import { cena, easeOut } from "personagem";
const C = cena("#tela", { bpm: 100 });                         // bpm = pulso de todos os idles (mesmo sem música)
C.ceu({ horizonte: .78 }).nuvem({ x: 220, y: 170, s: 1.1 }).chao({ y: 850, livre: [380, 900] });
const card = C.cartao({ x: 1120, y: 190, w: 540, h: 620, entra: [.35, .55] });   // chega num arco e assenta
const pz = card.pizza({ cx: 270, cy: 255, r: 175, valor: (t) => .82 * easeOut((t - .9) / 2), numero: { tam: 140, y: 565 } });
C.personagem({ x: 650, y: 864, u: 34,
  emocoes: [[0, "neutro"], [1.95, "triste"], [3.35, "surpreso"], [3.95, "comemorando"]],
  olhar: (t) => (t < 3.95 ? pz.borda(t) : null),             // olhos levam, corpo segue 0,18 s depois
  pulos: [[4.05, 4.5, 3.2]] });
C.camera([[0, 1.02, 960, 545], [4.3, 1.08, 905, 565]]);       // [t, zoom, cx, cy]
C.entrada({ dur: .5, cx: 650, cy: 700 }).saida({ de: 5.45, dur: .55, cx: 650, cy: 700 });   // íris
```

## API
| Peça | Opções |
|---|---|
| `personagem(o)` | `x, y` (pés), `u` (unidade; corpo ~10u de largura), `forma` bolinha / bloco / gota / sprite, `emocoes` (lista `[t, nome, extra]` ou nome fixo), `olhar(t)` → `[x, y]` ou null, `pulos [[t0, t1, h]]`, `piscas [t]`, `semente` (piscada), `flip`, `cor/corEsc/corClaro` (sem eles: cor de destaque da marca), `maoD/maoE(ctx, u, K, t)` (prop na mão), `pose(t, o)` (ajuste final), `take` (escala das reações). Sprite: `mascote, poses {emoção: pose}, altura` |
| emoções | `neutro, feliz, triste` (nuvem de chuva, tom azul, testa sombria), `surpreso` ("!"), `apaixonado` (olhos de coração), `pensando` (balão de pontos, mão no queixo), `comemorando` (confete da marca, risada), `confuso` ("?", coça a cabeça), `ideia` (lâmpada), `nervoso` (suor). `extra` troca qualquer campo: `{ emote: "brilho" }` |
| cenário | `ceu({horizonte, cor})`, `nuvem({x, y, s, vel, semente})`, `chao({y, ondas, grama, flores, livre:[x0, x1]})`, `desenho(fn)` |
| interação | `cartao({x, y, w, h, entra:[t0, dur], rot})` → `.pizza({cx, cy, r, valor, cor, numero})`, `.desenho(fn)`, `.mundo(t, x, y)`; pizza → `.borda(t)` (alvo do olhar), `.centro(t)` |
| câmera / costura | `camera(keys)`, `tremor(t, amp, dur)`, `entrada/saida({de, dur, cx, cy, cor, desde})` (íris) |
| funções | `kf, seg, ease, easeOut, easeIn, backOut, amortece` (mola), `aneis, emDois, arco, pulo, susto, tremido, mix, rgba, emocoes, sente, emote` |

## Receita de timing e storyboard (do guia do ClaudeAnimationBase)
Escreva `STORYBOARD.md` ANTES do código:
```
Logline: o personagem quer ___, mas ___, então ___.
Mundo: cenário, paleta curta, luz, como a cor muda no vídeo.   Motivo: o que volta e paga no fim.
Arco: as chaves de emoção do vídeo inteiro.
Plano A  início-fim  [entrada: ___]  o EVENTO · a reação · câmera
  leituras: início-fim  o que o espectador precisa entender primeiro (onde está o olho dele quando começa?)
            início-fim  a próxima ...
[saída: ___]
```
1. **Escreva as leituras.** Cada coisa que o espectador precisa entender é uma leitura com início e fim: tempo pra
   achar, entender e registrar. Pequeno, longe, rápido ou sutil demora mais.
2. **Uma leitura por vez.** Duas coisas juntas, ele vê uma. Causa e reação em SEQUÊNCIA (pizza dispara, DEPOIS o susto).
3. **Ação rápida, significado lento.** O movimento pode ser rápido se foi antecipado; o que ele significa precisa de
   tempo parado depois (o triste segura ~1 s).
4. **Guie o olho.** Antes de uma leitura importante, o personagem olha pra ela, ou ela se mexe ou acende primeiro.
5. **As leituras definem a duração.** Não espreme: aumenta o plano ou corta uma leitura. A última leitura precisa de
   tempo pra assentar antes do fim.
6. **Nada fica parado** (cada emoção tem seu idle no bpm), **rosto atua, não troca seco** (sempre `emocoes`), **toda
   costura tem transição** (íris, prop chegando em arco), **personagem grande** (u 20 a 28 em plano médio, 34 com
   pouco elemento; abaixo de 12 só em plano aberto).
7. **Sem texto.** Reação é emote pintado ("!", "?", nuvem), nunca palavra. Número de dado pode (é o dado, não legenda).

Princípios que o motor já faz por você: antecipação (aperta os olhos e amassa antes da troca), squash e stretch com
volume, slow in/out, arcos (`arco`, cartão chegando), follow-through (corpo segue o olhar com atraso, emote salta
com sobra). Os que dependem de você: **pose-chave forte** (cada emoção tem que ler como foto), **exagero** (take
tímido some), **evite gêmeos** (dois personagens: sementes e tempos diferentes, um braço faz a ação e o outro menos),
**mostre o pensamento** (olha, pensa, age).

## Falhas que denunciam "feito por IA"
Placa ou legenda repetindo a história · personagem parado sorrindo sem evento · tudo na mesma velocidade, eventos
empilhados · momento que acaba antes de ser entendido · personagem minúsculo em paisagem vazia · rosto que troca seco
· braços espelhados · take tímido · confete ou emote cobrindo o rosto (o motor põe confete atrás do corpo) · corte seco
sem íris · dado que passa do valor e volta (parece erro: anime até o valor e assente).

## Pegadinhas
- `olhar` sobrescreve o `lookX/lookY` da emoção: devolva `null` quando a emoção precisa do próprio olhar (pensando olha pra cima).
- Coordenadas da pizza e do desenho do cartão são DENTRO do cartão; pra mirar use `pz.borda(t)` / `card.mundo(t, x, y)`.
- Emote do sprite é ancorado na caixa `cabeca` do `mascote.json`; sprite sem essa caixa usa a altura do boneco.
- O número da pizza usa a fonte `--f-num` do branding; o motor espera a fonte carregar (`window.__hf.buildReady`).
- Vertical: `personagem.tela("tela", "vertical")` e pense o quadro em 1080x1920 (personagem embaixo, card em cima).

## Custo de render
- Teste B (6 s, 1080p): ~40 s de CPU na máquina do Felipe (Canvas 2D em resolução cheia + grão multiplicado por quadro).
  `index.html` de 56 KB. Galeria com 4 personagens: proporcional ao número de personagens.
- Provas: `studio-hf/acervo/_testes/personagem-pizza/` (teste B) e `_testes/personagem-emocoes/` (8 emoções x 3 formas + sprite).

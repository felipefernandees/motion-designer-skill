# Módulo FÍSICA (física real em 3D, assada)

Rapier (motor de física) + three.js, com luz de estúdio, sombra macia, chão com reflexo leve e profundidade de campo.
A simulação roda inteira no carregamento da página, com passo fixo, e grava posição e rotação de cada corpo 120 vezes por
segundo; a timeline só toca de volta. Resultado: o render busca qualquer quadro e sai sempre igual.
Origem: repo 7 do vídeo do Matt Penny (react-three-rapier, MIT, só a gramática). Ver `studio-hf/kit/modulos/fisica/NOTICE`.

## Quando usar
- Uma ideia que se explica por CAUSA E EFEITO: "uma coisa derruba a outra" (dominós), "um golpe derruba o que parecia
  sólido" (torre), "acumula" (chuva de moedas ou ícones num pote), "o acaso vira padrão" (Galton e a curva normal).
- Como cena de virada ou de fechamento, 4 a 8 s, quando a peça precisa de um momento "físico" que nenhum tween imita
  (peso, quique, pilha que assenta).
- Dominós escrevendo uma palavra: abertura de marca ou revelação do nome (até ~8 letras).

## Quando NÃO usar
- Pra enfeitar. Se a física não É a frase da fala, vira demo de engine (anti-ia: "efeito pelo efeito").
- Interface, número, gráfico preciso: use as peças do kit. O Galton é metáfora visual, não gráfico de dados.
- Mais de uma cena de física por vídeo curto (cansa e pesa o render). No reels, uma por vídeo.
- Palavra longa nos dominós (mais de 8 letras fica pequena) ou com acento (o acento é ignorado).

## Como chamar (montar.py)
```python
from kit.modulos import fisica as F
v.cena("f1", 0, 6, F.dominos(v, "CORE"), sem_saida=True)
v.cena("f2", 6, 11, F.torre(v, andares=14, impacto=1.3))
v.cena("f3", 11, 17, F.chuva(v, objeto="moeda", quantidade=90, inicio=0.3, fim=3.4))
v.cena("f4", 17, 25, F.galton(v, bolinhas=220, abre=0.4), sem_saida=True)
```
Presets e opções próprias:
- `dominos(v, palavra, tamanho=1.3, espaco=0.55, ordem="escrita"|"letras", toques=[s, ...], revela=True)`.
  A corrente percorre traço por traço e a face de trás de cada peça acende na cor de destaque; a câmera segue a frente da
  onda e sobe pra vista geral no fim. `velocidade="auto"`: a escrita termina em ~74% da cena. `toques` = segundo em que
  cada LETRA começa (bom pra cair na batida, ver `batida.md`).
- `torre(v, andares=14, impacto=1.2, altura_impacto=0.35, bola=0.55, lado="esquerda"|"direita")`. `impacto` = segundo
  da cena em que a bola encosta: ponha na palavra da fala.
- `chuva(v, objeto="moeda"|"cubo"|"bola"|"icone", quantidade=80, inicio=0.3, fim=3.2, recipiente="pote"|"tigela"|"nenhum", logos=["claude", ...])`.
  `objeto="card"`: card de tutorial/vídeo (380x280 por padrão, miniatura em degradê, play, título, 2 barrinhas; 1 a cada 3
  claro). `textos=[...]` repete embaralhado com a semente; `card={"proporcao": [380, 280], "canto": 20/380, "claro_cada": 3,
  "escuro": {...}, "claro": {...}, "aceso"}` troca o visual. Coreografia: `ondas=[s, ...]` + `por_onda` (um punhado por
  batida), `rajadas=[[de, ate, n]]` (janela densa, cai em anel), `heroi={"texto", "quando"}` (um card maior, quase plano,
  no centro, borda acesa e luz real nos vizinhos), `golpes=[[s, x, z, forca]]` (algo cai no monte e espalha),
  `limpa=s` (o chão abre e o monte sai de quadro), `monte=0.72` (altura do monte no quadro), `adianta=0.3` (solta antes
  pra ENCOSTAR na batida). Exemplo completo: `studio-hf/acervo/_testes/v2-chuva/trecho.py`.
- `galton(v, bolinhas=220, fileiras=11, abre=0.4, curva=True)`. Cada bolinha sorteia (com semente) o lado em cada pino e
  uma mola horizontal fraca a guia; o choque é real e o resultado é sempre binomial, então a curva aparece em qualquer
  semente. `velocidade="auto"`: a curva fecha em ~70% do tempo depois de abrir.

Opções comuns (todas as peças): `area="painel"|"cheia"|(w, h)`, `fundo=True` (palco próprio; `False` = canvas
transparente só com a sombra, pra entrar por cima de outra camada), `cores={"fundo","corpo","destaque","chao","tinta"}`,
`camera=[[t, [x,y,z], [x,y,z] alvo, fov], ...]` (substitui a câmera da receita), `atraso`, `velocidade` (0,5 = câmera
lenta da mesma física), `exposicao`, `reflexo` (0 a 0,35), `sombra` (1024 rascunho, 2048, 4096 close), `semente`,
`luz="estudio"|"suave"`, `foco` (profundidade de campo).

As cores saem do branding (`--bg`, `--fg`, `--dest`). Fundo escuro (luminância < 0,18) troca a receita de luz: recorte
tingido de destaque, vinheta, faces com brilho próprio.

## Receita
1. Ache a frase: qual é o "porque" físico da fala? Escolha UM preset.
2. Cena de 5 a 8 s. O evento (queda, impacto, comporta) no segundo da palavra; deixe 1 a 1,5 s de pouso no fim
   (a câmera da receita já faz o empurrão lento no hold).
3. `sem_saida=True` quando a cena termina no quadro final do vídeo ou corta seco pra próxima (o desfoque de saída do kit
   em cima de 3D fica feio).
4. Itere com `hyperframes snapshot --at t1,t2,...` (6 a 8 s por rodada) antes de qualquer render.
5. Loop de crítica do `portoes.md`. Teste A pronto: `studio-hf/acervo/_testes/fisica-dominos/` (review_log com as rodadas);
   presets: `studio-hf/acervo/_testes/fisica-presets/`.

## Pegadinhas
- **Carregamento local:** three, Rapier e postprocessing são copiados pro `assets/fisica/` do vídeo na montagem (sem CDN,
  sem importmap, pra não brigar com outro módulo). Precisa de `npm install` no studio-hf.
- **Prontidão:** o módulo registra `window.__hf.buildReady.fisica`; o render espera a simulação assar. Erro no preset
  aparece em vermelho dentro da própria peça (e no console do `hyperframes validate`).
- **Nada solto:** sem `requestAnimationFrame`, sem `Math.random`. Mudou a `semente`, muda o sorteio, sempre reprodutível.
- **Velocidade "auto" muda o ritmo da física, não a física.** Se a cena encurta muito, a queda fica acelerada (até 2,5x
  nos dominós). Abaixo de ~4 s pra uma palavra de 4 letras, prefira `ordem="letras"`.
- Dominós: a fonte é de traço único e própria (`fonte.js`, A-Z, 0-9, . ! ?). Cantos agudos são arredondados com raio de
  1,6 dominó (raio menor derruba a peça pra trás). Junção de traço some sozinha (tira peça que encosta).
- Fundo claro e corpo claro somem um no outro: o kit já mistura 10% de tinta no bloco da torre; em branding claro, passe
  `cores={"corpo": ...}` com contraste.
- `fundo=False` não tem chão refletido nem névoa: só a sombra (e a profundidade de campo, com alfa). Bom pra compor por cima
  de outra camada. Sombra de objeto ainda NO AR num chão invisível vira buraco preto no fundo: no card ela já é leve
  (`sombra_chao=0.26`).
- Chuva de cards: solte logo acima da borda de cima do quadro (padrão). Soltar mais alto passa entre a câmera e o monte
  e vira mancha desfocada enorme.
- Uma peça por cena. Várias cenas de física no mesmo vídeo funcionam (cada uma assa a sua), mas o carregamento soma.

## Custo de render (M4, 10 núcleos, GPU ligada)
| O quê | Tempo |
|---|---|
| Assar e montar a peça no carregamento (cada processo do render faz o seu) | dominós "CORE" 3,1 s; torre 2,3 s; chuva 90 moedas 3,2 s; Galton 220 bolinhas 5,8 s |
| Chuva de 71 cards (24 texturas) em 7,3 s de cena, dentro do vídeo de 36,5 s inteiro, 1080p | render do vídeo todo: 59 s |
| `hyperframes snapshot` de 4 a 6 quadros | 6 a 9 s |
| Dominós "CORE", 6 s, 1080p, final | 13,7 s (rascunho: 14,5 s; o gargalo é o carregamento, não o quadro) |
| Torre + chuva + Galton, 19 s, 1080p rascunho | 43 s (13 s disso é o carregamento com as três peças assando) |

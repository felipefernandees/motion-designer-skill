# Módulo BATIDA (sincronia com a trilha)

Acha a batida da trilha (librosa) e põe entrada de elemento, troca de cena e impacto no tempo dela. Origem: repo 9 do
vídeo do Matt Penny (librosa, ISC) + método de sincronia do video-shotcraft (Apache-2.0). Ver `studio-hf/kit/modulos/batida/NOTICE`.

## Quando usar
- Motion solto com trilha (promo, vinheta, abertura, publi sem fala, montagem): SEMPRE.
- Vídeo com fala e trilha de fundo (edicao-video): só pra troca de cena que cai numa pausa da fala e pro fechamento.

## Quando NÃO usar
- Trilha sem pulso (ambiente, piano livre, só voz): `batida.py` avisa (confiança baixa ou poucas batidas). Aí vale o ritmo da fala.
- Pra arrastar uma ação pra longe da palavra que ela ilustra. **A fala manda.**

## A regra de sincronia
1. **No tempo forte (o UM do compasso):** troca de cena, chegada do herói, marca assentando.
2. **Na batida:** entrada de elemento secundário (um recurso por batida, um logo por batida, clique do cursor).
3. **Impacto de quadro inteiro** (flash, zoom seco, tremida): só nos golpes de `R.impactos()`, no máximo 3 por vídeo, ≥16 batidas entre si. O drop é o primeiro candidato.
4. **Nunca tudo na batida.** Câmera, luz, deriva e respiração são contínuas; o que cai na batida é o EVENTO (chegou, trocou, estalou), não o movimento inteiro. Pulso repetido só num elemento por trecho (`pulsoNaBatida`), nunca no quadro.
5. **Nunca contra a fala.** Com voz, encaixa na batida só se ela estiver a até 3 quadros da palavra: `R.perto(W("palavra"), tolerancia=0.1)`. Troca de cena na pausa da fala.
6. **Alterne energia.** Trecho `alta` aguenta várias camadas; `media`/`baixa` pede uma camada só. Respiro/quebra da trilha = lugar de frase sozinha ou de "segurar o fôlego" antes do drop.
7. Contratempo (meia batida) só de propósito: incômodo (caos antes da solução) ou aceleração no fim de uma montagem.

## Como chamar
Análise (uma vez por trilha; ~40 s numa música de 4 min, depois cache em `public/trilhas/.batida/<slug>.json`):
```
python3 motor/hf/batida.py <slug-ou-arquivo> --resumo          # BPM, 1º tempo forte, seções, drops, impactos
python3 motor/hf/batida.py <slug> --clique /tmp/clique.wav     # trilha + clique em cada batida (agudo no forte) pra ouvir
```
No `montar.py`:
```python
from kit.modulos.batida.ritmo import Ritmo
ini = Ritmo.inicio_para("slug", alvo=4.0)            # trilha começa de modo que o DROP caia em 4,0 s do vídeo
v = Video(__file__, formato="horizontal", duracao=10, trilha="slug", trilha_inicio=ini)
R = Ritmo.do_video(v)                                 # mapa no tempo do vídeo + const B e funções no anima.js
s1, s2, s3 = R.plano([4, 4, 8], de=R.forte(0))        # cenas em BATIDAS a partir do 1º tempo forte
R.forte(n, tempo=1) · R.b(n) · R.perto(t, "forte", tolerancia=) · R.depois(t) · R.entre(a, b, "batida")
R.impactos() · R.drops · R.secoes · R.energia(t) · R.resumo()
```
`Ritmo.inicio_para(trilha, alvo, evento)`: evento `"drop"` (padrão), `"forte"`, `"respiro"` ou segundo da trilha. Use pra casar o clímax do vídeo com o da música.

No `anima.js` (vem junto pelo `Ritmo.do_video`): `B` (bpm, T, batidas, fortes, drops, impactos, secoes, energia),
`batida(n)`, `forte(n, tempo)`, `naBatida(t, "forte", tol)`, `depoisDe(t)`, `batidasEntre(a, b, "batida")`, `energiaEm(t)`,
`pulsoNaBatida(sel, de, ate, {grade, prop, cada})`, `impactoNaBatida(sel, t)`.

Conferir depois de montar: `python3 studio-hf/kit/modulos/batida/ritmo.py conferir <pasta-do-video>` (cada troca de cena em quadros até a batida e o forte; ≤1 ótimo, ≤3 aceitável, FORA reprova).

## Receita (o fluxo)
1. `batida.py <trilha> --resumo`: confiança, BPM, seções. Confiança baixa: ouvir o `--clique` antes de confiar.
2. Escolher o trecho da trilha: o clímax do vídeo (revelação) no drop (`inicio_para`). Vídeo curto que começa no meio da música: cortar no tempo forte.
3. Escrever o roteiro em batidas (receitas: `receitas.md`), `R.plano(...)` dá os segundos.
4. Dentro da cena: eventos com `R.b`/`forte`/`entre`; o resto contínuo.
5. `ritmo.py conferir` + folha. Teste feito: `studio-hf/acervo/_testes/batida-promo10/` (review_log com as medidas).

## Pegadinhas
- Tempo é em segundos do VÍDEO; o `Ritmo` já desconta `trilha_inicio`. Nunca some o início na mão.
- O BPM escalar do beat_track erra 1 a 2%: o módulo usa a grade ajustada nas batidas (resíduo em `qualidade`). Música ao vivo/com andamento variando: `fonte_batidas = detectadas` (sem grade).
- Ambiguidade 2x/0,5x (70 vs 140 BPM) é decidida pela cobertura de ataques reais; confira `qualidade.candidatos` se o ritmo parecer dobrado.
- O tempo forte é estimado (bumbo + mudança de harmonia). Um drop sempre cai no UM: se o drop aparecer fora do forte, desconfie da fase.
- Música dance de energia constante: quase tudo é `alta`; as quebras curtas (`respiro`, 1 compasso) são os momentos preciosos.
- Fade de entrada (0,6 s) e saída (1,5 s) do kit: não ponha impacto nos primeiros 0,6 s.
- Reanalisar o vídeo renderizado de 10 s não serve (curto demais); pra provar o áudio, meça o desvio por correlação contra a trilha (no teste: -0,8 ms).
- Trilha com direito autoral é pessoal (fora do Git). Peça pública usa trilha livre.

## Custo
Análise: ~40 s por música de 4 min, uma vez (cache). Montagem e render: nada a mais (só um JSON pequeno no anima.js).

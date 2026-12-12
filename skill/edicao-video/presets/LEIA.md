# Presets de estilo

Um preset guarda TODO o gosto de um tipo de vídeo num lugar só: visual, fontes e o jeito de usar cada uma, legenda, voz, cor, som, densidade de motion, componentes próprios, exemplos aprovados e a memória do que deu certo e errado. A IA não tem gosto: o gosto do criador é cozido aqui, e todo vídeo novo sai do preset, não do zero.

- `presets/neutro/`: o de fábrica (vai no Git). `presets/pessoais/<nome>/`: os do criador (fora do Git). Os do Felipe hoje: `reels-3d` (padrão do vertical), `reels-tambara` (2D), `reels-jake` (formato Opus Jake: "estilo Jake", "igual ao 144"), `reels-neon` (Neon 3D: "formato Neon", "estilo Neon", "igual ao 133"), `reels-tela` (minimalista de tela: o Felipe no quadro inteiro, card flutuando por cima com o take real, tarja embaixo, cursor simulado, zoom que mira e para; desenho corrigido pelo Felipe em 12/12), `youtube-premium`, `mascote`, `canal-dark-ai-labs`.
- O vídeo escolhe um: `Video(__file__, preset="<nome>", ...)` e `estado.py <id> abrir --preset <nome>`. Argumento passado na mão no `Video(...)` vence o preset.
- Preset herda do `neutro`: escreva só o que muda.

## Pasta de um preset
| Arquivo | O que é | Quem lê |
|---|---|---|
| `preset.json` | os números: o motor aplica sozinho (contrato abaixo) | o motor (`kit/video.py`, `voz.py`, `cor.py`) |
| `estilo.md` | as REGRAS de uso, em frase: quando cada fonte entra, onde a legenda fica, densidade, o que nunca fazer. Ler INTEIRO antes da pauta | a IA |
| `componentes.py` + `estilo.css` + `componentes.js` | peças próprias do preset (legenda, texturas, transições, cartões). O CSS e o JS entram sozinhos em todo vídeo do preset; as peças chegam como `v.C.<peca>(...)` | o motor |
| `look.cube` + `cor.json` | o look de cor (gerado pela etapa de cor) | `cor.py` |
| `exemplos/` | quadros e trechos aprovados + a referência de onde o estilo veio | a IA, no loop de crítica |
| `memoria.md` | aprovado e reprovado NESTE estilo, com data | a IA, antes da pauta |

## Contrato do `preset.json`
```json
{
  "serve": "frase: pra que tipo de vídeo é",
  "formato": "vertical | horizontal",
  "branding": "nome de um branding do kit (cor, raio, sombra)",
  "visual": {"cor": {"fundo": "#262626"}},
  "destaque": "#1E9BF0",
  "fontes": {"Inter": {"pesos": [400, 600, 800], "italico": [400]}},
  "legenda": {"ligada": true, "max_palavras": 3},
  "voz": {"alvo_lufs": -16, "teto_db": -1.5, "limpeza": "nenhuma | leve | sala | forte"},
  "cor": {"receita": "cor.json", "look": "look.cube", "intensidade": 1.0, "vinheta": 0.28, "entrada": "dlog"},
  // entrada (opcional): força dlog|normal em vez de detectar. No cor.json: "ajuste_final" (curva 1D depois do look, assada no look.cube)
  // e "igualar" {"alvo", "tolerancia"} (assinatura do look aprovado; salas de luz em presets/<nome>/salas/<sala>.cube + .json). Ver etapas/04-cor.md.
  "som": {"trilha": "sempre | opcional | nunca", "trilha_volume": 0.14},
  "motion": {"densidade": "frase curta", "telas_cheias_max": 2},
  "saida": {"resolucao": "4k", "fps": 30}
}
```
Chave que o preset não tiver vale a do `neutro`. Chave nova: acrescentar aqui antes de usar.

## Criar um preset a partir de uma referência
1. Baixar o vídeo de referência e tirar quadros dos trechos que importam (`exemplos/referencia/`).
2. Recriar EFEITO POR EFEITO, quadro contra quadro (uma peça por vez em `componentes.py`), nunca "copia o estilo" de uma vez.
3. Escrever o `estilo.md` com a regra de uso de cada peça (quando entra, quando não entra).
4. Folha de estética num trecho real do criador, lado a lado com a referência. Só vira preset com o OK dele.

## Depois de cada edição aprovada
Gravar no preset o que se aprendeu (`memoria.md`; se for número, no `preset.json`; se for peça, em `componentes.py`), pra próxima sair assim de primeira. Aprendizado que vale pra QUALQUER estilo vai pra `doutrina/`, não pro preset.

# Padrão do formato VERTICAL (reels, shorts, TikTok, publi vertical até ~3 min)

O `preparar.py` marca a edição como `vertical` quando o bruto está em pé. Composição 1080x1920. Vale junto da `doutrina-edicao.md`.

## Modos de tela (decisão desta skill, registrada na pauta)
- **Motion no topo** (painel de 0 a 900 px), câmera deslocada embaixo (`v.cena`). Até **2 telas cheias** por reels (`v.tela_cheia`, o motion cobre a câmera, a fala continua).
- Variações aprovadas: "câmera em cima, conteúdo embaixo" e "câmera cheia com inserções pontuais". A pauta diz qual.
- Área segura do Reels: ~90 px nas laterais, nada colado no topo, zoom incluído.

## Legenda
- Sempre, no estilo do `perfil.md` (padrão: Geist 600, minúscula, sem caixa, 2 a 3 palavras, entrada seca).
- Altura por fala (`modos=` no `Video`): `div` (logo abaixo da divisa do painel), `peito`, `cheio` (embaixo, na tela cheia; escura quando o fundo é claro).

## Trilha e ritmo
- Trilha de fundo em TODO reels, bem baixa (-20 LUFS, volume 0,14, ~17 a 19 dB abaixo da voz).
- Respiro entre falas acima de ~0,3 s incomoda no reels: apertar o corte pra ~0,17 s.

## Modelos
- `modelo-editado` (reels pronto), `modelo-overlay` (só o motion, `.mov` com alfa), `modelo-mascote` (formato mascote, `formato-mascote.md`).
- Demo: `python3 MD/motor/hf/demo.py` gera a edição `exemplo` (bruto em pé com 1 take errado).

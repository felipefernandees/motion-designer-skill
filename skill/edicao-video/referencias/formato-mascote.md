# Formato mascote

Reels 100% animado, SEM câmera, narrado pela voz do criador. Nasceu num reels do criador da skill e foi aprovado como está: este arquivo é a receita pra repetir igual.

**O que sai:** fundo cinza-claro; contador `$ 01/NN` no alto à esquerda e o rótulo do assunto à direita; manchete de 2 linhas (tinta + destaque) cuja 2ª linha entra NA palavra falada; UM card de interface por passo; o mascote pixel do criador no canto inferior esquerdo, trocando de pose a cada tela e com a boca (fechada, meio, aberta) batendo na voz; a grade de contribuições no canto inferior direito enchendo como barra de progresso; corte seco entre telas com entrada rápida (esmaecido para cheio em 0,18s). Sem legenda (a manchete é a legenda). Som: só interface, baixo, mais a trilha de fundo ~19 dB abaixo da voz.

## Quando usar
- Gatilhos: "formato mascote", "vídeo animado com meu mascote", "faz esse roteiro com o mascote", "sem aparecer, só com o mascote".
- Serve pra tutorial em passos (ferramenta, repositório, processo), lista, "como eu fiz X". Precisa de uma narração; a câmera não aparece.
- NÃO serve quando o criador quer aparecer (é o editado normal desta skill) nem pra motion sem fala (motion-designer).

## Peças (onde mora cada coisa)
| O quê | Onde | Git? |
|---|---|---|
| Camada fixa + ajudantes de card (`Mascote`, `card`, `cc`, `janela`, `prompt`, `linha`, `conta`, `barra`, `pasta`, `pilula`, `comentario`, `dig`) | `studio-hf/kit/mascote.py` + `mascote.css` + `mascote.js` | sim |
| Modelo pra copiar | `studio-hf/acervo/_modelos/modelo-mascote/` (roda com a demo) | sim |
| Branding de edição `mascote` (cinza #F3F5F7, cards brancos estilo GitHub, destaque #0969DA, Geist) | `studio-hf/kit/brandings/pessoais/mascote.json` | não (branding é pessoal); sem ele, use `branding="apple"` + `destaque=` |
| Sprites do mascote (rosto do criador) | `studio-hf/public/pessoal/mascotes/<nome>/` (link pra pasta estável do criador; o `perfil.md` diz qual) | NUNCA |
| Gerar sprites | `MD/motor/hf/mascote_sprites.py <pasta-do-mascote>` | sim |
| Áudio solto vira bruto | `MD/motor/hf/bruto_de_audio.py <audio> <saida.mp4>` | sim |

## Passo a passo
0. **Entrada.** Uma de três:
   - **Áudio ou vídeo gravado** (o normal): segue pro passo 1.
   - **Só roteiro:** o criador grava a narração (celular serve, retakes à vontade, último take vale). Voz clonada só se ele pedir: avisar que gasta crédito e que a voz dele gravada é o padrão.
   - **Link de referência:** primeiro o roteiro (skill de conteúdo do criador, modo clone ou adapta, com os passos numerados da referência), ele grava, aí volta pro passo 1. Da referência, copiar a contagem de passos, o tipo de card de cada passo e a duração.
1. **Bruto:** vídeo serve direto. Áudio (`.m4a`, `.wav`, `.mp3`): `python3 MD/motor/hf/bruto_de_audio.py <audio> <pasta-do-video>/bruto.mp4`.
2. **Takes e cortes:** como no fluxo normal (`takes.py`, último take de cada fala, `cortes.json` com o texto EXATO e as folgas), depois `python3 MD/motor/hf/preparar.py <id> <bruto> <cortes.json>`.
3. **Pauta (PORTÃO, esperar OK):** na pasta do vídeo, `pauta.md` no formato mascote:
   `| tempo | fala | passo / manchete | card (ação herói) | pose |` + 1 linha com mascote, branding, rótulo, trilha e duração.
   - **Passos:** cada ideia do roteiro é um passo (`$ 01/NN`). Gancho = passo 1, CTA = último. Um passo pode ter 2 ou 3 telas (troca de card na palavra), nunca 2 cards ao mesmo tempo.
   - **Manchete:** 2 linhas curtas (até ~16 caracteres por linha), a 2ª é a palavra-chave falada e entra NELA. Frase de impacto sem card = tela `solo`.
   - **Card:** interface real e crível do que está sendo dito (Claude Code digitando, repositório, post com curtidas, pasta, barra de instalação, comentário do CTA). Logo oficial de toda ferramenta citada. Número falado = número na tela.
   - **Ação herói na palavra:** cada coisa que muda no card cai na palavra que ela ilustra (`v.W`).
4. **Esqueleto:** `python3 MD/motor/hf/novo.py modelo-mascote <topico>/<slug>`; no `montar.py`: `edicao=<id>`, `MASCOTE=`, `rotulo=`, `trilha=`. Uma chamada `m.tela(...)` por linha da pauta. Pose extra no meio da tela: `m.pose(t, "joinha")`. Fecha com `m.fechar()` (no lugar do `v.montar()`).
5. **Cards:** é motion: seguir a doutrina da motion-designer (interface real, 1 ação herói, logo oficial, sem flutuação decorativa). Ajudantes prontos no `kit/mascote.py`; o que for só do vídeo vai no `estilo.css`/`anima.js` dele. Card que serve em outro vídeo sobe pro `kit/mascote.py`.
6. **Conferir:** `montar.py <slug> --checar` (0 erros) + `folha.py <slug> <saida.png> <segundos...>` (ver "O que conferir").
7. **Render** só com OK: `render.py <slug> <saida.mp4>`.

## Pose por fala
Troca de pose só em troca de tela (ou num `m.pose` com motivo). Não repetir a mesma pose em mais de 3 telas seguidas.
| Pose | Quando |
|---|---|
| `voce` (aponta pra câmera) | gancho falando com quem assiste, "se você quer", abertura do CTA |
| `aponta` (aponta pro card) | padrão de explicação: mostrando o que está no card |
| `indicador` (dedo pra cima) | ideia forte, virada, pergunta ("isso muda tudo", "usa o X?", "exatamente") |
| `ombros` (dá de ombros) | dor, problema, objeção, "se você é daqueles que", passo neutro de transição |
| `ok` | passo de processo, "passa pra ele", "pronto" |
| `dois` | número dois, "também", segundo item, adição |
| `punho` | força, "cria", "uma montanha", conquista |
| `tchau` | apresentar o próprio mascote, saudação |
| `joinha` | resultado, aprovação, "agora você tem", "te mando" (fim do CTA) |
| `orelha` | pedir comentário ("comenta X") |

## Pose nova (quando faltar uma)
Receita no README da pasta do mascote (o `perfil.md` diz onde está; nele ficam o prompt exato e o id da imagem base no Higgsfield). Em resumo:
1. Higgsfield `generate_image`, modelo `nano_banana_pro`, 2k, 1:1, referência = a imagem BASE (a pose `aponta` original, mesmo id de sempre), prompt "keep the character exactly identical (same head, same face, same expression, same pixel size and pixel grid, same colors, same position of the head in the frame, same white sticker border, same flat pure green #00FF00 background). Change ONLY the arms and hands: <a pose>. Mouth closed. No text."
2. Baixar como `gerado/pose-<nome>.png` na pasta do mascote e rodar `mascote_sprites.py <pasta-do-mascote>` (pose nova entra no mesmo recorte e escala). O script avisa se a cabeça não alinhou (casamento < 0,6): regerar.
3. Conferir as 3 bocas da pose nova numa folha antes de usar. Mascote do zero (outro criador): a receita do README começa da foto, gera a base, depois as poses e as bocas.

## O que conferir (folha nos pontos de troca de passo, na 2ª linha de manchete e no CTA)
- Contador certo em cada tela e o total igual ao número de passos; rótulo do assunto certo.
- 2ª linha da manchete aparece NA palavra (±3 quadros); manchete em 1 linha cada, sem invadir a régua.
- Mascote: pose da pauta, boca abrindo em fala e fechada em silêncio (abrir 2 quadros vizinhos de uma sílaba forte), sem sprite piscando entre poses, sem franja verde.
- Card: dentro da área segura (~90px das laterais), sem colar no mascote nem na grade (cards até ~y 1180), logo oficial, número da fala na tela.
- Grade enche até o fim; sem quadro parado longo sem motivo (`qa/quadro_parado.py`).
- Áudio: voz limpa, trilha ~17 a 19 dB abaixo, só som de interface.

## Pegadinhas
- **A pasta do vídeo vai em `acervo/pessoal/<slug>`** (tem a voz do criador). Nos comandos, passe `pessoal/<slug>` (o `montar.py`/`folha.py`/`render.py` não acham só pelo nome dentro de pasta-link).
- `mascote_sprites.py` leva ~1 minuto (alinha em 2048 px). Pose nova não muda o recorte das antigas (fica gravado no `mascote.json`).
- O `hyperframes check` avisa `nested_structure` e `container_overflow` no `#masc-in` (pulinho da pose): são esperados no formato.

## Prova (2026-10-20)
Trecho de 9,2s de uma narração gravada (`narracao.m4a`) → `bruto_de_audio.py` → `takes.py` → `cortes.json` → `preparar.py teste-mascote` → pauta → `novo.py modelo-mascote pessoal/mascote-teste` → 6 telas em 3 passos → check (0 erros) → folha → render em 10s (-16,7 LUFS). Boca fechada na pausa entre as falas, abrindo nas sílabas. Os sprites que o `mascote_sprites.py` gera dos originais são idênticos aos aprovados no reels original (diferença média 0,0005 em 0-255).

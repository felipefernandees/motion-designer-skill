# Lista anti-IA (o que denuncia motion feito por IA)

Conferida na folha junto do checklist "cara de premium" da doutrina, ANTES de mostrar. Cada item: o sintoma, como ver, a correção.

Fonte dos itens C, D, P, T e V: regras G5 do `scripts/lint.mjs` do **motionmaxxing**, de Tejas Makwana (https://github.com/tejashmakwana/motionmaxxing, commit 8c8ec0f, Apache-2.0; projeto associado FinalMotion, finalmotion.video). Texto traduzido e adaptado em 2026-10-14 (limiares relativos à região útil, português, exceção de interface oficial). Ver `motor/hf/qa/NOTICE`.

## Proibidos de fábrica (regras da casa, valem em todo motion)
Fonte: artigo do @0xMovez (2026-09-27, "How to build motion design studio with Opus 5.5", passo 02) somado ao que o criador já reprovou. Conferir no loop de crítica (`portoes.md`).
| Código | Proibido | Correção |
|---|---|---|
| A1 | Título centralizado sobre degradê (o padrão de quando a IA não tem referência) | a cena ilustra a fala com objeto ou interface; título só como parte de uma composição com referência |
| A2 | Tudo entrando do mesmo jeito (fade, ou subida curta com fade em tudo) | entrada escolhida por peça: de longe, nascendo de outro objeto, por máscara, desenhada por traço |
| A3 | Partícula genérica, brilho de enfeite, glow na interface | luz só com função (o herói, uma vez) |
| A4 | Rótulo de canto e moldura na borda | ver C1, C6 abaixo |
| A5 | Mais de uma fonte de display e uma de interface; mais de uma cor de destaque no quadro | uma de cada; destaque por peso ou pela cor única do branding |
| A6 | Batida morta: mais de ~2 s sem nada mudando fora leitura | ação na palavra-chave da fala |
| A7 | **Mexer na cor da câmera** (deixar a câmera transparente sobre o motion na entrada/saída, filtro de brilho/saturação, re-encode com outra matriz de cor) | a câmera é intocável: entra e sai inteira (corte ou deslize, opacidade 1); medir com `motor/hf/qa/cor_camera.py` (`portoes.md`) |

## A regra que vem antes de todas: interface OFICIAL não é slop
A doutrina manda mostrar a interface real e fiel (folha de comentários do Instagram, janela do Claude Code, tela do GitHub). Interface real legitimamente tem saudação ("Bom dia, Felipe"), "rótulo · valor", bolinha de status, cinza neutro e texto digitado num campo. **Esses sinais só contam como slop quando foram INVENTADOS por nós** (decoração em volta da prova ou card genérico que finge ser um app), nunca quando reproduzem fielmente a tela do produto citado. Não existe isenção geral: na dúvida, a pergunta é "isso está na tela real do produto?". Se sim, fica; se não, sai.

## Moldura de página (o filme vira slide)
| Código | Sintoma | Como ver | Correção |
|---|---|---|---|
| C1 | Microtexto parado no canto ou na borda (nome da marca, rótulo) | texto pequeno (≲4% da altura útil) fixo nos 20% laterais ou 14% de cima/baixo | tirar; se a informação importa, ela entra na cena, presa a um objeto |
| C2 | Rótulo em caixa alta espaçada ("CLAUDE CODE · TROCA DE MODELO") | maiúsculas com tracking ≥0,05em e fonte pequena | tirar ou virar parte da interface real |
| C3 | Contador de capítulo ("02 / FALA", "PASSO 3") | número + barra/traço + palavra | o capítulo muda pelo fundo + um objeto que atravessa (doutrina, continuidade), nunca por número |
| C4 | Metadado de produção (FPS, BPM, timecode, "v2.1") | texto técnico pequeno | tirar sempre |
| C5 | Microrrótulo em fonte mono (ALERTA, não reprova) | Geist Mono pequena solta | aceitar só dentro de interface real (terminal, código) |
| C6 | Barra de cabeçalho/rodapé, filete ou linha "esquerda ... direita" nas bordas | faixa de largura total no topo/base | tirar |
| C7 | Kicker em cima da headline | rótulo pequeno logo acima do título | tirar o kicker; a headline se sustenta ou a cena ilustra |

## Layout de apresentação
| Código | Sintoma | Como ver | Correção |
|---|---|---|---|
| D1 | Headline ancorada à esquerda com mídia à direita, subtítulo ou kicker (cara de slide) | bloco de título em x < 0,2 da região útil, segurado | centralizar a AÇÃO herói (doutrina: 1 ação, elemento grande); headline lateral sozinha e curta (<1,2s) só alerta |
| P1 | Barra de progresso decorativa crescendo | barra fina que cresce ≥8% da largura em 3+ amostras | tirar; progresso só quando é a interface real (render do Claude Code, upload) |
| T1 | Headline digitada letra a letra com cursor piscando | texto grande crescendo dentro da palavra | headline entra inteira (ou por máscara, `estetica-premium.md`). Digitar continua certo DENTRO de um campo de interface (`P.digitando` no comentário, no prompt) |

## Card de interface "vibe-coded"
| Código | Sintoma | Como ver | Correção |
|---|---|---|---|
| V1 | Saudação genérica inventada ("Good morning", "Olá, usuário") | cabeçalho de saudação | só se for a tela real do produto, com o nome real |
| V2 | Linha "rótulo · valor" inventada (preço, status, etiqueta artificial) | rótulo + separador + valor | dado real da interface ou dado da fala; nunca número que pareça medido e não é |
| V3 | Bolinha de status ao lado do texto (ALERTA) | círculo cheio de 5 a 15px colado num texto | só em interface real |
| V4 | Texto em cinza zinc padrão de template (ALERTA) | cor a ≤10 de distância RGB da paleta zinc | usar as variáveis do branding (`--mut`, `--fg`) |
| V5 | Card genérico que soma dois ou mais sinais acima | card arredondado com saudação + bolinha + rótulo·valor | trocar pela interface REAL e fiel do produto citado (doutrina, "real, não símbolo") |

## Já sabido em produção (2026-09-28 a 2026-10-09)
- Símbolo no lugar de interface (blocos coloridos, slots vazios, fios representando a ideia).
- Várias cores de destaque juntas.
- `back`/`elastic` do GSAP imitando mola.
- Vidro em card de conteúdo.
- Frase palavra por palavra no lugar de cena ilustrada (reprovada pelo Felipe em 2026-10-09).
- Elemento novo entrando por cima de outro; fio antes do card que ele liga.

**Não é slop (doutrina atual, confirmada no teste A/B de 2026-10-14):** mola física com quique no impacto, saída com desfoque, flutuação de leve do aparelho, contagem de número e onda no clique. Esta lista nunca reprova esses itens.

## Conflitos a decidir (não resolver sozinho)
- **NullMotion regra 3 x C2/C5:** a camada obsidiana (`estetica-premium.md`) pede "microtexto mono maiúsculo, tracking 0,2em" como rótulo. Isso é exatamente C2 e C5. Proposta: só dentro de um objeto (preso à peça, não no canto da tela) e nunca como kicker; testar no primeiro vídeo obsidiana e decidir com o Felipe.
- **Modelo `modelo-overlay` do kit:** o cabeçalho "CLAUDE CODE · TROCA DE MODELO" acima de "Trocando de modelo" é C2 + C7. Corrigir no modelo quando a divisão for oficializada (mudança no kit, PR próprio).

# Portões de qualidade do motion

Hoje só UM portão reprova por script: `montar.py --checar` (lint, layout e contraste do HyperFrames, 0 erros). O resto é DIAGNÓSTICO: aponta trechos pra olhar na folha e no vídeo, e quem decide é o olho (e o criador). Um portão só passa a reprovar sozinho depois de calibrado em vídeos anotados (critérios no fim).

Os portões MEDEM a doutrina atual, não a substituem: o teste A/B de 2026-10-14 manteve mola, saída com desfoque e flutuação de leve (as trocas do motionmaxxing foram rejeitadas).

Origem do plano: proposta do motionmaxxing (Tejas Makwana, Apache-2.0), análise interna de 2026-10-14 (seção C).

## Onde entra no fluxo
roteiro aprovado → **rascunho feio** (abaixo) → construção → `montar.py --checar` → folha → **`qa/quadro_parado.py` (diagnóstico)** → OK do criador → render final.

## Portões
| Portão | Medida | Estado |
|---|---|---|
| Lint, layout, contraste | `hyperframes check`, 0 erros | REPROVA (existe: `montar.py --checar`) |
| Quadro parado / campo vazio | `motor/hf/qa/quadro_parado.py`: luma média < 0,35/255 por ≥ 0,6 s; campo vazio > 3 quadros; mede no painel (`--regiao 0,0,1080,900`) porque a câmera embaixo esconde a UI parada | DIAGNÓSTICO (existe). Cada trecho apontado se resolve pela doutrina atual (`doutrina-movimento.md`): ganha ação na palavra, número rolando, mola ou saída com desfoque, ou tem motivo registrado (leitura da prova). A flutuação de leve do aparelho (regra 10) é padrão da doutrina, não maquiagem |
| Só transform (NullMotion 12) | no `anima.js`, animar só x, y, scale, opacity, filter; `left`, `top`, `width`, `height`, `margin` travam no render por quadro. Pra fechar um buraco, escala a peça a 0 e desliza as vizinhas com x | parcial (o lint pega parte); grep a criar |
| Mola, não ease pronto | grep por `back.`/`elastic` no `anima.js` | a criar |
| Área segura | nada visível fora de 90..990px no x, zoom incluído | a criar (precisa do coletor de DOM) |
| Texto legível | texto da prova legível no tamanho final de celular (~28px renderizados como alerta) | a criar (coletor de DOM) |
| Lista anti-IA (C1-C7, D1, P1, T1, V1-V5) | `anti-ia.md`, por snapshots do DOM | planejado: `lint_anti_slide` + `lint_anti_ia` |
| Card final (só filme de marca/vinheta; sem regra na doutrina atual, só se o Felipe aprovar) | lockup resolvido 0,6 a 1,4 s; CTA ≤ 25% da peça; medido por marcador, nunca adivinhado pelo último corte | planejado: `card_final.py` |
| Consolidação | PASSA / REPROVA / ALERTA / ERRO / INDETERMINADO; falha da ferramenta é ERRO, nunca PASSA | planejado: `portoes.py` |

## Planejado (ordem do motionmaxxing, nada disso existe ainda)
1. `manifesto-qa.json` por render, exportado pelo `kit/video.py` a partir das cenas: perfil (`demo_falada` ou `marca`), regiões por tempo (painel, câmera, legenda), eventos (palavra, segundo, ação, resultado), **pausas permitidas com motivo**, `cta_inicio`, `lockup_resolvido`. É o que deixa o `quadro_parado` reprovar só imobilidade NÃO justificada.
2. `coletar_dom.js` carregado na página de QA aberta pelo PORTAL do Maestri (`maestri portal create <url> "QA HyperFrames"`), nunca navegador escondido. Precisa posicionar o runtime do HyperFrames no tempo absoluto (o `seek` da timeline sozinho não basta: `.clip`, `data-start`, mídia). Sem adaptador correto, a coleta fica bloqueada, não simulada.
3. Lints anti-slide e anti-IA sobre o JSON exportado (coordenadas relativas à região útil, regex com acento e português, interface oficial com tratamento semântico).
4. `card_final.py` e `portoes.py`.

**Critério pra ligar `--estrito`:** um render falado e um filme de marca anotados à mão (pausa de leitura legítima, UI congelada, lacuna vazia, grão animado, legenda sobre UI parada, card final longo e ausente), comparando falsos positivos e negativos. Os 6 testes atuais validam só o detector mecânico.

**Primeira medição (Katana v3, 2026-10-14):** quadro inteiro PASSA nos 3 ganchos; painel de cima aponta 16 trechos em cada (maior ~2,2 s, por volta de 37,5 a 40,2 s, interface mostrando referência e prompt enquanto ele fala: leitura plausível). Os três têm ~2 s de hold final no painel. Ninguém reeditou nada por causa disso: é a amostra pra calibrar.

## Loop de crítica (nota de 1 a 10 até tudo dar 8+) · OBRIGATÓRIO antes de mostrar
Fonte: artigo do @0xMovez (passos 02 e 11). Vale em qualquer motor (HyperFrames ou Remotion): as folhas saem do vídeo renderizado.
1. **Folhas** (`motor/hf/qa/grade.py`, qualquer vídeo):
   - grade do trecho, 2 quadros por segundo: `grade.py <video> <saida.jpg> --de S --ate S --cada 0.5`
   - tira de 12 quadros seguidos em volta de cada ação rápida, troca de cena e entrada/saída de câmera: `grade.py <video> <saida.jpg> --tira S`
   - leitura pequena (player de notebook a 640 px; vertical a 360): `grade.py <video> <saida.jpg> --celular`
2. **Olhar como diretor carrasco, não como autor orgulhoso.** Nota de 1 a 10 em cada critério:
   | Critério | O que é 8+ |
   |---|---|
   | Gancho | a primeira palavra da fala já tem imagem forte; nada de quadro vazio no começo |
   | Leitura | todo texto legível na folha `--celular`; nada borrado por escala |
   | Movimento | mola, nada desliza linear, nada pula, nada sobrepõe na troca |
   | Ritmo | algo novo a cada palavra-chave; nenhum trecho morto de mais de ~2 s fora leitura |
   | Composição | uma ação herói grande, área segura, nada no canto, nada descentralizado |
   | Marca | branding certo (tokens), logo oficial na cor original, print conferido (é o produto citado e não outro parecido) |
   | Sincronia | a ação cai na palavra que ela ilustra (±3 quadros) |
   | Câmera intacta | `cor_camera.py` ok em todo motion que toca a câmera (abaixo) |
   | Mesma família | lado a lado com o calibre já aprovado da série (style_guide), parece o mesmo filme; segue a receita do estilo escolhido no seletor (`referencias/modulos/estilos.md`) do começo ao fim; misturar linguagens (traço + card de borda) não passa de 6 (lição de 2026-11-03, 9A reprovada) |
3. **Caçar de propósito:** proibidos A1 a A7 (`anti-ia.md`), texto sobrepondo na troca, coisa deslizando sem mola, texto borrado, batida morta, bonequinho cartoon, frase palavra por palavra, câmera ficando transparente na entrada.
4. **Os 3 piores problemas com o segundo de cada um**, corrigir, re-renderizar só o trecho, folhas novas, notas novas. Mínimo 2 rodadas; para quando tudo der 8+; no máximo 4 (se não chegar, mostra com a nota e o problema escrito).
5. **Registro:** `review_log.md` na pasta do vídeo (ou da série): rodada, notas, 3 problemas, o que foi feito.

## Portão de cor da câmera (A7) · REPROVA
O Felipe viu a câmera ficar "mais fosca ou mais forte" quando o motion entra (2026-10-22 e 2026-11-03). Medição de 2026-11-03 numa publi de vídeo longo: com a câmera parada no lugar, a cor é idêntica (diferença 0,4 a 0,6 de 255); o que muda é a **entrada**: por ~0,3 s o motion entra com fade de opacidade POR CIMA da câmera e a câmera recortada entra também com fade, então a pele mistura com o fundo azul-escuro (fosca, azulada). Os compositores antigos (`compor*.py` dos vídeos longos antigos) também têm no modo "vidro" um `eq=brightness=-0.03:saturation=1.15` na câmera desfocada atrás do vidro.
- **Regra:** a câmera nunca fica translúcida. Ela entra e sai inteira (corte seco dela ou deslize com opacidade 1); quem faz fade é o motion por TRÁS dela, ou o motion entra por máscara/deslize. Nada de filtro de cor na câmera. Tudo em BT.709, mesmo range, conferido no fim.
- **Medida:** `motor/hf/qa/cor_camera.py <base.mp4> <final.mp4> <segundos> --regiao x,y,l,a [--regiao-final x,y,l,a]`, com instantes logo antes, durante a entrada (a tira mostra onde) e no meio de cada motion. Diferença média acima de 2 reprova e o script diz se ficou mais fosca ou mais forte.

## Quadros de teste antes de animar (série)
Em série (aulas, vídeo longo inteiro), antes de animar: um quadro parado de 2 ou 3 motions DIFERENTES, no visual final, numa folha só, passado no loop de crítica e mostrado ao criador. Só depois do OK do visual o resto é animado (ele pediu ver a estética antes de renderizar tudo, 2026-10-07, e de novo em 2026-11-03).

## Portão visual antes do acabamento (NullMotion 13: rascunho feio)
Antes de branding e acabamento, cada seção do roteiro de motion vira um rascunho preto e branco com UM movimento (caixas e texto cru, sem cor, sem vidro, sem brilho). Folha do rascunho conferida: se ele não conta a história sozinho, o acabamento não salva, e a seção volta pro roteiro. Vale pra qualquer estética. Não é script: é uma folha a mais entre o roteiro aprovado e a construção.

# Camada de estética premium (OPCIONAL)

A doutrina diz COMO se mexe (mola, zoom, saída). Esta camada diz COMO PARECE quando o padrão Apple claro não basta. É **opcional e escolhida por vídeo**, declarada no roteiro de motion (ou na pauta) com a linha `estetica: obsidiana`. Sem essa linha, vale o de sempre.

**O que esta camada NÃO muda:** o padrão de fábrica continua `apple` claro; nada do que o criador aprovou no `MEMORY.md` é revogado (interface real, uma cor de destaque, logo oficial na cor original, Clawd só no gancho, legenda seca, som só de interface). Em conflito, vale o `MEMORY.md` e a doutrina; esta camada cede.

Fontes: análise do NullMotion (item 2, análise interna de 2026-10-14), um motion de produto de referência (2026-10-09) e estética aprovada de vídeo longo.

## Já sabido (antes do NullMotion)
- Motion de produto de referência (2026-10-09): cortes curtos, cartela de cor chapada com grade de vistas, meio-tom, número gigante, macro rápido, logo digitando. Bloco de 2s por cena com título é lento demais.
- Vídeo longo (aprovado): serifa de display, raio pequeno, logo original solta, ilustração no lugar de texto, virada muda.

## Regras da camada obsidiana (NullMotion, regras 1 a 11)
1. **Branding escuro "obsidiana"**, segunda opção ao lado do `apple` (não substitui): fundo #050506, poço de luz radial de cima (branco 16% → 0), vinheta, grão a 6 a 8%. Cards e controles: gradiente 42 → 7, borda 1px branca 12 a 20%, reflexo interno 1 a 2px no topo, sombra `0 40px 90px` preta a 55%. *A fazer:* `kit/brandings/obsidiana.json` (cores e sombras cabem nas variáveis atuais; poço de luz, vinheta e grão pedem uma classe de fundo no `kit.css`, porque hoje o branding só troca variáveis).
2. **Texto herói cromado:** sans pesada 780 a 800, tracking -0,05em, entrelinha 0,88, gradiente vertical #fff → #dedee2 → #8e8f97 recortado no texto, drop-shadow macia. Em número, gradiente em CADA dígito/span (no pai vaza por baixo de filho transparente; o `P.roll` tem filhos).
3. **Par tipográfico:** gigante pesado + microtexto mono maiúsculo (Geist Mono), tracking 0,2em, 40 a 50% de opacidade, com um tracinho na cor de destaque. Rótulo, nunca frase.
4. **Ambiente antes do objeto:** o palco (luz, atmosfera, guia) nasce 0,1 a 0,2s antes do herói. No escuro, fundo liso é proibido.
5. **Transição por portador:** em vez de corte, um elemento (risco de luz, linha, o próprio objeto) sai da cena atual e vira peça da próxima. Estende a regra da doutrina "a mesma peça atravessa cenas" pra luz.
6. **Escalonamento curto:** irmãos entram com 40 a 90 ms de diferença; entrada 0,4 a 0,8s; depois SEGURAR o quadro resolvido (≥0,8s) antes de sair. Num reels sincronizado, o "segurar" respeita a próxima palavra-gatilho da pauta.
7. **Antecipação + um overshoot só:** o herói comprime (0,93/1,06) antes de assentar com um único quique contido, usando `estalo`/`chegada` do kit. Quique só no herói, nunca em tudo.
8. **Um brilho especular por objeto, uma vez.** Sheen atravessa e some; nada de glow piscando em loop.
9. **Profundidade em camadas:** atmosfera desfocada atrás, órbita/guia fina no meio, objeto, sombra de contato desfocada embaixo. Leve `rotationX` na entrada que assenta reto.
10. **Entrada por máscara** pra texto grande (desliza de dentro do recorte) em vez de fade.
11. **Regras negativas:** sem ladrilho genérico, sem bob em loop, sem spam de brilho, sem "telemetria decorativa" (números e HUD que competem com a mensagem), marca nunca distorcida.
   - **Conflito a decidir:** a doutrina manda "tudo flutua de leve" (seno de 5px). Dentro da camada obsidiana, a flutuação fica DESLIGADA no herói (vale o "sem bob em loop"); no `apple` claro segue como está. Confirmar com o criador no primeiro vídeo obsidiana.

Regras 12 (só transform) e 13 (rascunho feio por seção) estão em `portoes.md`, porque valem pra qualquer estética.

## Ressalva (NullMotion, regra 14: decisão do criador)
Os filmes do NullMotion usam texto palavra por palavra com desfoque no gancho. O Felipe **reprovou em 2026-10-09** a frase que aparece e depois completa (`P.cena_texto`). **Não reintroduzir sem perguntar.** Se ele autorizar um teste, só com UMA palavra enorme que a câmera atravessa, nunca frase de legenda.

---
name: edicao-video
description: Edita vídeo GRAVADO com fala, do bruto com retakes ao vídeo pronto, no HyperFrames, e detecta sozinha o formato pelo bruto - em pé vira reels/shorts/TikTok (câmera embaixo, motion em cima, legenda, trilha), deitado vira vídeo longo de YouTube, aula ou publi 16:9 (câmera cheia, motion só onde explica, legenda e trilha opcionais). Escolhe o último take de cada fala, corta, tira buraco mudo, sincroniza a fala palavra por palavra, decide ONDE e QUANDO entra cada motion (pauta com portão) e encomenda as cenas à skill motion-designer na mesma composição, confere e renderiza. Também faz o modo overlay (vídeo já editado por outra pessoa, devolve o .mov transparente pro Premiere, After Effects ou CapCut), o formato mascote (vídeo 100% animado narrado pela voz do criador, só se ele tiver mascote) e o questionário de perfil sozinho. Use quando o criador mandar um bruto gravado e disser "edita esse vídeo", "edita esse reels", "edita esse bruto", "edita esse vídeo inteiro", "faz a edição completa", "corta esse vídeo", "escolhe os takes", "põe legenda e trilha", "faz o motion desse vídeo", "edita esse vídeo do YouTube", "edita essa aula", "edita igual a referência", "formato mascote", "vídeo animado com meu mascote", ou "configura a skill de vídeo comigo" (questionário de perfil). Vídeo gravado com fala = esta skill, mesmo quando o pedido fala só em motion. NÃO use para motion solto sem vídeo gravado (vinheta, demo de app, peça 16:9 do zero, motion pra site: isso é motion-designer), para vídeo gerado por IA, thumbnail ou carrossel.
---

# Skill: edicao-video

Edição de vídeo com IA: do bruto com retakes ao vídeo pronto, vertical ou horizontal. O MOTION (cenas, peças, movimento, branding) é da skill **motion-designer**; esta skill decide o que entra, onde e quando, e monta o resto do vídeo em volta.
- **Motor compartilhado, não duplicado:** os scripts moram em `../motion-designer/motor/hf/` e o estúdio em `studio-hf/` na raiz do repositório (ou `MOTION_STUDIO_HF`). Nesta skill, `MD` = `../motion-designer` (o `..` resolve pela pasta real do repositório, então funciona pelo link em `.claude/skills/` ou `.agents/skills/`).
- **Doutrina desta skill:** `referencias/doutrina-edicao.md` (vale nos dois formatos) + o padrão do formato: `referencias/vertical.md` (reels) ou `referencias/horizontal.md` (vídeo longo, aula, publi 16:9). **Contrato com a motion:** `../motion-designer/referencias/contrato.md`.

## Setup (leia antes de executar)
0. `../motion-designer/perfil.md` (pessoal, um perfil só pras duas skills). Se não existir, rode o questionário (`referencias/onboarding.md`) antes de editar.
1. `HANDOFF.md` se houver trabalho em andamento.
2. `MEMORY.md` (pessoal): o que o criador aprovou e reprovou na EDIÇÃO.
3. `referencias/doutrina-edicao.md`: OBRIGATÓRIO antes de escolher takes.
4. **Detectar o formato:** `python3 MD/motor/hf/preparar.py` olha o bruto (em pé = vertical, deitado = horizontal, já girando vídeo de iPhone gravado de lado). Ler `referencias/vertical.md` OU `referencias/horizontal.md`, não os dois. Se o criador pedir o contrário do bruto (ex.: reels a partir de bruto deitado), confirmar e passar `--vertical`/`--horizontal`.
5. Na fase de construção, carregar a skill **motion-designer** (o `SKILL.md` e a doutrina dela) antes de escrever qualquer cena.

## Questionário sozinho ("configura a skill de vídeo comigo")
Rodar `../motion-designer/referencias/onboarding.md` inteiro, sem bruto nenhum, e gravar o `perfil.md`. Responder no fim em 2 linhas o que ficou salvo e onde (o arquivo fica só no computador do criador, nunca vai pro Git).

## Fluxo (o mesmo nos dois formatos)
1. **Roteiro + referência ou briefing:** ler o texto exato de cada fala (de onde o `perfil.md` disser). No vídeo longo o roteiro é o MAPA do corte (ordem dos tópicos), não o texto: ele diz qual take é o certo e o que é desvio. Referência de EDIÇÃO (ritmo de corte, legenda, quando a câmera some) é desta skill; referência de MOVIMENTO vai pra motion-designer analisar (`../motion-designer/referencias/retroalimentacao.md`).
2. **Takes:** `python3 MD/motor/hf/takes.py <bruto>` (um trecho de fala por linha, cada um transcrito sozinho). Regra: o ÚLTIMO take de cada fala; murmúrio ensaiando não é take; ouvir na dúvida. Ler a lista INTEIRA antes de escolher (instrução de corte falada pelo criador pode vir minutos depois do trecho).
3. **Cortes:** `cortes.json` (`[[inicio, fim, "texto exato"], ...]` na ordem do bruto, folga ~0,08 s antes e ~0,1 s depois) e `python3 MD/motor/hf/preparar.py <id> <bruto> <cortes.json>` → proxy no formato certo + `edicoes/<id>.json` (orientação, falas, tempo por palavra). Em seguida, **`python3 MD/motor/hf/qa/buracos.py <id>`** (0 buracos: silêncio de 0,6 s ou mais dentro de um corte sai, partindo o corte).
4. **Pauta de motion (PORTÃO, obrigatório):** a tabela `| tempo | fala | modo | ação herói | peça |` + 1 linha com branding, som, trilha e duração, no formato do contrato (`pauta.md` na pasta do vídeo). Modos: vertical `topo`/`cheio`; horizontal `cam` (sem nada), `sobre` (por cima da câmera, lado livre) ou `cheio`. Aqui esta skill decide onde a câmera some, em que PALAVRA cada ação cai (`v.W`), o que é texto já na tela (sem legenda repetida) e onde a legenda fica. **Motion só onde explica algo** que a tela e a câmera não mostram: na dúvida, câmera. Esperar o OK do criador.
5. **Esqueleto:** `python3 MD/motor/hf/novo.py modelo-editado <topico>/<slug>` (vertical) ou `modelo-editado-horizontal` (horizontal). No `montar.py`, esta skill escreve a parte de EDIÇÃO: `Video(formato="editado", edicao=, modos=, manter=, legenda=, trilha=, trilha_inicio=)` (a orientação vem da edição), os tempos nomeados (`v.tempos`), as chamadas `v.cena` / `v.tela_cheia` com `de`/`ate` e os `v.som` de ritmo. O CONTEÚDO de cada cena fica marcado `# MOTION: <id>` pra motion-designer preencher.
6. **Motion:** carregar a motion-designer e passar a pauta aprovada. Ela preenche as cenas (peças do kit, `estilo.css`, `anima.js`), confere a folha contra os portões dela e devolve (contrato, seção "Volta").
7. **Conferir a edição:** `python3 MD/motor/hf/montar.py <slug> --checar` (0 erros) e `python3 MD/motor/hf/folha.py <slug> <saida.png> <segundos...>` nos pontos de corte, troca de modo e CTA (no vídeo longo, também `MD/motor/hf/qa/grade.py` pra grade do vídeo inteiro). Portões da edição: `doutrina-edicao.md` (fim) + `portoes-edicao.md`.
8. **Prévia** (opcional): `python3 MD/motor/hf/previa.py <slug>`.
9. **Render** só com OK: `python3 MD/motor/hf/render.py <slug> <saida>`.
10. **Acervo + retroalimentação:** ficha e catálogo no lugar do `perfil.md`; aprendizado de edição na `MEMORY.md`; de movimento, a motion-designer registra; o que vale pra todo criador sobe pra doutrina (PR, `COLABORACAO.md`).

## Modo overlay (vídeo já editado por outra pessoa, só falta o motion)
`python3 MD/motor/hf/transcrever.py <video>` → esta skill faz a pauta (pontos de motion por palavra) → `novo.py modelo-overlay`, `Video(formato="overlay", duracao=<exata>, palavras=<json>)`, `v.trocas(...)` → motion-designer preenche as cenas → `render.py` sai `.mov` ProRes 4444 com alfa. Sem legenda, sem som, sem trilha (o editor do criador mixa). No vídeo longo, o mesmo vale pra gerar só as faixas de motion e compor por cima do exportado (`horizontal.md`, "Vídeo muito longo").

## Formato mascote (opcional: só aparece se o criador tiver mascote)
Vídeo 100% animado, sem câmera, narrado pela voz do criador. Só oferecer se o `perfil.md` disser que existe um mascote (pasta em `studio-hf/public/pessoal/mascotes/<nome>/`); quem não tem não vê o modo. Receita completa em `referencias/formato-mascote.md` (LER INTEIRO antes). Resumo: entra roteiro (ele grava a narração), áudio/vídeo gravado ou link de referência (vira roteiro primeiro) → `MD/motor/hf/bruto_de_audio.py` se for só áudio → takes, `cortes.json`, `preparar.py` → pauta no formato do mascote (passo, manchete de 2 linhas, card, pose) com PORTÃO → `novo.py modelo-mascote <topico>/<slug>` → `m.tela(...)` por linha da pauta + `m.fechar()` → check + folha → render com OK. Camada fixa em `studio-hf/kit/mascote.py`, branding `mascote` (pessoal), sprites em `studio-hf/public/pessoal/mascotes/<nome>/`.

## Trilha e som
- Vertical: trilha de fundo em TODO reels editado, bem baixa (acervo pessoal, `python3 MD/motor/hf/trilha.py <arquivo> <slug> "<clima>"`); escolha pelo clima, declarada na pauta. Horizontal: opcional, declarada na pauta.
- Som de ritmo (corte, entrada de tela cheia) é desta skill; o som que nasce DENTRO de uma peça (clique do cursor, check) já vem da peça da motion-designer. Só som de interface, baixo.

## Regras
- Pauta antes de gerar, sempre. Nada de render sem OK.
- Último take de cada fala. Câmera até o fim. Legenda entra seca. Nada de buraco mudo.
- Esta skill nunca escreve o conteúdo de uma cena: se precisar de motion, encomenda pela pauta.
- Motion só onde explica algo; câmera cheia não pede motion.
- Área segura (~90 px nas laterais no reels; no 16:9, nada colado na borda), zoom incluído.
- Antes de entregar, varrer a tela gravada atrás de dado sensível (senha, chave, IP, e-mail, número) e avisar com o tempo (`horizontal.md`).
- Regras de texto e resolução de saída do criador: `perfil.md`.

## Portões automáticos
`referencias/portoes-edicao.md`: buraco mudo já é script (`qa/buracos.py`); os outros (sincronia, loudness, área segura da legenda, câmera até o fim) estão descritos lá pra virar checagem por script.

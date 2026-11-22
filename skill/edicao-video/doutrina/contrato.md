# Contrato entre quem encomenda o motion e a motion-designer

Quem encomenda: `edicao-video` (reels e vídeo 16:9 editado no HyperFrames), uma skill de produção de vídeo longo (faixas de YouTube) ou o criador direto. A composição é UMA só (um `montar.py`, uma timeline): a divisão é de responsabilidade, não de arquivo renderizado. Render separado e colado depois por cima perderia a sincronia do zoom, a troca topo/cheio com mola e a cor da legenda que depende do fundo.

## Vai (quem encomenda entrega)
Arquivo `pauta.md` na pasta do vídeo (`studio-hf/acervo/<topico>/<slug>/`), aprovado pelo criador:

```
formato: editado | overlay | horizontal
duracao: 27.2            # segundos, exata
branding: apple · destaque: #D97757
trilha: girlfriends (só editado) · som: interface

| id | de | ate | modo | fala (texto exato) | palavra-gatilho → segundo | ação herói | peça sugerida | assets |
|----|----|-----|------|--------------------|---------------------------|------------|---------------|--------|
| m1 | 0.00 | 2.10 | topo | "o opus acabou de matar o capcut" | matar → 1.42 | ícone do CapCut parte em dois | logo + clawd | claude-color, capcut |
| f1 | 7.30 | 9.05 | cheio | "só duas coisas" | duas → 8.02 | (cena ilustrada, não frase) | a definir | - |
```

Mais, no `montar.py`: o `Video(...)` configurado, os tempos nomeados (`v.tempos`) e cada `v.cena` / `v.tela_cheia` com `de`/`ate` e o conteúdo marcado `# MOTION: <id>`.

Restrições que viajam junto: painel de 900px no topo (ou 1920 no cheio), área segura de 90px, texto já na tela não ganha legenda (avisar quem encomenda), duração que a ação tem até a próxima palavra.

## Volta (a motion-designer devolve)
- O conteúdo de cada cena preenchido (peças do kit, `estilo.css`, `anima.js`), sem tocar no esqueleto.
- `montar.py --checar` com 0 erros e a folha dos segundos da pauta, conferida contra a doutrina, a lista anti-IA e os portões.
- Uma linha por cena: o que foi feito, se algo não coube no tempo (pedido de ajuste, nunca mudança silenciosa de tempo) e peça nova promovida pro kit, se houver.
- Quem encomenda renderiza.

## Solo
Sem encomenda, a própria motion-designer escreve a pauta (sem colunas de fala) e segue o mesmo formato.

# Doutrina de edição (o que faz o vídeo editado pela IA soar humano)

Vale pra qualquer criador e pros dois formatos (reels e vídeo longo). O que é só de um formato está em `vertical.md` ou `horizontal.md`. Nasceu das regras de "Edição" e "Som" da `doutrina-movimento.md` da motion-designer (2026-09-28 a 2026-10-09), que passam a morar aqui. O que é MOVIMENTO (mola, zoom, peça, interface real) continua lá. As regras de corte de vídeo longo nasceram da edição de mais de 10 vídeos de YouTube (2026-09-30 a 2026-11-02).

## Takes e corte
- **Take certo = o ÚLTIMO de cada fala** repetida (salvo o criador dizer "usa a última / logo após"). Murmúrio ensaiando a próxima fala NÃO é take. Mapear com `takes.py` e ouvir na dúvida.
- Folga ~0,08s antes e ~0,1s depois de cada fala.
- **Olhada pro lado / piscada no fim do take:** cortar a imagem antes do desvio, sem cortar a última palavra.
- A câmera vai até o último frame da composição (o último corte estica a imagem; o som para no fim da fala).
- **Nada de buraco mudo:** o corte final não tem trecho sem som. Espera, tela sem fala, pausa longa e trecho acelerado mudo saem inteiros (só ficam se o criador pedir com essas palavras). Silêncio de 0,6 s ou mais dentro de um corte = partir o corte. Trava: `MD/motor/hf/qa/buracos.py <id>` antes da pauta.
- **Instrução de corte falada no bruto vence o roteiro** ("pode tirar essa parte", "vou refazer tudo", "aqui só a câmera"): tirar a fala de instrução do corte e aplicar o pedido. Ela pode vir muitos minutos depois do trecho, então ler a lista de takes INTEIRA antes de escolher.
- Comentário pra si mesmo (erro, palavrão, "não sei como fiz antes") sai.

## Sincronia
- A ação da tela acontece NA palavra que ela ilustra (±3 frames). Conferir quanto tempo existe entre as palavras antes de pedir a ação (arrastar precisa de ≥1,2s; número em trecho curto vira degraus).
- Quando a fala lista N coisas, as N entram juntas e a etiqueta de cada uma aparece na palavra dela.

## Modos de tela (decisão desta skill, registrada na pauta)
- Vertical: `vertical.md` (motion no topo, câmera embaixo, até 2 telas cheias). Horizontal: `horizontal.md` (câmera cheia, sobreposição, tela cheia).
- **Motion só onde explica algo** que a câmera e a tela não mostram. Fala solta, pontuação, transição e comentário ficam só na câmera.

## Legenda
- No vertical, sempre. No horizontal, opcional (declarar na pauta).
- 2 a 3 palavras, minúscula, sem caixa, com sombra, **entrada seca** (mola ou desfoque parece legenda tremendo); altura variável (divisa / peito / embaixo na tela cheia); escura quando o fundo é claro.
- Texto que já aparece na tela (comando digitado num chat) não ganha legenda repetida.

## Som e trilha
- Trilha de fundo em todo reels editado (no horizontal, opcional), normalizada em -20 LUFS, volume 0,14 (~17-19 dB abaixo da voz), fade de 0,6s e 1,5s.
- Só som de interface (clique, pop, digitação, notificação), baixo (≤0,3). Laser, whoosh, impacto e riser ficam mudos (brigam com a trilha).
- Overlay sai sem trilha e sem som.

## Portões da edição (conferir na folha antes de mostrar)
- [ ] Último take de cada fala; nenhum ensaio.
- [ ] `qa/buracos.py` sem buraco mudo.
- [ ] Toda ação herói da pauta cai na palavra (±3 frames).
- [ ] Legenda dentro da área segura, cor certa pro fundo, sem repetir texto da tela.
- [ ] Câmera até o último frame; nenhum corte com olhada pro lado.
- [ ] Trilha presente e baixa (no reels); nenhum som fora do banco de interface.
- [ ] Nenhum dado sensível visível na tela gravada (senha, chave, IP, e-mail, número) sem aviso.

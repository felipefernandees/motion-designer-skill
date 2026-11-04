# Padrão do formato HORIZONTAL (vídeo longo de YouTube, aula, publi 16:9)

O `preparar.py` marca a edição como `horizontal` quando o bruto está deitado. Composição 1920x1080 com a câmera no quadro inteiro. Vale junto da `doutrina-edicao.md`. Nasceu da edição de mais de 10 vídeos longos (brutos de 10 a 170 min) entre 2026-09-30 e 2026-11-02.

## Como o vídeo longo é
Aula prática com prova na tela: um assunto com nome (framework), um bloco por item, a tela ou a câmera em cada bloco. O criador fala de improviso em cima de tópicos e repete a frase até acertar: quase toda frase aparece de 2 a 5 vezes no bruto, e metade do bruto costuma ser silêncio. **O roteiro (ou a lista de tópicos na ordem) é o que deixa o corte bom**: nunca editar sem ele aberto.

## Escolher o take (leia a lista de takes INTEIRA, com o roteiro ao lado)
- **O último take completo vence**, por frase (não por bloco). O trecho de cima costuma ser o erro.
- Trecho que termina em reticências, palavra pela metade, ou é só "E aí", "Hum", "Tchau", "Obrigado", "Legenda por..." é lixo (ruído ou invenção do transcritor).
- **Bloco inteiro refeito** (reexplica minutos depois, "vou refazer tudo"): fica a segunda versão inteira, sem misturar. O que a primeira dizia a mais vai pra lista de falas não usadas, com tempo, pro criador decidir.
- Último take que perdeu um detalhe bom de um take anterior: listar a alternativa com o tempo do bruto no relatório.
- Trecho longo com a frase boa no começo e o erro no fim: cortar o `fim` antes das primeiras palavras do erro. Repetição no começo: começar depois dela.
- Pergunta dita duas vezes em sequência: tirar uma.
- Demonstração na tela (formulário, ditado aparecendo): só o trecho em que ele fala; silêncio no meio sai.
- Pausa de mais de ~1 s no meio de um bloco contínuo sai (o `qa/buracos.py` acha).
- Os cortes ficam na **ordem do bruto** no `cortes.json`, mesmo quando ele gravou fora da ordem do roteiro (ele costuma avisar falando). Trecho fora de ordem embaralha os tempos.

## Modos de tela (registrados na pauta)
- `cam` (padrão): câmera cheia, nada por cima. Abertura, a primeira frase de cada bloco, comentário, transição e fechamento.
- `sobre`: `v.cena(...)` desenha por cima da câmera, **sem fundo**, no lado livre do quadro (olhar um quadro do bruto antes: a câmera pode estar espelhada e o lado livre troca). Lista simples, selo de CTA, nota pra "pausar e ler" (rolando devagar num canto, nunca tela cheia).
- `cheio`: `v.tela_cheia(...)` cobre a câmera quando o motion explica um conceito, teoria ou "como funciona por dentro".
- **Motion só explica o que NÃO está na tela.** Tutorial, plano sendo escolhido, cupom, clique, prompt sendo colado: a tela já explica, motion ali só repete. Nada de motion curto de 3 a 6 s pra enfeitar frase. Tela cheia em toda fala de bastidor cansa.
- Virada de bloco: um respiro visual curto (tela cheia de 2 a 3 s com o próximo item) quando o criador não disse o nome do bloco de forma nítida.
- Print de produto: abrir a imagem e conferir a marca antes de usar.

## Legenda, trilha e saída
- Legenda opcional (`legenda=True`): uma altura só, no terço de baixo; escurece sozinha em cima de tela cheia clara.
- Trilha opcional, declarada na pauta. CTA de YouTube é link na descrição e no comentário fixado, nunca "comenta PALAVRA".
- Resolução: perguntar (ou ler no `perfil.md`) se sai em 1080p, 2K ou 4K e se é pra YouTube ou comunidade.

## Antes de entregar (o que já pegou de surpresa)
- **Dado sensível na tela gravada:** senha (diálogo de painel, root), chave de API em texto, IP (SSH, barra do navegador), e-mail de login, números de telefone em arquivo aberto, cartão no checkout. Varrer a tela em resolução alta (folha de quadros a 1 por segundo nos trechos de setup), não confiar na fala ("tá tudo escondido"), listar com o tempo final e recomendar borrar ou cortar.
- **Virada de cabeça no fim do take:** o criador vira o rosto logo depois da frase; em câmera cheia isso vira um tranco a cada corte. Recuar o fim do corte até uns 4 quadros antes do começo da virada, nunca antes do último som + 0,05 s.
- **Vídeo tocando na tela com fala dentro** (podcast, resultado com voz): o transcritor pega como fala do criador. Limitar à mão: a fala + uns segundos da reprodução. Resultado tocando nunca acelera (voz e música distorcem); mostrar a melhor versão por mais tempo e as outras curtas, sempre com a reação dele.
- Número falado pode não bater com o painel na tela (atraso de atualização): avisar antes de fazer motion com o número.
- Fala prevista no roteiro que não foi gravada: listar como pendência (pode mudar o que o aluno consegue fazer, ou a marca pode cobrar numa publi).
- O transcritor inventa frase repetida em trecho de silêncio longo e pode pular uma frase inteira: na dúvida, transcrever só aquele pedaço e conferir.

## Vídeo muito longo (20 min ou mais)
- O `takes.py` e o `preparar.py` aguentam (cada trecho de fala é transcrito sozinho, que é o que funciona: transcrever o bruto inteiro de uma vez inventa frase e embaralha os tempos; transcrever só a fala concatenada junta takes repetidos num só). Rodar em segundo plano e não deixar o computador dormir.
- Render da composição inteira em 4K é lento. Alternativa: renderizar só as faixas de motion como overlay (`.mov` com alfa) e compor por cima do vídeo cortado com ffmpeg, em blocos de ~150 s (com dezenas de clipes de uma vez no 4K o ffmpeg morre sem mensagem). ProRes 4444 em 4K pesa ~90 MB por segundo: conferir o disco antes.
- **Cor única:** se uma parte do vídeo passa por conversão de cor e outra não (faixa cheia `pc` x faixa limitada `tv`), o resultado mistura trecho lavado com trecho saturado. Converter o vídeo inteiro uma vez (BT.709, faixa limitada) antes de compor e conferir no player do sistema (QuickTime), não só no ffmpeg.
- Conferir os tempos no arquivo exportado, não no plano: trecho acelerado ou ajustado muda a duração.

## Modelos
- `modelo-editado-horizontal` mostra os três modos (câmera cheia, sobreposição sem fundo, tela cheia) com legenda e som.
- Demo: `python3 MD/motor/hf/demo.py --horizontal` gera a edição `exemplo-h` (bruto deitado com 1 take errado).

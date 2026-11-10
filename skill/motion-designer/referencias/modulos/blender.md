# Módulo BLENDER (objeto 3D de verdade como camada de vídeo)

O Blender roda sem interface (`blender -b -P cena.py`), monta a cena de uma receita, renderiza uma sequência PNG com
alfa e o ffmpeg transforma em WebM VP9 com alfa (camada da composição) e, se pedir, em ProRes 4444 (pro editor).
A camada entra por cima das cenas do kit. Resultado em cache: `assets/blender/<nome>-<hash>/` (só renderiza de novo se
algo mudar). Origem: repo 4 do vídeo do Matt Penny (MCP for Blender, MIT, só a ideia). Ver `studio-hf/kit/modulos/blender/NOTICE`.

## Quando usar
- O objeto É o assunto: lançamento de produto, chip, ícone de app, logo em 3D, "o que tem dentro" (vista explodida),
  números que precisam de peso físico (colunas e prédios).
- Material que o navegador não faz bem: metal com reflexo de estúdio, vidro, verniz, sombra macia de contato (Cycles).
- Uma peça herói por vídeo, 3 a 6 s, com a frase do kit ao lado.

## Quando NÃO usar
- Interface, texto corrido, gráfico com muitos dados: peças do kit (HTML) são mais nítidas e mudam na hora.
- Física de muitos corpos: módulo `fisica` (assa no navegador, sem render externo).
- Quando ninguém vai olhar o objeto de perto: um ícone 2D bem iluminado custa zero e diz o mesmo.
- Máquina sem Blender (o módulo para com SystemExit e diz como instalar; não há plano B automático).

## Como chamar (montar.py)
```python
from kit.modulos import blender as B
r = B.heroi(v, "chip", texto="CORE", duracao=4, tamanho=(1080, 1080))   # roda o Blender (1a vez); depois é cache
v.cena("c1", 0, 4, cena_texto("O núcleo do seu conteúdo.", destaque=1, em=0.45, tamanho=124), sem_saida=True)
B.camada(v, r, de=0.0, x=1450, y=545, largura=1080, fade=0.18)            # x, y = CENTRO da camada em px
```
Receitas:
- `heroi(v, objeto, logo=, texto=, fonte=, material=, cor=, cor_logo=, entrada=1.0, arquivo=)`. Objetos: `"ladrilho"`
  (ícone de app em pé, marca em relevo), `"chip"` (chip de produto inclinado, marca brilhando na tampa), `"logo"` (o logo
  ou texto grosso e chanfrado), `"esfera"`, `"toro"`, `"capsula"`, `"arquivo"` (glb, gltf, obj, fbx, stl, blend; normaliza
  o tamanho). Materiais: `brilhante`, `fosco`, `metal`, `metal_escovado`, `vidro` (peça Cycles), `ceramica`.
- `explodido(v, rotulos=[...], arquivo=None, logo=/texto=, abre=0.7, duracao_abre=1.5, espaco=0.75, angulo=-52)`:
  sem arquivo, aparelho genérico em 6 camadas (vidro, tela, moldura, placa, bateria, tampa); com arquivo, cada malha é
  uma camada. Exporta a posição 2D de cada peça por quadro.
- `comparacao(v, valores, rotulos=, estilo="colunas"|"predios", destaque=None)`: colunas crescendo em cascata com
  mola, a maior (ou `destaque=i`) na cor da marca. Exporta a posição 2D do topo de cada coluna.
- `rotulos(v, r, camada, textos=[(titulo, subtitulo), ...], quando=[...], coluna=, tamanho=, faixa=(0.2, 0.8))`:
  legendas HTML que seguem o 3D quadro a quadro. No explodido: ponto na peça + linha em leque até uma coluna de texto. Na
  comparação: número em cima da coluna.

Opções comuns: `motor="eevee"|"cycles"`, `amostras`, `tamanho=(w, h)`, `cores={"fundo", "destaque", "tinta"}`,
`quadros=[1, 60, 120]` (só esses, pra conferir), `mov=True` (ProRes 4444 também), `ocupa`, `lente`, `elevacao`, `giro`
(graus de órbita no clipe), `sombra`, `foco`, `tom` ("Khronos PBR Neutral" mantém a cor da marca; "AgX" é mais filme).
Cores e fonte vêm do branding do vídeo (destaque, sobreDestaque, fonte display); nada fixo no módulo.

## Receita (fluxo)
1. Escolha o objeto pela frase. Uma peça herói; o texto do kit faz a leitura.
2. Confira com `quadros=[1, 45, 120]` (segundos de render) e componha os PNGs sobre a cor de fundo antes de pagar o vídeo.
3. Renderize em EEVEE. Só passe pra Cycles se o objeto for vidro ou se a sombra no chão for parte da cena (fundo claro).
4. Renderize só a área do objeto (`tamanho=(1080, 1080)` no 16:9), não o quadro inteiro: metade do custo.
5. Camada com `fade` curto (0,18 a 0,25 s) e a entrada do próprio 3D (`entrada=1.0`) fazem o objeto chegar assentando.
6. Brilho da marca atrás do objeto (radial em `--dest` a 25 a 30%) integra a camada no fundo; sem isso, parece colado.
7. Loop de crítica. Teste B pronto: `studio-hf/acervo/_testes/blender-heroi/` (review_log). Explodido e comparação com
   legendas: `studio-hf/acervo/_testes/blender-receitas/`.

## Pegadinhas
- **`<video>` não pode ficar dentro da cena** (elemento com `data-start`): o HyperFrames mostra o quadro errado e some
  no meio. Por isso `camada()` põe o vídeo solto na raiz. A cena por baixo é normal.
- **Shadow catcher só no Cycles.** No EEVEE o chão de sombra sai branco opaco; o módulo só põe o chão no Cycles.
- **Primeiro render em Cycles compila os kernels Metal (~3 min, uma vez por versão do Blender).** Não é travamento.
- **Vidro no EEVEE** precisa de refração por raio (o módulo liga); mesmo assim o Cycles é bem melhor pra vidro.
- **Cor da marca lavada:** texto emissivo com cor exata e pouca cor difusa (o módulo faz assim no chip); `tom="AgX"`
  dessatura azul e roxo saturados.
- **Cache:** o hash cobre argumentos, `cena.py` e os arquivos de entrada (svg, glb, fonte). Pra forçar, apague a pasta.
- Legendas do explodido: a âncora é o canto de cima à direita de cada peça; peça baixa (bateria) pode cruzar uma linha.
  Ajuste com `faixa=` ou a ordem dos `rotulos`.
- SVG: o importador do Blender lê formas preenchidas; traço sem preenchimento some. Logo com muitos detalhes finos: use
  `objeto="logo"` grande, nunca gravado pequeno.
- `fonte=` aceita ttf, otf, woff e woff2 (o padrão é a display do branding via @fontsource).

## Custo de render (Mac M4, 10 núcleos, 16 GB, Blender 5.2.3; medido com outros 4 terminais renderizando)
| O quê | Tempo |
|---|---|
| Chip herói, EEVEE, 1080x1080, 64 amostras | 0,9 a 1,15 s por quadro (4 s / 120 quadros: 113 a 126 s) |
| Chip herói, Cycles GPU Metal, 1080x1080, 96 amostras + denoise | 10 a 12 s por quadro (10x o EEVEE) + ~3 min de kernels na 1a vez |
| Explodido 1280x1080 / comparação 1920x1080, EEVEE | 0,9 a 1,0 s por quadro |
| Conversão PNG -> WebM VP9 alfa + ProRes 4444 (120 quadros) | ~5 s |
| Render do vídeo HyperFrames com a camada (4 s, 1080p) | ~6 s (a camada é só um vídeo; não pesa) |
Diferença visual EEVEE x Cycles no chip: quase nenhuma no fundo escuro; o Cycles ganha a sombra de contato e o
vidro. Regra: EEVEE por padrão.

## Blender MCP (opcional, pra conversar com o Blender ao vivo)
Repo: https://github.com/ahujasid/mcp-for-blender (MIT). Serve pra montar ou explorar uma cena conversando ("põe uma luz
de recorte azul", "importa um modelo do Poly Haven"), salvar o `.blend` e depois renderizar pelo módulo com
`objeto="arquivo"` (o render continua headless e reprodutível; o MCP não entra no render).
- Instalar tudo (uv, cliente MCP e addon): `uvx mcp-for-blender setup`. Só no Claude Code: `claude mcp add blender uvx mcp-for-blender`
  e o addon com `uvx mcp-for-blender install-addon`. Abra o Blender (painel N, aba MCP for Blender, Start MCP Server).
- Um servidor MCP por vez (não rode em dois clientes juntos).
- **Telemetria:** por padrão manda um registro anônimo mínimo (ID de instalação, ferramenta usada, versões, sistema).
  Desligar tudo: `DISABLE_TELEMETRY=true` no ambiente ou no `env` da config MCP. Conteúdo (prompts, código, capturas) só
  com opt-in nas preferências do addon.
- **Segurança:** a ferramenta `execute_blender_code` roda Python arbitrário no Blender aberto. Salve o trabalho antes.
  Nunca exponha a porta (9876) fora da máquina: não tem autenticação.

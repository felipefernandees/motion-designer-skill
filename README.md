# Kit de edição de vídeo com IA · edicao-video + motion-designer

> **Duas skills, um motor.** `edicao-video` edita o vídeo gravado (takes, cortes, sincronia, onde entra cada motion, legenda, trilha) e detecta sozinha o formato pelo bruto: em pé vira **reels**, deitado vira **vídeo longo de YouTube / aula / publi 16:9**. `motion-designer` cria o motion (cenas, peças, 16:9, overlay, vinheta). A de edição encomenda as cenas à de motion pela pauta (`skill/motion-designer/referencias/contrato.md`). Você fala normal; a IA escolhe a skill certa.

Funciona no **Claude Code**, no **Codex** e no **Antigravity** (as skills ficam em `.claude/skills/` e `.agents/skills/` da sua pasta).

Você manda o **bruto**, o **roteiro** e (quase sempre) um **vídeo de referência**. A edição:
1. acha cada fala no bruto e usa **o último take** de cada uma (retakes, ensaios e buracos mudos saem);
2. monta o vídeo no formato do bruto: no **reels**, câmera embaixo, motion em cima e até 2 telas cheias; no **16:9**, câmera cheia, motion só onde explica (por cima da câmera ou em tela cheia);
3. anima com **interfaces reais**, **logos oficiais**, **mola física**, zoom no ponto da ação e saída com desfoque;
4. põe **legenda** no seu estilo (opcional no 16:9), **efeitos sonoros de interface** baixinhos e **trilha**;
5. mostra a **pauta de motion** antes de construir, confere uma folha de quadros contra um checklist de qualidade e só renderiza com o seu OK.

Saídas: **reels pronto** (`.mp4`), **16:9 editado** (`.mp4`), **só o motion com transparência** (`.mov` ProRes 4444 com canal alfa, pra jogar por cima no Premiere, After Effects ou CapCut) e **motion 16:9** sem câmera.

Tudo roda na sua máquina, de graça: [HyperFrames](https://github.com/heygen-com/hyperframes) (vídeo em HTML, CSS e GSAP, código aberto), ffmpeg e whisper (transcrição local, sem API paga).

---

## Instalação (macOS; Linux e Windows: veja `PORTABILIDADE.md`)

### Jeito mais fácil: pedir pra sua IA
Abra a sua IA (Claude Code, Codex ou Antigravity) na pasta do seu segundo cérebro e cole:
> Instala no meu segundo cérebro o kit de edição de vídeo do repositório https://github.com/felipefernandees/motion-designer-skill: confere e instala o que faltar (Homebrew, Node 22+, Python 3, git, ffmpeg, whisper-cpp), clona em ~/motion-designer-skill e roda `python3 ~/motion-designer-skill/instalar.py --pasta "<esta pasta>"`.

### Na mão
```bash
brew install node ffmpeg whisper-cpp git        # Node 22 ou mais novo (nvm install 22 se o seu for antigo)
git clone https://github.com/felipefernandees/motion-designer-skill.git ~/motion-designer-skill
python3 ~/motion-designer-skill/instalar.py --pasta "/caminho/do/seu/segundo-cerebro"
```
O instalador:
- instala o estúdio (HyperFrames, GSAP e as fontes Geist e Inter Tight);
- baixa os modelos de transcrição (whisper base ~150 MB + small ~470 MB pro tempo por palavra);
- instala as ~950 logos oficiais de apps e IAs e os sons de interface;
- liga as 2 skills em `<pasta>/.claude/skills/` e `<pasta>/.agents/skills/` (sem `--pasta`, liga em `~/.claude/skills/`);
- gera 2 demos (um bruto em pé e um deitado, com voz sintetizada e 1 take errado de propósito), monta os 4 modelos, passa o lint e imprime **TUDO OK**.

Clone o repositório FORA da pasta do segundo cérebro (o instalador recusa se não for): a pasta fica só com os links das skills, sem o motor pesado dentro.

### Testar sem gravar nada
```bash
python3 ~/motion-designer-skill/skill/motion-designer/motor/hf/previa.py modelo-editado              # reels, no navegador
python3 ~/motion-designer-skill/skill/motion-designer/motor/hf/previa.py modelo-editado-horizontal   # 16:9
python3 ~/motion-designer-skill/skill/motion-designer/motor/hf/render.py modelo-editado ~/motion-designer-skill/studio-hf/out/demo
```
Você deve ver o take errado cortado, a legenda, os checks caindo na palavra e uma tela cheia.

### Primeiro uso de verdade
Abra uma **sessão nova** da sua IA na pasta e diga **"configura a skill de vídeo comigo"**: um questionário curto (`skill/motion-designer/referencias/onboarding.md`) grava o seu `perfil.md` (onde ficam roteiros e brutos, branding, cor, legenda, trilha, regras de texto). Ele é pessoal e nunca vai pro Git. Depois:
> edita esse vídeo: /caminho/do/bruto.mp4 · roteiro: <cola aqui ou diga onde está> · referência: <link, se tiver>

---

## Como a skill trabalha (o padrão de fábrica)

| Etapa | O que acontece | Você faz |
|---|---|---|
| Roteiro | lê o texto exato de cada fala (do seu gerenciador de conteúdo, arquivo ou conversa) | aponta onde está |
| Referência ou briefing | analisa a referência quadro a quadro (a *gramática*: o que entra, curva, câmera) ou faz 3 perguntas de briefing | manda o link ou responde |
| Takes | `motor/hf/takes.py` mapeia cada trecho falado com texto; escolhe o **último take** de cada fala | confere se precisar |
| Buracos | `qa/buracos.py` acha silêncio que sobrou dentro dos cortes | nada |
| Pauta de motion | tabela tempo · fala · modo (topo/cheio no reels; cam/sobre/cheio no 16:9) · ação herói · peça | **aprova ou ajusta** |
| Construção | reaproveita peças prontas; sincroniza cada ação NA palavra | nada |
| Conferência | folha de quadros contra o **checklist "cara de premium"** + área segura + nada sobreposto | nada |
| Prévia | HyperFrames Studio no navegador | assiste e comenta |
| Render | `.mp4` pronto (ou `.mov` com transparência no modo overlay) | **aprova** |
| Aprendizado | o que você elogiou/reprovou vai pro seu `MEMORY.md` | nada |

**Saídas:** *editado inteiro* (padrão: o reels ou o 16:9 pronto, conforme o bruto), *overlay* (só o motion por cima, `.mov` ProRes 4444 com transparência, pra você juntar no seu editor) e *horizontal* (motion 16:9 sem câmera).

**Overlay no Premiere:** importe o `.mov`, ponha na trilha de vídeo acima da câmera, alinhado no início do clipe. O canal alfa é reconhecido sozinho.

---

## As regras de design (por que o resultado parece caro)
Resumo da `skill/motion-designer/referencias/doutrina-movimento.md`, leitura obrigatória da skill:
- **Real, não símbolo:** a cena mostra a interface de verdade (app, post, comentário, repositório) com dados reais. Blocos coloridos representando a ideia deixam tudo genérico.
- **Uma ação herói por cena**, com o elemento grande. **Uma cor de destaque só** (a da marca do assunto).
- **Vidro só na camada de controle** (barra, notificação, etiqueta de cursor). O conteúdo é sólido, com sombra macia.
- **Mola física** (resposta + amortecimento, como a Apple descreve) em vez de curvas prontas.
- **Câmera com intenção:** zoom de 1,14 a 1,2 no ponto da ação, sempre dentro da **área segura do Reels** (~90px nas laterais).
- **Frases palavra por palavra** entre os atos, com desfoque. **Toda cena sai com desfoque.** Tudo flutua de leve.
- **Continuidade:** a mesma peça atravessa cenas (a janela cresce, vira outra coisa).
- **Números rolam em degraus** quando o trecho é curto.
- **Toda ferramenta citada aparece com a logo oficial.** O mascote do Claude (Clawd) só no gancho.
- **Som só de interface** (clique, pop, digitação), baixo. Nada de laser ou whoosh, que brigam com a trilha.
- **Fontes livres:** Geist no texto, Inter Tight nos números (a SF Pro não pode sair de app da Apple).

Mais detalhe: `referencias/apple-hig-para-motion.md` (Human Interface Guidelines destiladas pra motion).

---

## Mapa do repositório
```
skill/edicao-video/         a skill de EDIÇÃO (takes, cortes, pauta, legenda, trilha); usa o motor da motion-designer
  SKILL.md · referencias/ doutrina-edicao (comum) · vertical (reels) · horizontal (vídeo longo) · formato-mascote · portoes-edicao
skill/motion-designer/      a skill de MOTION e dona do motor
  SKILL.md                  gatilhos, fluxo, regras
  CLAUDE.md                 arquitetura, peças, pegadinhas
  referencias/              doutrina, Apple HIG, formatos, brandings, som, logos, onboarding
  motor/hf/                 takes.py · preparar.py · transcrever.py · novo.py · montar.py · folha.py · previa.py · render.py · trilha.py · demo.py · qa/
  motor/*.sh                scripts do motor legado (Remotion)
  perfil.exemplo.md         modelo do seu perfil (o seu, perfil.md, é pessoal)
  MEMORY.exemplo.md         modelo da sua memória (a sua, MEMORY.md, é pessoal)
studio-hf/                  motor de vídeo (HyperFrames)
  kit/kit.js                linguagem de movimento: mola física, curvas, verbos, peças animadas
  kit/kit.css               visual base: camadas do reels, vidro, janela, cursor, celular, legenda
  kit/pecas.py              peças: celular, palco, cena_texto, cursor, check, marca, logo, icone_app, clawd, janela...
  kit/video.py              montador: formatos, câmera cortada, legenda, som, trilha, assets
  kit/brandings/            apple.json (neutro) + pessoais/ (fora do Git)
  acervo/_modelos/          modelos pra copiar (modelo-editado, modelo-editado-horizontal, modelo-overlay, modelo-horizontal, modelo-mascote)
studio/                     motor legado (Remotion): acervo antigo e o exemplo premium "mundi"
PORTABILIDADE.md            o que depende de macOS e o que falta pra rodar em Windows
COLABORACAO.md              como mandar e receber melhorias no time
CHANGELOG.md                histórico de versões
instalar.sh · instalar.py    instalação (o .sh só chama o .py, que roda em qualquer sistema)
```

## Colaboração
Diga pra sua IA **"manda essa melhoria pro <nome>"** e ele abre um PR com o que mudou, o porquê e como testar. Diga **"o que o <nome> mandou?"** e ele resume, testa e só faz merge com o seu OK. O que é pessoal (perfil, memória, brutos) nunca sai da sua máquina. Detalhes: [`COLABORACAO.md`](COLABORACAO.md).

## Créditos e licenças de terceiros
- [HyperFrames](https://github.com/heygen-com/hyperframes) (código aberto) e [GSAP](https://gsap.com) (gratuito, licença própria).
- Motor legado: [Remotion](https://remotion.dev) (tem licença própria: gratuita pra indivíduos e empresas pequenas; confira antes de uso em empresa maior).
- Logos: [@lobehub/icons](https://github.com/lobehub/lobe-icons) (MIT); logo do HyperFrames do [repositório oficial](https://github.com/heygen-com/hyperframes). Logos são marcas dos donos; uso editorial.
- Sons: [Mixkit](https://mixkit.co/license/#sfxFree) (uso comercial liberado). Baixados na sua máquina pelo `instalar.sh`, não redistribuídos aqui.
- Fontes: Geist, Geist Mono e Inter Tight (OFL), via [Fontsource](https://fontsource.org).
- Clawd é mascote da Anthropic (Claude Code); uso editorial, sem sugerir parceria.
- Portão de quadro parado (`skill/motion-designer/motor/hf/qa/`): adaptado do [motionmaxxing](https://github.com/tejashmakwana/motionmaxxing), de Tejas Makwana (FinalMotion), Apache-2.0; `LICENSE` e `NOTICE` na pasta.
- Transcrição: [whisper.cpp](https://github.com/ggerganov/whisper.cpp) (MIT).

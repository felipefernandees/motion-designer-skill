# Colaboração: como o time troca melhorias da skill

Cada criador tem as DUAS skills do repositório instaladas (`edicao-video` e `motion-designer`), ligadas a este repositório (pelo `instalar.py --pasta`, em `.claude/skills/` e `.agents/skills/` do segundo cérebro). Um repo, um motor, duas skills: PR que mexe no kit ou em `motor/hf/` afeta as duas, e o teste é o mesmo. A regra de ouro:

| Compartilhado (vai pro Git) | Pessoal (nunca vai) |
|---|---|
| `skill/motion-designer/` e `skill/edicao-video/`: `SKILL.md`, `CLAUDE.md`, `referencias/*` (doutrinas, contrato, formatos...) | `perfil.md` (como VOCÊ trabalha) |
| `skill/motion-designer/motor/**` (scripts; os do motor novo em `motor/hf/`) | `MEMORY.md` (o SEU gosto, aprovações e reprovações) |
| `studio-hf/kit/**` (peças, movimento, montador, branding neutro), `studio-hf/acervo/_modelos/**`; no legado, `studio/src/**` | `HANDOFF.md` (retomada do seu trabalho) |
| `README.md`, `COLABORACAO.md`, `CHANGELOG.md`, `PORTABILIDADE.md`, `instalar.sh`, `instalar.py` | `public/brutos`, `edicoes`, `trilhas`, `pessoal` (nos dois estúdios), `studio-hf/acervo/pessoal/`, `kit/brandings/pessoais/`, renders |

O `.gitignore` já trava o lado pessoal. Mesmo assim, antes de mandar, a skill confere se nada pessoal (nome de cliente, rosto, número, chave, caminho da sua máquina) entrou em arquivo compartilhado.

## "Manda pro <nome>" / "manda essa melhoria pro time"
O que a skill faz:
1. `git status` e `git diff`: lista o que mudou e separa compartilhável x pessoal. Se a melhoria nasceu de uma preferência sua que vale pra todos, **reescreve de forma genérica** na doutrina (sem seu nome, sem cliente).
2. `git switch -c <seu-nome>/<assunto-curto>` (ex.: `max/trilha-e-mixagem`).
3. Testa: `python3 skill/motion-designer/motor/hf/montar.py modelo-editado --checar` e `... modelo-editado-horizontal --checar` (0 erros nos dois) + folha da demo (`motor/hf/folha.py modelo-editado <saida.png> 0.6 5.3 7.4 11.6 13.6`). Se mexeu na edição: `motor/hf/qa/buracos.py exemplo` e `exemplo-h`. Se mexeu no motor legado: `npx tsc --noEmit -p studio`.
4. Commit com mensagem clara em português + `git push -u origin <branch>`.
5. Abre o PR (`gh pr create`) preenchendo o template:
   - **O que mudou** (arquivos/peças)
   - **Por quê** (o que ficou melhor; antes e depois em imagem da folha, sem rosto de terceiros)
   - **Como testar** (comando + vídeo + segundos da folha)
   - **Regras novas pra doutrina** (se houver)
   - **Afeta o quê** (quebra algo existente? precisa rodar `instalar.sh` de novo?)
6. Entrega o link do PR pra você mandar pro colega (ou ele recebe o aviso do GitHub).

## "O que o <nome> mandou?" / "puxa a atualização"
1. `gh pr list` + `gh pr view <n>`: resume cada PR em linguagem simples (o que muda no SEU vídeo).
2. `gh pr checkout <n>`, testa (check + folha da demo) e mostra a folha.
3. Só com o seu OK: `gh pr merge <n> --squash` e `git switch main && git pull`.
4. Se o PR trouxe regra nova de doutrina, avisa em 1 linha o que muda no seu fluxo.
5. Se mexeu em dependência ou nos sons/logos: roda `./instalar.sh` de novo.

## Tipos de troca comuns
- **Trilha sonora e mixagem:** a lógica vai em `studio-hf/kit/video.py` (ex.: volume da trilha por baixo da voz, ducking) + regra em `referencias/som.md`. **Arquivos de música não vão pro Git** (licença): mande a lista com link e licença, e cada um baixa.
- **Peça nova** (ex.: tela do GitHub com estrelas animadas): função genérica em `studio-hf/kit/pecas.py` (+ estilo em `kit.css` e movimento em `kit.js`) + linha na tabela do `CLAUDE.md`.
- **Regra de qualidade de MOVIMENTO** ("isso ficou genérico por causa X"): `skill/motion-designer/referencias/doutrina-movimento.md`, `anti-ia.md` ou `estetica-premium.md`.
- **Regra de EDIÇÃO** (take, corte, legenda, trilha, sincronia): `skill/edicao-video/referencias/doutrina-edicao.md` (vale nos dois formatos), `vertical.md` (só reels) ou `horizontal.md` (só vídeo longo).
- **Mudança no contrato** (o que a pauta leva e o que a motion devolve): `skill/motion-designer/referencias/contrato.md`, sempre num PR próprio, porque mexe nas duas skills.
- **Branding novo:** é pessoal, fica em `studio-hf/kit/brandings/pessoais/` (fora do Git). Só vai PR se for mudança no neutro `apple.json` ou no mecanismo.

## Versões
`CHANGELOG.md` registra cada merge em uma linha (data · autor · o que mudou). O `main` é sempre a versão estável.


# Modo motion solo (motion sem vídeo gravado) e regras de motion

Motion design em código (HyperFrames), com linguagem de movimento fixa (Apple) e brandings trocáveis. Este arquivo vale quando NÃO há vídeo gravado (vinheta, demo de app, peça 16:9, motion de produto). Com vídeo gravado, o caminho são as etapas do `SKILL.md`; as regras de motion daqui valem nos dois casos.
- **Motor:** `studio-hf/` do repositório (kit com peças e mola física; `MOTION_STUDIO_HF` sobrescreve) + scripts em `motor/` desta pasta. Node 22.
- **Doutrina:** `doutrina/movimento.md`. **Contrato com quem encomenda:** `doutrina/contrato.md`.
- **Motor legado:** `studio/` (Remotion), só pra reabrir motion antigo (fim deste arquivo).

## Setup (leia antes de executar)
0. `perfil.md` (pessoal). Se não existir, `modos/perfil.md`.
1. `HANDOFF.md` se houver trabalho em andamento.
2. `MAPA.md` desta skill: arquitetura, peças, pegadinhas.
3. `MEMORY.md` (pessoal): o que o criador aprovou e reprovou no MOTION.
4. `doutrina/movimento.md`: OBRIGATÓRIO antes de montar qualquer cena.
5. Camadas de qualidade (ler as que estiverem preenchidas): `doutrina/anti-ia.md`, `doutrina/estetica-premium.md`, `doutrina/portoes.md`.
5b. **Camada de gosto do criador** (consultar ANTES de escrever cena, se existir): `presets/pessoais/gosto-<criador>.md` (o do Felipe é `gosto-felipe.md`). É pessoal e fica fora do Git. Vale quando o roteiro declara `estilo: cinetico | metamorfose | desenhado`; sem a linha, só o checklist "não parece o Claude" dela.
5c. **Módulos (desde 2026-11-10):** `doutrina/modulos/seletor.md` decide estilo, módulos e receita ANTES do roteiro. Módulos: `estilos` (10 estilos de filme + componentes de UI), `tres` (3D com Three.js), `luz` (pós: grão, vinheta, brilho, foco), `fisica` (Rapier, assada), `blender` (peça herói), `batida` (librosa: tudo no tempo da trilha), `receitas` (lançamento e promo em batidas), `pixel` (pixel art de verdade, 244 efeitos), `personagem` (personagem que atua, mascote em sprite). Código em `studio-hf/kit/modulos/<nome>/`, doc em `doutrina/modulos/<nome>.md`, licença de terceiros no `NOTICE` de cada um.
6. Sob demanda: `formatos.md`, `brandings.md`, `logos-e-simbolos.md`, `som.md` (só SFX de peça), `retroalimentacao.md`, `doutrina/apple-hig.md`. Dúvida de HyperFrames: skills `hyperframes-core` e `hyperframes-cli`.

## Duas entradas
- **Encomenda (vem de outra skill):** chega uma pauta no formato do `contrato.md` (tempo, fala, modo, ação herói, peça) e um `montar.py` com o esqueleto da edição e as cenas marcadas `# MOTION: <id>`. Esta skill preenche SÓ o conteúdo das cenas (peças, `estilo.css`, `anima.js`), não mexe em `Video(...)`, cortes, legenda, trilha nem nos `de`/`ate` das cenas. Se a ação não cabe no tempo dado, devolve o pedido de ajuste em vez de mudar o tempo.
- **Solo (motion sem vídeo gravado):** briefing curto (destino, formato, branding, ação principal de cada trecho, telas e apps que aparecem, tom), roteiro de motion com tempo estimado, portão, construção, render.

## Formatos
- **Horizontal 16:9** (YouTube, publi, comercial): `novo.py modelo-horizontal <topico>/<slug>`, `Video(formato="horizontal", duracao=...)`, sai `.mp4`.
- **Overlay** (só o motion, transparente): `novo.py modelo-overlay ...`, sai `.mov` ProRes 4444 com alfa. Com vídeo de fala, os tempos vêm da pauta (etapa 05); sem fala, da duração que o criador pedir.
- **Cenas de vídeo editado** (reels ou 16:9 com câmera cheia): dentro da composição do vídeo editado. No 16:9 editado, `v.cena` desenha POR CIMA da câmera, sem fundo (sobreposição no lado livre), e `v.tela_cheia` cobre a câmera.
- **Vinheta / abertura / motion de produto:** horizontal ou vertical (overlay com `trocas` em cheio), curto, sem fala.
- **Motion pra site (a validar):** a composição já é HTML + GSAP; exportar uma cena como trecho de página é possível, mas o kit é feito pra timeline pausada de render. Primeiro pedido real vira teste, não promessa.

## Fluxo (solo; na encomenda, pular para o 3)
1. Briefing (só o que faltar no `perfil.md`).
1b. **Guia de estilo da série** (`style_guide.md`, modelo em `formatos.md`): se o motion faz parte de uma série (aulas, vídeo longo inteiro, vários vídeos da mesma marca), escrever ou reaproveitar ANTES do roteiro, a partir da referência e do branding. Todo terminal que trabalha na série lê o mesmo guia. Junto vai o **inventário de assets** (logos, prints, fotos por motion, com caminho; abrir cada imagem e conferir a marca). Em série, mostrar os **quadros de teste** de 2 ou 3 motions antes de animar o resto (`portoes.md`).
1c. **Seletor** (`doutrina/modulos/seletor.md`): as 5 perguntas, UM estilo do `estilos.md` (a receita dele vale até o fim do vídeo), os módulos e a receita. Trilha com pulso → `R = v.batidas()` e toda troca de bloco cai num tempo forte.
2. **Roteiro de motion (PORTÃO):** `| tempo | o que se vê | ação herói | peça |` + branding e duração. Esperar o OK. Depois do OK, o rascunho feio de cada seção (`portoes.md`). Referência de motion: analisar a gramática (`retroalimentacao.md`) e dizer o que vai copiar.
3. **Construir:** acervo e peças do kit antes de criar; peça nova que serve em outro vídeo nasce genérica em `studio-hf/kit/` (`pecas.py` + `kit.css` + `kit.js`) e entra na tabela do `MAPA.md`.
4. **Conferir:** `python3 motor/montar.py <slug> --checar` (0 erros); com trilha, `python3 studio-hf/kit/modulos/batida/ritmo.py conferir <pasta>` (as trocas caíram na batida) + **loop de crítica** (`portoes.md`): folhas do `motor/qa/grade.py` (grade, tira e leitura pequena; serve pra vídeo de qualquer motor), nota de 1 a 10 por critério, 3 piores problemas, corrigir, repetir até tudo dar 8+ (mínimo 2 rodadas), registro em `review_log.md`. Motion que toca a câmera passa no portão de cor (`motor/qa/cor_camera.py`). Só então mostrar.
5. **Diagnóstico de quadro parado** (entre a folha e o render): render de rascunho (`render.py <slug> <saida> --rascunho`) + `python3 motor/qa/quadro_parado.py <saida>.mp4 --regiao 0,0,1080,900 --json <saida>.qa.json` (no 16:9 e no overlay, sem `--regiao` ou com a região do motion). NÃO reprova sozinho: cada trecho apontado ganha motivo (leitura, pausa da fala) ou ação, nunca flutuação decorativa (`doutrina/portoes.md`).
6. **Prévia** opcional (`previa.py`); **render** só com OK (`render.py`). 
7. **Acervo + retroalimentação:** ficha (`formatos.md`), `MEMORY.md`; aprendizado de movimento que vale pra todo criador sobe pra doutrina ou pro kit.

## Colaboração (trocar melhorias com o time)
Protocolo em `COLABORACAO.md` (raiz). "Manda pro <nome>": separar compartilhável do pessoal, branch `<autor>/<assunto>`, testes, PR no template. "O que o <nome> mandou?": listar PRs, testar (check + folha da demo), merge só com OK. Vale pras duas skills do repositório.

## Regras
- Roteiro ou pauta antes de gerar. Nada de render sem OK.
- **Motion só onde explica algo.** Câmera cheia não pede motion: fala solta, pontuação, transição e comentário ficam só na câmera, mesmo dentro de uma faixa marcada pra motion. Na dúvida, não põe (Felipe, 2026-11-03: medo de a skill encher de motion onde não precisa).
- **Resolução e destino:** antes de editar, perguntar se é comunidade ou YouTube e se sai em 1080p, 2K ou 4K. Padrão sugerido: 4K (na comparação lado a lado de 2026-11-03, o 1080p ficou mole); o padrão de cada criador fica no `perfil.md`.
- **Mais de um vídeo = esteira, não render em paralelo.** O render já usa todos os núcleos; dois renders juntos só dividem a máquina. Fluxo: termina os motions do vídeo A (roteiro, código, crítica), solta o render 4K dele em segundo plano e já começa a escrever o vídeo B. Quando o render de A acaba, compõe, confere um quadro e avisa; B entra no render na sequência. O tempo de render fica escondido atrás do trabalho de escrita.
- Checklist "cara de premium" + anti-IA conferidos na folha ANTES de mostrar. Proibidos de fábrica (A1 a A7) no topo do `anti-ia.md`; a câmera do criador nunca muda de cor (A7).
- Gosto do criador que vale sempre (`gosto-<criador>.md`, seção "Vale SEMPRE") vence a doutrina pública nos vídeos dele.
- Motor: HyperFrames é o padrão do kit; Remotion (`studio/`) segue válido onde estão as peças aprovadas do criador (vídeo longo do Felipe). O motor não decide o premium: o método (guia de estilo, referência, loop de crítica) decide.
- Interface real e fiel em vez de símbolo; toda ferramenta citada com a logo oficial, na cor original; Clawd só no gancho.
- **Luz em todo motion:** `luz.liga(v, "<preset>")` é o acabamento padrão (fundo escuro = `noite`). 3D (`tres`, `fisica`, `blender`) só no momento herói, de 1 a 3 por vídeo; o resto é DOM.
- **Cena de canvas ou 3D:** `sem_saida=True` (a saída com desfoque do kit não combina com WebGL) e, com várias cenas do mesmo módulo, passar `de`/`ate` de cada uma.
- **Mesma família:** o critério do loop de crítica inclui "segue a receita do estilo escolhido"; misturar estilos no mesmo quadro (pixel com UI vetorial, papel com vidro) reprova.
- Som só de interface, e só o que nasce na peça (clique do cursor, check). Trilha não é desta skill.
- Área segura do Reels (~90px nas laterais), zoom incluído.
- Nunca marca, logo ou fonte licenciada de empresa real como se fosse do app mostrado.
- Regras de texto do criador: `perfil.md`.
- Pasta de saída (motion de um vídeo, peça reaproveitável, teste): a que o `perfil.md` definir em "Pastas de vídeo"; criar se não existir.

## Motor legado (Remotion)
`studio/` segue intocado, com os motions feitos nele. Só pra reabrir ou ajustar o que já existe lá: `motor/*.sh`, `motor/preparar.py`, `studio/src/Root.tsx`, `cd studio && npm run studio`, `studio/instalar-remotion.sh`.

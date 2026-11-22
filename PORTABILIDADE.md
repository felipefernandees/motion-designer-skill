# Portabilidade: o que depende de macOS (ou da máquina do Felipe) e o que falta pro Windows

Mapa feito durante a migração do motor pra HyperFrames (2026-10-03). **É só um mapa: nada daqui foi testado em Windows.** Serve de base pro kit dos editores de terceiros (Premiere, After Effects e CapCut; Mac e, possivelmente, Windows).

Legenda: **OK** = já roda em qualquer sistema, pelo código · **AJUSTE** = roda com um passo manual · **FALTA** = precisa ser construído ou testado.

## 1. O que o motor novo já resolveu
| Item | Antes (Remotion) | Agora (HyperFrames) | Estado |
|---|---|---|---|
| Scripts do motor | `.sh` (bash, `awk`, `mktemp`, `printf`) | Python em `skill/edicao-video/motor/` (`takes`, `preparar`, `transcrever`, `novo`, `montar`, `folha`, `previa`, `render`, `trilha`, `demo`) | OK |
| Instalador | `instalar.sh` (bash, `curl`, `cp -n`, `ln -s`) | `instalar.py` (downloads com `urllib`, cópia com `shutil`, link com `os.symlink` e, se o Windows negar, junção `mklink /J`); o `.sh` só chama o `.py` | OK no código, FALTA testar |
| Caminhos | `$HOME`, `/tmp`, `~/.cache` em shell | `pathlib`, `tempfile`, `Path.home()` | OK |
| Achar o motor | `MOTION_STUDIO` + caminho relativo em shell | `MOTION_STUDIO_HF` ou a pasta `studio-hf/` ao lado da skill | OK |
| Versão do Node | o padrão da máquina (20) servia | o HyperFrames exige Node 22; `comum.py` procura no PATH, no nvm, no nvm-windows e no fnm | OK no código, FALTA testar no Windows |
| Fontes | Google Fonts baixada pelo Remotion na hora do render | arquivos `.woff2` dentro do `node_modules` (`@fontsource/*`), copiados pro vídeo: não depende de fonte instalada no sistema | OK |
| GSAP | não usava | cópia local em `node_modules/gsap` (o render não depende de internet) | OK |
| Arquivos compartilhados entre vídeos | `staticFile()` do Remotion | hardlink com queda pra cópia (`os.link` funciona em NTFS sem ser administrador; symlink exigiria modo desenvolvedor) | OK no código |
| Saída com transparência | ProRes 4444 pelo Remotion | `render --format mov` nativo do HyperFrames (ProRes 4444, `yuva444p12le`), mais `.webm` VP9 com alfa e sequência de PNG | OK no macOS, FALTA abrir no Premiere de verdade |

## 2. O que ainda depende de macOS ou da máquina do Felipe
| Item | Onde | Por que prende | O que fazer pro Windows |
|---|---|---|---|
| `brew install ...` | README, mensagens do instalador | Homebrew só existe no macOS e Linux | Documentar `winget install OpenJS.NodeJS.LTS Gyan.FFmpeg Python.Python.3.12 Git.Git` (ou Chocolatey). O `instalar.py` já troca a dica pra `winget` quando roda no Windows |
| **whisper-cli** (whisper.cpp) | `motor/comum.py > whisper()`, usado por `takes.py`, `preparar.py`, `transcrever.py` | No macOS vem do Homebrew. No Windows não há instalador oficial: baixa-se o `.zip` do release do whisper.cpp | AJUSTE: variável `WHISPER_BIN` apontando pro `whisper-cli.exe` (já suportada). Com placa NVIDIA, o `.zip` com cublas (CUDA); o `maquina.py` reconhece pela `ggml-cuda.dll` e avisa quando falta (passo a passo em `skill/edicao-video/maquina/LEIA.md`). Alternativa a avaliar: `hyperframes transcribe` (a própria CLI do HyperFrames transcreve por palavra, com whisper ou Parakeet, e baixa o modelo sozinha), que tiraria essa dependência. FALTA testar a qualidade em português e adaptar a saída pro formato do `preparar.py` |
| Modelo do whisper | `~/.cache/whisper-cpp/ggml-base.bin` | Caminho no estilo Unix, mas montado com `Path.home()`: funciona no Windows (`C:\Users\<nome>\.cache\...`) | OK. `WHISPER_MODELO` sobrescreve |
| Voz da demo (`say`) | `motor/demo.py` | `say` é do macOS | Já tem caminho pro Windows (PowerShell + `System.Speech`) e Linux (`espeak-ng`). FALTA testar; no Windows a voz em português depende do pacote de idioma instalado |
| nvm | `source ~/.nvm/nvm.sh; nvm use 22` nas instruções | nvm é de macOS/Linux | No Windows, instalar o Node 22 direto (ou nvm-windows). Os scripts não chamam o nvm: só procuram as pastas dele |
| Scripts `.sh` do motor legado | `motor/*.sh`, `studio/instalar-remotion.sh` | bash | Não portar: o legado (Remotion) fica só pra reabrir motion antigo, no Mac. No Windows funcionariam via Git Bash ou WSL, sem garantia |
| `motor/mixar-trilha.sh` | motor legado | bash + `awk` | Não é mais necessário no motor novo (a trilha já sai mixada no render). Se o time pedir pra pôr trilha em vídeo pronto, portar pra Python (15 linhas de ffmpeg) |
| Caminhos absolutos pessoais | `perfil.md`, `HANDOFF.md`, `MEMORY.md` (fora do Git) citam pastas do computador do criador (vault, cartão de memória, projetos) | São do Felipe | Não vão pro kit. Cada editor gera o próprio `perfil.md` pelo questionário (`modos/perfil.md`) |
| Cartão SD da DJI (`/Volumes/...`, `rsync --partial`) | `perfil.md` | macOS | No Windows o cartão vira uma letra (`E:\DCIM\...`) e a cópia é pelo Explorer ou `robocopy /Z`. Só documentação |
| `yt-dlp --cookies-from-browser brave` | `perfil.md`, `retroalimentacao.md` | Navegador do Felipe | Trocar pelo navegador do editor (`chrome`, `edge`). Só documentação |
| Links das skills (`<pasta>/.claude/skills/` e `<pasta>/.agents/skills/`, ou `~/.claude/skills/`) | `instalar.py --pasta` | Symlink de pasta no Windows exige modo desenvolvedor | O `instalar.py` cai pra junção (`mklink /J`), que não exige. [CONFIRMAR] testar no Windows, e se o Codex e o Antigravity seguem junção |
| Emojis na tela (folha de comentários do Instagram) | cenas com emoji | O Chrome do render usa a fonte de emoji do SISTEMA: Apple Color Emoji no Mac, Segoe UI Emoji no Windows. O mesmo vídeo sai com emojis diferentes | Se a fidelidade importar: empacotar uma fonte de emoji livre (Noto Color Emoji) no kit e declarar no CSS. FALTA |
| Fonte de sistema como reserva | `sans-serif`, `monospace` no fim das listas de fonte | Se um `.woff2` faltar, cai na fonte do sistema, que muda de máquina pra máquina | O montador já avisa quando a fonte do branding não está instalada. Manter o aviso como erro no kit dos editores |
| Chrome do render | `~/.cache/hyperframes/chrome/` | O HyperFrames baixa o próprio `chrome-headless-shell` no primeiro render (precisa de internet nessa hora, ~1 min) | Igual no Windows. No kit: rodar um render de teste na instalação pra já deixar baixado |
| Aceleração de vídeo | render, proxy, cor | O HyperFrames usa a GPU do sistema quando acha; no Windows varia por placa | `motor/maquina.py` detecta a placa e testa o encoder e a decodificação dela (VideoToolbox no Mac, NVENC e `cuda` na NVIDIA), e escolhe os workers do render pela memória. Testado no Mac; no Windows só com dados falsos (`motor/qa/testar_maquina.py`). Guia em `skill/edicao-video/maquina/LEIA.md`. FALTA medir no PC |

## 2b. Perfil da máquina (`skill/edicao-video/motor/maquina.py`, 2026-11-22)
A skill roda em dois computadores: o Mac (M4, 16 GB) e um PC Windows (RTX 5070, Ryzen 7 7800X3D, 32 GB). O `maquina.py` detecta e decide uma vez por execução: encoder (`args_encoder`), decodificação na placa (`args_decodificacao`), Chromes no render (`workers_render`), tarefas em paralelo (`paralelos`) e motor de transcrição (`transcritor`). Sobrescrita em `maquina/local.json` (fora do Git). Medido no Mac: proxy de 40 s do bruto D-Log 4K de 43,8 s para 12,0 s; `takes.py` de 120 s de 8,7 s para ~4 s com texto idêntico. Tabela "testado no Mac / NÃO testado no Windows" no `maquina/LEIA.md`.

## 3. Entrega pro time de editores (Premiere, After Effects, CapCut)
| Formato | Como sai | Premiere | After Effects | CapCut desktop |
|---|---|---|---|---|
| `.mov` ProRes 4444 com alfa (alvo) | `render.py <video> <saida>` em vídeo `formato="overlay"` | Lê com transparência no Mac e no Windows (o Premiere traz o próprio decodificador ProRes) | Idem. Interpretar o alfa como **direto (straight)**, que é o que o ProRes 4444 carrega | Lê `.mov` com alfa nas versões recentes. FALTA confirmar na versão do time |
| `.webm` VP9 com alfa | `render.py ... --webm` | **Não abre nativo** (precisa de plugin) | Não abre nativo | Não confiável |
| Sequência de PNG (RGBA) | `hyperframes render --format png-sequence` (ainda sem atalho no `render.py`) | Abre como sequência de imagens | Formato preferido pra composição | Não prático |
| `.mp4` do reels pronto | `render.py` em vídeo `formato="editado"` | Abre | Abre | Abre |

Pontos de atenção:
- **Tamanho:** ProRes 4444 em 1080x1920 dá perto de 9 MB por segundo (8s = 76 MB; um reels de 30s passa de 250 MB). Normal pro formato; avisar o time.
- **Taxa de quadros:** o motor rende a 30 fps. Sequência do Premiere em 23,976 ou 60 fps vai reinterpretar: combinar o padrão com o time ou render com `--fps 60`.
- **Cor:** o render é SDR Rec.709, 8 bits de origem (o ProRes guarda em 12). Não usar em linha do tempo HDR sem conversão.
- **Áudio:** o overlay sai **sem áudio** de propósito (efeitos e trilha são do editor). Se o time quiser os efeitos de interface separados, dá pra gerar um `.wav` só com eles a partir da mesma composição (FALTA: um `--som` no `render.py`).
- **Alinhamento:** a composição do overlay tem a duração exata do vídeo gravado. O editor alinha o `.mov` no início do clipe e não precisa mexer em mais nada.

## 4. O que precisaria existir pro kit rodar em Windows (em ordem)
1. **Testar o `instalar.py` numa máquina Windows limpa** (Node 22, Python 3, ffmpeg no PATH). É o passo que revela o resto.
2. **Resolver a transcrição sem Homebrew:** ou `WHISPER_BIN` com o `.exe` baixado pelo instalador, ou trocar pra `hyperframes transcribe`. É a maior pendência real.
3. **Trocar `python3` por `py` nas instruções** quando for Windows (o instalador já imprime o comando certo no final).
4. **Pasta sem espaço nem acento no caminho** como recomendação do kit (ffmpeg e o HyperFrames aguentam, mas o concat do ffmpeg e algumas ferramentas tropeçam em caminho com apóstrofo).
5. **Fonte de emoji empacotada** se as telas recriadas usarem emoji.
6. **Um teste de fumaça único** (`python motor/render.py modelo-overlay <saida>`) que o editor roda depois de instalar e que confere sozinho o canal alfa (o `render.py` já recusa entregar `.mov` sem alfa).

## 5. O que NÃO depende de sistema
A doutrina, o checklist "cara de premium", o kit (`studio-hf/kit/`: HTML, CSS, JavaScript e Python puro), os modelos, os brandings em JSON, o formato do `edit.json` e o render do HyperFrames (Chrome próprio + ffmpeg).

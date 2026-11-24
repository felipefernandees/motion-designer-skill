# Máquina: o que cada computador aguenta

`python3 motor/maquina.py` (no Windows: `py motor\maquina.py`) detecta o sistema, os núcleos, a memória, a placa de vídeo e o que o ffmpeg DESTA máquina sabe fazer, testa de verdade o encoder e a decodificação na placa, e imprime o que os scripts vão usar. Os scripts leem sozinhos (`preparar.py`, `render.py`, `takes.py`, `cor.py`); sem o `maquina.py`, eles voltam pro comportamento antigo (CPU, 2 workers, 1 trecho por vez).

| O quê | Mac (Apple Silicon) | Windows ou Linux com NVIDIA | Sem placa |
|---|---|---|---|
| Encoder do proxy e das saídas | `h264_videotoolbox` | `h264_nvenc` (qualidade constante, `-cq 19`) | `libx264 -crf 18` |
| Decodificar o bruto 4K HEVC 10 bits | `-hwaccel videotoolbox` | `-hwaccel cuda` | CPU |
| Chromes no render (`--workers`) | 2 com 16 GB | 6 com 32 GB e 16 threads | pela memória |
| Trechos de transcrição juntos | 4 | 4 | pela CPU |
| Transcrição | whisper.cpp com Metal | whisper.cpp compilado com CUDA | whisper.cpp na CPU |

Encoder que aparece no ffmpeg mas falha no teste (driver velho, ffmpeg antigo pra placa nova) é descartado com aviso e cai pro próximo.

## Medido neste Mac (M4, 10 núcleos, 16 GB, ffmpeg 8.1.1), 2026-11-22
- **Proxy de 40 s do bruto D-Log 4K HEVC 10 bits:** `preparar.py` 43,8 s na CPU, 12,0 s com decodificação e encoder na placa. A decodificação na placa sozinha dá quadro idêntico (mesmo SSIM) e 2,7x de velocidade.
- **Qualidade do encoder** (15 s, 4K para 1080p, SSIM contra a fonte): `libx264 -crf 18` 0,9922 (7 MB); `h264_videotoolbox -q:v 80` 0,9927 (9 MB), em 1/5 do tempo. Keyframe a cada 1 s nos dois.
- **Transcrição (`takes.py`, 120 s):** 1 trecho por vez 8,7 a 9,9 s; 4 juntos 3,6 a 4,5 s. Texto idêntico ao serial.

## Sobrescrever na mão: `maquina/local.json` (fora do Git)
```json
{"encoder_h264": "libx264", "decodificacao": "nenhuma", "workers_render": 3, "paralelos_leve": 2, "transcritor": {"args": ["-t", "8"]}}
```
Chaves aceitas: as do bloco `decisao` de `python3 motor/maquina.py --json`. Encoder que não existe no ffmpeg é recusado com aviso. Pra um script só: `takes.py` aceita `TAKES_PARALELOS=n`; `render.py` aceita `--workers n`.

## Render na placa pela raea (`motor/render_raea.py`)
Lê o mesmo `index.html` que o `montar.py` gera e desenha em TSX nativo, sem navegador. Corte, voz, cor, peças e tempos continuam vindo do kit: só o motor de render muda.
- **Comando:** `render_raea.py <video> <saida> [--rascunho] [--4k] [--quadros 100,2500] [--ate N] [--sem-montar]`. `--quadros` confere cenas soltas em segundos. O final respeita os portões do `estado.py`.
- **Binário:** `C:\ferramentas\raea\raea\bin\raea.exe` (ou `RAEA_BIN`). Nunca o `raea.cmd` da raiz: ele abre a janela do app e trava.
- **Não mandar a página HTML pra raea:** no Windows a mídia falha com `os error 123` e cai no modo lento. 150 quadros não fecharam em 170 s.
- **Câmera em 4K pesa:** decodificar o bruto 4K era cerca de 650 dos 757 ms de cada quadro. Para 1080p, gerar `assets/bruto-1080.mp4` (NVENC, `-bf 0 -g 30`, 37 mil quadros em 80 s); o script usa sozinho. Medido com ela: 93,5 ms por quadro no trecho inicial.
- **`--frames` não funciona com `<Composition>`:** a raea avisa `NOT APPLIED` e renderiza tudo. Para testar um trecho, usar `--ate N`, que corta nos dados.
- **Código 1 com `APPLIED`:** o vídeo saiu e a checagem reclamou de algo. A régua da linha do tempo sai da tela de propósito e cai nisso. O script lista o aviso e segue.
- **Fica de fora:** filtros SVG de lente e brilho. O mosaico vira um desfoque em degraus.
- **Peça nova no kit:** se ela anima por JS, precisa da mesma curva em `raea/motor.tsx`, senão aparece parada.
- **Processos:** padrão no Windows 6 em 1080p (medido) e 4 em 4K (pedido do Felipe em 2026-11-24). **Antes de cada render 4K inteiro,
  medir:** `--4k --rascunho --ate 900 --processos N` com 2, 4 e 6, comparar os quadros por segundo e rodar o final com o mais rápido.
- **REELS NA RAEA: ABANDONADO (decisão do Felipe, 2026-11-24).** Reels vão sempre pelo `render.py`, como já fazem. O `render_raea.py`
  recusa vídeo em pé. Motivo: o motion de cada reels mora no `anima.js` do vídeo (GSAP), que só o navegador roda; consertar a câmera
  e o `#panel` deixaria o reels sem motion. A publi MCP v4 saiu na raea por um TSX escrito à mão (`raea/exemplos/publi-mcp-v4.tsx`), só referência.

## Fila entre terminais (`motor/fila.py`, 2026-11-24)
Vários terminais editando ao mesmo tempo (modo lote) não podem renderizar todos juntos. A fila segura: `render` 1 (render.py e render_raea.py),
`gpu` 2 (proxy do preparar.py e cor.py aplicar), `whisper` 2 (takes.py). A trava é do sistema operacional e some quando o processo morre.
`python3 motor/fila.py` mostra quem ocupa. `FILA_<NOME>=N` muda o limite. Detalhe e ordem do lote: `modos/lote.md`.

## Instalar no Windows com a RTX 5070 (Ryzen 7 7800X3D, 32 GB)
1. **Driver NVIDIA** recente (a série 50 exige a família 570 ou mais nova). Conferir: `nvidia-smi` no terminal mostra a placa.
2. **ffmpeg completo e recente** (7.1 ou mais novo, com NVENC): `winget install Gyan.FFmpeg`. Conferir: `ffmpeg -hide_banner -encoders | findstr nvenc` lista `h264_nvenc` e `hevc_nvenc`; `ffmpeg -hide_banner -hwaccels` lista `cuda`.
3. **Node 22 ou mais novo** (o HyperFrames exige): `winget install OpenJS.NodeJS.LTS`. O `comum.py` também acha o nvm-windows e o fnm.
4. **Python 3.12+**: `winget install Python.Python.3.12`. No Windows o comando é `py`, não `python3`.
5. **Git**: `winget install Git.Git`. Depois `py instalar.py` na raiz do repositório.
6. **Chrome do render:** o HyperFrames baixa o próprio `chrome-headless-shell` no primeiro render (precisa de internet, ~1 min). Rodar um render de teste logo na instalação.
7. **whisper na placa:** baixar do release do whisper.cpp o `.zip` com **cublas** (CUDA) pra x64, descompactar numa pasta fixa e apontar `WHISPER_BIN` pro `whisper-cli.exe` (`setx WHISPER_BIN "C:\ferramentas\whisper\whisper-cli.exe"`). O `maquina.py` reconhece o CUDA pela `ggml-cuda.dll` ao lado do executável. Se o zip pronto não reconhecer a série 50 (ela pede CUDA 12.8 ou mais novo), compilar: CUDA Toolkit 12.8+, `cmake -B build -DGGML_CUDA=1 && cmake --build build --config Release`. Modelos: `WHISPER_MODELO` e `WHISPER_ALINHAR` (o `instalar.py` baixa o base e o small em `%USERPROFILE%\.cache\whisper-cpp\`).
   - Alternativa: **faster-whisper** (CTranslate2 na placa, `pip install faster-whisper`, precisa de cuDNN 9). O motor ainda NÃO fala com ele (o `preparar.py` lê o JSON do whisper.cpp com tempo por token); seria um adaptador novo. Só vale se o whisper.cpp com CUDA der problema.
8. **Junção em vez de symlink:** os links de `studio-hf/public/brutos`, `edicoes`, `trilhas` e `node_modules` (e os das skills) viram junção: `mklink /J <link> <pasta real>` (não pede modo desenvolvedor). O `instalar.py` já cai pra junção sozinho.
9. **Caminho com espaço:** os scripts passam caminho como lista pro ffmpeg, então espaço funciona. No terminal, sempre entre aspas. Evite acento e apóstrofo no caminho do repositório (o concat do ffmpeg tropeça em apóstrofo).
10. **Conferir:** `py motor\maquina.py` (tem de mostrar `h264_nvenc`, `cuda` e a transcrição na `cuda`) e `py motor\qa\testar_maquina.py` (tem de terminar em `TUDO OK`).

## O que muda de desempenho no PC (estimativa, NÃO medido)
- **Proxy e cor:** a RTX decodifica HEVC 10 bits e codifica H.264 na placa; espere ganho parecido ou maior que o do Mac (3 a 4x contra a CPU).
- **Render:** 6 Chromes em vez de 2 tende a dar 2 a 3x num vídeo longo (o 7800X3D tem 8 núcleos; acima de 6 workers o ganho some). Se der falta de memória, `"workers_render": 4` no `local.json`.
- **Transcrição:** whisper.cpp com CUDA na RTX costuma ser várias vezes mais rápido que no Metal do M4, e 4 trechos juntos cabem nos 12 GB da placa com o modelo small.
- Medir na primeira semana e trocar as estimativas acima por números.

## Testado no Mac / NÃO testado no Windows
| Item | Mac (M4) | Windows (RTX 5070) |
|---|---|---|
| Detecção (sistema, núcleos, memória, placa, ffmpeg) | testado | só com dados falsos (`motor/qa/testar_maquina.py`) |
| Encoder na placa + keyframe por segundo + yuv420p | testado (VideoToolbox) | NÃO testado (NVENC); argumentos escritos pela documentação |
| Decodificação na placa | testado, quadro idêntico | NÃO testado (`cuda`) |
| Teste de encoder que falha cai pra CPU | testado com dados falsos | NÃO testado de verdade |
| Workers do render pelo perfil | testado (2) | NÃO testado (6) |
| Transcrição em paralelo, ordem mantida | testado (texto idêntico) | NÃO testado |
| whisper.cpp com CUDA detectado | n/a | só com dados falsos |
| Memória do Windows (`GlobalMemoryStatusEx`) e placa sem NVIDIA (PowerShell) | n/a | NÃO testado |
| `voz.py` (só ffmpeg) | testado | NÃO testado, mas não depende de nada do sistema |

## Recomendações (não implementadas)
- **Máscara de pessoa (fundo x pessoa) no Windows:** no Mac o caminho seria o Vision da Apple. Com NVIDIA: primeiro testar o `hyperframes remove-background` (já vem no HyperFrames, roda nos dois sistemas). Se a qualidade no cabelo não bastar: **NVIDIA Maxine Video Effects SDK** (AI Green Screen, feito pra RTX, rápido, mas SDK fechado e só Windows/Linux) ou **BiRefNet** (MIT) via `onnxruntime-gpu` quadro a quadro (melhor borda, mais lento). Evitar o RobustVideoMatting no kit: licença GPL-3.0.
- **Limpeza de voz por IA (`limpeza: "ia"`, ClearerVoice-Studio da Alibaba, Apache-2.0):** vale como opção SÓ no PC com a RTX e só pra áudio ruim (sala com eco, rua, ventilador). O modelo certo é o `MossFormer2_SE_48K` (o único de 48 kHz; os outros são 16 kHz e tirariam o agudo). Instala com `pip install clearvoice` (PyTorch; a série 50 pede PyTorch com CUDA 12.8 ou mais novo) e baixa os pesos do HuggingFace na primeira vez. Encaixe no `voz.py`: no lugar do `afftdn`, gerando um `.wav` limpo a partir do `voz-original.m4a` e seguindo a cadeia dali. Antes de virar padrão, provar duas coisas no PC: (1) a saída tem o mesmo número de amostras e deslocamento 0 (o `voz.py` já mede isso e reprova); (2) ouvir: modelo de IA às vezes "inventa" consoante ou deixa a voz com cara de telefone. No Mac fica de fora (lento na CPU e o microfone do Felipe já sai limpo: ruído de fundo medido em -72 dB).

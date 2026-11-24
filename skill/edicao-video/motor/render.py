#!/usr/bin/env python3
"""Renderiza um vídeo no formato certo. Uso: render.py <video> <saida-sem-extensao> [--rascunho] [--fps 30] [--webm] [--4k]
  --4k: 3840x2160 (o canvas 3D dos módulos acompanha a densidade).
  editado (reels pronto) e horizontal (16:9): sai .mp4 H.264 com o áudio (fala + efeitos + trilha).
  overlay (só o motion): sai .mov ProRes 4444 COM TRANSPARÊNCIA, pra jogar por cima no Premiere, After Effects ou CapCut.
    --webm gera também um .webm VP9 com alfa (leve, pra editor/navegador que não abre ProRes).
Só renderize depois do OK do criador no script de motion e da folha conferida."""
import subprocess
import sys
from pathlib import Path
from comum import falha, hyperframes, meta, montar, precisa, projeto

args = sys.argv[1:]
rascunho, webm, fps = "--rascunho" in args, "--webm" in args, "30"
quatro_k = (["--resolution", "4k"] if "--4k" in args else [])
# workers: cada um é um Chrome; no "auto" um vídeo longo estoura a RAM de um Mac de 16 GB. O padrão vem do perfil da máquina
# (maquina.py: 2 num Mac de 16 GB, mais numa máquina de 32 GB); sem ele, 2. Troca com --workers N
try:
    import maquina
    _padrao = str(maquina.workers_render())
except Exception:
    _padrao = "2"
workers = ["--workers", args[args.index("--workers") + 1] if "--workers" in args else _padrao]
gpu = ["--gpu"] if "--gpu" in args else []  # --gpu: codifica na placa (NVENC) e deixa o processador só pros Chromes
if "--blocos" in args:  # --blocos: vídeo longo em 4K. Reinicia os Chromes a cada 2 blocos (o processo de GPU vaza memória) e guarda cada bloco pronto
    import os
    os.environ.update(HF_SEGMENTED_CAPTURE="true", HF_SEGMENT_FRAMES="240", HF_SEGMENT_BROWSER_RECYCLE="2")
    gpu += ["--resume", "--keep-segments"]
if "--fps" in args:
    fps = args[args.index("--fps") + 1]
pos = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] not in ("--fps", "--workers"))]
if len(pos) < 2:
    sys.exit(__doc__)
precisa("ffmpeg", "ffprobe")
p, base = projeto(pos[0]), Path(pos[1]).resolve()
montar(p)
m = meta(p)
if m.get("edicao") and not rascunho:  # render final: recusa vídeo com portão aberto ou etapa velha (rascunho passa, é a prévia)
    import estado
    estado.exige(m["edicao"], "export")
base.parent.mkdir(parents=True, exist_ok=True)
qualidade = "draft" if rascunho else "delivery"


def sonda(arq):
    return subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=codec_name,profile,pix_fmt,width,height",
                           "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(arq)], capture_output=True, text=True).stdout.split()


from fila import vaga
_vaga = vaga("render")  # um render por vez na máquina, mesmo com vários terminais (motor/fila.py)
_vaga.__enter__()
if m["formato"] == "overlay":
    out = base.with_suffix(".mov")
    hyperframes(["render", "--format", "mov", "--fps", fps] + quatro_k + workers + ["-o", out, "--quiet"], p)
    s = sonda(out)
    if not any("yuva" in x or "rgba" in x or "argb" in x for x in s):
        falha(f"o .mov saiu SEM canal alfa ({s}); não entregue como overlay")
    print(f"{out}  ({' '.join(s)}: ProRes 4444 com alfa)")
    if webm:
        w = base.with_suffix(".webm")
        hyperframes(["render", "--format", "webm", "--fps", fps, "-o", w, "--quiet"], p)
        print(w)
else:
    out = base.with_suffix(".mp4")
    hyperframes(["render", "--format", "mp4", "--fps", fps, "--quality", qualidade] + quatro_k + workers + gpu + ["-o", out, "--quiet"], p)
    print(f"{out}  ({' '.join(sonda(out))})")

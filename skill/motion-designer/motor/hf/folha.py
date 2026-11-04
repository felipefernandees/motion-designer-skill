#!/usr/bin/env python3
"""Folha de conferência: tira frames do vídeo e monta uma imagem lado a lado (fundo cinza mostra a transparência).
Uso: folha.py <video> <saida.png> <segundo1> <segundo2> ... [--contra <video-de-referencia>] [--escala 0.4]
  Os momentos são em SEGUNDOS do vídeo (no Remotion eram frames: segundo = frame / 30).
  --contra põe embaixo de cada frame o mesmo instante de um vídeo de referência (ex.: a versão aprovada).
OLHE a folha contra o checklist "cara de premium" da doutrina antes de mostrar."""
import subprocess
import sys
import tempfile
from pathlib import Path
from comum import falha, hyperframes, montar, precisa, projeto

args = sys.argv[1:]
contra, escala = None, 0.4
if "--contra" in args:
    i = args.index("--contra"); contra = args[i + 1]; del args[i:i + 2]
if "--escala" in args:
    i = args.index("--escala"); escala = float(args[i + 1]); del args[i:i + 2]
if len(args) < 3:
    sys.exit(__doc__)
precisa("ffmpeg", "ffprobe")
p, out, tempos = projeto(args[0]), Path(args[1]).resolve(), [float(t) for t in args[2:]]
montar(p)
with tempfile.TemporaryDirectory() as tmp:
    hyperframes(["snapshot", "--at", ",".join(str(t) for t in tempos), "--no-end", "--describe", "false", "-o", tmp], p, quieto=True)
    frames = sorted(Path(tmp).glob("frame-*.png"))
    if len(frames) != len(tempos):
        falha(f"esperava {len(tempos)} frames, saíram {len(frames)}")
    wh = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", str(frames[0])], capture_output=True, text=True).stdout.strip().split(",")
    L, A = int(int(wh[0]) * escala) // 2 * 2, int(int(wh[1]) * escala) // 2 * 2
    n, ent = len(frames), []
    for f in frames:
        ent += ["-i", str(f)]
    fc = "".join(f"[{j}]scale={L}:{A}[s{j}];" for j in range(n)) + "".join(f"[s{j}]" for j in range(n)) + f"hstack=inputs={n},format=rgba[h];color=c=0x444444:s={L * n}x{A}[bg];[bg][h]overlay=format=auto[cima]"
    if contra:
        for t in tempos:
            ent += ["-ss", str(t), "-i", contra]
        fc += ";" + "".join(f"[{n + j}]scale={L}:{A}[r{j}];" for j in range(n)) + "".join(f"[r{j}]" for j in range(n)) + f"hstack=inputs={n}[baixo];[cima][baixo]vstack[fim]"
    saida = "[fim]" if contra else "[cima]"
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y"] + ent + ["-filter_complex", fc, "-map", saida, "-frames:v", "1", str(out)], check=True)
print(out)

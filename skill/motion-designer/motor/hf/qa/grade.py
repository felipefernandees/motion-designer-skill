#!/usr/bin/env python3
"""Folhas do loop de crítica, a partir de QUALQUER vídeo renderizado (HyperFrames, Remotion ou outro).
Uso:
  grade.py <video> <saida.jpg> [--de S] [--ate S] [--cada 0.5] [--colunas 6] [--largura 320]
      grade do trecho: um quadro a cada --cada segundos (padrão 0.5), --colunas por linha
  grade.py <video> <saida.jpg> --tira S [--largura 320]
      tira de 12 quadros SEGUIDOS em volta do segundo S (pega pulo, sobreposição e texto borrado na ação rápida)
  grade.py <video> <saida.jpg> --celular [--de S] [--ate S]
      teste de leitura pequena: 1 quadro por segundo a 640 px de largura (16:9 no player de notebook) ou 360 (vertical)
Depois, OLHAR a folha e dar as notas do loop de crítica (referencias/portoes.md)."""
import json
import math
import subprocess
import sys


def opt(nome, padrao=None, tipo=float):
    if nome in sys.argv:
        return tipo(sys.argv[sys.argv.index(nome) + 1])
    return padrao


def sonda(arq):
    o = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                   "stream=width,height,r_frame_rate:format=duration", "-of", "json", arq],
                                  capture_output=True, text=True, check=True).stdout)
    s = o["streams"][0]
    n, d = s["r_frame_rate"].split("/")
    return int(s["width"]), int(s["height"]), float(n) / float(d), float(o["format"]["duration"])


pos = [a for i, a in enumerate(sys.argv[1:], 1) if not a.startswith("--") and not sys.argv[i - 1].startswith("--")]
if len(pos) < 2:
    sys.exit(__doc__)
video, saida = pos[0], pos[1]
w, h, fps, dur = sonda(video)
de, ate = opt("--de", 0.0), opt("--ate", dur)
tira = opt("--tira")
if tira is not None:
    larg, n = int(opt("--largura", 320)), 12
    ini = max(0.0, tira - 6 / fps)
    vf = f"scale={larg}:-2,tile={n}x1"
    # o tile junta os 12 quadros seguidos num só
    cmd = ["ffmpeg", "-v", "error", "-y", "-ss", f"{ini:.3f}", "-i", video, "-vf", vf, "-frames:v", "1", saida]
else:
    if "--celular" in sys.argv:
        cada, larg, col = 1.0, (640 if w >= h else 360), 5
    else:
        cada, larg, col = opt("--cada", 0.5), int(opt("--largura", 320)), int(opt("--colunas", 6))
    total = max(1, math.floor((ate - de) / cada))
    lin = math.ceil(total / col)
    vf = f"fps=1/{cada},scale={larg}:-2,tile={col}x{lin}:padding=4"
    cmd = ["ffmpeg", "-v", "error", "-y", "-ss", f"{de:.3f}", "-t", f"{ate - de:.3f}", "-copyts", "-i", video,
           "-vf", vf, "-frames:v", "1", saida]
subprocess.run(cmd, check=True)
if tira is None:
    print('quadros (esquerda pra direita, linha a linha):', ', '.join(f'{de + i * cada:.1f}s' for i in range(total)))
print(saida)

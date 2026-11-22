#!/usr/bin/env python3
"""Portão de cor: o motion NÃO pode mudar a cor da câmera (pedido do Felipe, 2026-11-03; já tinha acontecido em 2026-10-22).
Compara a câmera do vídeo de BASE (o exportado do Screen Studio, já com o tratamento de cor) com o vídeo FINAL
(com os motions compostos) nos mesmos instantes, na mesma região. Câmera igual = diferença perto de 0.

Uso:
  cor_camera.py <base.mp4> <final.mp4> <seg> [<seg> ...] [--regiao x,y,l,a] [--regiao-final x,y,l,a] [--limite 2]
  --regiao        região da câmera na BASE, em pixels do vídeo (padrão: quadro inteiro)
  --regiao-final  região da câmera no FINAL, se ela mudou de lugar (tela dividida: a câmera vai pra metade direita)
  Escolha os segundos logo ANTES, NO MEIO e logo DEPOIS de cada motion que toca a câmera (cheia, dividida, por cima).

Sai com código 1 se algum instante passar do limite (diferença média absoluta em RGB 0-255). Também mostra o
desvio de brilho e de saturação, pra dizer se a câmera ficou mais fosca (saturação caiu) ou mais forte (subiu)."""
import json
import subprocess
import sys

import numpy as np


def opt(nome, padrao=None):
    return sys.argv[sys.argv.index(nome) + 1] if nome in sys.argv else padrao


def tam(arq):
    o = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                                   "-of", "json", arq], capture_output=True, text=True, check=True).stdout)["streams"][0]
    return o["width"], o["height"]


def quadro(arq, t, reg):
    w, h = tam(arq)
    x, y, l, a = reg or (0, 0, w, h)
    # sempre converte pra RGB de range cheio, respeitando as tags de cor do arquivo
    b = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", arq, "-frames:v", "1",
                        "-vf", f"crop={l}:{a}:{x}:{y},scale=in_range=auto:out_range=pc,format=rgb24", "-f", "rawvideo", "-"],
                       capture_output=True, check=True).stdout
    return np.frombuffer(b, np.uint8).reshape(a, l, 3).astype(float)


def sat(px):
    return (px.max(2) - px.min(2)).mean()


pos = [a for i, a in enumerate(sys.argv[1:], 1) if not a.startswith("--") and not sys.argv[i - 1].startswith("--")]
if len(pos) < 3:
    sys.exit(__doc__)
base, final, tempos = pos[0], pos[1], [float(t) for t in pos[2:]]
rb = tuple(int(v) for v in opt("--regiao").split(",")) if opt("--regiao") else None
rf = tuple(int(v) for v in opt("--regiao-final").split(",")) if opt("--regiao-final") else rb
limite = float(opt("--limite", 2))
ruim = False
print(f"{'seg':>8} {'dif':>6} {'brilho':>7} {'saturação':>10}  veredito")
for t in tempos:
    a, b = quadro(base, t, rb), quadro(final, t, rf)
    if a.shape != b.shape:
        sys.exit(f"regiões de tamanho diferente em {t}s: {a.shape} x {b.shape}")
    dif = np.abs(a - b).mean()
    db, ds = b.mean() - a.mean(), sat(b) - sat(a)
    v = "ok" if dif <= limite else ("MAIS FORTE" if ds > 0 else "MAIS FOSCA") + " · REPROVA"
    ruim |= dif > limite
    print(f"{t:8.2f} {dif:6.2f} {db:+7.2f} {ds:+10.2f}  {v}")
sys.exit(1 if ruim else 0)

#!/usr/bin/env python3
"""Cria um vídeo novo copiando um modelo. Uso: novo.py <modelo> <topico>/<slug>
  modelos: modelo-editado (reels pronto), modelo-editado-horizontal (vídeo longo 16:9 com câmera),
           modelo-overlay (só o motion, com alfa), modelo-horizontal (motion 16:9 sem câmera), modelo-mascote.
Cria studio-hf/acervo/<topico>/<slug>/ com montar.py, estilo.css e anima.js pra editar."""
import shutil
import sys
from comum import STUDIO, falha

if len(sys.argv) < 3:
    sys.exit(__doc__)
orig, dest = STUDIO / "acervo" / "_modelos" / sys.argv[1], STUDIO / "acervo" / sys.argv[2]
if not orig.exists():
    falha(f"modelo não existe: {orig}")
if dest.exists():
    falha(f"já existe: {dest}")
shutil.copytree(orig, dest, ignore=shutil.ignore_patterns("index.html", "video.json", "assets", "snapshots", "renders", ".thumbnails", ".hyperframes", ".waveform-cache"))
print(dest)

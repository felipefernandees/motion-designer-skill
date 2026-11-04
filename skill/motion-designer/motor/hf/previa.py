#!/usr/bin/env python3
"""Prévia ao vivo no navegador (HyperFrames Studio). Uso: previa.py <video>
Deixa o servidor no ar; remonte com montar.py <video> a cada mudança e recarregue a página."""
import sys
from comum import hyperframes, montar, projeto

if len(sys.argv) < 2:
    sys.exit(__doc__)
p = projeto(sys.argv[1])
montar(p)
hyperframes(["preview"] + sys.argv[2:], p)

#!/usr/bin/env python3
"""Monta o index.html de um vídeo (roda o montar.py dele). Uso: montar.py <video> [--checar]
  <video> = pasta com montar.py (caminho, caminho dentro de studio-hf/acervo, ou só o nome da pasta).
  --checar roda também o `hyperframes check` (lint + layout + movimento + contraste)."""
import sys
from comum import hyperframes, montar, projeto

if len(sys.argv) < 2:
    sys.exit(__doc__)
p = projeto(sys.argv[1])
montar(p)
if "--checar" in sys.argv:
    hyperframes(["check"], p)

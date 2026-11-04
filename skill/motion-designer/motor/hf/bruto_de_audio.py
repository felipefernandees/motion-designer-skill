#!/usr/bin/env python3
"""Transforma um ÁUDIO (narração gravada no celular, voz clonada, trecho de vídeo) num bruto que o preparar.py aceita.

Uso: bruto_de_audio.py <audio ou video> <saida.mp4>
Sai um .mp4 1080x1920 com imagem parada (não aparece: o formato mascote não tem câmera) e o áudio original em AAC.
Depois: takes.py <saida.mp4> pra achar as falas, e preparar.py <id> <saida.mp4> <cortes.json>."""
import subprocess
import sys
from pathlib import Path
from comum import precisa

if len(sys.argv) < 3:
    sys.exit(__doc__)
precisa("ffmpeg")
ent, sai = Path(sys.argv[1]).expanduser(), Path(sys.argv[2]).expanduser()
if not ent.exists():
    sys.exit(f"não existe: {ent}")
sai.parent.mkdir(parents=True, exist_ok=True)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=0xF3F5F7:s=1080x1920:r=30", "-i", str(ent),
                "-map", "0:v", "-map", "1:a:0", "-shortest", "-c:v", "libx264", "-tune", "stillimage", "-preset", "fast", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(sai)], check=True)
print(f"ok · {sai}")

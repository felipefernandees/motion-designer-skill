#!/usr/bin/env python3
"""Entra uma trilha no acervo: normaliza o volume (todas em -20 LUFS) e registra no catálogo.
Uso: trilha.py <arquivo-de-audio> <slug> "<clima em poucas palavras>"
Saída: studio-hf/public/trilhas/<slug>.mp3 + linha em studio-hf/public/trilhas/CATALOGO.md
As trilhas são PESSOAIS (música com direito autoral): a pasta fica fora do Git.
No vídeo: Video(__file__, trilha="<slug>", trilha_inicio=<s>). Toca a 0,14 por baixo da voz, fade de 0,6s e 1,5s."""
import subprocess
import sys
from pathlib import Path
from comum import PUBLIC, duracao, precisa

if len(sys.argv) < 3:
    sys.exit(__doc__)
precisa("ffmpeg", "ffprobe")
ORIG, SLUG, CLIMA = Path(sys.argv[1]), sys.argv[2], (sys.argv[3] if len(sys.argv) > 3 else "")
DEST = PUBLIC / "trilhas"
DEST.mkdir(parents=True, exist_ok=True)
CAT = DEST / "CATALOGO.md"
if not CAT.exists():
    CAT.write_text("# Trilhas do acervo\n\nNormalizadas em -20 LUFS (volume padrão na mixagem: 0,14, ~19 dB abaixo da voz).\n\n| slug | duração | clima | origem |\n|---|---|---|---|\n", encoding="utf-8")
out = DEST / f"{SLUG}.mp3"
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(ORIG), "-vn", "-af", "loudnorm=I=-20:TP=-2:LRA=11", "-ar", "48000", "-ac", "2", "-b:a", "256k", str(out)], check=True)
d = duracao(out)
txt = CAT.read_text(encoding="utf-8")
if f"| {SLUG} |" not in txt:
    CAT.write_text(txt + f"| {SLUG} | {int(d // 60)}:{int(d % 60):02d} | {CLIMA} | {ORIG.name} |\n", encoding="utf-8")
print(out)

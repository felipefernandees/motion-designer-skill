#!/usr/bin/env python3
"""Transcreve o vídeo do criador com tempo por palavra (base da sincronia do OVERLAY).
Uso: transcrever.py <video> [saida.json]
Saída: JSON [{"p": "palavra", "ini": seg, "fim": seg}, ...] + .txt com blocos de 8 palavras e tempos.
No montar.py do overlay: Video(__file__, formato="overlay", duracao=<s>, palavras="<saida.json>") e v.W("palavra")."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from comum import duracao, precisa, whisper

if len(sys.argv) < 2:
    sys.exit(__doc__)
precisa("ffmpeg", "ffprobe")
VIDEO = Path(sys.argv[1])
SAIDA = Path(sys.argv[2]) if len(sys.argv) > 2 else VIDEO.with_suffix(".palavras.json")
wb, wm = whisper()
with tempfile.TemporaryDirectory() as tmp:
    T = Path(tmp)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(VIDEO), "-ar", "16000", "-ac", "1", "-c:a", "pcm_s16le", str(T / "a.wav")], check=True)
    subprocess.run([wb, "-m", wm, "-l", os.environ.get("WHISPER_LINGUA", "pt"), "-f", str(T / "a.wav"), "-ml", "1", "-sow", "-ojf", "-of", str(T / "t")], check=True, capture_output=True)
    d = json.loads((T / "t.json").read_text(encoding="utf-8", errors="replace"))
out = [{"p": s["text"].strip(), "ini": s["offsets"]["from"] / 1000, "fim": s["offsets"]["to"] / 1000} for s in d.get("transcription", []) if s["text"].strip()]
SAIDA.write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
with open(SAIDA.with_suffix(".txt"), "w", encoding="utf-8") as f:
    for i in range(0, len(out), 8):
        b = out[i:i + 8]
        f.write(f"[{b[0]['ini']:6.2f}s] " + " ".join(x["p"] for x in b) + "\n")
print(f"{len(out)} palavras · vídeo de {duracao(VIDEO):.2f}s -> {SAIDA}")

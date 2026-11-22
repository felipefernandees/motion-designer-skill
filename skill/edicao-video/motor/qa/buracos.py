#!/usr/bin/env python3
"""Portão "nada de buraco mudo": acha silêncio DENTRO dos cortes de uma edição (o que sobrou de espera, pausa longa,
tela sem fala). Regra da doutrina de edição: o corte final não tem trecho sem som; a pausa sai, não fica.
Uso: buracos.py <id> [--min 0.6] [--limiar -35]
  <id> = a edição do preparar.py (public/edicoes/<id>.json + public/brutos/<id>.mp4)
Imprime cada buraco com o tempo no vídeo editado e no bruto, e a sugestão de onde partir o corte no cortes.json.
Sai com código 1 se achar algum (dá pra usar como trava antes do render)."""
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from comum import PUBLIC, falha, precisa  # noqa: E402

args = sys.argv[1:]
if not args or args[0].startswith("--"):
    sys.exit(__doc__)
MIN = float(args[args.index("--min") + 1]) if "--min" in args else 0.6
LIM = args[args.index("--limiar") + 1] if "--limiar" in args else "-35"
precisa("ffmpeg")
ID = args[0]
ed, bruto = PUBLIC / "edicoes" / f"{ID}.json", PUBLIC / "brutos" / f"{ID}.mp4"
if not ed.exists() or not bruto.exists():
    falha(f"edição não encontrada: {ed} / {bruto} (rode preparar.py antes)")
segs = json.loads(ed.read_text(encoding="utf-8"))["segs"]
achados = []
for i, s in enumerate(segs):
    dur = s["end"] - s["start"]
    log = subprocess.run(["ffmpeg", "-v", "info", "-ss", str(s["media_start"]), "-t", f"{dur:.3f}", "-i", str(bruto), "-vn",
                          "-af", f"silencedetect=noise={LIM}dB:d={MIN}", "-f", "null", "-"], capture_output=True, text=True).stderr
    ini = [float(x) for x in re.findall(r"silence_start: (-?[0-9.]+)", log)]
    fim = [float(x) for x in re.findall(r"silence_end: ([0-9.]+)", log)]
    for k, a in enumerate(ini):
        b = fim[k] if k < len(fim) else dur
        a = max(0.0, a)
        # silêncio colado na borda do corte é a folga normal (0,08 s antes, 0,1 s depois): só conta se for maior que ela
        if b - a < MIN:
            continue
        achados.append((i, s["start"] + a, s["start"] + b, s["media_start"] + a, s["media_start"] + b, s["text"]))
if not achados:
    print(f"ok · {ID} · {len(segs)} cortes · nenhum silêncio de {MIN}s ou mais dentro dos cortes")
    sys.exit(0)
print(f"{len(achados)} buraco(s) mudo(s) em {ID} (silêncio ≥ {MIN}s dentro de um corte):")
for i, a, b, ma, mb, txt in achados:
    print(f"  corte {i} · editado {a:7.2f}-{b:7.2f}s · bruto {ma:7.2f}-{mb:7.2f}s · {b - a:.2f}s · \"{txt[:60]}\"")
    print(f"     → parta o corte {i} no cortes.json: termine em ~{ma + 0.1:.2f} e recomece em ~{mb - 0.08:.2f} (as folgas da doutrina)")
sys.exit(1)

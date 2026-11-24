#!/usr/bin/env python3
"""Mapa de takes do bruto: acha cada trecho falado (entre silêncios) e transcreve ele isolado. Serve pra escolher os cortes.
REGRA: de cada fala repetida vale o ÚLTIMO take (salvo o criador dizer "usa a última / logo após");
murmúrio ensaiando a próxima fala não é take. Ouvir na dúvida.
Uso: takes.py <bruto.mp4> [limiar_db=-35] [silencio_min_s=0.25]"""
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from comum import precisa, whisper

try:  # perfil da máquina: quantos trechos transcrever ao mesmo tempo e com quantas threads cada (maquina.py)
    import maquina
    PARALELOS, EXTRA = maquina.paralelos("leve"), maquina.transcritor()["args"]
except Exception:
    PARALELOS, EXTRA = 1, []
PARALELOS = int(os.environ.get("TAKES_PARALELOS", PARALELOS))

if len(sys.argv) < 2:
    sys.exit(__doc__)
precisa("ffmpeg", "ffprobe")
B, LIM, MIN = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "-35"), (sys.argv[3] if len(sys.argv) > 3 else "0.25")
wb, wm = whisper()
with tempfile.TemporaryDirectory() as tmp:
    T = Path(tmp)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", B, "-vn", "-ac", "1", "-ar", "16000", str(T / "a.wav")], check=True)
    DUR = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(T / "a.wav")], capture_output=True, text=True).stdout)
    log = subprocess.run(["ffmpeg", "-i", str(T / "a.wav"), "-af", f"silencedetect=noise={LIM}dB:d={MIN}", "-f", "null", "-"], capture_output=True, text=True).stderr
    v = [float(x) for x in re.findall(r"silence_(?:start|end): ([0-9.]+)", log)]
    sil = [(v[i], v[i + 1] if i + 1 < len(v) else DUR) for i in range(0, len(v), 2)]
    fala, ant = [], 0.0
    for a, b in sil:
        if a - ant > 0.35:
            fala.append((ant, a))
        ant = b
    if DUR - ant > 0.35:
        fala.append((ant, DUR))
    def transcreve(i):
        a, b = fala[i]
        seg = T / f"seg{i}.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.2f}", "-to", f"{b:.2f}", "-i", str(T / "a.wav"), str(seg)], check=True)
        return subprocess.run([wb, "-m", wm, "-l", os.environ.get("WHISPER_LINGUA", "pt"), "-nt", "-np"] + EXTRA + ["-f", str(seg)],
                              capture_output=True, text=True).stdout.replace("\n", " ").strip()
    from fila import vaga
    _v = vaga("whisper"); _v.__enter__()  # no máximo 2 transcrições na placa entre terminais (motor/fila.py)
    with ThreadPoolExecutor(max_workers=max(1, PARALELOS)) as ex:  # map devolve na ordem dos trechos, não na ordem em que terminam
        for (a, b), txt in zip(fala, ex.map(transcreve, range(len(fala)))):
            print(f"[{a:7.2f} - {b:7.2f}] {txt}", flush=True)

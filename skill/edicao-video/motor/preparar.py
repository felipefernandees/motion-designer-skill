#!/usr/bin/env python3
"""Prepara um reels pra edição completa no motor HyperFrames (studio-hf).

Uso: preparar.py <id> <bruto.MP4> <cortes.json> [--vertical | --horizontal]
  O formato sai do próprio bruto (largura x altura, girando se a câmera gravou de lado): em pé = reels 1080x1920,
  deitado = vídeo longo/YouTube 1920x1080. --vertical ou --horizontal força.
  cortes.json = [[inicio_s, fim_s, "texto EXATO que ele fala nesse take"], ...] na ordem do vídeo.
  Escolha os takes com takes.py (regra: o ÚLTIMO take de cada fala). Dê ~0,08s de folga antes e ~0,1s depois.
Gera em studio-hf/public/:
  brutos/<id>.mp4    proxy H.264 30fps com um keyframe por segundo, 1080x1920 (vertical) ou 1920x1080 (horizontal)
                     (o bruto 4K HEVC da câmera não serve direto)
  edicoes/<id>.json  {orientacao, segs, words}: formato do bruto, falas no tempo da edição + tempo de cada palavra
                     (o texto vem do cortes.json, o tempo vem do whisper; a transcrição erra nomes)
Tempo por palavra: cada fala é transcrita sozinha (whisper small, tempo por token via DTW) e o texto certo
é casado letra a letra com a transcrição (alinhar.py). Palavra que casa leva o tempo real; só a que o whisper
errou é interpolada entre as vizinhas. Medido contra alinhamento acústico em 2026-10-14, em dois reels reais.
O formato do JSON é o mesmo do motor Remotion (motor/preparar.py): uma edição serve nos dois motores."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from alinhar import alinhar
from comum import PUBLIC, orientacao, precisa, whisper_alinhamento

RECUO = 0.13  # o DTW do whisper marca o token ~0,13 s depois do início real da palavra (platô 0,12 a 0,14 no 59 e no 67)

pos = [a for a in sys.argv[1:] if not a.startswith("--")]
if len(pos) < 3:
    sys.exit(__doc__)
precisa("ffmpeg", "ffprobe")
ID, BRUTO, CORTES = pos[0], Path(pos[1]), Path(pos[2])
ORI = "vertical" if "--vertical" in sys.argv else "horizontal" if "--horizontal" in sys.argv else orientacao(BRUTO)
LARG, ALT = (1080, 1920) if ORI == "vertical" else (1920, 1080)
wb, wm, dtw = whisper_alinhamento()
(PUBLIC / "brutos").mkdir(parents=True, exist_ok=True)
(PUBLIC / "edicoes").mkdir(parents=True, exist_ok=True)
c = json.loads(CORTES.read_text(encoding="utf-8"))
proxy = PUBLIC / "brutos" / f"{ID}.mp4"
if not proxy.exists():
    # encoder e decodificação pela placa de vídeo quando a máquina tem (maquina.py); sempre 30 fps, yuv420p e 1 keyframe por segundo
    CPU = ([], ["-c:v", "libx264", "-crf", "18", "-preset", "fast", "-pix_fmt", "yuv420p"])
    try:
        import maquina
        DEC, ENC = maquina.args_decodificacao(), maquina.args_encoder("h264", "alta")
    except Exception as e:
        print(f"AVISO: perfil da máquina indisponível ({e}); proxy na CPU", file=sys.stderr)
        DEC, ENC = CPU

    def faz_proxy(dec, enc):
        subprocess.run(["ffmpeg", "-v", "error", "-y"] + dec + ["-i", str(BRUTO), "-map", "0:v:0", "-map", "0:a:0", "-vf", f"scale={LARG}:{ALT}:force_original_aspect_ratio=increase,crop={LARG}:{ALT},fps=30"]
                       + enc + ["-g", "30", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(proxy)], check=True)
    try:
        faz_proxy(DEC, ENC)
    except subprocess.CalledProcessError:
        if (DEC, ENC) == CPU:
            raise
        print(f"AVISO: proxy com {ENC[1]} falhou; refazendo na CPU (libx264)", file=sys.stderr)
        faz_proxy(*CPU)
segs, t = [], 0.0
for a, b, txt in c:
    segs.append({"start": round(t, 3), "end": round(t + b - a, 3), "media_start": a, "text": txt}); t += b - a
words = []
with tempfile.TemporaryDirectory() as tmp:
    T = Path(tmp)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(BRUTO), "-vn", "-ac", "1", "-ar", "16000", str(T / "a.wav")], check=True)
    for si, s in enumerate(segs):
        dur = s["end"] - s["start"]
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(s["media_start"]), "-t", str(dur), "-i", str(T / "a.wav"), str(T / f"c{si}.wav")], check=True)
        cmd = [wb, "-m", wm, "-l", os.environ.get("WHISPER_LINGUA", "pt"), "-ojf", "-of", str(T / f"w{si}"), "-np", "-f", str(T / f"c{si}.wav")]
        if dtw:
            cmd += ["-dtw", dtw, "-nfa"]
        subprocess.run(cmd, check=True, capture_output=True)
        d = json.loads((T / f"w{si}.json").read_text(encoding="utf-8", errors="replace"))
        toks = []
        for k in (k for x in d["transcription"] for k in x["tokens"] if not k["text"].startswith("[_")):
            ini = k["t_dtw"] / 100 - RECUO if dtw and k.get("t_dtw", -1) >= 0 else k["offsets"]["from"] / 1000
            toks.append((k["text"], ini, ini + .05))
        pal = s["text"].split()
        for p, (tt, _) in zip(pal, alinhar(pal, toks, 0.0, dur)):
            words.append({"w": p, "t": round(s["start"] + min(tt, dur - .05), 2), "seg": si})
for i in range(1, len(words)):
    if words[i]["t"] <= words[i - 1]["t"]:
        words[i]["t"] = round(words[i - 1]["t"] + .08, 2)
(PUBLIC / "edicoes" / f"{ID}.json").write_text(json.dumps({"orientacao": ORI, "segs": segs, "words": words}, ensure_ascii=False, indent=1), encoding="utf-8")
import estado
estado.marca(ID, "corte", insumos=[BRUTO, CORTES], nota=f"{len(segs)} falas, {round(t, 2)} s")
print(f"ok · {ID} · {ORI} {LARG}x{ALT} · {round(t, 2)}s · {len(segs)} falas · {len(words)} palavras · {proxy} + {PUBLIC / 'edicoes' / (ID + '.json')}")

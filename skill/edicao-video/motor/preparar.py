#!/usr/bin/env python3
"""Prepara um reels pra edição completa no motor HyperFrames (studio-hf).

Uso: preparar.py <id> <bruto.MP4> <cortes.json> [--vertical | --horizontal] [--4k]
  O formato sai do próprio bruto (largura x altura, girando se a câmera gravou de lado): em pé = reels 1080x1920,
  deitado = vídeo longo/YouTube 1920x1080. --vertical ou --horizontal força.
  4K (proxy 3840x2160 ou 2160x3840): com --4k, ou sozinho quando o preset do estado do vídeo tem saida.resolucao "4k".
  Proxy que já existe em OUTRO tamanho é refeito do bruto, e as etapas voz e cor do estado voltam a pendente (o proxy
  novo sai sem elas: rode voz.py e cor.py de novo).
  cortes.json = [[inicio_s, fim_s, "texto EXATO que ele fala nesse take"], ...] na ordem do vídeo.
  Escolha os takes com takes.py (regra: o ÚLTIMO take de cada fala). Dê ~0,08s de folga antes e ~0,1s depois.
Gera em studio-hf/public/:
  brutos/<id>.mp4    proxy H.264 30fps com um keyframe por segundo, 1080x1920 (vertical) ou 1920x1080 (horizontal), o dobro em 4K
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
import estado


def _quer_4k():
    if "--4k" in sys.argv:
        return True
    e = estado.le(ID)
    return bool(e) and str(json.loads(estado._bloco(e["preset"], "saida")).get("resolucao", "")).lower() == "4k"


if _quer_4k():
    LARG, ALT = LARG * 2, ALT * 2
wb, wm, dtw = whisper_alinhamento()
(PUBLIC / "brutos").mkdir(parents=True, exist_ok=True)
(PUBLIC / "edicoes").mkdir(parents=True, exist_ok=True)
c = json.loads(CORTES.read_text(encoding="utf-8"))
proxy = PUBLIC / "brutos" / f"{ID}.mp4"
if proxy.exists():
    tam = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0",
                          str(proxy)], capture_output=True, text=True).stdout.strip()
    if tam != f"{LARG},{ALT}":
        print(f"proxy existente é {tam.replace(',', 'x')}, o pedido é {LARG}x{ALT}: refazendo do bruto (voz e cor voltam a pendente)", file=sys.stderr)
        proxy.unlink()
        proxy.with_name(f"{ID}.sem-cor.mp4").unlink(missing_ok=True)  # o 'sem cor' guardado era do tamanho antigo
        e = estado.le(ID)
        if e:
            for etapa in ("voz", "cor"):
                e["etapas"].pop(etapa, None)
            estado.grava(ID, e)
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
    from fila import vaga
    with vaga("gpu"):  # vários terminais fazendo proxy ao mesmo tempo: no máximo 2 na placa (motor/fila.py)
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
estado.marca(ID, "corte", insumos=[BRUTO, CORTES], nota=f"{len(segs)} falas, {round(t, 2)} s")
print(f"ok · {ID} · {ORI} {LARG}x{ALT} · {round(t, 2)}s · {len(segs)} falas · {len(words)} palavras · {proxy} + {PUBLIC / 'edicoes' / (ID + '.json')}")

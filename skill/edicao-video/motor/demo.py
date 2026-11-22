#!/usr/bin/env python3
"""Gera um BRUTO DE TESTE (voz sintetizada do sistema + fundo animado) e prepara a edição "exemplo".
Serve pra testar a instalação inteira sem ter gravado nada. Tem um take ERRADO de propósito
(a regra da skill é usar o ÚLTIMO take de cada fala).
Voz: `say` no macOS, System.Speech (PowerShell) no Windows, espeak-ng no Linux.
Uso: demo.py                 bruto em pé (reels), edição "exemplo"    → modelo-editado
     demo.py --horizontal    bruto deitado (YouTube), edição "exemplo-h" → modelo-editado-horizontal
(depois: render.py <modelo> <saida>  ou  previa.py <modelo>)"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from comum import WIN, duracao, falha, precisa

precisa("ffmpeg", "ffprobe")
H = "--horizontal" in sys.argv
ID, TAM, MODELO = ("exemplo-h", "1920x1080", "modelo-editado-horizontal") if H else ("exemplo", "1080x1920", "modelo-editado")
FALAS = [
    "Esse vídeo foi editado... não, espera, de novo.",
    "Esse vídeo foi editado inteiro por inteligência artificial.",
    "Os cortes, as legendas e o motion saíram sozinhos.",
    "E pra fazer igual, você só precisa de duas coisas.",
    "Comenta MOTION que eu te mando o passo a passo.",
]


def fala(texto, wav, T):
    if sys.platform == "darwin" and shutil.which("say"):
        voz = os.environ.get("VOZ_DEMO", "Luciana")
        tem = subprocess.run(["say", "-v", voz, ""], capture_output=True).returncode == 0
        subprocess.run(["say", "-o", str(T / "f.aiff")] + (["-v", voz] if tem else []) + [texto], check=True)
        orig = T / "f.aiff"
    elif WIN:
        orig = T / "sintese.wav"  # nome próprio: "f0.wav" é a saída da 1ª fala e o ffmpeg recusa entrada = saída
        ps = ("Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
              f"$s.SetOutputToWaveFile('{orig}'); $s.Speak([Console]::In.ReadToEnd()); $s.Dispose()")
        subprocess.run(["powershell", "-NoProfile", "-Command", ps], input=texto, text=True, check=True)
    elif shutil.which("espeak-ng") or shutil.which("espeak"):
        orig = T / "sintese.wav"
        subprocess.run([shutil.which("espeak-ng") or shutil.which("espeak"), "-v", "pt-br", "-w", str(orig), texto], check=True)
    else:
        falha("sem sintetizador de voz (macOS: say; Windows: PowerShell; Linux: espeak-ng). Grave um vídeo curto e rode preparar.py exemplo <video> <cortes.json>")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(orig), "-ar", "48000", "-ac", "1", str(wav)], check=True)


with tempfile.TemporaryDirectory() as tmp:
    T = Path(tmp)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", "1", str(T / "sil.wav")], check=True)
    t, lista, cortes = 1.0, [f"file '{(T / 'sil.wav').as_posix()}'"], []
    for i, f in enumerate(FALAS):
        fala(f, T / f"f{i}.wav", T)
        d = duracao(T / f"f{i}.wav")
        if i > 0:  # o take 0 é o errado: fica no bruto, mas não entra nos cortes
            cortes.append([round(t - .08, 2), round(t + d + .1, 2), f])
        lista += [f"file '{(T / f'f{i}.wav').as_posix()}'", f"file '{(T / 'sil.wav').as_posix()}'"]
        t += d + 1.0
    (T / "l.txt").write_text("\n".join(lista), encoding="utf-8")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(T / "l.txt"), str(T / "voz.wav")], check=True)
    (T / "cortes.json").write_text(json.dumps(cortes, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"bruto de teste: {t:.1f}s, {len(cortes)} falas boas (1 take errado descartado)")
    D = duracao(T / "voz.wav")
    base = ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i"]
    fim = ["-i", str(T / "voz.wav"), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(T / "bruto.mp4")]
    if subprocess.run(base + [f"gradients=s={TAM}:c0=0x2b2d42:c1=0x8d99ae:speed=0.02:d={D}"] + fim, capture_output=True).returncode != 0:
        subprocess.run(base + [f"color=c=0x3a3d4d:s={TAM}:d={D}"] + fim, check=True)
    from comum import PUBLIC
    velho = PUBLIC / "brutos" / f"{ID}.mp4"
    if velho.exists():
        velho.unlink()  # o proxy da demo é sempre refeito (a voz muda de máquina pra máquina)
    r = subprocess.run([sys.executable, str(Path(__file__).with_name("preparar.py")), ID, str(T / "bruto.mp4"), str(T / "cortes.json")])
    if r.returncode != 0:
        falha("preparar.py falhou")
print(f"Pronto. Veja a demo: python3 motor/previa.py {MODELO}   ou renderize: python3 motor/render.py {MODELO} <saida>")

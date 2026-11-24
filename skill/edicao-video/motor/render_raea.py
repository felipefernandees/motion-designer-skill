#!/usr/bin/env python3
"""Renderiza um vídeo do kit na raea (placa de vídeo, sem navegador). Mesmas peças e tempos do montar.py.
Uso: render_raea.py <video> <saida-sem-extensao> [--rascunho] [--4k] [--quadros 100,2500,8100] [--ate N] [--sem-montar] [--processos N]
  --quadros: só esses quadros, em PNG, na pasta <saida>/ (conferência rápida).
  --ate N: só os N primeiros quadros (teste de velocidade).
  --processos N: divide o vídeo em N pedaços nos cortes de câmera, renderiza ao mesmo tempo e junta sem recodificar. Padrão no Windows: 6 em 1080p, 4 em 4K (medir antes do render 4K inteiro).
  --rascunho: passa sem o portão do estado. Render final exige os portões fechados, igual ao render.py.
A pasta de trabalho da raea fica em <pasta do vídeo>/raea-render (dados.ts, main.tsx, media/)."""
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comum import falha, meta, montar, precisa, projeto
from raea.exportar import exportar

SR = 48000


def binario():
    for c in (os.environ.get("RAEA_BIN"), r"C:\ferramentas\raea\raea\bin\raea.exe", shutil.which("raea")):
        if c and Path(c).exists() and "raea.cmd" not in c.lower():
            return c
    falha("raea não encontrada (instale ou aponte RAEA_BIN pro binário bin/raea.exe; o raea.cmd abre o app, não serve)")


def _pcm(arq, cache):
    """Áudio inteiro de um arquivo em float estéreo 48 kHz, guardado em disco pra próxima rodada."""
    import hashlib
    import numpy as np
    arq = Path(arq)
    k = hashlib.md5(f"{arq}|{arq.stat().st_size}|{arq.stat().st_mtime_ns}".encode()).hexdigest()[:16]
    saida = cache / f"{k}.f32"
    if not saida.exists():
        tmp = saida.with_suffix(".tmp")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(arq), "-vn", "-ac", "2", "-ar", str(SR), "-f", "f32le", str(tmp)], check=True)
        tmp.replace(saida)
    return np.memmap(saida, dtype="<f4", mode="r").reshape(-1, 2)


def mixar(pasta, trabalho, audios, dur):
    """Soma as mesmas faixas do index.html (fala, som do episódio, efeitos), com 6 ms de rampa em cada ponta contra estalo."""
    import numpy as np
    cache = trabalho / "audio-cache"
    cache.mkdir(exist_ok=True)
    mix = np.zeros((int(round(dur * SR)) + SR, 2), dtype="float32")
    fontes, rampa = {}, int(.006 * SR)
    for a in audios:
        src = a["src"]
        if src not in fontes:
            fontes[src] = _pcm(pasta / src, cache)
        pcm = fontes[src]
        i0, n, m0 = int(round(a["s"] * SR)), int(round(a["d"] * SR)), int(round(a["ms"] * SR))
        n = min(n, len(pcm) - m0, len(mix) - i0)
        if n <= 0:
            continue
        tre = np.array(pcm[m0:m0 + n], dtype="float32") * float(a["v"])
        r = min(rampa, n // 2)
        if r:
            env = np.linspace(0, 1, r, dtype="float32")[:, None]
            tre[:r] *= env
            tre[-r:] *= env[::-1]
        mix[i0:i0 + n] += tre
    mix = mix[:int(round(dur * SR))]
    arq = trabalho / "out" / "mix.f32"
    mix.tofile(arq)
    return arq


def _faixas(D, total, n):
    cortes = sorted({round(c["s"] * D["fps"]) for c in D["cam"]})
    lim = [0]
    for i in range(1, n):
        alvo = total * i // n
        perto = min(cortes, key=lambda x: abs(x - alvo)) if cortes else alvo
        if lim[-1] < perto < total:
            lim.append(perto)
    return list(zip(lim, lim[1:] + [total]))


def _em_pedacos(cmd, trabalho, D, total, n, video):
    """Cada pedaço é um main_pNN.tsx ao lado do main.tsx: enxerga a mesma pasta media/ sem atalho (a raea recusa junção no Windows)."""
    from concurrent.futures import ThreadPoolExecutor
    base = trabalho / "pedacos"
    shutil.rmtree(base, ignore_errors=True)
    base.mkdir(parents=True)
    dados, motor = (trabalho / "dados.ts").read_text(encoding="utf-8"), (trabalho / "main.tsx").read_text(encoding="utf-8")
    if motor.count('from "./dados"') != 1:
        falha("main.tsx sem o import de ./dados")
    pedacos, temporarios = [], []
    try:
        for i, (a, b) in enumerate(_faixas(D, total, n)):
            nome = f"p{i:02d}"
            (trabalho / f"dados_{nome}.ts").write_text(dados + f"\nD.ini = {a};\nD.dur = {b - a} / {D['fps']};\n", encoding="utf-8")
            (trabalho / f"main_{nome}.tsx").write_text(motor.replace('from "./dados"', f'from "./dados_{nome}"'), encoding="utf-8")
            temporarios += [trabalho / f"dados_{nome}.ts", trabalho / f"main_{nome}.tsx"]
            pedacos.append(nome)

        def roda(nome):
            saida, arq = base / f"{nome}.mp4", base / f"{nome}.log"
            c = [f"main_{nome}.tsx" if x == "main.tsx" else x for x in cmd] + ["-o", str(saida)]
            with open(arq, "w", encoding="utf-8", errors="replace") as log:
                r = subprocess.run(c, cwd=trabalho, stdout=log, stderr=subprocess.STDOUT)
            txt = arq.read_text(encoding="utf-8", errors="replace")
            if r.returncode and (r.returncode != 1 or "APPLIED" not in txt or not saida.exists()):
                return f"pedaço {nome} falhou (código {r.returncode}): {txt[-800:]}"
            return None

        with ThreadPoolExecutor(max_workers=len(pedacos)) as ex:
            erros = [e for e in ex.map(roda, pedacos) if e]
        if erros:
            falha(erros[0])
        lista = base / "lista.txt"
        lista.write_text("".join(f"file '{(base / (x + '.mp4')).as_posix()}'\n" for x in pedacos), encoding="utf-8")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lista), "-c", "copy", str(video)], check=True)
        q = subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v:0", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", str(video)],
                           capture_output=True, text=True).stdout.strip().strip(",")
        if q != str(total):
            falha(f"a junção deu {q} quadros, o vídeo tem {total}")
        (trabalho / "out" / "render.log").write_text(f"{len(pedacos)} pedaços, {q} quadros\n", encoding="utf-8")
        shutil.rmtree(base, ignore_errors=True)
    finally:
        for f in temporarios:
            f.unlink(missing_ok=True)


def main():
    if os.name == "nt":  # segura o PC acordado só enquanto este render roda; solta sozinho quando o processo termina
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)
    args = sys.argv[1:]
    def valor(nome):
        return args[args.index(nome) + 1] if nome in args else None
    com_valor = {"--quadros", "--ate", "--processos"}
    pos = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] not in com_valor)]
    if len(pos) < 2:
        sys.exit(__doc__)
    precisa("ffmpeg", "ffprobe")
    raea = binario()
    p, base = projeto(pos[0]), Path(pos[1]).resolve()
    # Reels em pé: o motion de cada reels mora no anima.js do vídeo (GSAP), que só roda no navegador. Aqui sairia sem motion
    # e com a câmera no tamanho do 16:9 (testado em 2026-11-24). Recusa antes de montar e manda pro render.py.
    if (p / "video.json").exists() and meta(p).get("orientacao") == "vertical":
        falha("a raea ainda não faz reels em pé (o motion do reels está no anima.js, que só o navegador roda): "
              f"use motor/render.py {pos[0]} {pos[1]}")
    if "--sem-montar" not in args:
        montar(p)
    m = meta(p)
    quadros, ate = valor("--quadros"), valor("--ate")
    if m.get("edicao") and "--rascunho" not in args and not quadros and not ate:
        import estado
        estado.exige(m["edicao"], "export")
    trabalho = p / "raea-render"
    # 1080p desenha a câmera de uma cópia 1080p sem quadro B: decodificar o bruto 4K era quase todo o tempo de cada quadro
    leve = "assets/bruto-4k-leve.mp4" if "--4k" in args else "assets/bruto-1080.mp4"
    D, audios = exportar(p, trabalho, camera=leve if (p / leve).exists() else None)
    shutil.copy2(Path(__file__).resolve().parent / "raea" / "motor.tsx", trabalho / "main.tsx")
    cmd = [raea, "render", "main.tsx"]
    if "--4k" in args:  # --w/--h não valem com <Composition>: a escala vai nos dados
        with open(trabalho / "dados.ts", "a", encoding="utf-8") as f:
            f.write("D.esc = 2;\n")
    if quadros:
        base.mkdir(parents=True, exist_ok=True)
        r = subprocess.run(cmd + ["--at", quadros, "-o", str(base) + os.sep], cwd=trabalho, capture_output=True, text=True, encoding="utf-8", errors="replace")
        print((r.stdout + r.stderr)[-1500:])
        sys.exit(r.returncode)
    video = trabalho / "out" / "video.mp4"
    if ate:  # a raea ignora --frames quando a composição declara a duração: o corte tem de vir nos dados
        with open(trabalho / "dados.ts", "a", encoding="utf-8") as f:
            f.write(f"D.dur = {int(ate)} / {D['fps']};\n")
    if "--rascunho" not in args and not ate:  # versão de revisão fica no padrão (quase igual ao master, um quinto do disco)
        cmd += ["--quality", "master"]
    total = int(ate) if ate else round(D["dur"] * D["fps"])
    # medido em 2026-11-23 na RTX 5070, 1080p: 1 processo 11,7 qps, 2 = 22,5, 4 = 32, 6 = 34,9, 8 = 33,7.
    # 4K: 4 por pedido do Felipe (2026-11-24, "um processo só é inviável"). Antes de cada render 4K inteiro, medir 2, 4 e 6 num trecho (etapa 09)
    padrao = (4 if "--4k" in args else 6) if os.name == "nt" and total >= 1800 else 1
    processos = int(valor("--processos") or padrao)
    from fila import vaga
    with vaga("render"):  # um render por vez na máquina, mesmo com vários terminais (motor/fila.py)
        t0 = time.time()
        if processos > 1:
            _em_pedacos(cmd, trabalho, D, total, processos, video)
            r = subprocess.CompletedProcess(cmd, 0)
        else:
            cmd += ["-o", str(video)]
            with open(trabalho / "out" / "render.log", "w", encoding="utf-8", errors="replace") as log:
                r = subprocess.run(cmd, cwd=trabalho, stdout=log, stderr=subprocess.STDOUT)
        seg = time.time() - t0
    txt = (trabalho / "out" / "render.log").read_text(encoding="utf-8", errors="replace")
    if r.returncode:
        # código 1 com APPLIED = o vídeo saiu inteiro e a checagem da raea reclamou de algo (ex.: régua da linha do tempo que sai da tela de propósito)
        if r.returncode != 1 or "APPLIED" not in txt or not video.exists():
            print(txt[-2500:])
            falha(f"raea render falhou (código {r.returncode})")
        limpo = re.sub(r"\x1b\[[0-9;]*m", "", txt)
        print("AVISOS da checagem da raea (conferir no vídeo):")
        for l in limpo.splitlines():
            if l.startswith("error "):
                print("  " + l[:220])
    n = int(ate) if ate else round(D["dur"] * D["fps"])
    print(f"imagem: {n} quadros em {seg:.0f} s ({n / max(seg, .1):.1f} qps, {n / D['fps'] / max(seg, .1):.2f}x tempo real)")
    if ate:
        print(video)
        return
    pcm = mixar(p, trabalho, audios, D["dur"])
    saida = base.with_suffix(".mp4")
    saida.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", str(pcm), "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-af", "alimiter=limit=0.89:level=false", "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", "-shortest", str(saida)], check=True)
    pcm.unlink(missing_ok=True)
    s = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,width,height", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(saida)], capture_output=True, text=True).stdout.split()
    print(f"{saida}  ({' '.join(s)})")


main()

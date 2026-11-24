#!/usr/bin/env python3
"""Etapa 03 · Voz: polimento da voz do proxy, só com ffmpeg, pela receita do preset. Etapa com portão.

Uso: voz.py <id> [--preset <nome>] [--sem-gravar]
  --preset     receita de outro preset (padrão: o do estado do vídeo; sem estado, o neutro)
  --sem-gravar mede e mostra a tabela sem trocar o áudio do proxy

O que faz:
  1. Guarda o áudio original do proxy UMA vez (brutos/<id>.voz-original.m4a) e sempre processa a partir dele:
     rodar duas vezes dá o mesmo resultado, e trocar o preset não acumula processamento.
  2. Cadeia: corte de grave (80 Hz) -> redução de ruído (afftdn, pelo ruído medido nos trechos sem fala; conforme
     'limpeza') -> compressor suave -> ganho até o alvo + limiter de segurança -> loudnorm em DUAS passadas (modo
     linear: um ganho só, sem bombear) -> limiter no teto (com compensação de atraso: o tempo não muda).
  3. Regrava o proxy com o vídeo copiado sem recodificar e o áudio novo.
Receita (preset.json, bloco "voz"): alvo_lufs, teto_db, limpeza = nenhuma | leve | sala | forte.

Portão (código 1 e o proxy fica como estava): volume a mais de 1 LU do alvo, pico real acima do teto, ou duração do
áudio diferente da original (nem 1 amostra: a legenda por palavra depende do tempo). Passou: marca o estado na etapa voz
e grava as medidas em edicoes/<id>.voz.json."""
import array
import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path

from comum import PUBLIC, falha, precisa

PRESETS = Path(os.environ.get("EDICAO_PRESETS", Path(__file__).resolve().parents[1] / "presets"))
# afftdn: (nr = redução máxima em dB, nf = ruído medido + este tanto). O nf do afftdn não está na escala do RMS medido: só age
# com ele 14 a 20 dB acima. Medido em 2026-11-22 (voz + ruído rosa): leve tira ~8 dB de ruído e -0,4 dB de agudo; forte ~16 dB e -0,9 dB
LIMPEZA = {"nenhuma": None, "leve": (12, 14), "sala": (12, 14), "forte": (24, 20)}  # sala = leve + expansor que abaixa a cauda de eco
TOLERANCIA_LU = 1.0
MARGEM_PRE = 1.0    # limiter antes do loudnorm fica 1 dB abaixo do teto (deixa o loudnorm em modo linear)
MARGEM_FINAL = 0.3  # limiter final mede pico de amostra; o pico real passa um pouco: folga de 0,3 dB
ETIQUETA = "voz-polida"


# ---------- receita ----------
def receita(nome):
    """Bloco 'voz' do preset, herdando do neutro. Devolve (receita, [arquivos preset.json usados])."""
    usados, base = [], {}
    for n in dict.fromkeys(["neutro", nome or "neutro"]):
        d = next((p for p in (PRESETS / n, PRESETS / "pessoais" / n) if (p / "preset.json").exists()), None)
        if d is None:
            falha(f"preset não encontrado: {n} (procurado em {PRESETS} e {PRESETS / 'pessoais'})")
        usados.append(d / "preset.json")
        base.update(json.loads((d / "preset.json").read_text(encoding="utf-8")).get("voz") or {})
    r = {"alvo_lufs": float(base.get("alvo_lufs", -16)), "teto_db": float(base.get("teto_db", -1.5)), "limpeza": base.get("limpeza", "leve")}
    if r["limpeza"] not in LIMPEZA:
        falha(f"voz.limpeza = {r['limpeza']!r} no preset (use {', '.join(LIMPEZA)})")
    return r, usados


# ---------- medidas (tudo pelo ffmpeg: roda igual no Mac e no Windows) ----------
def _ff(args):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats"] + args, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        falha("ffmpeg falhou:\n" + r.stderr[-2000:])
    return r.stderr


def _db(txt):
    return float("-inf") if "inf" in txt else float(txt)


def loudnorm_json(entrada, filtro, alvo, teto):
    """Passada de medição do loudnorm depois de 'filtro'. Devolve o JSON (input_i, input_tp, input_lra, input_thresh...)."""
    af = (filtro + "," if filtro else "") + f"loudnorm=I={alvo}:TP={teto}:LRA=11:print_format=json"
    log = _ff(["-i", str(entrada), "-map", "0:a:0", "-af", af, "-f", "null", "-"])
    return json.loads(log[log.rindex("{"):log.rindex("}") + 1])


def medidas(entrada, quietas=None):
    """Volume integrado (LUFS), pico real (dBTP), faixa dinâmica (LRA), amostras e ruído de fundo.
    Ruído: média de potência das janelas de 100 ms mais quietas (10% do original = trechos sem fala). 'quietas' reusa as
    mesmas janelas do original pra comparar o mesmo pedaço antes e depois."""
    sr = int(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=sample_rate", "-of", "csv=p=0", str(entrada)],
                            capture_output=True, text=True).stdout.strip() or 48000)
    log = _ff(["-i", str(entrada), "-filter_complex",
               f"[0:a:0]asplit=2[x][y];[x]ebur128=peak=true:framelog=quiet,astats@total=measure_perchannel=none:measure_overall=Number_of_samples[o1];"
               f"[y]asetnsamples=n={sr // 10}:p=0,astats=metadata=1:reset=1:measure_perchannel=none:measure_overall=RMS_level,"
               f"ametadata=print:key=lavfi.astats.Overall.RMS_level[o2]", "-map", "[o1]", "-f", "null", "-", "-map", "[o2]", "-f", "null", "-"])
    resumo = log[log.rindex("Summary:"):]
    m = {"lufs": _db(re.search(r"I:\s+(\S+) LUFS", resumo).group(1)), "lra": float(re.search(r"LRA:\s+(\S+) LU", resumo).group(1)),
         "pico": _db(re.search(r"Peak:\s+(\S+) dBFS", resumo).group(1)), "amostras": int(re.search(r"Number of samples: (\d+)", log).group(1)), "sr": sr}
    janelas = [_db(x) for x in re.findall(r"lavfi\.astats\.Overall\.RMS_level=(\S+)", log)]
    if quietas is None:
        ordem = sorted(range(len(janelas)), key=lambda i: janelas[i])
        quietas = ordem[:max(1, len(janelas) // 10)]
    pot = [10 ** (janelas[i] / 10) for i in quietas if i < len(janelas) and janelas[i] != float("-inf")]
    m["ruido"] = round(10 * math.log10(sum(pot) / len(pot)), 1) if pot else float("-inf")
    return m, quietas


BANDAS = [(80, 200), (200, 800), (800, 3000), (3000, 8000), (8000, 16000)]


def bandas(entrada):
    """Nível (RMS dB) em 5 faixas de frequência: comparado antes x depois mostra se o timbre mudou (voz metálica, abafada)."""
    n = len(BANDAS)
    fc = f"[0:a:0]asplit={n}" + "".join(f"[s{i}]" for i in range(n)) + ";" + ";".join(
        f"[s{i}]highpass=f={a},lowpass=f={b},astats@b{i}=measure_perchannel=none:measure_overall=RMS_level[o{i}]" for i, (a, b) in enumerate(BANDAS))
    args = ["-i", str(entrada), "-filter_complex", fc]
    for i in range(n):
        args += ["-map", f"[o{i}]", "-f", "null", "-"]
    log = _ff(args)
    return [_db(re.search(rf"astats@b{i} @ [^\]]+\] RMS level dB: (\S+)", log).group(1)) for i in range(n)]


def md5_audio(arq):
    """Hash dos pacotes de áudio (sem decodificar): reconhece o áudio que esta etapa gravou, mesmo depois de um remux."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(arq), "-map", "0:a:0", "-c", "copy", "-f", "md5", "-"], capture_output=True, text=True)
    return r.stdout.strip().replace("MD5=", "")


def etiqueta(arq):
    return subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream_tags=handler_name", "-of", "csv=p=0", str(arq)],
                          capture_output=True, text=True).stdout.strip()


def atraso(sr, filtro):
    """Atraso (em amostras) que 'filtro' põe no som: passa um impulso e acha onde o pico saiu. 0 = tempo intacto."""
    n0 = sr // 2
    r = subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"aevalsrc='if(eq(n,{n0}),0.9,0)':s={sr}:d=2", "-af", filtro, "-f", "f32le", "-"],
                       capture_output=True, check=True).stdout
    a = array.array("f")
    a.frombytes(r[:len(r) - len(r) % 4])
    return max(range(len(a)), key=lambda k: abs(a[k])) - n0 if a else None


# ---------- cadeia ----------
def cadeia(antes, r):
    """Filtros ANTES do loudnorm, a partir das medidas do original. Devolve (filtro, nota)."""
    partes = ["highpass=f=80:poles=2"]
    if LIMPEZA[r["limpeza"]]:
        nr, acima = LIMPEZA[r["limpeza"]]
        nf = max(-80.0, min(-20.0, (antes["ruido"] if antes["ruido"] != float("-inf") else -94.0) + acima))
        dn = f"afftdn=nr={nr}:nf={nf:.1f}:tn=0"  # ruído fixo pelo medido: sem "respirar" junto com a fala
        # o afftdn ATRASA o som em meia janela (25 ms, medido em 2026-11-22) e come o fim: completa o fim e corta o começo
        d = atraso(antes["sr"], dn) or 0
        partes.append(f"apad=pad_len={d},{dn},atrim=start_sample={d},asetpts=PTS-STARTPTS" if d > 0 else dn)
    if r["limpeza"] == "sala":  # abaixa até 9 dB o que fica 14 dB abaixo da fala (cauda da sala); não tem atraso
        partes.append(f"agate=threshold={10 ** ((antes['lufs'] - 14) / 20):.5f}:ratio=1.8:range=0.35:attack=8:release=140:knee=3:detection=rms")
    # compressor suave: só pega o que passa 4 dB acima da fala média (grito, risada), 2:1, ataque lento (não come a consoante).
    # Limiar NA fala média (medido em 2026-11-22) puxava respiração e ruído pra cima junto: LRA subiu de 5,5 pra 5,9
    partes.append(f"acompressor=threshold={antes['lufs'] + 4:.1f}dB:ratio=2:attack=20:release=250:knee=4:makeup=1")
    return ",".join(partes)


def limitador(teto_db):
    lim = 10 ** (teto_db / 20)
    return f"alimiter=limit={max(0.0625, min(1.0, lim)):.4f}:attack=5:release=80:level=false:latency=true"


def processa(original, proxy, saida, r, antes):
    pre = cadeia(antes, r)
    a = loudnorm_json(original, pre, r["alvo_lufs"], r["teto_db"])  # passada 0: quanto falta pro alvo depois da cadeia
    ganho = r["alvo_lufs"] - float(a["input_i"])
    pre2 = f"{pre},volume={ganho:.2f}dB,{limitador(r['teto_db'] - MARGEM_PRE)}"
    b = loudnorm_json(original, pre2, r["alvo_lufs"], r["teto_db"])  # passada 1 do loudnorm (medição)
    lra = min(50.0, max(11.0, float(b["input_lra"]) + 1))  # alvo de LRA acima do medido: é o que mantém o loudnorm LINEAR
    ln = (f"loudnorm=I={r['alvo_lufs']}:TP={r['teto_db']}:LRA={lra}:measured_I={b['input_i']}:measured_TP={b['input_tp']}:measured_LRA={b['input_lra']}"
          f":measured_thresh={b['input_thresh']}:offset={b['target_offset']}:linear=true:print_format=json")
    final = f"{pre2},{ln},aresample={antes['sr']},{limitador(r['teto_db'] - MARGEM_FINAL)}"
    def grava(filtro):
        return _ff(["-i", str(proxy), "-i", str(original), "-filter_complex", f"[1:a:0]{filtro}[a]", "-map", "0:v:0", "-map", "[a]",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-metadata:s:a:0", f"handler_name={ETIQUETA}", "-movflags", "+faststart", "-y", str(saida)])
    log = grava(final)
    modo = json.loads(log[log.rindex("{"):log.rindex("}") + 1]).get("normalization_type", "?")
    pico = medidas(saida)[0]["pico"]
    if pico > r["teto_db"]:  # o pico entre amostras e o AAC passam do limiter (0,9 + 0,2 dB no 115): um ganho fixo devolve ao teto
        final += f",volume={r['teto_db'] - pico - 0.1:.2f}dB"
        grava(final)
    return {"filtro": final, "ganho_db": round(ganho, 2), "loudnorm": modo}


# ---------- principal ----------
def main():
    pos = [a for i, a in enumerate(sys.argv[1:]) if not a.startswith("--") and (i == 0 or sys.argv[i] != "--preset")]
    if not pos:
        sys.exit(__doc__)
    precisa("ffmpeg", "ffprobe")
    vid = pos[0]
    proxy = PUBLIC / "brutos" / f"{vid}.mp4"
    if not proxy.exists():
        falha(f"proxy não encontrado: {proxy} (rode a etapa 02: preparar.py)")
    import estado
    estado.exige(vid, "voz")
    e = estado.le(vid)
    nome = sys.argv[sys.argv.index("--preset") + 1] if "--preset" in sys.argv else (e or {}).get("preset") or "neutro"
    r, presets_usados = receita(nome)

    original = PUBLIC / "brutos" / f"{vid}.voz-original.m4a"
    lado = PUBLIC / "edicoes" / f"{vid}.voz.json"
    anterior = json.loads(lado.read_text(encoding="utf-8")) if lado.exists() else {}
    atual = md5_audio(proxy)
    ja_polido = original.exists() and (atual == anterior.get("md5_polido") or etiqueta(proxy) == ETIQUETA)
    if not ja_polido and not (original.exists() and md5_audio(original) == atual):  # áudio novo (1ª vez ou o preparar refez o proxy): vira o original
        if original.exists():
            print(f"AVISO: o áudio do proxy mudou desde o último polimento (proxy refeito?); {original.name} substituído pelo áudio atual", file=sys.stderr)
        _ff(["-i", str(proxy), "-map", "0:a:0", "-c", "copy", "-y", str(original)])

    antes, quietas = medidas(original)
    novo = proxy.with_name(f".{vid}.voz-tmp.mp4")  # mesma pasta do proxy: a troca no fim é atômica (os.replace), inclusive no Windows
    try:
        info = processa(original, proxy, novo, r, antes)
        depois, _ = medidas(novo, quietas)
        b0, b1 = bandas(original), bandas(novo)
        bruto = [y - x for x, y in zip(b0, b1)]
        delta = [round(d - bruto[2], 1) for d in bruto]  # relativo à faixa 800 Hz a 3 kHz (o corpo da voz): mostra só a mudança de timbre

        f = lambda v, u="": "-inf" if v == float("-inf") else f"{v:.1f}{u}"  # noqa: E731
        print(f"\nVoz · {vid} · preset {nome} · alvo {r['alvo_lufs']} LUFS · teto {r['teto_db']} dBTP · limpeza {r['limpeza']}")
        print(f"  {'':28}{'antes':>10}{'depois':>10}")
        print(f"  {'volume integrado (LUFS)':28}{f(antes['lufs']):>10}{f(depois['lufs']):>10}")
        print(f"  {'pico real (dBTP)':28}{f(antes['pico']):>10}{f(depois['pico']):>10}")
        print(f"  {'faixa dinâmica (LRA, LU)':28}{f(antes['lra']):>10}{f(depois['lra']):>10}")
        print(f"  {'ruído sem fala (dB RMS)':28}{f(antes['ruido']):>10}{f(depois['ruido']):>10}")
        print(f"  {'amostras de áudio':28}{antes['amostras']:>10}{depois['amostras']:>10}")
        hz = lambda v: f"{v / 1000:g}k" if v >= 1000 else str(v)  # noqa: E731
        print("  timbre (dB por faixa, relativo a 800-3k): " + "  ".join(f"{hz(a)}-{hz(b)} {d:+.1f}" for (a, b), d in zip(BANDAS, delta)))
        print(f"  ganho aplicado {info['ganho_db']:+.2f} dB · loudnorm em modo {info['loudnorm']}")

        desvio = atraso(antes["sr"], info["filtro"])
        print(f"  sincronia: a cadeia inteira desloca o som em {desvio} amostra(s)")
        erros = []
        if desvio is None or abs(desvio) > 1:
            erros.append(f"a cadeia desloca o som em {desvio} amostras ({(desvio or 0) / antes['sr'] * 1000:+.1f} ms): a legenda por palavra sairia fora de sincronia")
        if abs(depois["lufs"] - r["alvo_lufs"]) > TOLERANCIA_LU:
            erros.append(f"volume {depois['lufs']:.1f} LUFS fora do alvo {r['alvo_lufs']} ± {TOLERANCIA_LU}")
        if depois["pico"] > r["teto_db"]:
            erros.append(f"pico real {depois['pico']:.1f} dBTP acima do teto {r['teto_db']}")
        if depois["amostras"] != antes["amostras"]:
            erros.append(f"duração mudou: {antes['amostras']} -> {depois['amostras']} amostras ({(depois['amostras'] - antes['amostras']) / antes['sr'] * 1000:+.1f} ms)")
        avisos = [f"timbre mudou {max(delta, key=abs):+.1f} dB numa faixa: ouvir antes de seguir"] if max(abs(d) for d in delta) > 3 else []
        if info["loudnorm"] != "linear":
            avisos.append(f"loudnorm saiu em modo {info['loudnorm']} (pode bombear): ouvir")
        for a in avisos:
            print(f"  AVISO: {a}")
        if erros:
            print("REPROVADO (o proxy NÃO foi trocado):\n  - " + "\n  - ".join(erros))
            sys.exit(1)
        if "--sem-gravar" in sys.argv:
            print("aprovado · --sem-gravar: proxy não trocado")
            return
        os.replace(novo, proxy)
    finally:
        novo.unlink(missing_ok=True)

    lado.write_text(json.dumps({"preset": nome, "receita": r, "md5_polido": md5_audio(proxy), "antes": antes, "depois": depois,
                                "timbre_db": delta, **info}, ensure_ascii=False, indent=1), encoding="utf-8")
    nota = f"{antes['lufs']:.1f} -> {depois['lufs']:.1f} LUFS, pico {depois['pico']:.1f} dBTP, limpeza {r['limpeza']}"
    estado.marca(vid, "voz", insumos=[original], bloco="voz", nota=nota, prova=lado)  # o preset entra pelo bloco voz, não pelo arquivo inteiro
    print(f"aprovado · {proxy} regravado (original em {original.name}) · {nota}")


if __name__ == "__main__":
    main()

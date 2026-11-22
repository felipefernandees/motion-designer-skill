#!/usr/bin/env python3
"""Lê a batida de uma trilha e devolve o mapa do ritmo em JSON (com cache).
Uso: batida.py <trilha> [--json saida.json] [--forcar] [--resumo] [--clique saida.wav]
  <trilha> = slug do acervo (studio-hf/public/trilhas/<slug>.mp3) ou caminho de um áudio.
  --forcar   refaz a análise mesmo com cache válido.
  --resumo   imprime o mapa legível (BPM, seções, drops, impactos) em vez do JSON.
  --clique   grava a trilha com um clique em cada batida (agudo no tempo forte) pra conferir de ouvido.

Saída (segundos da TRILHA, sempre float, nunca frame; o kit converte pra segundos do vídeo descontando trilha_inicio):
  bpm, periodo, t0, compasso      grade de batida ajustada por mínimos quadrados (o BPM do beat_track erra 1 a 2%)
  batidas[]                       uma por tempo (da grade quando a música é de andamento fixo; senão as detectadas)
  fortes[]                        tempos fortes (1 de cada compasso, o "UM" do 1-2-3-4)
  onsets[]                        {t, s, k}: ataques reais; s = força 0..1; k = grave (bumbo) | caixa | agudo (chimbal)
  impactos[]                      os 3 golpes mais fortes da música inteira, ≥16 batidas entre si (referência; o vídeo usa ritmo.impactos())
  secoes[]                        {de, ate, compassos, energia, nivel baixa|media|alta, tipo intro|frase|subida|drop|quebra|respiro|fim}
  drops[]                         segundos em que a energia salta pra alta (o melhor lugar pra revelação do herói)
  energia[]                       energia por batida (0..1; 0,8 = volume típico da música), pra dosar quanto se mexe
  golpe[]                         força do ataque grave em cada batida (0..1): candidatos a impacto, o kit escolhe 2 a 3 por vídeo
  qualidade                       resíduo da grade (ms), candidato escolhido (0,5x/1x/2x) e a cobertura de ataques

Roda com o Python isolado do librosa (~/.local/share/motion-batida/.venv; MOTION_BATIDA_PY sobrescreve):
este script se reexecuta lá sozinho. Cache em <pasta da trilha>/.batida/<nome>.json, invalidado por tamanho,
data e versão da análise. Método da grade e das faixas de frequência adaptado do video-shotcraft
(references/music-beat-sync.md, Apache-2.0; ver studio-hf/kit/modulos/batida/NOTICE). librosa é ISC."""
import json
import os
import subprocess
import sys
from pathlib import Path

VERSAO = 7
PY_ISOLADO = Path(os.environ.get("MOTION_BATIDA_PY", Path.home() / ".local/share/motion-batida/.venv/bin/python"))
AQUI = Path(__file__).resolve().parent


def _reexecuta():
    """Sem librosa neste Python: roda de novo no Python isolado."""
    try:
        import librosa  # noqa: F401
        return
    except ImportError:
        pass
    if not PY_ISOLADO.exists():
        sys.exit(f"ERRO: librosa não está instalado e o Python isolado não existe em {PY_ISOLADO}.\n"
                 f"Instale: python3 -m venv ~/.local/share/motion-batida/.venv && ~/.local/share/motion-batida/.venv/bin/pip install librosa")
    if Path(sys.executable).resolve() == PY_ISOLADO.resolve():
        sys.exit("ERRO: o Python isolado existe mas não tem librosa (pip install librosa nele)")
    os.execv(str(PY_ISOLADO), [str(PY_ISOLADO), "-I", str(Path(__file__).resolve())] + sys.argv[1:])


def acha_trilha(arg):
    p = Path(arg)
    if p.exists():
        return p.resolve()
    raiz = next((p for p in AQUI.parents if (p / "studio-hf").exists()), AQUI.parents[2])
    studio = Path(os.environ.get("MOTION_STUDIO_HF", raiz / "studio-hf"))
    for base in (studio / "public" / "trilhas", raiz / "studio" / "public" / "trilhas"):
        for ext in (".mp3", ".wav", ".m4a", ".aac", ".flac"):
            if (base / f"{arg}{ext}").exists():
                return (base / f"{arg}{ext}").resolve()
    sys.exit(f"ERRO: trilha não encontrada: {arg} (slug em studio-hf/public/trilhas/ ou caminho de arquivo)")


def caminho_cache(trilha):
    return trilha.parent / ".batida" / f"{trilha.stem}.json"


def cache_valido(trilha):
    c = caminho_cache(trilha)
    if not c.exists():
        return None
    try:
        d = json.loads(c.read_text(encoding="utf-8"))
    except Exception:
        return None
    st = trilha.stat()
    if d.get("versao") == VERSAO and d.get("_tam") == st.st_size and d.get("_mtime") == int(st.st_mtime):
        return d
    return None


# ------------------------------------------------------------------ análise
def analisa(trilha):
    import numpy as np
    import librosa
    from scipy.signal import butter, sosfiltfilt

    sr = 22050
    y, sr = librosa.load(str(trilha), sr=sr, mono=True)
    dur = len(y) / sr
    hop = 256
    fps_env = sr / hop

    # componente de percussão: ataque mais limpo com voz e baixo grossos (hpss, sugestão do shotcraft)
    y_perc = librosa.effects.percussive(y, margin=2.0)

    def env_faixa(lo, hi):
        sos = butter(4, [lo, min(hi, sr / 2 - 100)], btype="band", fs=sr, output="sos")
        e = librosa.onset.onset_strength(y=sosfiltfilt(sos, y_perc), sr=sr, hop_length=hop)
        return e / (e.max() + 1e-9)

    env = librosa.onset.onset_strength(y=y_perc, sr=sr, hop_length=hop)
    env = env / (env.max() + 1e-9)
    grave, caixa, agudo = env_faixa(40, 160), env_faixa(1000, 3500), env_faixa(6000, 10500)
    tempos_env = librosa.times_like(env, sr=sr, hop_length=hop)

    def valor(curva, t, janela=0.035):
        """Pico da curva perto de t (o ataque real raramente cai no frame exato)."""
        i0, i1 = np.searchsorted(tempos_env, [t - janela, t + janela])
        return float(curva[i0:max(i0 + 1, i1)].max()) if i0 < len(curva) else 0.0

    # 1) batidas detectadas + grade ajustada por mínimos quadrados (o tempo escalar do beat_track erra)
    _, bt = librosa.beat.beat_track(onset_envelope=env, sr=sr, hop_length=hop, tightness=400, units="time")
    bt = np.asarray(bt, dtype=float)
    if len(bt) < 8:
        raise SystemExit("ERRO: poucas batidas detectadas (trilha sem pulso? ambiente/piano livre não serve pra sincronia)")

    def ajusta(b):
        i = np.arange(len(b))
        A = np.vstack([i, np.ones_like(i)]).T
        (T, t0), *_ = np.linalg.lstsq(A, b, rcond=None)
        res = b - (t0 + i * T)
        return float(T), float(t0), res

    T1, t01, res1 = ajusta(bt)

    # 2) candidatos 0,5x / 1x / 2x: ganha quem tem mais ataques reais em cima da grade (não o ouvido)
    onset_t = librosa.onset.onset_detect(onset_envelope=env, sr=sr, hop_length=hop, units="time", backtrack=False)
    onset_t = np.asarray(onset_t, dtype=float)

    def pontua(T, t0):
        n = int((dur - t0) / T)
        g = t0 + np.arange(max(0, n)) * T
        g = g[(g > 0) & (g < dur)]
        if not len(g) or not len(onset_t):
            return 0.0, 0.0, g
        d = np.abs(onset_t[np.clip(np.searchsorted(onset_t, g), 1, len(onset_t) - 1)][:, None] - g[:, None])
        d2 = np.abs(onset_t[np.clip(np.searchsorted(onset_t, g) - 1, 0, len(onset_t) - 1)][:, None] - g[:, None])
        dist = np.minimum(d, d2)[:, 0]
        cobre = float((dist < 0.04).mean())
        forca = float(np.mean([valor(env, t) for t in g]))
        return cobre, forca, g

    cands = []
    for nome, T in (("1x", T1), ("2x", T1 / 2), ("0,5x", T1 * 2)):
        t0 = t01 % T
        cobre, forca, g = pontua(T, t0)
        bpm = 60 / T
        # andamento de música de vídeo vive entre 70 e 180 BPM; fora disso perde pontos
        faixa = 1.0 if 70 <= bpm <= 180 else 0.6
        cands.append({"nome": nome, "bpm": round(bpm, 3), "cobertura": round(cobre, 3), "forca": round(forca, 3),
                      "nota": round(cobre * (0.5 + forca) * faixa, 4), "T": T, "t0": t0})
    ganha = max(cands, key=lambda c: c["nota"])
    T, t0 = ganha["T"], ganha["t0"]

    # grade fixa só se a música é de andamento fixo (resíduo pequeno); senão segue as batidas detectadas
    res_ms_max = float(np.abs(res1).max() * 1000)
    res_ms_med = float(np.abs(res1).mean() * 1000)
    fixa = res_ms_med < 25
    # a curva de ataque (fluxo espectral) chega ~1 janela depois do golpe físico: acerta a fase pela subida real do
    # sinal percussivo (mediana do desvio nas batidas fortes), limitado a ±40 ms
    env_amp = np.abs(y_perc)
    k = max(1, int(0.002 * sr))
    env_amp = np.convolve(env_amp, np.ones(k) / k, mode="same")
    desvios = []
    for tb in bt:
        i0, i1 = int(max(0, tb - 0.06) * sr), int(min(dur, tb + 0.06) * sr)
        seg = env_amp[i0:i1]
        if len(seg) < 10 or seg.max() < 0.05 * env_amp.max():
            continue
        subida = i0 + int(np.argmax(seg >= 0.5 * seg.max()))
        desvios.append(subida / sr - tb)
    ajuste = float(np.clip(np.median(desvios), -0.04, 0.04)) if len(desvios) >= 8 else 0.0
    t0 = (t0 + ajuste) % T
    if fixa:
        batidas = t0 + np.arange(int((dur - t0) / T) + 1) * T
        batidas = batidas[(batidas >= 0) & (batidas < dur - 0.05)]
        fonte = "grade"
    else:
        bt = bt + ajuste
        batidas = bt if ganha["nome"] == "1x" else (np.sort(np.concatenate([bt, (bt[:-1] + bt[1:]) / 2])) if ganha["nome"] == "2x" else bt[::2])
        fonte = "detectadas"

    # 3) tempo forte: das 4 fases do compasso, a que tem mais bumbo + mais mudança de harmonia
    chroma = librosa.feature.chroma_cqt(y=librosa.effects.harmonic(y, margin=2.0), sr=sr, hop_length=hop * 2)
    tchroma = librosa.times_like(chroma, sr=sr, hop_length=hop * 2)

    def muda_harmonia(t):
        i = np.searchsorted(tchroma, t)
        a, b = chroma[:, max(0, i - 8):i], chroma[:, i:i + 8]
        if a.shape[1] == 0 or b.shape[1] == 0:
            return 0.0
        return float(np.linalg.norm(a.mean(1) - b.mean(1)))

    g_b = np.array([valor(grave, t) for t in batidas])
    h_b = np.array([muda_harmonia(t) for t in batidas])
    h_b = h_b / (h_b.max() + 1e-9)
    notas_fase = []
    for f in range(4):
        sel = np.arange(f, len(batidas), 4)
        notas_fase.append(float(g_b[sel].mean() + 1.5 * h_b[sel].mean()))
    fase = int(np.argmax(notas_fase))
    fortes = batidas[fase::4]

    # 4) energia por compasso em dB, relativa à mediana da própria música (dance de energia constante não vira
    #    "tudo alto"); seções = trechos do mesmo nível + troca de frase (timbre) dentro dos trechos longos
    rms = librosa.feature.rms(y=y, hop_length=hop)[0]
    trms = librosa.times_like(rms, sr=sr, hop_length=hop)
    rms_db = librosa.amplitude_to_db(rms, ref=np.max)
    S = np.abs(librosa.stft(y, hop_length=hop * 2))
    fS = librosa.fft_frequencies(sr=sr)
    tS = librosa.times_like(S, sr=sr, hop_length=hop * 2)
    graves_S, agudos_S = S[(fS > 30) & (fS < 150)].mean(0), S[fS > 5000].mean(0)

    def media_em(curva, tc, a, b, db=False):
        i0, i1 = np.searchsorted(tc, [a, b])
        if i0 >= len(curva):
            return -80.0
        v = curva[i0:max(i0 + 1, i1)]
        return float(v.mean()) if not db else float(20 * np.log10(v.mean() + 1e-9))

    limites = list(fortes) + [dur]
    nb = len(fortes)
    # volume do compasso = média do volume geral com o volume do grave (é o grave que faz o "drop" no corpo)
    rms_g = librosa.feature.rms(S=np.abs(librosa.stft(sosfiltfilt(butter(4, 150, btype="low", fs=sr, output="sos"), y), hop_length=hop)), hop_length=hop)[0]
    g_db = librosa.amplitude_to_db(rms_g, ref=np.max)
    vol = (rms_db + g_db[:len(rms_db)]) / 2
    rms_db = vol
    db_comp = np.array([media_em(rms_db, trms, limites[i], limites[i + 1]) for i in range(nb)])
    ref = float(np.percentile(db_comp, 70))  # "volume de refrão" da própria música (a mediana cai na intro se ela for longa)
    norm = lambda x: float(np.clip(0.8 + (x - ref) / 18.75, 0, 1))  # referência = 0,8; 15 dB abaixo = 0
    nivel = lambda x: "alta" if x >= ref - 3 else ("media" if x >= ref - 9 else "baixa")
    niv = [nivel(x) for x in db_comp]

    # trechos do mesmo nível; trecho curto (≤2 compassos) entre vizinhos do mesmo nível só fica se a diferença
    # for de verdade (≥6 dB): variação de linha de baixo não é respiro
    def agrupa(nv):
        tr, ini = [], 0
        for i in range(1, nb + 1):
            if i == nb or nv[i] != nv[ini]:
                tr.append([ini, i])
                ini = i
        return tr
    mudou = True
    while mudou:
        mudou = False
        trechos = agrupa(niv)
        for k in range(1, len(trechos) - 1):
            a, b = trechos[k]
            if b - a <= 2 and niv[trechos[k - 1][0]] == niv[trechos[k + 1][0]]:
                viz = np.concatenate([db_comp[max(0, a - 2):a], db_comp[b:b + 2]])
                if abs(float(db_comp[a:b].mean()) - float(viz.mean())) < 6:
                    for i in range(a, b):
                        niv[i] = niv[trechos[k - 1][0]]
                    mudou = True
                    break
    trechos = agrupa(niv)
    # tudo antes do primeiro trecho alto é UMA intro; tudo depois do último trecho alto é UM fim
    altos = [k for k, (a, _) in enumerate(trechos) if niv[a] == "alta"]
    if altos:
        if altos[0] > 1:
            trechos = [[0, trechos[altos[0] - 1][1]]] + trechos[altos[0]:]
            altos = [k for k, (a, _) in enumerate(trechos) if niv[a] == "alta"]
        if altos[-1] < len(trechos) - 2:
            trechos = trechos[:altos[-1] + 1] + [[trechos[altos[-1] + 1][0], nb]]
        for a, b in (trechos[0], trechos[-1]):
            if niv[a] != "alta":
                for i in range(a, b):
                    niv[i] = niv[a]
    # troca de frase dentro de trecho longo: novidade de timbre (grave, agudo, densidade) em múltiplos de 4 compassos
    feats = np.array([[media_em(graves_S, tS, limites[i], limites[i + 1], db=True), media_em(agudos_S, tS, limites[i], limites[i + 1], db=True),
                       float(((onset_t >= limites[i]) & (onset_t < limites[i + 1])).sum())] for i in range(nb)])
    feats = (feats - feats.mean(0)) / (feats.std(0) + 1e-9)
    cortes = []
    for a, b in trechos:
        if b - a < 12:
            continue
        nov = {}
        for i in range(a + 4, b - 3, 4):
            nov[i] = float(np.abs(feats[i - 4:i].mean(0) - feats[i:i + 4].mean(0)).sum())
        for i in sorted(nov, key=lambda k: -nov[k]):
            if nov[i] >= 0.8 and all(abs(i - c) >= 8 for c in cortes + [a, b]):
                cortes.append(i)
    bordas = sorted(set([a for a, _ in trechos] + cortes))
    secoes, drops = [], []
    for k, c in enumerate(bordas):
        fimc = bordas[k + 1] if k + 1 < len(bordas) else nb
        en = float(np.mean([norm(x) for x in db_comp[c:fimc]]))
        s = {"de": round(float(fortes[c]) if c > 0 else 0.0, 3), "ate": round(float(limites[fimc]), 3), "compassos": fimc - c,
             "energia": round(en, 3), "nivel": niv[c]}
        ant = secoes[-1] if secoes else None
        ordem_n = {"baixa": 0, "media": 1, "alta": 2}
        if ant is None:
            s["tipo"] = "intro" if s["nivel"] != "alta" else "drop"
        elif ordem_n[s["nivel"]] < ordem_n[ant["nivel"]]:
            s["tipo"] = "fim" if fimc == nb else ("respiro" if s["compassos"] <= 2 else "quebra")
        elif ordem_n[s["nivel"]] > ordem_n[ant["nivel"]]:
            s["tipo"] = "drop" if s["nivel"] == "alta" else "subida"
        else:
            s["tipo"] = "frase"
        if s["tipo"] == "drop" and s["de"] > 0:
            drops.append(s["de"])
        secoes.append(s)

    # 5) ataques classificados por faixa (grave = bumbo, caixa = estalo, agudo = chimbal)
    onsets = []
    for t in onset_t:
        s = valor(env, t)
        if s < 0.12:
            continue
        g, c, a = valor(grave, t), valor(caixa, t), valor(agudo, t)
        k = "grave" if g >= max(c, a) * 0.9 else ("caixa" if c >= a else "agudo")
        onsets.append({"t": round(float(t), 3), "s": round(s, 3), "k": k})

    # 6) golpe por batida (0..1): ataque grave NA batida pesado pela energia do compasso. É a lista de CANDIDATOS a
    #    impacto; quem escolhe os 2 a 3 do vídeo (≥16 batidas entre si, dentro do trecho usado) é o kit (ritmo.py).
    #    O drop vale golpe cheio: a entrada da música é o impacto natural.
    eb = np.array([norm(media_em(rms_db, trms, t, t + T)) for t in batidas])
    golpe = np.array([valor(grave, t) * (0.35 + 0.65 * eb[i]) for i, t in enumerate(batidas)])
    golpe = golpe / (golpe.max() + 1e-9)
    for d0 in drops:
        golpe[int(np.argmin(np.abs(batidas - d0)))] = 1.0
    impactos, ordem = [], np.argsort(-golpe)
    for i in ordem:
        if len(impactos) == 3:
            break
        if all(abs(int(i) - j) >= 16 for j in impactos):
            impactos.append(int(i))
    impactos = sorted(float(batidas[i]) for i in impactos)

    return {
        "versao": VERSAO, "arquivo": trilha.name, "duracao": round(dur, 3),
        "bpm": round(60 / T, 2), "periodo": round(T, 5), "t0": round(t0, 4), "compasso": 4, "fase_forte": fase,
        "fonte_batidas": fonte,
        "batidas": [round(float(t), 3) for t in batidas],
        "fortes": [round(float(t), 3) for t in fortes],
        "impactos": [round(t, 3) for t in impactos],
        "drops": [round(t, 3) for t in drops],
        "secoes": secoes,
        "energia": [round(float(e), 2) for e in eb],
        "golpe": [round(float(g), 2) for g in golpe],
        "onsets": onsets,
        "qualidade": {"ajuste_fase_ms": round(ajuste * 1000, 1), "residuo_ms_max": round(res_ms_max, 1), "residuo_ms_medio": round(res_ms_med, 1),
                      "candidatos": [{k: v for k, v in c.items() if k not in ("T", "t0")} for c in cands], "escolhido": ganha["nome"],
                      "notas_fase": [round(n, 3) for n in notas_fase],
                      "confianca": "alta" if res_ms_med < 15 and ganha["cobertura"] > 0.6 else ("media" if res_ms_med < 30 else "baixa")},
    }


def resumo(d):
    q = d["qualidade"]
    linhas = [f"{d['arquivo']} · {d['duracao']:.1f}s · {d['bpm']} BPM (batida a cada {d['periodo']:.3f}s, compasso {d['compasso']}) · "
              f"{len(d['batidas'])} batidas, {len(d['fortes'])} tempos fortes · grade: {d['fonte_batidas']} · confiança {q['confianca']} "
              f"(resíduo médio {q['residuo_ms_medio']} ms, candidato {q['escolhido']})",
              f"1º tempo forte em {d['fortes'][0]:.3f}s · impactos: {', '.join(f'{t:.2f}s' for t in d['impactos']) or '-'} · drops: {', '.join(f'{t:.2f}s' for t in d['drops']) or '-'}",
              "seções:"]
    for s in d["secoes"]:
        barra = "█" * int(round(s["energia"] * 20))
        linhas.append(f"  {s['de']:7.2f} → {s['ate']:7.2f}s  {s['compassos']:3d} comp.  {s['tipo']:<7} {s['nivel']:<6} {barra}")
    return "\n".join(linhas)


def grava_clique(trilha, d, saida):
    import numpy as np
    import librosa
    import soundfile as sf
    y, sr = librosa.load(str(trilha), sr=44100, mono=True)
    fortes = set(round(t, 3) for t in d["fortes"])
    for t in d["batidas"]:
        f = 1760 if round(t, 3) in fortes else 880
        n = int(0.05 * sr)
        clk = 0.6 * np.sin(2 * np.pi * f * np.arange(n) / sr) * np.exp(-np.arange(n) / (0.012 * sr))
        i = int(t * sr)
        y[i:i + n] += clk[:max(0, min(n, len(y) - i))]
    sf.write(str(saida), np.clip(y, -1, 1), sr)
    return saida


def main():
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help"):
        sys.exit(__doc__)
    trilha = acha_trilha(args[0])
    forcar, so_resumo = "--forcar" in args, "--resumo" in args
    d = None if forcar else cache_valido(trilha)
    if d is None:
        _reexecuta()
        d = analisa(trilha)
        st = trilha.stat()
        d["_tam"], d["_mtime"] = st.st_size, int(st.st_mtime)
        c = caminho_cache(trilha)
        c.parent.mkdir(parents=True, exist_ok=True)
        c.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    if "--json" in args:
        Path(args[args.index("--json") + 1]).write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    if "--clique" in args:
        _reexecuta()
        print(grava_clique(trilha, d, Path(args[args.index("--clique") + 1])))
    if so_resumo:
        print(resumo(d))
    elif "--json" not in args and "--clique" not in args:
        print(json.dumps({k: v for k, v in d.items() if not k.startswith("_")}, ensure_ascii=False))


if __name__ == "__main__":
    main()

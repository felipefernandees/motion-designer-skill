"""Ritmo da trilha pra composição: batidas, tempos fortes, impactos e seções em SEGUNDOS DO VÍDEO.

A análise (librosa) é do `motor/hf/batida.py` da skill motion-designer; aqui só se lê o mapa (com cache) e se
converte pro tempo do vídeo, descontando o `trilha_inicio` (o kit corta a trilha a partir dele).

No montar.py:

    import sys, pathlib
    sys.path.insert(0, str(next(p for p in pathlib.Path(__file__).resolve().parents if (p / "kit" / "video.py").exists())))
    from kit import Video, P
    from kit.modulos.batida.ritmo import Ritmo

    ini = Ritmo.inicio_para("minha-trilha", alvo=4.0)      # a trilha começa de modo que o drop caia em 4,0s do vídeo
    v = Video(__file__, formato="horizontal", duracao=10, trilha="minha-trilha", trilha_inicio=ini)
    R = Ritmo.do_video(v)                                    # lê o mapa e põe const B + funções de batida no anima.js
    a, b, c = R.plano([4, 4, 8], de=R.forte(0))              # 3 cenas de 4, 4 e 8 batidas, a partir do 1º tempo forte
    v.cena("s1", *a, ...)

Regra de sincronia (doutrina, `referencias/modulos/batida.md`): entrada de elemento, troca de cena e impacto caem no
tempo forte ou na batida; NUNCA tudo na batida (o resto respira) e NUNCA contra a fala (com voz, a palavra manda:
só encaixa na batida se ela estiver a até 3 quadros da palavra).
"""
import json
import os
import subprocess
import sys
from bisect import bisect_left
from pathlib import Path

AQUI = Path(__file__).resolve().parent
STUDIO = AQUI.parents[2]
RAIZ = STUDIO.parent


def _script_analise():
    """Onde mora o motor/hf/batida.py (skill motion-designer). MOTION_BATIDA_SCRIPT sobrescreve."""
    cands = [os.environ.get("MOTION_BATIDA_SCRIPT", ""), RAIZ / "skill" / "motion-designer" / "motor" / "hf" / "batida.py",
             Path.home() / ".claude" / "skills" / "motion-designer" / "motor" / "hf" / "batida.py"]
    for c in cands:
        if c and Path(c).exists():
            return Path(c)
    raise SystemExit("batida: não achei motor/hf/batida.py (defina MOTION_BATIDA_SCRIPT)")


def _acha_trilha(trilha):
    p = Path(str(trilha))
    if p.exists():
        return p.resolve()
    for base in (STUDIO / "public" / "trilhas", RAIZ / "studio" / "public" / "trilhas"):
        for ext in (".mp3", ".wav", ".m4a", ".aac", ".flac"):
            if (base / f"{trilha}{ext}").exists():
                return (base / f"{trilha}{ext}").resolve()
    raise SystemExit(f"batida: trilha não encontrada: {trilha} (studio-hf/public/trilhas/<slug>.mp3 ou caminho)")


def mapa(trilha):
    """Mapa do ritmo da trilha (segundos da TRILHA). Usa o cache; se não houver, roda a análise (~30 a 60s numa
    música de 4 min, uma vez só por trilha)."""
    arq = _acha_trilha(trilha)
    cache = arq.parent / ".batida" / f"{arq.stem}.json"
    st = arq.stat()
    if cache.exists():
        try:
            d = json.loads(cache.read_text(encoding="utf-8"))
            if d.get("_tam") == st.st_size and d.get("_mtime") == int(st.st_mtime):
                return d
        except Exception:
            pass
    print(f"  batida: analisando {arq.name} (uma vez só; fica em cache)…", file=sys.stderr)
    r = subprocess.run([sys.executable, str(_script_analise()), str(arq)], capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"batida: a análise falhou:\n{r.stderr[-2000:]}")
    return json.loads(cache.read_text(encoding="utf-8"))


class Ritmo:
    """Mapa do ritmo no tempo do VÍDEO (0 = primeiro quadro). Tudo em segundos (float); quadro só no fim."""

    def __init__(self, trilha, inicio=0.0, duracao=None, fps=30):
        self.trilha, self.inicio, self.fps = trilha, float(inicio), fps
        self.m = mapa(trilha)
        self.dur = float(duracao) if duracao is not None else self.m["duracao"] - self.inicio
        self.T = self.m["periodo"]
        self.bpm = self.m["bpm"]
        conv = lambda ts: [round(t - self.inicio, 4) for t in ts]
        dentro = lambda ts: [t for t in conv(ts) if -1e-6 <= t <= self.dur + 1e-6]
        self.batidas = dentro(self.m["batidas"])
        self.fortes = dentro(self.m["fortes"])
        self.drops = dentro(self.m["drops"])
        # golpe/energia por batida, alinhados com self.batidas
        idx = [i for i, t in enumerate(self.m["batidas"]) if -1e-6 <= t - self.inicio <= self.dur + 1e-6]
        self._golpe = [self.m["golpe"][i] for i in idx]
        self._energia = [self.m["energia"][i] for i in idx]
        self.secoes = []
        for s in self.m["secoes"]:
            de, ate = s["de"] - self.inicio, s["ate"] - self.inicio
            if ate <= 0 or de >= self.dur:
                continue
            self.secoes.append(dict(s, de=round(max(0.0, de), 3), ate=round(min(self.dur, ate), 3)))
        self.onsets = [dict(o, t=round(o["t"] - self.inicio, 4)) for o in self.m["onsets"] if 0 <= o["t"] - self.inicio <= self.dur]
        if not self.batidas:
            raise SystemExit("batida: nenhuma batida dentro do vídeo (confira trilha_inicio e duracao)")

    # ------------------------------------------------------------ construção
    @classmethod
    def do_video(cls, v, trilha=None, js=True):
        """Lê o ritmo da trilha do Video (`trilha` e `trilha_inicio` dele) e, com js=True, injeta no anima.js
        `const B` + as funções de batida (batida(n), forte(n), naBatida(t), pulsoNaBatida(...), impactoNaBatida(...)). Guarda em v.R."""
        r = cls(trilha or v.trilha, inicio=v.trilha_inicio, duracao=v.DUR, fps=v.fps)
        if js:
            v.extra(js=r.js())
        v.R = r
        return r

    @staticmethod
    def inicio_para(trilha, alvo, evento="drop", n=0, minimo=0.0):
        """Segundo da TRILHA onde ela deve começar pra que o evento caia em `alvo` (segundo do vídeo).
        evento: "drop" (n-ésimo drop), "forte" (n-ésimo tempo forte), "respiro" (n-ésima seção respiro/quebra),
        ou um número (segundo da trilha). Use no Video(trilha_inicio=...). Ex.: revelação do herói no drop."""
        m = mapa(trilha)
        if isinstance(evento, (int, float)):
            t = float(evento)
        elif evento == "drop":
            if not m["drops"]:
                raise SystemExit("batida: esta trilha não tem drop detectado (use evento='forte')")
            t = m["drops"][min(n, len(m["drops"]) - 1)]
        elif evento == "forte":
            t = m["fortes"][n]
        elif evento == "respiro":
            rs = [s["de"] for s in m["secoes"] if s["tipo"] in ("respiro", "quebra")]
            if not rs:
                raise SystemExit("batida: esta trilha não tem respiro/quebra detectado")
            t = rs[min(n, len(rs) - 1)]
        else:
            raise SystemExit(f"batida: evento desconhecido: {evento}")
        ini = round(t - alvo, 3)
        if ini < minimo:
            raise SystemExit(f"batida: o evento está em {t:.2f}s da trilha; não dá pra ele cair em {alvo}s do vídeo (começaria em {ini:.2f}s)")
        return ini

    # ------------------------------------------------------------ consulta
    def _grade(self, grade):
        if grade in ("batida", "b"):
            return self.batidas
        if grade in ("forte", "f"):
            return self.fortes
        if grade in ("meia", "m"):  # batidas + contratempos (colcheia)
            return sorted(self.batidas + [round(t + self.T / 2, 4) for t in self.batidas if t + self.T / 2 <= self.dur])
        if grade in ("drop", "d"):
            return self.drops
        raise ValueError(f"grade desconhecida: {grade} (batida, forte, meia, drop)")

    def b(self, n):
        """Segundo da n-ésima batida do vídeo (0 = primeira). n fracionário = entre batidas (0.5 = contratempo)."""
        k, ult = int(n // 1), len(self.batidas) - 1
        if k < 0:
            return round(self.batidas[0] + n * self.T, 4)
        if k > ult:
            return round(self.batidas[ult] + (n - ult) * self.T, 4)
        return round(self.batidas[k] + (n - k) * self.T, 4)

    def forte(self, n, tempo=1):
        """Segundo do `tempo` (1 a 4) do n-ésimo compasso do vídeo (compasso 0 = primeiro tempo forte)."""
        if not self.fortes:
            raise SystemExit("batida: nenhum tempo forte dentro do vídeo")
        base = self.fortes[min(n, len(self.fortes) - 1)] + max(0, n - (len(self.fortes) - 1)) * 4 * self.T
        return round(base + (tempo - 1) * self.T, 4)

    def perto(self, t, grade="batida", tolerancia=None):
        """A batida (ou forte, meia, drop) mais perto de t. Com `tolerancia` (s), só encaixa se estiver a até
        essa distância; senão devolve o próprio t. Com fala: tolerancia=3 quadros (0,1s), a palavra manda."""
        g = self._grade(grade)
        if not g:
            return t
        i = bisect_left(g, t)
        c = min((g[j] for j in (i - 1, i) if 0 <= j < len(g)), key=lambda x: abs(x - t))
        if tolerancia is not None and abs(c - t) > tolerancia:
            return t
        return c

    def depois(self, t, grade="batida"):
        g = self._grade(grade)
        i = bisect_left(g, t + 1e-6)
        return g[i] if i < len(g) else None

    def antes(self, t, grade="batida"):
        g = self._grade(grade)
        i = bisect_left(g, t - 1e-6)
        return g[i - 1] if i > 0 else None

    def entre(self, de, ate, grade="batida"):
        return [t for t in self._grade(grade) if de - 1e-6 <= t < ate - 1e-6]

    def energia(self, t):
        """Energia da música em t (0..1; 0,8 = volume típico da música)."""
        if not self._energia:
            return 0.0
        i = max(0, min(len(self._energia) - 1, bisect_left(self.batidas, t) - 1))
        return self._energia[i]

    def secao(self, t):
        return next((s for s in self.secoes if s["de"] <= t < s["ate"]), None)

    def impactos(self, maximo=3, espaco=16, de=0.0, ate=None, minimo=0.5):
        """Os golpes mais fortes dentro do trecho (≤ `maximo`, ≥ `espaco` batidas entre si, força ≥ `minimo`).
        Únicos lugares de impacto de quadro inteiro (flash, tremida, zoom seco). Num vídeo inteiro: até 3."""
        ate = self.dur if ate is None else ate
        cands = sorted(((g, i) for i, g in enumerate(self._golpe) if de - 1e-6 <= self.batidas[i] <= ate and g >= minimo), reverse=True)
        esc = []
        for g, i in cands:
            if len(esc) == maximo:
                break
            if all(abs(i - j) >= espaco for j in esc):
                esc.append(i)
        return sorted(self.batidas[i] for i in esc)

    # ------------------------------------------------------------ plano de cenas
    def plano(self, batidas, de=None, grade="batida"):
        """Corta o tempo em cenas com duração em BATIDAS: plano([4, 4, 8]) → [(de, ate), (de, ate), (de, ate)].
        Começa em `de` (segundo; padrão = 1ª batida ≥ 0) e cada borda cai na grade. Batida fracionária vale (2.5).
        A última cena pode passar do fim do vídeo: confira ou use `ate=v.DUR` nela."""
        t = self.perto(self.batidas[0] if de is None else de, grade)
        i0 = min(range(len(self.batidas)), key=lambda i: abs(self.batidas[i] - t))
        out, acc = [], 0.0
        for n in batidas:
            a = self.b(i0 + acc)
            acc += n
            out.append((round(a, 3), round(min(self.b(i0 + acc), self.dur), 3)))
        return out

    # ------------------------------------------------------------ anima.js
    def js(self):
        """`const B` (o mapa no tempo do vídeo) + as funções de batida do batida.js, pra entrar no v.extra(js=...)."""
        B = {"bpm": self.bpm, "T": self.T, "batidas": self.batidas, "fortes": self.fortes, "drops": self.drops,
             "impactos": self.impactos(), "secoes": [{k: s[k] for k in ("de", "ate", "tipo", "nivel", "energia")} for s in self.secoes],
             "energia": self._energia, "golpe": self._golpe}
        return f"const B = {json.dumps(B, ensure_ascii=False)};\n" + (AQUI / "batida.js").read_text(encoding="utf-8")

    def resumo(self):
        linhas = [f"{self.bpm} BPM · batida a cada {self.T:.3f}s · {len(self.batidas)} batidas e {len(self.fortes)} tempos fortes no vídeo "
                  f"(trilha de {self.inicio:.2f}s a {self.inicio + self.dur:.2f}s)",
                  f"  1ª batida {self.batidas[0]:.3f}s · 1º forte {self.fortes[0] if self.fortes else '-'} · drops {self.drops or '-'} · impactos {self.impactos()}"]
        for s in self.secoes:
            linhas.append(f"  {s['de']:6.2f} → {s['ate']:6.2f}s  {s['tipo']:<7} {s['nivel']}")
        return "\n".join(linhas)


# ---------------------------------------------------------------- conferência
def conferir(pasta, trilha=None, inicio=None, fps=30):
    """Lê o index.html montado e mede, pra cada troca de cena (data-start dos .clip de cena), a distância até a
    batida e o tempo forte mais perto, em QUADROS. Fala não entra: só cenas. Devolve (linhas, pior_em_quadros)."""
    import re
    pasta = Path(pasta)
    meta = json.loads((pasta / "video.json").read_text(encoding="utf-8"))
    trilha = trilha or meta.get("trilha")
    if not trilha:
        raise SystemExit("conferir: o vídeo não tem trilha (passe trilha=)")
    if inicio is None:
        txt = (pasta / "montar.py").read_text(encoding="utf-8")
        m = re.search(r"trilha_inicio\s*=\s*([\d.]+)", txt)
        inicio = float(m.group(1)) if m else 0.0
        chave = pasta / "assets" / "trilha.txt"
        if chave.exists():  # o kit grava "slug|inicio|dur|mtime" ao cortar a trilha
            inicio = float(chave.read_text().split("|")[1])
    r = Ritmo(trilha, inicio=inicio, duracao=meta["duracao"], fps=fps)
    html = (pasta / "index.html").read_text(encoding="utf-8")
    cenas = re.findall(r'<div id="([^"]+)" class="clip scene[^"]*" data-start="([\d.]+)"', html)
    linhas, pior = [], 0.0
    for cid, t in cenas:
        t = float(t)
        if t < 0.05:
            continue
        db, df = (t - r.perto(t)) * fps, (t - r.perto(t, "forte")) * fps
        pior = max(pior, abs(db))
        selo = "forte" if abs(df) <= 1.01 else ("batida" if abs(db) <= 1.01 else ("perto" if abs(db) <= 3 else "FORA"))
        linhas.append(f"  {cid:<14} {t:7.3f}s   batida {db:+5.1f} q   forte {df:+5.1f} q   {selo}")
    return linhas, pior


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) >= 2 and a[0] == "conferir":
        ls, pior = conferir(a[1])
        print("\n".join(ls) + f"\npior desvio de troca de cena: {pior:.1f} quadros (≤1 ótimo, ≤3 aceitável)")
    elif a:
        print(Ritmo(a[0], inicio=float(a[1]) if len(a) > 1 else 0.0, duracao=float(a[2]) if len(a) > 2 else None).resumo())
    else:
        print("uso: python3 ritmo.py <trilha> [inicio] [duracao]   |   python3 ritmo.py conferir <pasta-do-video>")

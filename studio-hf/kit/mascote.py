"""Formato MASCOTE: reels 100% animado, sem câmera, narrado pela voz do criador (nasceu num reels aprovado do criador da skill).

O que o formato dá pronto (camada fixa):
  - contador de passos `$ NN/TT` no alto à esquerda + rótulo do assunto à direita;
  - manchete de 2 linhas (tinta + destaque); a 2ª linha entra NA palavra falada;
  - mascote pixel do criador no canto inferior esquerdo: troca de pose a cada tela, boca (fechada/meio/aberta)
    guiada pela energia da voz quadro a quadro;
  - grade de contribuições no canto inferior direito enchendo como barra de progresso;
  - corte seco entre telas com entrada rápida (esmaecido 0,3 para cheio em 0,18s).
O que cada vídeo escreve: as telas (um card de interface por passo) com `m.tela(...)`, usando os ajudantes daqui.

Uso no montar.py (modelo em acervo/_modelos/modelo-mascote/):
    from kit import Video
    from kit.mascote import Mascote, card, cc, prompt, linha
    v = Video(__file__, formato="editado", edicao="<id>", branding="mascote", legenda=False, brilho=False, trilha="<slug>")
    m = Mascote(v, mascote="<nome>", rotulo="meu-repo / <b>meu-repo</b>")
    m.tela("p1", 0, v.W("GitHub"), 1, "Número um", "do GitHub", v.W("GitHub"), card("..."), pose="aponta")
    ...
    m.fechar()      # no lugar do v.montar()

Mascote: pasta public/pessoal/mascotes/<nome>/sprites/ com <pose>-<boca>.png + mascote.json
(gerada por motor/hf/mascote_sprites.py). É PESSOAL (rosto do criador): fica fora do Git.
"""
import html
import json
import subprocess
import tempfile
import wave
from pathlib import Path

from .video import KIT, _liga, acha

BOCAS = ("fechada", "meio", "aberta")
GRADE = 91  # 13 colunas x 7 linhas, igual à grade do GitHub


# ---------------- ajudantes de card (interface com cara de produto real) ----------------
def e(s):
    return html.escape(str(s))


def dig(txt, t0, t1, cls=""):
    """Texto digitado letra a letra entre t0 e t1."""
    return f'<span class="dig {cls}" data-t0="{t0:.3f}" data-t1="{t1:.3f}">' + "".join(f"<em>{e(c)}</em>" for c in txt) + "</span>"


def card(corpo, larg=900, top=690, cls="", extra=""):
    """Card branco centralizado (borda fina, sombra baixa). top padrão = logo abaixo da régua da manchete."""
    return f'<div class="card {cls}" style="width:{larg}px;left:{(1080 - larg) // 2}px;top:{top}px" {extra}>{corpo}</div>'


def janela(titulo, corpo, larg=900, top=690, logo=None, cls="", extra=""):
    """Janela de app (bolinhas do macOS + título). logo = nome de assets/logos/<logo>.svg."""
    lg = f'<img class="jn-logo" src="assets/logos/{logo}.svg" />' if logo else ""
    return card(f'<div class="jn-h"><i class="sm r"></i><i class="sm a"></i><i class="sm v"></i>{lg}<b>{titulo}</b></div><div class="jn-b">{corpo}</div>',
                larg, top, f"jn {cls}".strip(), extra)


def cc(corpo, larg=900, top=690, titulo="Claude Code", cls=""):
    """Janela do Claude Code (logo oficial)."""
    return janela(titulo, corpo, larg, top, "claude-color", f"cc {cls}".strip())


def prompt(txt, t0=None, t1=None):
    """Caixa de prompt `>`; com t0/t1 o texto é digitado."""
    corpo = dig(txt, t0, t1) if t0 is not None else e(txt)
    return f'<div class="pr"><span class="gt">&gt;</span><span class="pt">{corpo}</span></div>'


def linha(txt, t, tipo="ok"):
    """Linha de resultado que surge em t: ok (✓ verde), bul (● destaque), sh ($ comando)."""
    ic = {"ok": "✓", "bul": "●", "sh": "$"}[tipo]
    return f'<div class="ln {tipo}" data-surge="{t:.3f}"><span class="ic">{ic}</span>{e(txt)}</div>'


def conta(de, ate, t0, t1, mil=False):
    """Número que conta de `de` até `ate` entre t0 e t1 (mil=True escreve 82,5)."""
    m = ' data-mil="1"' if mil else ""
    return f'<b class="conta" data-de="{de}" data-ate="{ate}" data-t0="{t0:.3f}" data-t1="{t1:.3f}"{m}>{de}</b>'


def barra(t0, t1, rotulo=None):
    """Barra de progresso que enche entre t0 e t1 (com rótulo vira linha de progresso)."""
    b = f'<div class="bar"><i data-enche="{t0:.3f},{t1:.3f}"></i></div>'
    return f'<div class="prog"><span>{e(rotulo)}</span>{b}</div>' if rotulo else b


def pasta(nome, t):
    """Ícone de pasta azul que estala em t."""
    return f'<div class="pasta" data-chega="{t:.3f}"><i class="folder"></i><span>{e(nome)}</span></div>'


def pilula(txt, t=None, tipo="ok"):
    """Selo arredondado (ok verde, dest azul, escura)."""
    c = f' data-chega="{t:.3f}"' if t is not None else ""
    return f'<span class="pil {tipo}"{c}>{e(txt)}</span>'


def comentario(palavra, t, larg=860, top=700):
    """Caixa de comentário do CTA: a palavra é digitada em volta de t (a hora que ela é falada) e o cursor pisca."""
    return card(f'<div class="cm-h"><b>Comentários</b></div><div class="cm-in">{dig(palavra, t - .12, t + .3, "cm-t")}<i class="caret"></i></div>'
                f'<div class="cm-f"><span>Adicione um comentário...</span><b class="cm-btn">Publicar</b></div>', larg, top, "cm")


# ---------------- a camada fixa ----------------
class Mascote:
    def __init__(self, v, mascote, passos=None, rotulo="", grade=True):
        """v = Video(formato="editado", ...). mascote = nome da pasta em public/pessoal/mascotes/.
        passos = total do contador (padrão: o maior passo usado). rotulo = HTML do canto superior direito."""
        if v.formato != "editado":
            raise SystemExit("formato mascote: use Video(formato='editado', edicao=<id do preparar.py>) (a voz vem da edição)")
        self.v, self.nome, self.total, self.rotulo, self.grade = v, mascote, passos, rotulo, grade
        meta = acha(f"pessoal/mascotes/{mascote}/sprites/mascote.json")
        if not meta:
            raise SystemExit(f"mascote '{mascote}' não encontrado em public/pessoal/mascotes/{mascote}/sprites/ "
                             f"(gere com motor/hf/mascote_sprites.py e ligue a pasta; ver edicao-video/referencias/formato-mascote.md)")
        self.dir = meta.parent
        self.meta = json.loads(meta.read_text(encoding="utf-8"))
        self.poses = self.meta["poses"]
        self._telas, self._poses = [], []

    def _confere(self, pose):
        if pose not in self.poses:
            raise SystemExit(f"pose '{pose}' não existe no mascote '{self.nome}' (tem: {', '.join(self.poses)}). "
                             "Escolha outra ou gere a pose nova pela receita (formato-mascote.md, seção Pose nova).")

    def tela(self, cid, de, ate, passo, l1="", l2=None, t2=None, corpo="", pose=None, solo=False):
        """Uma tela do passo `passo`: manchete l1 (tinta) + l2 (destaque, entra em t2 = a palavra falada) + o card.
        solo=True: manchete grande no meio, sem card (frase de impacto). pose = pose do mascote a partir de `de`."""
        t2 = de if t2 is None else t2

        def fit(txt, base):  # cabe em 1 linha de ~950px
            return min(base, int(950 / (0.53 * max(1, len(txt)))))
        b1, b2 = (130, 178) if solo else (118, 118)
        h2 = f'<div class="l2" data-t2="{t2:.3f}" style="font-size:{fit(l2, b2)}px">{l2}</div>' if l2 else ""
        hl = f'<div class="hl{" solo" if solo else ""}"><div class="l1" style="font-size:{fit(l1, b1)}px">{l1}</div>{h2}</div>' if l1 else ""
        regua = '<div class="regua"></div>' if l1 and not solo else ""
        self.v.cena(cid, de, ate, hl + regua + corpo, sem_saida=True)
        self._telas.append((round(de, 3), passo))
        if pose:
            self.pose(de, pose)

    def pose(self, t, pose):
        """Troca a pose no meio de uma tela (ex.: joinha no 'te mando' do CTA)."""
        self._confere(pose)
        self._poses.append((round(t, 3), pose))

    # ---- boca pela voz ----
    def _boca(self, assets):
        """Nível da boca quadro a quadro (0 fechada, 1 meio, 2 aberta) pela energia da voz de cada fala.
        Corte por percentis da própria fala (35 e 72), mediana de 3 quadros e cada estado segura >= 2 quadros."""
        v = self.v
        cache, chave = assets / "boca.json", assets / "boca.txt"
        k = f"{v.bruto}|{v.bruto.stat().st_mtime_ns}|{json.dumps(v.segs)}"
        if cache.exists() and chave.exists() and chave.read_text() == k:
            return json.loads(cache.read_text())
        import numpy as np
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(v.bruto), "-vn", "-ac", "1", "-ar", "16000", f"{d}/a.wav"], check=True)
            w = wave.open(f"{d}/a.wav")
            sr = w.getframerate()
            raw = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(float) / 32768
        fps = v.fps
        n = int(v.DUR * fps)
        db = np.full(n, -90.0)
        for s in v.segs:
            for i in range(int(s["start"] * fps), min(n, int(s["end"] * fps))):
                tm = s["media_start"] + (i / fps - s["start"])
                a = raw[int(tm * sr): int((tm + 1 / fps) * sr)]
                if len(a):
                    db[i] = 20 * np.log10(np.sqrt((a ** 2).mean()) + 1e-9)
        fala = db[db > -60]
        if not len(fala):
            raise SystemExit("formato mascote: não achei voz no áudio da edição (bruto mudo?)")
        lo, hi = np.percentile(fala, 35), np.percentile(fala, 72)
        nivel = np.where(db < lo, 0, np.where(db < hi, 1, 2))
        nivel = np.array([int(np.median(nivel[max(0, i - 1): i + 2])) for i in range(n)])
        out, ult, desde = [], -1, 0
        for i, x in enumerate(nivel):
            if x != ult and (i - desde >= 2 or ult == -1):
                out.append([round(i / fps, 3), int(x)])
                ult, desde = x, i
        cache.write_text(json.dumps(out))
        chave.write_text(k)
        return out

    def fechar(self):
        """Monta a camada fixa (contador, rótulo, grade, mascote) + eventos, e chama v.montar()."""
        v = self.v
        if not self._telas:
            raise SystemExit("formato mascote: nenhuma tela (use m.tela(...))")
        if not self._poses:
            raise SystemExit("formato mascote: nenhuma pose (passe pose= nas telas)")
        assets = v.pasta / "assets"
        assets.mkdir(exist_ok=True)
        # sprites: só as poses usadas, 3 bocas cada
        usadas = sorted({p for _, p in self._poses})
        for p in usadas:
            for b in BOCAS:
                _liga(self.dir / f"{p}-{b}.png", assets / "mascote" / f"{p}-{b}.png")
        total = self.total or max(n for _, n in self._telas)
        passos_ids = sorted({n for _, n in self._telas})
        cont = "".join(f'<span class="cnt" id="c{n}">$ {n:02d}/{total:02d}</span>' for n in passos_ids)
        grade = f'<div id="grade">{"".join(f"<i class=gc id=g{k}></i>" for k in range(GRADE))}</div>' if self.grade else ""
        imgs = "".join(f'<img class="spr" id="s-{p}-{b}" src="assets/mascote/{p}-{b}.png" />' for p in usadas for b in BOCAS)
        rot = f'<div class="rpn">{self.rotulo}</div>' if self.rotulo else ""
        v.solto(f'<div id="hud"><div class="chip">{cont}</div>{rot}</div>{grade}<div id="masc"><div id="masc-in">{imgs}</div></div>')
        # eventos: pose x boca → qual sprite aparece
        boca = self._boca(assets)
        poses = sorted(self._poses)
        pm, bm = dict(poses), {t: b for t, b in boca}
        ev, p_at, b_at = [], None, 0
        for t in sorted(set(pm) | set(bm)):
            p_at = pm.get(t, p_at)
            b_at = bm.get(t, b_at)
            if p_at:
                ev.append([round(t, 3), f"s-{p_at}-{BOCAS[b_at]}"])
        evm = {"spr": ev, "passos": sorted(self._telas), "grade": GRADE if self.grade else 0}
        v.extra(css=(KIT / "mascote.css").read_text(encoding="utf-8"),
                js=f"const EVM = {json.dumps(evm)};\n" + (KIT / "mascote.js").read_text(encoding="utf-8"))
        return v.montar()

#!/usr/bin/env python3
"""Lê o index.html de um vídeo do kit e escreve os dados que o motor.tsx da raea desenha (dados.ts + pasta media/).
A raea renderiza TSX nativo muito mais rápido que página HTML; aqui nada é redesenhado: mesmas peças, CSS e tempos.
Uso direto: exportar.py <pasta do vídeo> <pasta raea>. O caminho normal é motor/render_raea.py."""
import json
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path

VAZIOS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
SVG = {"viewbox": "viewBox", "pathlength": "pathLength", "preserveaspectratio": "preserveAspectRatio"}
JSON_DATA = {"miras", "luz", "lente", "ax"}  # ax = verbos do módulo explica (kit/modulos/explica)


def _estilo(txt):
    out = {}
    for parte in re.split(r";(?![^(]*\))", txt or ""):
        if ":" not in parte:
            continue
        k, v = parte.split(":", 1)
        k = k.strip()
        out[k if k.startswith("--") else re.sub(r"-([a-z])", lambda m: m[1].upper(), k)] = v.strip()
    return out


def _dado(k, v):
    if k in JSON_DATA:
        try:
            return json.loads(v)
        except (TypeError, ValueError):
            return v
    try:
        return float(v)
    except (TypeError, ValueError):
        return v


def _no(tag, attrs):
    n = {"t": tag, "k": []}
    for k, v in attrs:
        if k == "class":
            n["c"] = v
        elif k == "id":
            n["i"] = v
        elif k == "style":
            n["s"] = _estilo(v)
        elif k.startswith("data-"):
            n.setdefault("d", {})[k[5:]] = _dado(k[5:], v)
        else:
            n.setdefault("a", {})[SVG.get(k, k)] = True if v is None else v
    return n


class Arvore(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.raiz = {"t": "raiz", "k": []}
        self.p = [self.raiz]

    def handle_starttag(self, tag, attrs):
        n = _no(tag, attrs)
        self.p[-1]["k"].append(n)
        if tag not in VAZIOS:
            self.p.append(n)

    def handle_startendtag(self, tag, attrs):
        self.p[-1]["k"].append(_no(tag, attrs))

    def handle_endtag(self, tag):
        if tag in VAZIOS:
            return
        for i in range(len(self.p) - 1, 0, -1):
            if self.p[i]["t"] == tag:
                del self.p[i:]
                return

    def handle_data(self, x):
        if x.strip():
            self.p[-1]["k"].append(x)
        elif x and "\n" not in x:
            self.p[-1]["k"].append(" ")


def classes(n):
    return (n.get("c") or "").split() if isinstance(n, dict) else []


def filhos(n):
    return [x for x in n.get("k", []) if isinstance(x, dict)]


def varre(n):
    yield n
    for f in filhos(n):
        yield from varre(f)


def _prepara(n, efeitos):
    """Escreve no próprio nó o que no HyperFrames vinha de um seletor do JS (quem é filho de quem)."""
    for x in varre(n):
        c, d = classes(x), x.get("d") or {}
        if "m" in c and "a" in c and d.get("stream"):
            ws = [w for w in varre(x) if "w" in classes(w)]
            passo = d["stream"] / max(1, len(ws))
            for i, w in enumerate(ws):
                w.setdefault("d", {})["wt"] = round(d["em"] + .12 + i * passo, 3)
        if d.get("yp") == "digita":
            letras = [l for l in filhos(x) if l["t"] == "span"]
            for i, l in enumerate(letras):
                l.setdefault("d", {})["li"] = round(d["em"] + i * .05, 3)
            for f in filhos(x):
                if "yp-caret" in classes(f):
                    f.setdefault("d", {})["caret"] = [d["em"], d["em"] + len(letras) * .05 + .7]
        if d.get("yp") == "cabeca":
            for f in varre(x):
                if "yp-tl-cabeca" in classes(f):
                    f.setdefault("d", {})["anda"] = [d["de"], d["ate"], d["andar"]]
        if d.get("yp") == "etiqueta":
            e = [d["de"], d["ate"], d["sub"]]
            for f in varre(x):
                cf = classes(f)
                papel = "nome" if "yp-etq-nome" in cf else "sub" if "yp-etq-sub" in cf else "corpo" if "corpo" in cf else "ponta" if "ponta" in cf else None
                if papel:
                    f.setdefault("d", {}).update(etq=papel, e=e)
        if "parado" in c:
            for f in filhos(x):
                if "parado-in" in classes(f):
                    x.setdefault("d", {})["empurra"] = [f["d"]["de"], f["d"]["ate"]]
        if "luz" in c and isinstance(d.get("luz"), dict):
            px = 256 * d["luz"].get("graoTam", 1.4)
            opac = float((x.get("s") or {}).get("--luz-grao", .08))
            for f in filhos(x):
                if "luz-grao" in classes(f):
                    f["s"] = {"left": -px, "top": -px, "width": 1920 + 2 * px, "height": 1080 + 2 * px, "opacity": opac,
                              "backgroundImage": "url(media/grao.png)", "backgroundSize": f"{px}px {px}px"}
                    f.setdefault("d", {})["grao"] = [px, d["luz"].get("semente", 7)]
        i = x.get("i") or ""
        if i.endswith("-mira") and i[:-5] in efeitos["mergulho"]:
            x.setdefault("d", {})["merg"] = efeitos["mergulho"][i[:-5]]
        if i.endswith("-cam") and i[:-4] in efeitos["mosaico"]:
            x.setdefault("d", {})["mos"] = efeitos["mosaico"][i[:-4]]
        if i in efeitos["chats"]:
            x.setdefault("d", {})["rola"] = efeitos["chats"][i]
        for sel, de, ate, alvo in efeitos["nums"]:
            if sel.lstrip(".") in c:
                x.setdefault("d", {})["conta"] = [de, max(.4, ate - de), alvo]


def _css(h):
    css = "\n".join(re.findall(r"<style>(.*?)</style>", h, re.S))
    css = css.replace("url(assets/", "url(media/assets/")
    css = css.replace("url(midia/", "url(media/midia/")                 # fonte/imagem do próprio vídeo (estilo.css)
    css = re.sub(r"filter:\s*url\(#[^)]+\)\s*;?", "", css)              # lente e brilho são filtros SVG: a raea não aplica
    css = re.sub(r"\.scene\.full:has\(\.\w+\) \.stage \{[^}]*\}", "", css)
    # .yp-w pinta a letra com background-clip: a caixa precisa cobrir a perna do g, do p e do y
    return css + "\n.bloco > .stage { display:block; }\n.yp-w { padding-bottom:.2em; margin-bottom:-.2em; }\n"


def _ligar(media, nome, alvo):
    """Junção no Windows, link no resto: a raea enxerga a mídia sem copiar 8 GB."""
    dest = media / nome
    if dest.exists():
        return
    if sys.platform == "win32":
        subprocess.run(["cmd", "/c", "mklink", "/J", str(dest), str(alvo)], check=True, capture_output=True)
    else:
        dest.symlink_to(alvo, target_is_directory=True)


def _grao(arq):
    if arq.exists():
        return
    import numpy as np
    from PIL import Image
    r = np.random.default_rng(7)
    l = np.clip(128 + r.normal(0, 46, (256, 256)), 0, 255).astype("uint8")
    Image.fromarray(np.dstack([l, l, l])).save(arq)


def exportar(pasta, dest, camera=None):
    """camera: troca o arquivo da câmera na imagem (cópia leve de decodificar). O som continua vindo do original."""
    pasta, dest = Path(pasta), Path(dest)
    (dest / "media").mkdir(parents=True, exist_ok=True)
    (dest / "out").mkdir(exist_ok=True)
    _ligar(dest / "media", "assets", pasta / "assets")
    if (pasta / "midia").exists():
        _ligar(dest / "media", "midia", pasta / "midia")
    _grao(dest / "media" / "grao.png")
    meta = json.loads((pasta / "video.json").read_text(encoding="utf-8"))
    h = (pasta / "index.html").read_text(encoding="utf-8")
    ini = h.index("<body")
    js = h[h.index("<script>", ini):]
    g = re.search(r"const CAMMODOS = (\[.*?\]); const NUMS = (\[.*?\]); const CHATS = (\[.*?\]); const CREDS", js, re.S)
    cam_modos, nums, chats = (json.loads(x) for x in g.groups()) if g else ([], [], [])
    efeitos = {"nums": nums, "chats": {s.lstrip("#"): p for s, p in chats},
               "mergulho": {m[0]: [m[1], float(m[2]), float(m[3]), float(m[4])] for m in re.findall(r'ypMergulho\("#(\S+?)-mira", "([^"]+)", ([\d.]+), ([\d.]+), ([\d.]+)\);', js)},
               "mosaico": {m[0]: [float(m[1]), float(m[2])] for m in re.findall(r'ypMosaico\("#(\S+?)-cam", ([\d.]+), ([\d.]+)\);', js)}}
    glitches = [[float(t), json.loads(q)] for t, q in re.findall(r"ypGlitch\(([\d.]+), (\[.*?\])\);", js)]
    a = Arvore()
    a.feed(h[ini:h.index("<script>", ini)])
    root = next(x for x in varre(a.raiz) if x.get("i") == "root")
    cam, clipes, audios = [], [], []
    # motion solo 16:9 (v.cena sem câmera): as cenas moram dentro do #panel; sobem pro mesmo nível das telas cheias
    nos = [f for n in filhos(root) for f in (filhos(n) if n.get("i") == "panel" else [n])]
    for n in nos:
        d = n.get("d") or {}
        if n.get("i") == "cam":
            cam = [{"s": f["d"]["start"], "d": f["d"]["duration"], "ms": f["d"].get("media-start", 0), "src": camera or f["a"]["src"], "c": f.get("c", "")} for f in filhos(n)]
        elif n["t"] == "audio":
            audios.append({"src": n["a"]["src"], "s": d["start"], "d": d["duration"], "ms": d.get("media-start", 0), "v": d.get("volume", 1)})
        elif "start" in d:
            _prepara(n, efeitos)
            if any(k in classes(x) for x in varre(n) for k in ("chat", "parado")):
                n["c"] = (n.get("c", "") + " bloco").strip()
            clipes.append({"s": d["start"], "d": d["duration"], "n": n})
        else:
            # camada solta com vídeo dentro (ex.: explica.gravacao): o HyperFrames proíbe data-start no pai do <video>,
            # então o tempo do clipe vem do próprio vídeo; a visibilidade fica com o data-ax da camada
            vid = next((x for x in varre(n) if x.get("t") == "video" and "start" in (x.get("d") or {})), None)
            if vid:
                _prepara(n, efeitos)
                clipes.append({"s": vid["d"]["start"], "d": vid["d"]["duration"], "n": n})
    D = {"w": meta["largura"], "h": meta["altura"], "fps": meta["fps"], "dur": meta["duracao"], "rootC": root.get("c", ""),
         "css": _css(h), "cam": cam, "camModos": sorted(cam_modos, key=lambda x: x[0]), "clipes": clipes, "glitches": glitches}
    (dest / "dados.ts").write_text("export const D: any = " + json.dumps(D, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    (dest / "audios.json").write_text(json.dumps(audios, ensure_ascii=False), encoding="utf-8")
    print(f"raea · {len(cam)} cortes de câmera, {len(clipes)} clipes, {len(glitches)} glitches, {len(audios)} áudios, {D['dur']} s")
    return D, audios


if __name__ == "__main__":
    exportar(sys.argv[1], sys.argv[2])

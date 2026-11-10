"""Módulo PERSONAGEM: personagem fofo vetorial que ATUA (emoções com antecipação, take, pulo, olhar que segue o alvo)
num cenário de papel, desenhado num <canvas> em resolução cheia. Atuação portada do ClaudeAnimationBase (MIT), ver NOTICE.

Uso no montar.py (depois de criar o Video e as cenas, ANTES de v.montar()):

    from kit.modulos import personagem
    v.cena("p1", 0, 6, personagem.tela("tela", v.formato), sem_saida=True)
    personagem.liga(v, "cena_personagem.js")

Com o mascote do criador (sprites gerados por motor/hf/mascote_sprites.py, em public/pessoal/mascotes/<nome>/sprites/):

    m = personagem.mascote(v, "felipe", poses={"neutro": "ok", "feliz": "joinha", "triste": "ombros"})
    personagem.liga(v, "cena_personagem.js", mascotes={"felipe": m})      # na cena: window.PERSONAGEM_MASCOTES.felipe

O `cena_personagem.js` é um ES module: `import { cena, kf } from "personagem";` (API no doc referencias/modulos/personagem.md).
"""
import json
from pathlib import Path

from kit.modulos.pixel import empacota
from kit.video import _liga, acha

AQUI = Path(__file__).resolve().parent
RES = {"horizontal": (1920, 1080), "vertical": (1080, 1920), "quadrado": (1080, 1080)}
CSS = """
.pp-tela { position:absolute; left:0; top:0; width:100%; height:100%; display:block; }
"""


def tela(cid="tela", formato="horizontal", res=None, cls="", estilo=""):
    """Canvas do palco de papel em resolução cheia (1920x1080, 1080x1920 ou 1080x1080). Formatos do kit que não
    estão em RES (editado, overlay) caem no vertical."""
    w, h = res or RES.get(formato, RES["vertical"] if formato in ("editado", "overlay", "reels") else RES["horizontal"])
    st = f' style="{estilo}"' if estilo else ""
    return f'<canvas id="{cid}" class="{f"pp-tela {cls}".strip()}" width="{w}" height="{h}"{st}></canvas>'


def mascote(v, nome, poses=None):
    """Liga os sprites do mascote `nome` na pasta do vídeo (assets/personagem/<nome>/) e devolve o dicionário que a cena
    usa (sprites, poses, caixa da cabeça). poses = {emoção: pose} (só essas poses entram; padrão: todas)."""
    meta_p = acha(f"pessoal/mascotes/{nome}/sprites/mascote.json")
    if not meta_p:
        raise SystemExit(f"personagem: mascote '{nome}' não encontrado em public/pessoal/mascotes/{nome}/sprites/ "
                         "(gere com motor/hf/mascote_sprites.py)")
    meta = json.loads(meta_p.read_text())
    usadas = sorted(set((poses or {}).values()) or set(meta.get("poses", [])))
    sprites = {}
    for p in usadas:
        for b in ("fechada", "meio", "aberta"):
            orig = meta_p.parent / f"{p}-{b}.png"
            if orig.exists():
                _liga(orig, Path(v.pasta) / "assets" / "personagem" / nome / orig.name)
                sprites[f"{p}-{b}"] = f"assets/personagem/{nome}/{orig.name}"
    # caixa da cabeça em px do sprite (o json guarda no quadro original + recorte)
    cab, rec = meta.get("cabeca"), meta.get("recorte")
    w, h = meta.get("largura"), meta.get("altura")
    if cab and rec and w and h:
        sx, sy = w / (rec[2] - rec[0]), h / (rec[3] - rec[1])
        cab = [(cab[0] - rec[0]) * sx, (cab[1] - rec[1]) * sy, (cab[2] - rec[0]) * sx, (cab[3] - rec[1]) * sy]
    return {"nome": nome, "sprites": sprites, "poses": usadas, "cabeca": cab, "largura": w, "altura": h}


def liga(v, cena="cena_personagem.js", mascotes=None):
    """Empacota `cena` (arquivo da pasta do vídeo) com o motor e injeta na composição. Chame antes de v.montar()."""
    entrada = Path(v.pasta) / cena
    if not entrada.exists():
        raise SystemExit(f"personagem: cena não encontrada: {entrada}")
    js = empacota(entrada, {"personagem": AQUI / "personagem.js"})
    pre = f"window.PERSONAGEM_MASCOTES = {json.dumps(mascotes or {}, ensure_ascii=False)};\n" if mascotes else ""
    v.extra(css=CSS, js=pre + js)
    return v

#!/usr/bin/env python3
"""Gera os sprites do mascote pixel (formato mascote) a partir das imagens geradas em fundo verde.

Uso: mascote_sprites.py <pasta-do-mascote> [--largura 760] [--recortar]

A pasta do mascote (pessoal, fora do Git) tem:
  gerado/pose-<nome>.png   uma imagem por pose, mesma cabeça e mesmo enquadramento, fundo verde chapado #00FF00
  gerado/boca-meio.png     a pose BASE com a boca meio aberta (só a boca muda)
  gerado/boca-aberta.png   a pose BASE com a boca aberta
  sprites/mascote.json     (opcional na 1ª vez) {"base": "<pose base>"}; o script completa com o resto
Sai em sprites/: <pose>-<fechada|meio|aberta>.png (fundo transparente, recorte comum, largura fixa) + mascote.json.

Como funciona: acha a área da boca pela diferença entre a base e as bocas; alinha a cabeça de cada pose pela
da base (casamento de modelo dos olhos e nariz); cola a boca meio/aberta em cada pose; tira o verde (com despill).
O recorte comum (união dos alfas) fica gravado no mascote.json: pose nova entra no MESMO recorte e escala
(--recortar recalcula, e aí todo sprite muda de escala; só com motivo). Precisa de opencv-python e numpy.
"""
import json
import sys
from pathlib import Path

try:
    import cv2
    import numpy as np
except ImportError:
    sys.exit("precisa de opencv-python e numpy: pip3 install opencv-python numpy")

args = [a for a in sys.argv[1:] if not a.startswith("--")]
if not args:
    sys.exit(__doc__)
PASTA = Path(args[0]).expanduser().resolve()
LARG = int(sys.argv[sys.argv.index("--largura") + 1]) if "--largura" in sys.argv else None
G, OUT = PASTA / "gerado", PASTA / "sprites"
OUT.mkdir(parents=True, exist_ok=True)
arq_meta = OUT / "mascote.json"
meta = json.loads(arq_meta.read_text(encoding="utf-8")) if arq_meta.exists() else {}
poses = sorted(p.stem[5:] for p in G.glob("pose-*.png"))
if not poses:
    sys.exit(f"nenhuma gerado/pose-*.png em {PASTA}")
base_nome = meta.get("base") or poses[0]
if base_nome not in poses:
    sys.exit(f"pose base '{base_nome}' não tem gerado/pose-{base_nome}.png")
base = cv2.imread(str(G / f"pose-{base_nome}.png"))
H, Wd = base.shape[:2]
bocas = {"fechada": base}
for b in ("meio", "aberta"):
    f = G / f"boca-{b}.png"
    if not f.exists():
        sys.exit(f"falta gerado/boca-{b}.png (a pose base com a boca {b})")
    bocas[b] = cv2.imread(str(f))

# 1 · área da boca = onde as bocas diferem da base (maior mancha)
if "boca" not in meta:
    dif = np.zeros((H, Wd), np.uint8)
    for b in ("meio", "aberta"):
        dif |= ((np.abs(bocas[b].astype(int) - base.astype(int)).sum(2) > 40) * 255).astype(np.uint8)
    dif = cv2.morphologyEx(dif, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    dif = cv2.dilate(dif, np.ones((25, 25), np.uint8))
    n, _, st, _ = cv2.connectedComponentsWithStats(dif)
    if n < 2:
        sys.exit("não achei diferença de boca entre a base e boca-meio/boca-aberta (as imagens são iguais?)")
    i = 1 + int(np.argmax(st[1:, 4]))
    x, y, w, h = (int(v) for v in st[i, :4])
    meta["boca"] = [x, y, x + w, y + h]
bx0, by0, bx1, by1 = meta["boca"]
# 2 · modelo da cabeça (olhos e nariz, sem braços) logo acima da boca
if "cabeca" not in meta:
    bw, bh = bx1 - bx0, by1 - by0
    meta["cabeca"] = [max(0, bx0 - int(.35 * bw)), max(0, by0 - int(2.0 * bh)), min(Wd, bx1 + int(.35 * bw)), by0]
hx0, hy0, hx1, hy1 = meta["cabeca"]
tpl = base[hy0:hy1, hx0:hx1]


def alfa(img):
    b, g, r = (img[..., i].astype(int) for i in range(3))
    a = np.where(g - np.maximum(r, b) > 60, 0, 255).astype(np.uint8)
    a = cv2.erode(a, np.ones((3, 3), np.uint8))  # tira a franja verde
    out = cv2.cvtColor(img, cv2.COLOR_BGR2BGRA)
    out[..., 3] = a
    sp = (g > np.maximum(r, b)) & (a > 0)  # despill na borda
    out[..., 1] = np.where(sp, np.maximum(r, b), g).astype(np.uint8)
    return out


cheios, info = {}, {}
for p in poses:
    img = cv2.imread(str(G / f"pose-{p}.png"))
    if img.shape[:2] != (H, Wd):
        img = cv2.resize(img, (Wd, H), interpolation=cv2.INTER_NEAREST)
    _, sc, _, (mx, my) = cv2.minMaxLoc(cv2.matchTemplate(img, tpl, cv2.TM_CCOEFF_NORMED))
    dx, dy = hx0 - mx, hy0 - my
    img = cv2.warpAffine(img, np.float32([[1, 0, dx], [0, 1, dy]]), (Wd, H), borderValue=(0, 255, 0))
    info[p] = {"dx": int(dx), "dy": int(dy), "casamento": round(float(sc), 3)}
    for bn, bimg in bocas.items():
        v = img.copy()
        if bn != "fechada":
            m = (np.abs(bimg[by0:by1, bx0:bx1].astype(int) - base[by0:by1, bx0:bx1].astype(int)).sum(2) > 40).astype(np.uint8) * 255
            m = (cv2.dilate(m, np.ones((9, 9), np.uint8)) > 0)[..., None]
            v[by0:by1, bx0:bx1] = np.where(m, bimg[by0:by1, bx0:bx1], v[by0:by1, bx0:bx1])
        cheios[f"{p}-{bn}"] = alfa(v)

# 3 · recorte comum (fixo depois da 1ª vez) e redução
if "recorte" not in meta or "--recortar" in sys.argv:
    un = np.zeros((H, Wd), bool)
    for im in cheios.values():
        un |= im[..., 3] > 0
    ys, xs = np.where(un)
    meta["recorte"] = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, H]
x0, y0, x1, y1 = meta["recorte"]
larg = LARG or meta.get("largura", 760)
alt = round((y1 - y0) * larg / (x1 - x0))
for k, im in cheios.items():
    c = cv2.resize(im[y0:y1, x0:x1], (larg, alt), interpolation=cv2.INTER_AREA)
    cv2.imwrite(str(OUT / f"{k}.png"), c, [cv2.IMWRITE_PNG_COMPRESSION, 9])
meta.update({"base": base_nome, "poses": poses, "largura": larg, "altura": alt, "alinhamento": info})
arq_meta.write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
ruins = [p for p, i in info.items() if i["casamento"] < .6]
print(f"ok · {len(poses)} poses x 3 bocas · {larg}x{alt} · {OUT}")
if ruins:
    print(f"  ! cabeça mal alinhada (casamento < 0,6): {', '.join(ruins)}. Regere essas poses pedindo a cabeça idêntica.", file=sys.stderr)

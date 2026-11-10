"""Módulo LUZ: pós-processamento.

1) Cena DOM (a maioria): uma linha no montar.py, DEPOIS das cenas e ANTES de v.montar():

    from kit.modulos import luz
    luz.liga(v)                      # preset "cinema": brilho + halation nos destaques, grão, vinheta, poço de luz
    luz.liga(v, "sutil", grao=.06)   # outro preset, com ajuste fino

   No anima.js ficam disponíveis: luzPassa(t, alvo, {...}) e luzProfundidade({...}).foco(t, plano, dur).

2) Cena 3D (Three.js, módulo tres): no cena3d.js, `import { pos } from "luz3d"` (bloom, profundidade de campo,
   grão, vinheta, aberração cromática e cor de lente via postprocessing). Ver referencias/modulos/luz.md.

Como funciona (DOM): brilho e halation são um FILTRO SVG no container do motion (#panel e .full), com limiar por
luminância; grão, vinheta e poço de luz são uma camada por cima (overlay/screen). Onde entra (anti-ia A7, a câmera
nunca muda de cor):
  horizontal (motion 16:9 sem câmera) ........ quadro inteiro
  editado vertical (reels) ................... só no painel de motion (0 a 900 px) e nas telas cheias
  editado horizontal (vídeo longo com câmera) . só nas telas cheias (.full): a câmera fica intocada
  overlay (.mov transparente) ................ só grão e vinheta no painel (o filtro somaria alfa)
"""
import json
from pathlib import Path

AQUI = Path(__file__).resolve().parent

# calibrados pra não lavar a cor: o grão tem média neutra; brilho e halation só acendem acima do limiar de luminância
PRESETS = {
    "sutil":  {"grao": .05, "vinheta": .20, "bloom": .4, "halation": .0, "poco": .0, "limiar": .76},
    "cinema": {"grao": .07, "vinheta": .28, "bloom": .6, "halation": .32, "poco": .05, "limiar": .7},
    "noite":  {"grao": .09, "vinheta": .36, "bloom": .85, "halation": .45, "poco": .08, "limiar": .64, "bloom_raio": 34},
    "3d":     {"grao": .045, "vinheta": .0, "bloom": .0, "halation": .0, "poco": .0},   # cena Three.js: brilho, foco e vinheta são do luz3d
    "papel":  {"grao": .09, "vinheta": .10, "bloom": .0, "halation": .0, "poco": .0},   # fundo claro: só textura
}
# fundo claro: tudo passa do limiar e o brilho lavaria a imagem; vinheta escura suja o branco
CLARO = {"bloom": 0, "halation": 0, "poco": 0}
_N = [0]


def _config(preset, claro, ajustes):
    if preset not in PRESETS:
        raise SystemExit(f"módulo luz: preset desconhecido '{preset}' (use {', '.join(PRESETS)})")
    c = dict(PRESETS[preset])
    if claro:
        c.update(CLARO)
        c["vinheta"] = min(c["vinheta"], .12)
    c.update({k: v for k, v in ajustes.items() if v is not None})
    return c


def filtro_svg(fid, bloom=.45, halation=.3, limiar=.72, bloom_raio=26, hal_raio=7, hal_cor=(1.0, .38, .16), protege=(.08, .42), **_):
    """Filtro SVG de brilho + halation. Limiar por luminância: só acende o que passa de `limiar` (0 a 1).
    Raios em px CSS (no 4K o Chrome escala junto). hal_cor = tom da halation (vermelho alaranjado de filme).
    protege (a, b): o brilho é atenuado onde a VIZINHANÇA já é clara (luminância média): inteiro abaixo de `a`, zero acima
    de `b`. Assim um card branco brilha pra fora, mas o texto escuro dentro dele não fica cinza; estrela, traço e letra
    clara no fundo escuro brilham inteiros. None desliga."""
    s = 1 / max(.02, 1 - limiar)
    r, g, b = hal_cor
    partes = [
        # máscara: alfa = luminância, cortada no limiar
        '<feColorMatrix in="SourceGraphic" type="luminanceToAlpha" result="lum"/>',
        f'<feComponentTransfer in="lum" result="mask"><feFuncA type="linear" slope="{s:.3f}" intercept="{-limiar * s:.3f}"/></feComponentTransfer>',
        '<feComposite in="SourceGraphic" in2="mask" operator="in" result="alto"/>',
    ]
    if protege:
        # luminância em cinza (alfa 1), média na vizinhança, invertida: 1 no escuro, 1-protege no claro
        partes += ['<feColorMatrix in="SourceGraphic" type="matrix" values=".2126 .7152 .0722 0 0  .2126 .7152 .0722 0 0  .2126 .7152 .0722 0 0  0 0 0 0 1" result="lg"/>',
                   f'<feGaussianBlur in="lg" stdDeviation="{max(6, bloom_raio * 1.1):.1f}" result="lgb"/>',
                   ('<feComponentTransfer in="lgb" result="atn">' + "".join(
                       f'<feFunc{c} type="linear" slope="{-1 / (protege[1] - protege[0]):.3f}" intercept="{protege[1] / (protege[1] - protege[0]):.3f}"/>'
                       for c in "RGB") + '</feComponentTransfer>')]
    base = "SourceGraphic"
    if bloom:
        partes += [f'<feGaussianBlur in="alto" stdDeviation="{bloom_raio}" result="bb"/>',
                   f'<feColorMatrix in="bb" type="matrix" values="{bloom} 0 0 0 0  0 {bloom} 0 0 0  0 0 {bloom} 0 0  0 0 0 1 0" result="bk0"/>']
        partes += ['<feComposite in="bk0" in2="atn" operator="arithmetic" k1="1" k2="0" k3="0" k4="0" result="bk"/>'] if protege else \
                  ['<feOffset in="bk0" dx="0" dy="0" result="bk"/>']
        partes += [f'<feBlend in="bk" in2="{base}" mode="screen" result="c1"/>']
        base = "c1"
    if halation:
        # halation: luminância do destaque pintada no tom quente, raio curto (o "vazamento" em volta da luz)
        m = f"{r * .3 * halation:.3f} {r * .59 * halation:.3f} {r * .11 * halation:.3f} 0 0  " \
            f"{g * .3 * halation:.3f} {g * .59 * halation:.3f} {g * .11 * halation:.3f} 0 0  " \
            f"{b * .3 * halation:.3f} {b * .59 * halation:.3f} {b * .11 * halation:.3f} 0 0  0 0 0 1 0"
        partes += [f'<feGaussianBlur in="alto" stdDeviation="{hal_raio}" result="hb"/>',
                   f'<feColorMatrix in="hb" type="matrix" values="{m}" result="hk0"/>']
        partes += ['<feComposite in="hk0" in2="atn" operator="arithmetic" k1="1" k2="0" k3="0" k4="0" result="hk"/>'] if protege else \
                  ['<feOffset in="hk0" dx="0" dy="0" result="hk"/>']
        partes += [f'<feBlend in="hk" in2="{base}" mode="screen"/>']
    return (f'<filter id="{fid}" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB">'
            + "".join(partes) + "</filter>")


def camada(preset="cinema", claro=False, de=None, ate=None, **ajustes):
    """HTML da camada por cima (poço de luz, vinheta, grão). Brilho e halation NÃO estão aqui (são o filtro do container).
    Pra usar cena a cena: ponha luz.camada() como ÚLTIMA coisa do conteúdo da cena e passe cls=luz.filtro_cls(v, ...) na cena.
    ajustes: grao, vinheta, poco (0 a 1); grao_tam (px CSS por texel, 1.4); cadencia (1 = muda a cada quadro);
    grao_cor (0 a .5); poco_cor ("rgba(...)"); semente."""
    c = _config(preset, claro, ajustes)
    dados = {"grao": c["grao"], "graoTam": c.get("grao_tam", 1.4), "cadencia": c.get("cadencia", 1),
             "graoCor": c.get("grao_cor", 0), "semente": c.get("semente", 7)}
    if de is not None:
        dados["de"] = de
    if ate is not None:
        dados["ate"] = ate
    estilo = [f"--luz-grao:{c['grao']}", f"--luz-vin:{c['vinheta']}"]
    if c.get("poco_cor"):
        estilo.append(f"--luz-poco-cor:{c['poco_cor']}")
    elif c["poco"]:
        estilo.append(f"--luz-poco-cor:rgba(255,255,255,{c['poco']})")
    partes = []
    if c["poco"] or c.get("poco_cor"):
        partes.append('<div class="luz-poco"></div>')
    if c["vinheta"]:
        partes.append('<div class="luz-vinheta"></div>')
    if c["grao"]:
        partes.append('<div class="luz-grao"></div>')
    return f'<div class="luz" data-luz=\'{json.dumps(dados)}\' style="{"; ".join(estilo)}">' + "".join(partes) + "</div>"


def css_js():
    return (AQUI / "luz.css").read_text(encoding="utf-8"), (AQUI / "luz.js").read_text(encoding="utf-8")


def filtro_cls(v, preset="cinema", **ajustes):
    """Cria um filtro de brilho/halation e devolve a CLASSE pra pôr numa cena (v.cena(..., cls=...)).
    Útil no 16:9 com câmera (só a tela cheia ganha brilho) ou pra um preset diferente numa cena só."""
    c = _config(preset, getattr(v, "claro", False), ajustes)
    if not (c["bloom"] or c["halation"]):
        return ""
    _N[0] += 1
    fid = f"luz-f-{_N[0]}"
    v.solto(f'<svg class="luz-defs" aria-hidden="true">{filtro_svg(fid, **c)}</svg>')
    v.extra(css=f".luz-filtro-{_N[0]} {{ filter:url(#{fid}); }}")
    return f"luz-filtro-{_N[0]}"


def liga(v, preset="cinema", **ajustes):
    """Liga a luz no vídeo inteiro, no lugar certo pra cada formato (ver o topo deste arquivo).
    Chamar DEPOIS das cenas e ANTES de v.montar(): a camada de grão/vinheta tem que ser a última coisa desenhada."""
    css, js = css_js()
    v.extra(css=css, js=js)
    claro = getattr(v, "claro", False)
    c = _config(preset, claro, ajustes)
    deitado = v.formato == "editado" and getattr(v, "deitado", False)
    if v.formato != "overlay" and (c["bloom"] or c["halation"]):
        _N[0] += 1
        fid = f"luz-f-{_N[0]}"
        v.solto(f'<svg class="luz-defs" aria-hidden="true">{filtro_svg(fid, **c)}</svg>')
        alvo = ".full" if deitado else "#panel, .full"
        v.extra(css=f"{alvo} {{ filter:url(#{fid}); }}")
    if v.formato == "horizontal":
        v.solto(camada(preset, claro, **ajustes))
    elif v.formato == "editado" and not deitado:
        # reels: grão/vinheta numa "cena" do painel inteiro (0 a 900 px); a câmera embaixo fica intocada
        v.cena("luz-camada", 0, v.DUR, camada(preset, claro, **ajustes), sem_saida=True, cls="luz-cena")
    elif v.formato == "overlay":
        v.cena("luz-camada", 0, v.DUR, camada(preset, claro, **ajustes), sem_saida=True, cls="luz-cena")
    # editado horizontal: grão/vinheta só onde houver tela cheia (luz.camada() dentro dela)


def so_codigo(v):
    """Só o CSS e o JS (luzPassa, luzProfundidade), sem camada global: pra usar luz.camada() cena a cena."""
    css, js = css_js()
    v.extra(css=css, js=js)

"""Módulo explica: explainer de interface escuro (cards, texto falso, trilha do agente, print com grifo, tela gravada).

Nasceu do Raio-X do canal AI LABS (2026-11-26, `negocios/core/canal-dark/analise/padrao-edicao.md` no vault do Felipe),
mas as peças são genéricas: usam só as variáveis do branding (--bg, --sup, --agr, --fg, --mut, --dest, --dest-esc, --ok)
e mais umas poucas próprias (--ex-*), que o preset pode trocar.

COMO O MOVIMENTO FUNCIONA (vale pros dois motores):
  cada elemento leva data-ax = lista de verbos [nome, t, ...] em SEGUNDOS do vídeo inteiro.
  - no navegador (HyperFrames, render.py, check): explica.js põe cada verbo na timeline única (GSAP).
  - na raea (render_raea.py): motor/raea/motor.tsx refaz a MESMA curva quadro a quadro.
  Verbo novo = mexer nos dois arquivos com a mesma conta. Nunca animar por anima.js um elemento que tem data-ax.

Uso no montar.py:
    from kit.modulos import explica as X
    X.liga(v)                                    # põe explica.css + explica.js (o preset canal-dark-ai-labs já liga)
    v.cena("c1", 6.43, 10.5, X.card(...), sem_saida=True)

Tamanhos default medidos no quadro 1920x1080 da referência. Coordenadas: x, y = canto de cima à esquerda, em px,
relativos ao pai (a cena inteira, ou o `mundo` quando a câmera desliza)."""
import html as _html
import json as _json
import math
from pathlib import Path

AQUI = Path(__file__).resolve().parent
_N = [0]


def _id(p):
    _N[0] += 1
    return f"{p}{_N[0]}"


def _r(x, n=3):
    return round(float(x), n)


def _e(s):
    return _html.escape(str(s), quote=True)


def liga(v):
    """CSS e JS do módulo no vídeo (uma vez só)."""
    if getattr(v, "_explica_ligado", False):
        return
    v._explica_ligado = True
    v.extra(css=(AQUI / "explica.css").read_text(encoding="utf-8"), js=(AQUI / "explica.js").read_text(encoding="utf-8"))


# ======================================================================= verbos (data-ax)
# Curvas aceitas: "none", "power1.in/out/inOut", "power2.*", "power3.*", "power4.out" e as molas do kit pelo nome
# ("padrao", "entrada", "chegada", "estalo", "lento": aí a duração é a da mola se dur=None).
def surge(t, dur=.2, dy=10):
    """Entrada do estilo: fade de 0,2 s subindo 10 px (medido em 0:06,4 e 1:54,4 da referência). Sem escala, sem desfoque."""
    return ["surge", _r(t), _r(dur), dy]


def some(t, dur=.15):
    return ["some", _r(t), _r(dur)]


def liga_em(t):
    """Aparece seco no segundo t (letra digitada, número em degrau)."""
    return ["liga", _r(t)]


def janela(t0, t1):
    """Visível só entre t0 e t1 (troca seca de conteúdo: número 3 vira 1, valor do contador)."""
    return ["janela", _r(t0), _r(t1)]


def move(t, dur, de, para, ease="power3.inOut"):
    """Translada de `de` (dx, dy) até `para` (dx, dy). Câmera lateral: dur .45, power3.inOut, dx 900 a 1000."""
    return ["move", _r(t), _r(dur), ease, _r(de[0], 1), _r(de[1], 1), _r(para[0], 1), _r(para[1], 1)]


def escala(t, dur, de, para, ease="power2.out", eixo=""):
    """eixo "" = scale, "x" = scaleX (grifo), "y" = scaleY (barra crescendo). transform-origin vem do CSS da peça."""
    return ["esc" + eixo, _r(t), _r(dur), ease, _r(de), _r(para)]


def traca(t, dur, de=1.0, para=0.0, ease="power1.inOut"):
    """Traço se desenhando: strokeDashoffset num <path pathLength="1" stroke-dasharray="1">."""
    return ["traca", _r(t), _r(dur), ease, _r(de, 4), _r(para, 4)]


def rota(t, dur, pontos, ease="power1.inOut"):
    """Anda por uma lista de pontos JÁ reamostrados por comprimento igual (use `amostra()`): velocidade constante no caminho."""
    return ["rota", _r(t), _r(dur), ease, [[_r(x, 1), _r(y, 1)] for x, y in pontos]]


def gira(t, dur, de, para, ease="none"):
    return ["gira", _r(t), _r(dur), ease, _r(de, 1), _r(para, 1)]


def gira3d(t, dur, rx, ry, ease="chegada"):
    """Inclinação 3D (perspectiva 1600 px): rx = (de, para) em graus no eixo X, ry = (de, para) no eixo Y.
    Acrescentado em 2026-11-27 (publi Hostinger, celular que entra inclinado e assenta reto). Mesma conta no motor.tsx."""
    return ["gira3d", _r(t), _r(dur), ease, _r(rx[0], 2), _r(rx[1], 2), _r(ry[0], 2), _r(ry[1], 2)]


def marca(t):
    """Check, X, selo trocando: escala .6 → 1 com a mola `estalo` do kit + opacidade."""
    return ["marca", _r(t)]


def desfoca(t, dur, de, para, ease="power2.out"):
    return ["blur", _r(t), _r(dur), ease, _r(de, 1), _r(para, 1)]


def ax(*verbos):
    """Atributo data-ax pronto pra colar numa tag. Verbos None são ignorados."""
    L = sorted([v for v in verbos if v], key=lambda v: v[1])
    return f' data-ax="{_e(_json.dumps(L, separators=(",", ":")))}"' if L else ""


def _pos(x, y, w=None, h=None, extra=""):
    s = f"left:{_r(x, 1)}px;top:{_r(y, 1)}px;"
    if w is not None:
        s += f"width:{_r(w, 1)}px;"
    if h is not None:
        s += f"height:{_r(h, 1)}px;"
    return s + extra


# ======================================================================= geometria de caminho
def _bez(p0, p1, p2, p3, n=40):
    out = []
    for i in range(n + 1):
        t = i / n
        a, b, c, d = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t * t, t ** 3
        out.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0], a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    return out


def trajeto(*partes):
    """Polilinha densa a partir de partes: ("L", (x, y)) reta até o ponto, ("C", c1, c2, fim) curva de Bézier.
    Começa no primeiro ("M", (x, y))."""
    pts = []
    for p in partes:
        if p[0] == "M":
            pts = [p[1]]
        elif p[0] == "L":
            a, b = pts[-1], p[1]
            n = max(2, int(math.dist(a, b) // 12))
            pts += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(1, n + 1)]
        elif p[0] == "C":
            pts += _bez(pts[-1], p[1], p[2], p[3])[1:]
    return pts


def comprimento(pts):
    return sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))


def amostra(pts, de=0.0, ate=1.0, n=None):
    """Pontos igualmente espaçados no comprimento, do trecho [de, ate] (frações do caminho inteiro)."""
    L = comprimento(pts)
    acc = [0.0]
    for i in range(len(pts) - 1):
        acc.append(acc[-1] + math.dist(pts[i], pts[i + 1]))
    n = n or max(8, int(L * (ate - de) / 10))
    out, j = [], 0
    for k in range(n + 1):
        s = (de + (ate - de) * k / n) * L
        while j < len(acc) - 2 and acc[j + 1] < s:
            j += 1
        seg = acc[j + 1] - acc[j] or 1
        u = (s - acc[j]) / seg
        a, b = pts[j], pts[j + 1]
        out.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u))
    return out


def fracao(pts, ponto):
    """Fração do caminho no ponto da polilinha mais perto de `ponto`."""
    L = comprimento(pts)
    best, acc, s = None, 0.0, 0.0
    for i in range(len(pts)):
        if i:
            acc += math.dist(pts[i - 1], pts[i])
        d = math.dist(pts[i], ponto)
        if best is None or d < best:
            best, s = d, acc
    return s / L if L else 0


def _d(pts):
    return "M" + " L".join(f"{_r(x, 1)} {_r(y, 1)}" for x, y in pts)


# ======================================================================= ícones (traço fino estilo SF Symbols/Lucide)
ICONES = {
    "relogio": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "banco": '<ellipse cx="12" cy="5.5" rx="7.5" ry="2.8"/><path d="M4.5 5.5v13c0 1.5 3.4 2.8 7.5 2.8s7.5-1.3 7.5-2.8v-13M4.5 12c0 1.5 3.4 2.8 7.5 2.8s7.5-1.3 7.5-2.8"/>',
    "arquivo": '<path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4"/>',
    "pasta": '<path d="M3 6.5h7l2 2h9v10.5H3z"/>',
    "seta_cima": '<path d="M12 20V5M6 11l6-6 6 6"/>',
    "check": '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
    "x": '<path d="M6 6l12 12M18 6L6 18"/>',
    "lupa": '<circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5L21 21"/>',
}


def icone(nome, tamanho=28, cor=None, traco=1.8, cls=""):
    cor = cor or "var(--ex-icone, #6E7682)"
    return (f'<svg class="ex-ic {cls}" viewBox="0 0 24 24" width="{tamanho}" height="{tamanho}" fill="none" stroke="{cor}" '
            f'stroke-width="{traco}" stroke-linecap="round" stroke-linejoin="round">{ICONES[nome]}</svg>')


def agente(tamanho=128, cor=None, cls="", attrs=""):
    """O agente pixel (mascote do Claude Code, laranja original) no desenho DEITADO da referência: corpo 96x57, braços na
    altura do meio, 4 pernas. `tamanho` = largura total com os braços (128 no quadro inteiro, 78 no cabeçalho de card).
    Âncora = centro da caixa (os braços ficam na altura do traço). Logo de terceiro: só em vídeo sobre Claude Code."""
    cor = cor or "var(--ex-agente, #D97757)"
    r = lambda x, y, w, h, c="": f'<rect x="{x}" y="{y}" width="{w}" height="{h}"{c}/>'
    corpo = r(16, 0, 96, 57) + r(0, 30, 16, 12) + r(112, 30, 16, 12)
    pernas = r(32, 57, 7, 15) + r(46, 57, 8, 15) + r(76, 57, 8, 15) + r(90, 57, 8, 15)
    olhos = r(30, 15, 8, 15, ' fill="var(--bg)"') + r(90, 15, 8, 15, ' fill="var(--bg)"')
    alt = tamanho * 72 / 128
    return (f'<svg class="ex-agente {cls}" viewBox="0 0 128 72" width="{_r(tamanho, 1)}" height="{_r(alt, 1)}" '
            f'shape-rendering="crispEdges" fill="{cor}"{attrs}>{corpo}{pernas}{olhos}</svg>')


def _pessoa(cor="var(--ex-falso2)"):
    return (f'<svg viewBox="0 0 44 58" width="44" height="58" fill="{cor}"><circle cx="22" cy="12" r="12"/>'
            f'<path d="M0 58c0-17 10-28 22-28s22 11 22 28z"/></svg>')


def _doc():
    return ('<div class="ex-doc"><i style="width:40px"></i><i style="width:26px"></i></div>')


def cronometro(tamanho=96, ponteiro=None, giro=None, cls=""):
    """Cronômetro de traço com ponteiro que gira. giro = (t, dur, graus_de, graus_ate)."""
    cor = ponteiro or "var(--fg)"
    g = ax(gira(giro[0], giro[1], giro[2], giro[3], "none")) if giro else ""
    return (f'<div class="ex-crono {cls}" style="width:{tamanho}px;height:{tamanho * 1.2:.0f}px">'
            f'<svg viewBox="0 0 96 116" width="{tamanho}" height="{tamanho * 116 / 96:.0f}" fill="none" stroke="var(--ex-icone)" stroke-width="5" stroke-linecap="round">'
            f'<circle cx="48" cy="68" r="44"/><path d="M48 24V12M38 6h20M80 32l7-7"/></svg>'
            f'<div class="ex-crono-p" style="left:{tamanho / 2:.1f}px;top:{tamanho * 68 / 96:.1f}px"><i style="background:{cor}"{g}></i></div></div>')


# ======================================================================= peças
def texto_falso(larguras=(320, 125), altura=20, gap=22, cor=None, cls=""):
    """Barras arredondadas no lugar de texto (o estilo só escreve a palavra que a fala cita)."""
    c = f"background:{cor};" if cor else ""
    return (f'<div class="ex-falso {cls}">' + "".join(f'<i style="width:{w}px;height:{altura}px;{c}"></i>' for w in larguras) +
            f'</div>').replace('class="ex-falso', f'style="gap:{gap}px" class="ex-falso', 1)


def chip(nome="", icone_nome="arquivo", altura=70, cls="", attrs=""):
    ic = icone(icone_nome, 26) if icone_nome else ""
    return f'<div class="ex-chip {cls}" style="height:{altura}px"{attrs}>{ic}<span>{_e(nome)}</span></div>'


def selo(texto, tipo="neutro", cls="", attrs=""):
    """Pílula de status: ok (verde), erro (vermelho), velho (âmbar), neutro (cinza), agente (laranja)."""
    return f'<span class="ex-selo ex-selo-{tipo} {cls}"{attrs}>{_e(texto)}</span>'


def card(x, y, largura, corpo="", altura=None, titulo=None, logo=None, direita="", cab=100, em=None, cls="", attrs="", verbos=()):
    """Card do estilo: fundo --sup, cabeçalho mais escuro com logo + título (34 px, 600), borda de 1 px, raio 20,
    sombra larga e quase invisível. `em` = segundo da entrada (surge). `corpo` é HTML posicionado dentro (relativo)."""
    lg = f'<img class="ex-logo" src="assets/logos/{logo}.svg" alt="" />' if logo else ""
    tt = f'<span class="ex-card-t">{_e(titulo)}</span>' if titulo else ""
    dr = f'<span class="ex-card-d">{direita}</span>' if direita else ""
    cabeca = f'<div class="ex-card-cab" style="height:{cab}px">{lg}{tt}{dr}</div>' if (lg or tt or dr) else ""
    v = list(verbos) + ([surge(em)] if em is not None else [])
    return (f'<div class="ex-card {cls}" style="{_pos(x, y, largura, altura)}"{ax(*v)}{attrs}>{cabeca}'
            f'<div class="ex-card-corpo">{corpo}</div></div>')


def linha(y, numero, conteudo, largura, destaque=False, altura=125, verbos=(), cls=""):
    """Linha numerada de lista dentro do card (y relativo ao corpo). `numero` pode ser HTML (dois spans com janela)."""
    d = " ex-linha-dest" if destaque else ""
    return (f'<div class="ex-linha{d} {cls}" style="{_pos(30, y, largura - 60, altura)}"{ax(*verbos)}>'
            f'<span class="ex-linha-n">{numero}</span><div class="ex-linha-c">{conteudo}</div></div>')


def barras(x, y, alturas, largura=67, gap=26, base=270, em=None, passo=.03, dur=.35, destaque=(), grade=3, cls=""):
    """Gráfico de barras cinza crescendo de baixo (escala Y, power3.out). destaque = índices em laranja."""
    w = len(alturas) * largura + (len(alturas) - 1) * gap
    linhas = "".join(f'<i class="ex-grade" style="top:{_r(base * k / grade, 1)}px"></i>' for k in range(grade))
    bs = ""
    for i, h in enumerate(alturas):
        v = [escala(em + i * passo, dur, 0, 1, "power3.out", "y")] if em is not None else []
        cor = " ex-barra-dest" if i in destaque else ""
        bs += f'<i class="ex-barra{cor}" style="left:{i * (largura + gap)}px;width:{largura}px;height:{h}px"{ax(*v)}></i>'
    return f'<div class="ex-barras {cls}" style="{_pos(x, y, w + 2 * gap, base)}">{linhas}<div class="ex-barras-in" style="left:{gap}px">{bs}</div><i class="ex-eixo"></i></div>'


def grade_pessoas(x, y, colunas=5, linhas=4, passo=(81, 90), em=0.0, intervalo=.05, legenda=None, legenda_em=None, cls=""):
    """Grade de bonequinhos cinza aparecendo um a um (mesma entrada surge)."""
    out = ""
    for r in range(linhas):
        for c in range(colunas):
            k = r * colunas + c
            out += f'<div class="ex-pessoa" style="{_pos(c * passo[0], r * passo[1])}"{ax(surge(em + k * intervalo))}>{_pessoa()}</div>'
    w = (colunas - 1) * passo[0] + 44
    lg = (f'<div class="ex-rotulo" style="left:0;width:{w}px;top:{(linhas - 1) * passo[1] + 58 + 42}px;text-align:center"'
          f'{ax(surge(legenda_em if legenda_em is not None else em))}>{_e(legenda)}</div>') if legenda else ""
    return f'<div class="ex-grade-p {cls}" style="{_pos(x, y, w, (linhas - 1) * passo[1] + 58)}">{out}{lg}</div>'


def alvo(cx, cy, rotulo=None, raio=80, em=None, cls=""):
    """Alvo do caminho: anel #252931, miolo e ponto claro. Rótulo 34 px embaixo."""
    v = ax(surge(em)) if em is not None else ""
    rt = f'<div class="ex-alvo-t">{_e(rotulo)}</div>' if rotulo else ""
    return (f'<div class="ex-alvo {cls}" style="{_pos(cx - raio, cy - raio, 2 * raio, 2 * raio)}"{v}>'
            f'<i class="a1"></i><i class="a2"></i><i class="a3"></i><i class="a4"></i>{rt}</div>')


def bandeira(cx, cy, tamanho=48, cor="var(--ex-icone)", em=None):
    v = ax(surge(em)) if em is not None else ""
    return (f'<svg class="ex-band" style="{_pos(cx - 4, cy - tamanho / 2)}" width="{tamanho * .7:.0f}" height="{tamanho}" viewBox="0 0 34 48"{v}>'
            f'<rect x="0" y="0" width="4" height="48" fill="{cor}"/><rect x="4" y="2" width="28" height="22" fill="{cor}"/></svg>')


def caminho(pts, planejado=None, cor=None, espessura=6, pontos=True, desenho=(), agente_mov=(), agente_tam=128,
            agente_inicio=None, em=None, cls=""):
    """Trilha do agente. pts = polilinha densa (trajeto()). planejado = polilinha do caminho certo (pontilhado).
    desenho = [(t, dur, frac_de, frac_ate, ease)] trechos em que a trilha se desenha atrás do agente.
    agente_mov = [(t, dur, frac_de, frac_ate, ease)] o agente anda junto (mesmas frações = cola no traço).
    agente_inicio = (x, y) se o agente começa fora do caminho; senão nasce no começo de pts."""
    cor = cor or "var(--dest)"
    W, H = 1920, 1080
    camadas = ""
    if planejado and pontos:
        camadas += (f'<path d="{_d(planejado)}" fill="none" stroke="var(--ex-pontos)" stroke-width="8" stroke-linecap="round" '
                    f'stroke-dasharray="0.5 26.5"{ax(surge(em, .25, 0)) if em is not None else ""}/>')
    v = [traca(t, d, 1 - a, 1 - b, e) for t, d, a, b, e in desenho]
    ini_frac = desenho[0][2] if desenho else 1
    estilo_ini = f'stroke-dashoffset:{_r(1 - ini_frac, 4)}'
    camadas += (f'<path d="{_d(pts)}" pathLength="1" stroke-dasharray="1 1" style="{estilo_ini}" fill="none" stroke="{cor}" '
                f'stroke-width="{espessura}" stroke-linecap="round" stroke-linejoin="round"{ax(*v)}/>')
    svg = f'<svg class="ex-trilha" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{camadas}</svg>'
    ag = ""
    if agente_tam:
        x0, y0 = agente_inicio or pts[0]
        mv = [rota(t, d, amostra(pts, a, b), e) for t, d, a, b, e in agente_mov]
        vs = list(mv) + ([surge(em)] if em is not None else [])
        a = agente(agente_tam)
        ag = (f'<div class="ex-agente-m" style="left:0;top:0"{ax(*mv)}>'
              f'<div class="ex-agente-c" style="margin-left:{-agente_tam / 2:.1f}px;margin-top:{-agente_tam * 36 / 128:.1f}px;'
              f'left:{_r(x0, 1)}px;top:{_r(y0, 1)}px"{ax(surge(em)) if em is not None else ""}>{a}</div></div>') if not mv else (
              f'<div class="ex-agente-m" style="left:0;top:0"{ax(*mv)}>'
              f'<div class="ex-agente-c" style="margin-left:{-agente_tam / 2:.1f}px;margin-top:{-agente_tam * 36 / 128:.1f}px"'
              f'{ax(surge(em)) if em is not None else ""}>{a}</div></div>')
    return f'<div class="ex-caminho {cls}" style="left:0;top:0;width:{W}px;height:{H}px">{svg}{ag}</div>'


def rotulo(x, y, texto, tamanho=34, cor=None, peso=500, centro=False, em=None, verbos=(), cls=""):
    st = f"font-size:{tamanho}px;font-weight:{peso};" + (f"color:{cor};" if cor else "")
    if centro:
        st += "transform-origin:50% 50%;"
        return (f'<div class="ex-rotulo-c {cls}" style="{_pos(x - 600, y, 1200)}"><div class="ex-rotulo" style="{st}"'
                f'{ax(*(list(verbos) + ([surge(em)] if em is not None else [])))}>{_e(texto)}</div></div>')
    return f'<div class="ex-rotulo {cls}" style="{_pos(x, y)}{st}"{ax(*(list(verbos) + ([surge(em)] if em is not None else [])))}>{_e(texto)}</div>'


def logo_solto(nome, cx, cy, tamanho, verbos=(), cls=""):
    """Logo oficial solto (cor original), centrado em (cx, cy). Mexa com move/escala nos verbos."""
    return (f'<div class="ex-logo-solto {cls}" style="{_pos(cx - tamanho / 2, cy - tamanho / 2, tamanho, tamanho)}"{ax(*verbos)}>'
            f'<img src="assets/logos/{nome}.svg" alt="" style="width:{tamanho}px;height:{tamanho}px" /></div>')


def numero(cx, cy, de, ate, t, dur, tamanho=64, sufixo="%", passos=18, cor=None, casas=0, cls=""):
    """Número grande que conta em degraus (cada valor aparece seco e para), com o sufixo menor ao lado."""
    vals = [de + (ate - de) * (1 - (1 - k / passos) ** 3) for k in range(passos + 1)]
    out = ""
    for k, val in enumerate(vals):
        t0 = t + dur * k / passos
        t1 = t + dur * (k + 1) / passos if k < passos else 1e5
        txt = f"{val:.{casas}f}"
        out += f'<span class="ex-num-v"{ax(janela(t0, t1)) if k else ax(janela(-1, t1))}>{txt}</span>'
    out = f'<span class="ex-num-mede">{vals[-1]:.{casas}f}</span>' + out
    c = f"color:{cor};" if cor else ""
    return (f'<div class="ex-num {cls}" style="{_pos(cx - 300, cy - tamanho * .6, 600)}{c}">'
            f'<span class="ex-num-n" style="font-size:{tamanho}px">{out}</span><span class="ex-num-s" style="font-size:{tamanho * .56:.0f}px">{_e(sufixo)}</span></div>')


def donut(cx, cy, valor, t, dur=.9, raio=135, espessura=36, logo=None, cls=""):
    """Anel que fecha até `valor` (0 a 1) + número grande no meio (ou logo no meio e número embaixo)."""
    L = 2 * math.pi * (raio - espessura / 2)
    arco = (f'<path d="M {raio} {espessura / 2} A {raio - espessura / 2} {raio - espessura / 2} 0 1 1 {raio - .01} {espessura / 2}" '
            f'stroke-dasharray="{L:.1f} {L:.1f}" style="stroke-dashoffset:{L:.1f}" fill="none" stroke="var(--dest)" stroke-width="{espessura}" '
            f'stroke-linecap="round"{ax(liga_em(t), traca(t, dur, L, L * (1 - valor), "power3.out"))}/>')
    trilho = f'<circle cx="{raio}" cy="{raio}" r="{raio - espessura / 2}" fill="none" stroke="var(--ex-pontos)" stroke-width="{espessura}"/>'
    meio = f'<img class="ex-donut-logo" src="assets/logos/{logo}.svg" alt="" />' if logo else ""
    return (f'<div class="ex-donut {cls}" style="{_pos(cx - raio, cy - raio, 2 * raio, 2 * raio)}">'
            f'<svg width="{2 * raio}" height="{2 * raio}" viewBox="0 0 {2 * raio} {2 * raio}">{trilho}{arco}</svg>{meio}</div>'
            + numero(cx, cy + raio + 70, 0, valor * 100, t, dur))


def navegador(x, y, largura, altura, url, imagem, grifos=(), em=None, imagem_y=0, rola=(), escuro=False, cls=""):
    """Print real dentro de um navegador escuro desenhado (3 bolinhas, barra de endereço em mono), raio 20.
    grifos = [(x, y, l, a, t, dur)] em px DENTRO da imagem: retângulo salmão por trás do texto, crescendo da esquerda
    (scaleX linear, ~0,2 s por palavra). rola = [(t, dur, y_de, y_ate)] rolagem da página.
    escuro=True em print de página escura: o salmão em multiply some no preto, então vira salmão translúcido por cima."""
    gs = "".join(f'<i class="ex-grifo{" ex-grifo-e" if escuro else ""}" style="{_pos(gx, gy, gl, ga)}"{ax(escala(gt, gd, 0, 1, "none", "x"))}></i>'
                 for gx, gy, gl, ga, gt, gd in grifos)
    mv = [move(t, d, (0, -a), (0, -b), "power2.inOut") for t, d, a, b in rola]
    v = [surge(em)] if em is not None else []
    return (f'<div class="ex-nav {cls}" style="{_pos(x, y, largura, altura)}"{ax(*v)}>'
            f'<div class="ex-nav-barra"><b></b><b></b><b></b><span class="ex-nav-url">{_e(url)}</span></div>'
            f'<div class="ex-nav-vista"><div class="ex-nav-pag" style="top:{-imagem_y}px"{ax(*mv)}>'
            f'<img src="{_e(imagem)}" alt="" style="width:{largura}px" />{gs}</div></div></div>')


_ng = [0]


def gravacao(v, video, de, dur, inicio=0.0, fundo="#35B1BE", zooms=(), caixas=(), cls="", largura_janela=1580,
             topo=45, proporcao=None, z=4, sobre="", fundo_esc=None, exato=False):
    """Tela gravada numa janela de cantos 20 sobre fundo liso (degradê leve), de `de` a `de + dur` (segundos do vídeo).
    NÃO vai dentro de v.cena: regra do HyperFrames, <video> não pode morar dentro de elemento com data-start. Ela mesma
    entra como camada solta (v.solto), aparece e some por `janela`; o exportador da raea promove a camada a clipe.
    zooms = [(t, dur, escala, (cx, cy))] em px DA JANELA (1,6 a 2,5, power2.inOut, ~0,9 s); escala 1 volta ao plano aberto.
    caixas = [(x, y, l, a, t, tipo)] em px da janela, tipo "grifo" (azul de seleção, scaleX), "branca" (4 px),
    "amarela" (8 px à mão). `video` = caminho em midia/; `inicio` = segundo do arquivo em que começa."""
    liga(v)
    _ng[0] += 1
    gid = f"exg{_ng[0]}"
    w = largura_janela
    h = w * (proporcao or 9 / 16)
    x0 = (1920 - w) / 2
    vz = []
    esc, ox, oy = 1.0, 0.0, 0.0
    for t, d, s, (cx, cy) in zooms:
        # câmera: leva (cx, cy) da janela pro centro do quadro, com escala s (transform-origin 0 0 na camada)
        nx, ny = 960 - (x0 + cx * s), 540 - (topo + cy * s)
        if exato:
            # exato=True (S1 do vídeo 1, 2026-11-26): a conta antiga não escala a margem da janela e erra o centro
            # em x0*(s-1), topo*(s-1). Aqui (cx, cy) cai mesmo no centro, e a câmera encosta na borda da janela
            # em vez de mostrar o fundo (igual ao prende da moldura). O padrão continua o antigo pra não mexer em
            # zoom que outro vídeo já acertou no olho.
            nx, ny = 960 - (x0 + cx) * s, 540 - (topo + cy) * s
            nx = min(-x0 * s, max(1920 - (x0 + w) * s, nx)) if w * s >= 1920 else 960 - (x0 + w / 2) * s
            ny = min(-topo * s, max(1080 - (topo + h) * s, ny)) if h * s >= 1080 else 540 - (topo + h / 2) * s
        if s == 1:
            nx, ny = 0, 0
        vz.append(["cam", _r(t), _r(d), "power2.inOut", _r(ox, 1), _r(oy, 1), _r(esc), _r(nx, 1), _r(ny, 1), _r(s)])
        esc, ox, oy = s, nx, ny
    marcas = ""
    for gx, gy, gl, ga, gt, tipo in caixas:
        if tipo == "grifo":
            marcas += f'<i class="ex-sel" style="{_pos(gx, gy, gl, ga)}"{ax(escala(gt, .25, 0, 1, "none", "x"))}></i>'
        elif tipo == "branca":
            marcas += f'<i class="ex-cx-b" style="{_pos(gx, gy, gl, ga)}"{ax(liga_em(gt))}></i>'
        else:
            marcas += (f'<svg class="ex-cx-a" style="{_pos(gx - 10, gy - 10, gl + 20, ga + 20)}" viewBox="0 0 {gl + 20} {ga + 20}">'
                       f'<path d="M{gl * .08:.0f} 14 L{gl + 12:.0f} 10 L{gl + 8:.0f} {ga + 12:.0f} L12 {ga + 8:.0f} L8 4" pathLength="1" stroke-dasharray="1 1" '
                       f'style="stroke-dashoffset:1" fill="none" stroke="#F7D400" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"'
                       f'{ax(traca(gt, .45, 1, 0, "power2.out"))}/></svg>')
    vd = (f'<video id="{gid}v" class="clip ex-grav-v" src="{_e(video)}" data-start="{_r(de)}" data-duration="{_r(dur)}" data-media-start="{_r(inicio)}" '
          f'data-track-index="3" muted playsinline></video>')
    # sobre = HTML por cima da câmera (selo fixo, contador), em px do quadro · fundo_esc = cor dos cantos do degradê
    esc_ = _esc_fundo(fundo, fundo_esc)
    v.solto(_conserta(f'<div id="{gid}" class="ex-grav {cls}" style="z-index:{z};background-color:{fundo};background-image:radial-gradient(ellipse at 50% 45%, {fundo} 0%, {esc_} 100%)"'
            f'{ax(janela(de, de + dur))}><div class="ex-grav-cam"{ax(*vz)}><div class="ex-grav-j" style="{_pos(x0, topo, w, h)}">{vd}{marcas}</div></div>{sobre}</div>'))
    return {"id": gid, "de": de, "dur": dur}


def terminal_claude(pedido, linhas=(), t_pedido=0.0, cps=25, versao="Claude Code v2.1.325", modelo="Opus 5.5 · Claude Ultra",
                    pasta="~/Desktop/project", em=None, cls=""):
    """Terminal do Claude Code recriado (tela cheia): cabeçalho com o agente + versão, pedido digitado letra a letra numa
    barra cinza, respostas em mono 30 px com bolinha (laranja = ferramenta, branca = texto). linhas = [(t, tipo, texto)],
    tipo "ferramenta" | "texto" | "pensando" | "sub"."""
    letras = "".join(f'<span{ax(liga_em(t_pedido + i / cps))}>{_e(ch)}</span>' for i, ch in enumerate(pedido))
    corpo = ""
    for t, tipo, txt in linhas:
        b = {"ferramenta": '<b class="ex-t-bola o"></b>', "texto": '<b class="ex-t-bola w"></b>', "pensando": '<b class="ex-t-est"><i></i><i></i><i></i></b>', "sub": '<b class="ex-t-sub">⎿</b>'}[tipo]
        corpo += f'<div class="ex-t-l ex-t-{tipo}"{ax(liga_em(t))}>{b}<span>{_e(txt)}</span></div>'
    v = [surge(em)] if em is not None else []
    return (f'<div class="ex-term {cls}"{ax(*v)}><div class="ex-term-cab">{agente(150)}<div><b>{_e(versao)}</b>'
            f'<span>{_e(modelo)}</span><span>{_e(pasta)}</span></div></div>'
            f'<div class="ex-term-ped"><b>&gt;</b> {letras}</div><div class="ex-term-corpo">{corpo}</div>'
            f'<div class="ex-term-pe"><i></i><span>? for shortcuts</span></div></div>')


def tela_final(titulo="Obrigado por assistir", canal="@corecomunidade", logo="midia/logo-core.png", em=0.0, cls=""):
    """Tela final da Core: fundo --bg (#050507 no preset), grade de cruzes, título 150 px, espaços dos elementos finais do
    YouTube (vídeo 770x433 e círculo 360) com contorno, e a barra do canal. Sem cursor clicando (não é a página real)."""
    cruzes = "".join(f'<i style="left:{x}px;top:{y}px"></i><b style="left:{x}px;top:{y}px"></b>' for x in range(45, 1920, 90) for y in range(45, 1080, 90))
    return (f'<div class="ex-fim {cls}"><div class="ex-fim-cruz">{cruzes}</div>'
            f'<div class="ex-fim-t"{ax(surge(em, .3, 16))}>{_e(titulo)}</div>'
            f'<div class="ex-fim-v"{ax(surge(em + .15))}></div><div class="ex-fim-c"{ax(surge(em + .2))}></div>'
            f'<div class="ex-fim-canal"{ax(surge(em + .3))}><img src="{_e(logo)}" alt="" /><span>{_e(canal)}</span><b>INSCREVER-SE</b></div></div>')


def mundo(conteudo, verbos=(), cls=""):
    """Camada 1920x1080 que a câmera desliza (move de 900 a 1000 px, .45 s, power3.inOut) quando a fala compara duas coisas."""
    return f'<div class="ex-mundo {cls}"{ax(*verbos)}>{conteudo}</div>'


def _esc_fundo(fundo, fundo_esc=None, f=.72):
    return fundo_esc or "#%02X%02X%02X" % tuple(int(int(fundo[i:i + 2], 16) * f) for i in (1, 3, 5))


def moldura(imagens, tamanho, fundo="#35B1BE", fundo_esc=None, zooms=(), caixas=(), largura_janela=1580, margem=45,
            prende=True, sobre="", cls=""):
    """PRINT parado na moldura da tela gravada (janela de cantos 20 sobre fundo liso em degradê), com a MESMA câmera da
    `gravacao` (verbo cam). Diferente da gravacao, é <img>: vai DENTRO do v.cena (corte seco da cena manda no tempo).
    Criada no vídeo 1 do canal dark (S3, 2026-11-26).
    imagens = "midia/x.png" ou [(src, t0, t1)] / [(src, t0, t1, [verbos])]: troca seca de quadro (digitação em pedaços,
      timelapse, rolagem); t0/t1 None = sempre. Todas com o MESMO tamanho.
    tamanho = (largura, altura) em px da imagem original: zooms e caixas usam ESSAS coordenadas.
    Janela: largura_janela px, ou menor se a altura passar de 1080 - 2*margem; centrada.
    zooms = [(t, dur, escala, (cx, cy))] ou com 5º item ease (padrão power2.inOut): leva (cx, cy) pro centro do quadro.
      prende=True: com a janela maior que o quadro, a câmera não mostra o fundo além da borda (encosta na borda).
      escala 1 volta ao plano aberto.
    caixas = [(x, y, l, a, t, tipo[, dur[, ate]])] em px da imagem: "grifo" (azul de seleção crescendo, dur padrão .25),
      "branca" (4 px, seca), "amarela" (8 px à mão). `ate` = some nesse segundo.
    sobre = HTML por cima da câmera (selo fixo, contador), em px do quadro."""
    iw, ih = tamanho
    w = largura_janela
    h = w * ih / iw
    if h > 1080 - 2 * margem:
        h = 1080 - 2 * margem
        w = h * iw / ih
    x0, y0, k = (1920 - w) / 2, (1080 - h) / 2, w / iw
    vz, esc, ox, oy = [], 1.0, 0.0, 0.0
    for z in zooms:
        t, d, s, (cx, cy) = z[:4]
        e = z[4] if len(z) > 4 else "power2.inOut"
        if s == 1:
            nx, ny = 0.0, 0.0
        else:
            nx, ny = 960 - (x0 + cx * k) * s, 540 - (y0 + cy * k) * s
            if prende:
                nx = min(-x0 * s, max(1920 - (x0 + w) * s, nx)) if w * s >= 1920 else 960 - (x0 + w / 2) * s
                ny = min(-y0 * s, max(1080 - (y0 + h) * s, ny)) if h * s >= 1080 else 540 - (y0 + h / 2) * s
        vz.append(["cam", _r(t), _r(d), e, _r(ox, 1), _r(oy, 1), _r(esc), _r(nx, 1), _r(ny, 1), _r(s)])
        esc, ox, oy = s, nx, ny
    if isinstance(imagens, str):
        imagens = [(imagens, None, None)]
    ims = ""
    for it in imagens:
        src, t0, t1 = it[:3]
        vb = list(it[3]) if len(it) > 3 else []
        if t0 is not None or t1 is not None:
            vb.append(janela(-1 if t0 is None else t0, 1e5 if t1 is None else t1))
        ims += f'<img class="ex-mold-i" src="{_e(src)}" alt="" style="width:{_r(w, 1)}px;height:{_r(h, 1)}px"{ax(*vb)} />'
    marcas = ""
    for c in caixas:
        gx, gy, gl, ga, gt, tipo = c[:6]
        gd = c[6] if len(c) > 6 and c[6] else .25
        fim = [janela(-1, c[7])] if len(c) > 7 and c[7] else []
        gx, gy, gl, ga = gx * k, gy * k, gl * k, ga * k
        if tipo == "grifo":
            marcas += f'<i class="ex-sel" style="{_pos(gx, gy, gl, ga)}"{ax(escala(gt, gd, 0, 1, "none", "x"), *fim)}></i>'
        elif tipo == "branca":
            vb = janela(gt, c[7]) if len(c) > 7 and c[7] else liga_em(gt)  # janela(-1) antes do liga deixaria a caixa acesa antes da hora
            marcas += f'<i class="ex-cx-b" style="{_pos(gx - 6, gy - 6, gl + 12, ga + 12)}"{ax(vb)}></i>'
        else:
            marcas += (f'<svg class="ex-cx-a" style="{_pos(gx - 10, gy - 10, gl + 20, ga + 20)}" viewBox="0 0 {gl + 20:.0f} {ga + 20:.0f}"{ax(*fim)}>'
                       f'<path d="M{gl * .08:.0f} 14 L{gl + 12:.0f} 10 L{gl + 8:.0f} {ga + 12:.0f} L12 {ga + 8:.0f} L8 4" pathLength="1" stroke-dasharray="1 1" '
                       f'style="stroke-dashoffset:1" fill="none" stroke="#F7D400" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"'
                       f'{ax(traca(gt, .45, 1, 0, "power2.out"))}/></svg>')
    esc_ = _esc_fundo(fundo, fundo_esc)
    return (f'<div class="ex-grav ex-mold {cls}" style="background-color:{fundo};background-image:radial-gradient(ellipse at 50% 45%, {fundo} 0%, {esc_} 100%)">'
            f'<div class="ex-grav-cam"{ax(*vz)}><div class="ex-grav-j" style="{_pos(x0, y0, w, h)}">{ims}{marcas}</div></div>{sobre}</div>')


def contador(x, y, de, ate, t, dur, tamanho=40, cor=None, rotulo=None, em=None, cls=""):
    """Relógio m:ss que conta de `de` a `ate` segundos (inteiros) entre t e t+dur, em degraus secos (timelapse,
    "abriu em 6 segundos"). Pílula escura em mono; `rotulo` = texto cinza depois do número. x, y = canto de cima."""
    de, ate = int(de), int(ate)
    n = max(1, ate - de)
    out = ""
    for i in range(n + 1):
        s = de + i
        t0 = t + dur * i / n
        t1 = t + dur * (i + 1) / n if i < n else 1e5
        out += f'<span class="ex-cont-v"{ax(janela(-1 if i == 0 else t0, t1))}>{s // 60}:{s % 60:02d}</span>'
    mede = f'<span class="ex-cont-m">{ate // 60}:{ate % 60:02d}</span>'
    c = f"color:{cor};" if cor else ""
    rt = f'<span class="ex-cont-r">{_e(rotulo)}</span>' if rotulo else ""
    return (f'<div class="ex-cont {cls}" style="{_pos(x, y)}font-size:{tamanho}px;{c}"{ax(surge(em)) if em is not None else ""}>'
            f'<span class="ex-cont-n">{mede}{out}</span>{rt}</div>')


def arvore(x, y, itens, largura=620, passo=64, em=None, cls=""):
    """Árvore de arquivos (pasta e arquivos com recuo). itens = [(nivel, nome, icone, verbos_da_linha)], icone
    "pasta" | "arquivo". Pra trocar o nome na hora (renomear), passe o nome como HTML de dois spans com janela."""
    out = ""
    for i, it in enumerate(itens):
        nv, nome, ic = it[:3]
        vb = list(it[3]) if len(it) > 3 else []
        cor = "var(--ex-pasta, #4A90D9)" if ic == "pasta" else None
        out += (f'<div class="ex-arv-l" style="{_pos(nv * 40, i * passo, largura - nv * 40, passo - 8)}"{ax(*vb)}>'
                f'{icone(ic, 30, cor)}<span>{nome}</span></div>')
    v = ax(surge(em)) if em is not None else ""
    return f'<div class="ex-arv {cls}" style="{_pos(x, y, largura, len(itens) * passo)}"{v}>{out}</div>'


# ----- risco e cursor (vídeo 1 do canal dark, S1, 2026-11-26)
def risco(x, y, largura, t, cor="#E5484D", espessura=6, dur=.18, cls=""):
    """Risco (corte) que cresce da esquerda por cima de um chip ou palavra: 'sem X', 'não precisa de X'."""
    return (f'<i class="ex-risco {cls}" style="{_pos(x, y - espessura / 2, largura, espessura)}background:{cor}"'
            f'{ax(escala(t, dur, 0, 1, "power2.out", "x"))}></i>')


def cursor(x, y, movs=(), cliques=(), tamanho=64, em=None, cls=""):
    """Seta do mouse (branca, contorno preto), ponta em (x, y). movs = [(t, dur, (x, y))] em px da cena (power2.inOut);
    cliques = [t] dá um aperto rápido. em = segundo em que aparece."""
    vs, px, py = [], 0, 0
    for t, d, (nx, ny) in movs:
        vs.append(move(t, d, (px, py), (nx - x, ny - y), "power2.inOut"))
        px, py = nx - x, ny - y
    ck = []
    for t in cliques:
        ck += [escala(t, .08, 1, .82, "power1.out"), escala(t + .08, .14, .82, 1, "power1.out")]
    ent = [surge(em, .15, 0)] if em is not None else []
    seta = (f'<svg viewBox="0 0 24 24" width="{tamanho}" height="{tamanho}"><path d="M5 2.5 L5 19.5 L9.4 15.4 L12.3 21.6 L15.2 20.3 '
            f'L12.4 14.2 L18.6 14.2 Z" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.4" stroke-linejoin="round"/></svg>')
    return (f'<div class="ex-mouse {cls}" style="{_pos(_r(x - tamanho * 5 / 24, 1), _r(y - tamanho * 2.5 / 24, 1), tamanho, tamanho)}"{ax(*vs)}>'
            f'<div class="ex-mouse-in"{ax(*(ent + ck))}>{seta}</div></div>')


# ======================================================================= acabamento
import re as _re

_TAG = _re.compile(r"<(svg|path|circle|rect|ellipse|g)\b([^>]*)>")


_NUM = _re.compile(r"[ML]\s*(-?[\d.]+)[ ,]+(-?[\d.]+)")


def _px(m):
    """<path pathLength="1"> de M/L: troca as frações por px (dasharray, offset inicial e verbos traca)."""
    tag = m.group(0)
    dd = _re.search(r'\sd="([^"]+)"', tag)
    pts = [(float(x), float(y)) for x, y in _NUM.findall(dd.group(1))] if dd else []
    if len(pts) < 2:
        return tag
    L = comprimento(pts)
    tag = tag.replace(' pathLength="1"', "").replace('stroke-dasharray="1 1"', f'stroke-dasharray="{L:.1f} {L:.1f}"')
    tag = _re.sub(r"stroke-dashoffset:(-?[\d.]+)", lambda mm: f"stroke-dashoffset:{float(mm.group(1)) * L:.1f}", tag)

    def vb(mm):
        lst = _json.loads(_html.unescape(mm.group(1)))
        for v in lst:
            if v[0] == "traca":
                v[4], v[5] = _r(v[4] * L, 1), _r(v[5] * L, 1)
        return ' data-ax="' + _html.escape(_json.dumps(lst, separators=(",", ":")), quote=True) + '"'
    return _re.sub(r'\sdata-ax="([^"]+)"', vb, tag)


def _conserta(h):
    """fill/stroke com var() e stroke-dasharray como ATRIBUTO: passa pro style (navegador e raea leem do style)."""
    def f(m):
        tag, at = m.group(1), m.group(2)
        extra = []
        at2 = _re.sub(r'\s(fill|stroke)="(var\([^"]+\))"', lambda mm: extra.append(f"{mm.group(1)}:{mm.group(2)}") or "", at)
        # a raea só aplica tracejado vindo do CSS (atributo stroke-dasharray é ignorado): vai pro style também
        at2 = _re.sub(r'\s(stroke-dasharray)="([^"]+)"', lambda mm: extra.append(f"{mm.group(1)}:{mm.group(2)}") or "", at2)
        if not extra:
            return m.group(0)
        fecha = at2.endswith("/")
        if fecha:
            at2 = at2[:-1]
        if ' style="' in at2:
            at2 = at2.replace(' style="', ' style="' + ";".join(extra) + ";", 1)
        else:
            at2 += f' style="{";".join(extra)}"'
        return f"<{tag}{at2}{'/' if fecha else ''}>"
    return _TAG.sub(f, _re.sub(r'<path\b[^>]*pathLength="1"[^>]*>', _px, h))


def _embrulha():
    import functools
    g = globals()
    for nome in ("icone", "agente", "cronometro", "texto_falso", "chip", "selo", "card", "linha", "barras", "grade_pessoas", "alvo",
                 "bandeira", "caminho", "rotulo", "logo_solto", "numero", "donut", "navegador", "terminal_claude",
                 "tela_final", "mundo", "moldura", "contador", "arvore", "risco", "cursor"):
        fn = g[nome]

        @functools.wraps(fn)
        def w(*a, _fn=fn, **k):
            return _conserta(_fn(*a, **k))
        g[nome] = w


_embrulha()


# ======================================================================= peças acrescentadas pelo Editor 2 (vídeo dark-core-01, 2026-11-26)
# Todas genéricas e só com verbos que já existem (surge, janela, move, cam, traca, liga): nada novo no explica.js nem no axEstado.
ICONES.update({
    "cadeado": '<rect x="5" y="10.5" width="14" height="10" rx="2"/><path d="M8 10.5V7.5a4 4 0 0 1 8 0v3"/>',
    "menu": '<path d="M4 6.5h16M4 12h16M4 17.5h16"/>',
    "seta_baixo": '<path d="M12 4v15M6 13l6 6 6-6"/>',
    "seta_dir": '<path d="M4 12h15M13 6l6 6-6 6"/>',
    "terminal": '<rect x="3" y="4.5" width="18" height="15" rx="2.5"/><path d="M7 9.5l3 2.5-3 2.5M12.5 15h4.5"/>',
    "engrenagem": '<circle cx="12" cy="12" r="3.2"/><path d="M12 2.8v3M12 18.2v3M2.8 12h3M18.2 12h3M5.5 5.5l2.1 2.1M16.4 16.4l2.1 2.1M5.5 18.5l2.1-2.1M16.4 7.6l2.1-2.1"/>',
    "lixeira": '<path d="M4.5 7h15M9.5 7V4.5h5V7M6.5 7l1 13h9l1-13"/>',
    "estrela": '<path d="M12 3.5l2.6 5.3 5.9.9-4.3 4.1 1 5.8-5.2-2.8-5.2 2.8 1-5.8-4.3-4.1 5.9-.9z"/>',
    "imagem": '<rect x="3" y="4.5" width="18" height="15" rx="2.5"/><circle cx="8.5" cy="9.5" r="1.8"/><path d="M4 18l5.5-5.5 4 4 2.5-2.5L21 19"/>',
    "video": '<rect x="3" y="5.5" width="13" height="13" rx="2.5"/><path d="M16 10l5-3v10l-5-3z"/>',
    "calendario": '<rect x="3.5" y="5" width="17" height="15" rx="2.5"/><path d="M3.5 10h17M8 3v4M16 3v4"/>',
    "email": '<rect x="3" y="5.5" width="18" height="13" rx="2.5"/><path d="M3.5 7l8.5 6.5L20.5 7"/>',
})


def interruptor(x, y, liga=None, ligado=False, largura=84, cls=""):
    """Interruptor (toggle) estilo sistema: trilho cinza, bolinha branca. liga = segundo em que ele liga (a bolinha anda
    e o trilho vira verde em 0,2 s). ligado=True já nasce ligado (verde)."""
    hgt = largura * 50 / 84
    curso = largura - hgt
    if ligado:
        verde, mv, esq = '<i class="ex-int-v"></i>', "", 4 + curso
    elif liga is not None:
        verde, mv, esq = f'<i class="ex-int-v"{ax(surge(liga, .2, 0))}></i>', ax(move(liga, .25, (0, 0), (curso, 0), "power2.inOut")), 4
    else:
        verde, mv, esq = "", "", 4
    bola = f'<i class="ex-int-b" style="left:{esq:.0f}px;width:{hgt - 8:.0f}px;height:{hgt - 8:.0f}px"{mv}></i>'
    return f'<div class="ex-int {cls}" style="{_pos(x, y, largura, hgt)}border-radius:{hgt / 2:.0f}px">{verde}{bola}</div>'


def pixel(linhas, px=10, cor="#C8CDD6", cores=None, cls="", attrs=""):
    """Sprite de pixel art a partir de strings ('#' = cor, '.' = vazio; outra letra = cores[letra]). Bichinho genérico,
    ícone retrô. Posicione o pai; o svg tem largura = colunas x px."""
    cores = cores or {}
    rects = ""
    for yy, ln in enumerate(linhas):
        for xx, ch in enumerate(ln):
            if ch == ".":
                continue
            c = cor if ch == "#" else cores.get(ch, cor)
            rects += f'<rect x="{xx}" y="{yy}" width="1" height="1" fill="{c}"/>'
    w, h = max(len(l) for l in linhas), len(linhas)
    return (f'<svg class="ex-pix {cls}" viewBox="0 0 {w} {h}" width="{w * px}" height="{h * px}" shape-rendering="crispEdges"{attrs}>'
            f'{rects}</svg>')


def desenho(tracos, cor="#5D6472", espessura=4, cls=""):
    """Traços de linha (só M/L) que se desenham: tracos = [(pontos, t, dur)], pontos [(x, y), ...] no quadro 1920x1080.
    Planta, esquema, fio ligando duas peças. Curva power1.inOut."""
    camadas = ""
    for pts, t, d in tracos:
        camadas += (f'<path d="{_d(pts)}" pathLength="1" stroke-dasharray="1 1" style="stroke-dashoffset:1" fill="none" stroke="{cor}" '
                    f'stroke-width="{espessura}" stroke-linecap="round" stroke-linejoin="round"{ax(traca(t, d, 1, 0, "power1.inOut"))}/>')
    return _conserta(f'<svg class="ex-trilha {cls}" width="1920" height="1080" viewBox="0 0 1920 1080" style="left:0;top:0">{camadas}</svg>')


def seta_cursor(x, y, tamanho=64, verbos=(), cls=""):
    """Cursor de seta grande (preto com borda branca, ~2x do normal, como nas gravações da referência). (x, y) = a ponta."""
    return (f'<div class="ex-cursor {cls}" style="{_pos(x - tamanho * 3 / 24, y - tamanho * 2 / 24)}"{ax(*verbos)}>'
            f'<svg viewBox="0 0 24 24" width="{tamanho}" height="{tamanho}">'
            f'<path d="M3 2 L3 19 L7.5 15 L10.5 22 L13.5 20.7 L10.6 14 L17 14 Z" fill="#111111" stroke="#FFFFFF" stroke-width="1.6" stroke-linejoin="round"/></svg></div>')


# ======================================================================= ícones acrescentados pelo Editor 4 (vídeo dark-core-01, S4, 2026-11-26)
ICONES.update({k: v for k, v in {
    "navegador": '<rect x="3" y="4.5" width="18" height="15" rx="2.5"/><path d="M3 9h18"/><path d="M6 6.8h.01M8.4 6.8h.01M10.8 6.8h.01"/>',
    "celular": '<rect x="7" y="2.5" width="10" height="19" rx="2.5"/><path d="M11 18.5h2"/>',
    "pinguim": '<path d="M12 3c-2.6 0-4 2.2-4 5 0 1.6-.6 2.6-1.5 4-1 1.6-1.8 3.4-1.8 5.2 0 1.6 1 2.8 2.6 2.8h9.4c1.6 0 2.6-1.2 2.6-2.8 0-1.8-.8-3.6-1.8-5.2-.9-1.4-1.5-2.4-1.5-4 0-2.8-1.4-5-4-5z"/><path d="M10.3 8.2h.01M13.7 8.2h.01M10.8 10.4l1.2.9 1.2-.9"/>',
    "cartao": '<rect x="2.5" y="5.5" width="19" height="13" rx="2.5"/><path d="M2.5 10h19M6 15h4"/>',
    "app": '<rect x="4" y="4" width="16" height="16" rx="4.5"/><path d="M9 12h6M12 9v6"/>',
    "loja": '<path d="M4 9.5L5.5 4h13L20 9.5M4 9.5h16M4 9.5c0 1.6 1.2 2.6 2.7 2.6s2.6-1 2.6-2.6c0 1.6 1.2 2.6 2.7 2.6s2.7-1 2.7-2.6c0 1.6 1.1 2.6 2.6 2.6S20 11.1 20 9.5M5.5 12v8h13v-8"/>',
    "pessoa": '<circle cx="12" cy="8" r="4"/><path d="M4.5 20.5c0-4.2 3.4-7 7.5-7s7.5 2.8 7.5 7"/>',
    "sino": '<path d="M6 16.5V11a6 6 0 0 1 12 0v5.5l1.5 2h-15z"/><path d="M10 20.5a2 2 0 0 0 4 0"/>',
    "polegar": '<path d="M7 10.5v9H4v-9zM7 10.5l4-7c1.6 0 2.5 1.1 2.2 2.7L12.6 9.5H18c1.3 0 2.2 1.2 1.9 2.4l-1.6 6c-.3 1-1.1 1.6-2.1 1.6H7"/>',
    "link": '<path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1"/><path d="M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/>',
    "plugue": '<path d="M9 3v5M15 3v5M6.5 8h11v3a5.5 5.5 0 0 1-11 0zM12 16.5V21"/>',
    "codigo": '<path d="M8.5 7L3.5 12l5 5M15.5 7l5 5-5 5M13.5 4.5l-3 15"/>',
    "teclado": '<rect x="2.5" y="6" width="19" height="12" rx="2.5"/><path d="M6 10h.01M9.3 10h.01M12.6 10h.01M15.9 10h.01M7.5 14.5h9"/>',
    "camadas": '<rect x="3" y="8" width="12" height="11" rx="2"/><path d="M8 8V5.5A1.5 1.5 0 0 1 9.5 4H19.5A1.5 1.5 0 0 1 21 5.5V14a1.5 1.5 0 0 1-1.5 1.5H15"/>',
    "barra_menu": '<rect x="3" y="4" width="18" height="16" rx="2.5"/><path d="M3 8.5h18M15.5 6.2h3"/>',
}.items() if k not in ICONES})


# ======================================================================= ícones acrescentados pelo Editor 5 (vídeo dark-core-01, S1B, 2026-11-26)
ICONES.update({k: v for k, v in {
    "painel": '<rect x="3" y="4" width="18" height="16" rx="2.5"/><path d="M7.5 16v-4M12 16V8.5M16.5 16v-6"/>',
    "apresentacao": '<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M12 16v4M8.5 20.5h7M7 8h6M7 11.5h9"/>',
    "caixa": '<path d="M3.5 8L12 4l8.5 4v8.5L12 20.5l-8.5-4z"/><path d="M3.5 8L12 12l8.5-4M12 12v8.5"/>',
    "wifi": '<path d="M2.5 9a14 14 0 0 1 19 0M5.5 12.3a9.5 9.5 0 0 1 13 0M8.6 15.5a5 5 0 0 1 6.8 0"/><path d="M12 19h.01"/>',
    "monitor": '<rect x="2.5" y="4" width="19" height="12.5" rx="2"/><path d="M12 16.5v3.5M8 20.5h8"/>',
    "cadeado_aberto": '<rect x="5" y="10.5" width="14" height="10" rx="2"/><path d="M8 10.5V7.5a4 4 0 0 1 7.7-1.5"/>',
    "documento": '<path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4M9 12h6M9 15.5h6"/>',
    "conversa": '<path d="M4 5.5h16v10.5H9.5L5 19.5V16H4z"/>',
}.items() if k not in ICONES})

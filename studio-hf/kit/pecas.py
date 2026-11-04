"""Peças prontas do motor HyperFrames (equivalentes das primitivas do Remotion).

Cada função devolve HTML. O movimento vem do kit.js, que lê os atributos data-k e os tempos
(sempre em SEGUNDOS do vídeo). Som de peça sai por data-som="nome@segundo@volume", recolhido
pelo Video na montagem (só toca se o som estiver ligado).
"""
import html as _html
import json as _json

_n = [0]


def _id(prefixo):
    _n[0] += 1
    return f"{prefixo}{_n[0]}"


def _t(v):
    return round(float(v), 3)


def logo(nome, tamanho=None, cor=None, cls=""):
    """Logo de app/IA de public/logos (pacote @lobehub/icons + oficiais extras). Nome = arquivo sem .svg.
    "<nome>-color" sai na cor original (preferir); "<nome>" é mono e pinta com `cor`."""
    st = f"width:{tamanho}px;height:{tamanho}px;" if tamanho else ""
    src = f"assets/logos/{nome}.svg"
    if cor is None or nome.endswith("-color") or "-brand-color" in nome:
        return f'<img class="k-logo {cls}" src="{src}" alt="" style="{st}" />'
    return f'<div class="k-logo mono {cls}" style="{st}--src:url({src});--cor:{cor}"></div>'


def clawd(cls="", arma=False, tamanho=None, tchau=None, pisca=(), anda=None, arma_em=None):
    """Mascote pixel do Claude Code (grade 12 x 8). REGRA: só no gancho, junto da logo do Claude.
    tchau/pisca/anda/arma_em em segundos; sem eles, anime no anima.js pelas classes (.armR, .eye, .l1...l4, .gun)."""
    u = 10
    r = lambda x, y, w, h, c="body": f'<rect class="{c}" x="{x*u}" y="{y*u}" width="{w*u}" height="{h*u}"/>'
    corpo = r(2, 0, 8, 6) + r(0, 2, 2, 2, "arm armL") + r(10, 2, 2, 2, "arm armR")
    olhos = r(3, 1, 1, 1, "eye") + r(8, 1, 1, 1, "eye")
    pernas = r(2, 6, 1, 2, "leg l1") + r(4, 6, 1, 2, "leg l2") + r(7, 6, 1, 2, "leg l3") + r(9, 6, 1, 2, "leg l4")
    gun = f'<g class="gun">{r(11, 1.5, 3, 1, "gunc")}{r(11.5, 2.5, 1, 1.2, "gunc")}{r(14, 1.7, .6, .6, "gunt")}</g>' if arma else ""
    vb = f"-2 -2 {14*u+14} {8*u+4}" if arma else f"-2 -2 {12*u+4} {8*u+4}"
    d = ""
    if tchau is not None or pisca or anda or arma_em is not None:
        d = ' data-k="clawd"'
        if tchau is not None: d += f' data-tchau="{_t(tchau)}"'
        if pisca: d += f" data-pisca='{_json.dumps([_t(x) for x in pisca])}'"
        if anda: d += f" data-anda='{_json.dumps([_t(x) for x in anda])}'"
        if arma_em is not None: d += f' data-arma="{_t(arma_em)}"'
    st = f' style="width:{tamanho}px"' if tamanho else ""
    return f'<svg class="clawd {cls}" viewBox="{vb}" shape-rendering="crispEdges"{st}{d}>{corpo}{olhos}{pernas}{gun}</svg>'


SETA = '<svg class="seta" viewBox="0 0 24 24"><path d="M4 2l16 10-7 1.6L9.2 21z"/></svg>'


def cursor(pontos=None, cliques=(), some=None, etiqueta=None, etiqueta_logo=None, esquerda=False, som=True):
    """Cursor. Com `pontos` [(t, x, y), ...] ele anda sozinho, aperta nos `cliques` [t, ...] e solta uma onda
    na cor de destaque (coordenadas do elemento pai). Sem `pontos`, anime pelo anima.js (classe .cursor).
    `etiqueta` = texto num cápsula de vidro ao lado (ex.: "Opus 5.5"); `esquerda` vira a etiqueta pra dentro."""
    tag = ""
    if etiqueta:
        lg = f'<img class="ctag-logo" src="assets/logos/{etiqueta_logo}.svg" alt="" />' if etiqueta_logo else ""
        tag = f'<div class="ctag vidro">{lg}<span>{_html.escape(etiqueta)}</span></div>'
    cls = "cursor esq" if esquerda else "cursor"
    if not pontos:
        return f'<div class="{cls}">{SETA}{tag}</div>'
    cid = _id("kcur")
    pts = [[_t(a), b, c] for a, b, c in pontos]

    def pos(t):  # posição do cursor no instante t (pra onda nascer no lugar do clique)
        for i in range(1, len(pts)):
            if t <= pts[i][0]:
                a, b = pts[i - 1], pts[i]
                k = 0 if b[0] == a[0] else max(0, min(1, (t - a[0]) / (b[0] - a[0])))
                return a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k
        return pts[-1][1], pts[-1][2]

    ondas = ""
    for i, c in enumerate(cliques):
        x, y = pos(c)
        s = f' data-som="ui-clique@{_t(c)}@0.2"' if som else ""
        ondas += f'<i class="k-onda" data-de="{cid}" data-i="{i}" style="left:{x + 8:.0f}px;top:{y + 5:.0f}px"{s}></i>'
    ex = f' data-some="{_t(some)}"' if some is not None else ""
    return (f'{ondas}<div id="{cid}" class="{cls}" data-k="cursor" data-pontos=\'{_json.dumps(pts)}\' '
            f"data-cliques='{_json.dumps([_t(c) for c in cliques])}'{ex}>{SETA}{tag}</div>")


def check(em, tamanho=104, som=True):
    """Check de sucesso: bola chega com quique curto e o traço se desenha."""
    s = f' data-som="ui-notificacao@{_t(em)}@0.2"' if som else ""
    return (f'<div class="k-check" data-k="check" data-em="{_t(em)}" style="width:{tamanho}px;height:{tamanho}px"{s}>'
            '<svg viewBox="0 0 54 54"><path d="M14 28 L23 37 L41 18"/></svg></div>')


def cena_texto(frase, destaque=-1, em=None, tamanho=120, destaque_em=None, passo=None):
    """Frase curta (3 a 5 palavras) palavra por palavra com desfoque; `destaque` = índice da palavra na cor da marca.
    `em` = segundo em que a frase começa (obrigatório pra animar sozinha); `destaque_em` = segundo em que a palavra
    de destaque é FALADA (ela entra junto da voz). Sem `em`, anime pelo anima.js (classes .frase .pw)."""
    ps = "".join(f'<span class="pw{" dest" if i == destaque else ""}">{_html.escape(p)}</span>' for i, p in enumerate(frase.split(" ")))
    d = ""
    if em is not None:
        d = f' data-k="frase" data-em="{_t(em)}"'
        if destaque_em is not None: d += f' data-dest-em="{_t(destaque_em)}"'
        if passo is not None: d += f' data-passo="{_t(passo)}"'
    return f'<div class="frase" style="font-size:{tamanho}px"{d}>{ps}</div>'


def celular(conteudo, escuro=False, fundo=None, ilha=None, sobre="", cls=""):
    """iPhone genérico 390x844 (tela 370x824, offset 10). `conteudo` é livre, em coordenadas da tela.
    ilha = dict(abre=t, fecha=t, conteudo=html): a Dynamic Island abre e fecha. `sobre` = cursor/ondas fora do recorte."""
    il = ilha or {}
    d = ' data-k="ilha"' + (f' data-abre="{_t(il["abre"])}"' if "abre" in il else "") + (f' data-fecha="{_t(il["fecha"])}"' if "fecha" in il else "") if il else ""
    st = f' style="background:{fundo}"' if fundo else ""
    barras = "".join(f'<i style="height:{h}px"></i>' for h in (6, 8, 10, 12))
    return (f'<div class="k-cel{" escuro" if escuro else ""} {cls}"><div class="k-tela"{st}>{conteudo}'
            f'<div class="k-hora">9:41</div><div class="k-status">{barras}<div class="k-bat"><b></b></div></div>'
            f'<div class="k-ilha-pos"><div class="k-ilha"{d}><div class="k-ilha-in">{il.get("conteudo", "")}</div></div></div></div>{sobre}</div>')


def palco(conteudo, em, ate=None, escala=1.3, topo=120, diametro=900, largura=1080, altura=900, cx=None, extra=""):
    """Palco padrão: círculo da marca atrás + aparelho subindo com mola e flutuando. `conteudo` = o celular().
    largura/altura = área de desenho (painel do reels 1080x900; tela cheia 1080x1920; 16:9 1920x1080).
    Zoom de câmera: use zoom= na cena (Video.cena) ou zoom() no anima.js."""
    cx = largura / 2 if cx is None else cx
    a = f' data-ate="{_t(ate)}"' if ate is not None else ""
    return (f'<div class="k-palco" data-k="palco" data-em="{_t(em)}" data-escala="{escala}"{a}>'
            f'<div class="k-circulo" style="left:{cx - diametro / 2:.0f}px;top:{altura * .56 - diametro / 2:.0f}px;width:{diametro}px;height:{diametro}px"></div>'
            f'<div class="k-aparelho" style="left:{cx - 195:.0f}px;top:{topo}px"><div>{conteudo}</div></div>{extra}</div>')


def barra(titulo, direita=""):
    """Barra de janela estilo macOS (camada de controle = vidro)."""
    return f'<div class="barra vidro"><i class="sem r"></i><i class="sem a"></i><i class="sem v"></i><span class="btit">{titulo}</span>{direita}</div>'


def janela(titulo, corpo, direita="", cls="", attrs=""):
    """Janela de app com barra. `cls` dimensiona (ex.: classe própria no estilo.css do projeto)."""
    return f'<div class="janela {cls}" {attrs}>{barra(titulo, direita)}{corpo}</div>'


def roll(cls, itens, passos=None):
    """Número que ROLA (nunca troca seco). itens = valores em ordem. passos = [(t, k, dur)]: no segundo t vai pro
    k-ésimo item; sem dur é degrau (entra e para), com dur é rolagem contínua. Sem passos, use rola()/degraus() no anima.js."""
    d = f" data-k=\"roll\" data-passos='{_json.dumps([[_t(p[0]), p[1]] + ([p[2]] if len(p) > 2 else []) for p in passos])}'" if passos else ""
    return f'<span class="roll {cls}"{d}><span class="roll-in">{"".join(f"<b>{i}</b>" for i in itens)}</span></span>'


def icone_app(nome_logo, tamanho=160, em=0, legenda=None, sel=None, sel_fim=None, cor=None):
    """Ícone de app no estilo Icon Composer (cantos 22,4%, vidro com especular). Entra com mola em `em`;
    `sel` = segundo em que ganha o anel de destaque (e `sel_fim` quando perde)."""
    d = f' data-em="{_t(em)}"' + (f' data-sel="{_t(sel)}"' if sel is not None else "") + (f' data-sel-fim="{_t(sel_fim)}"' if sel_fim is not None else "")
    lg = f'<div class="k-icone-l">{_html.escape(legenda)}</div>' if legenda else ""
    return (f'<div class="k-icone" data-k="icone" style="--t:{tamanho}px"{d}><div class="k-icone-q"><div class="k-icone-anel"></div>'
            f'<div class="k-icone-f">{logo(nome_logo, round(tamanho * .56), cor)}</div></div>{lg}</div>')


def marca(palavra, em, frase="", ponto=True, tamanho=210, cobre=2400):
    """Encerramento: círculo da marca cobre a tela, a palavra sobe letra a letra, o ponto estala."""
    ls = "".join(f"<span>{_html.escape(l)}</span>" for l in palavra)
    pt = '<i class="k-marca-pt"></i>' if ponto else ""
    f = f'<div class="k-marca-f">{_html.escape(frase)}</div>' if frase else ""
    return (f'<div class="k-marca" data-k="marca" data-em="{_t(em)}" style="--t:{tamanho}px;--cobre:{cobre}px">'
            f'<div class="k-marca-c"></div><div class="k-marca-p">{ls}{pt}</div>{f}</div>')


def notificacao(titulo, texto, foto=None, quando="agora", attrs=""):
    """Notificação de vidro (camada de controle). `foto` = caminho da imagem (ex.: midia/avatar.jpg)."""
    im = f'<img src="{foto}" alt="" />' if foto else ""
    return (f'<div class="k-notif vidro" {attrs}>{im}<div class="tx"><b>{_html.escape(titulo)}</b>'
            f'<span>{_html.escape(texto)}</span></div><small>{_html.escape(quando)}</small></div>')


def digitando(texto, cls="dig"):
    """Texto que será digitado letra a letra (anime com digita(sel, t0, t1) no anima.js)."""
    return f'<span class="{cls}">{"".join(f"<em>{_html.escape(c)}</em>" for c in texto)}</span>'

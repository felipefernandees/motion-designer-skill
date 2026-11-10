"""Peças do estilo BLUEPRINT. palco() = canvas da prancha (BLUEPRINT.desenho("#<pid>-c", itens, op) no anima.js);
legenda() = carimbo técnico do canto (título + linhas campo/valor); carimbo() = selo na cor da marca (uma vez)."""

_FILTRO = ('<svg width="0" height="0" style="position:absolute"><filter id="e-bp-roido"><feTurbulence type="fractalNoise" baseFrequency="1.2" numOctaves="2" seed="9"/>'
           '<feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -1.3 1.75"/><feComposite in="SourceGraphic" operator="in"/></filter></svg>')


def palco(pid, conteudo="", grao=True):
    return (f'<div class="e-palco e-blueprint" id="{pid}">{_FILTRO}<canvas id="{pid}-c"></canvas>{conteudo}'
            + ('<div class="e-grao"></div>' if grao else "") + "</div>")


def legenda(lid, titulo, campos=()):
    """campos: [(rótulo, valor), ...] em pares de célula."""
    cel = "".join(f"<div>{a}</div><div>{b}</div>" for a, b in campos)
    return f'<div class="e-bp-legenda" id="{lid}"><div class="t">{titulo}</div>{cel}</div>'


def titulo(tid, texto, sub="", x=96, y=86):
    s = f"<small>{sub}</small>" if sub else ""
    return f'<div class="e-bp-tit" id="{tid}" style="left:{x}px; top:{y}px"><span class="e-m"><span>{texto}{s}</span></span></div>'


def carimbo(cid, texto, x, y):
    return f'<div class="e-bp-carimbo" id="{cid}" style="left:{x}px; top:{y}px">{texto}</div>'

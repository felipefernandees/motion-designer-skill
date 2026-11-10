"""Peças do estilo NANQUIM. O papel (fibra) e a tela onde se pinta (NANQUIM.palco + traco/aguada no anima.js),
título serifado itálico no vazio (com o quadradinho vermelho), coluna vertical e o selo vermelho com borda roída."""

_FILTRO = ('<svg width="0" height="0" style="position:absolute"><filter id="e-nanquim-borda"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="4"/>'
           '<feDisplacementMap in="SourceGraphic" scale="5"/></filter></svg>')


def palco(pid, conteudo="", grao=True):
    return (f'<div class="e-palco e-nanquim" id="{pid}">{_FILTRO}<div class="e-fibra"></div><canvas id="{pid}-c"></canvas>{conteudo}'
            + ('<div class="e-grao"></div>' if grao else "") + "</div>")


def titulo(tid, texto, x, y):
    return f'<div class="e-nanquim-tit" id="{tid}" style="left:{x}px; top:{y}px"><span class="e-m"><span>{texto}</span></span></div>'


def vertical(vid, texto, x, y):
    return f'<div class="e-nanquim-vert" id="{vid}" style="left:{x}px; top:{y}px">{texto}</div>'


def selo(sid, texto, x, y):
    """Selo vermelho (a cor da marca no papel do vermelhão). Uma vez só por quadro."""
    return f'<div class="e-nanquim-selo" id="{sid}" style="left:{x}px; top:{y}px">{texto}</div>'

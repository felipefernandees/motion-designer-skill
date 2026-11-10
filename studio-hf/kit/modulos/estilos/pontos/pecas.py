"""Peças do estilo PONTOS. fundo() = relevo/ondas/campo em matriz de pontos (PONTOS.fundo no anima.js);
titulo() = frase nítida por cima (palavra entre ** na cor clara da marca); letreiro() = número/palavra em pontos."""


def palco(pid, conteudo="", grao=True):
    return (f'<div class="e-palco e-pontos" id="{pid}"><div class="e-pontos-bg" id="{pid}-bg"><canvas id="{pid}-bgc"></canvas>'
            f'<div class="e-pontos-mask"></div></div><div class="e-pontos-veu"></div>{conteudo}'
            + ('<div class="e-grao"></div>' if grao else "") + "</div>")


def titulo(tid, texto, top=150):
    partes = texto.split("**")
    h = "".join(f"<em>{p}</em>" if i % 2 else p for i, p in enumerate(partes))
    return f'<div class="e-pontos-tit" id="{tid}" style="top:{top}px">{h}</div>'


def letreiro(lid, texto, x="50%", y="56%"):
    return f'<div id="{lid}" class="e-pontos-let" data-texto="{texto}" style="left:{x}; top:{y}; translate:-50% -50%"></div>'

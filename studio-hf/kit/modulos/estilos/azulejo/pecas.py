"""Peças do estilo AZULEJO. palco() = parede (AZULEJO.parede("#<pid>-c", {...}) no anima.js);
cartela() = texto dentro das peças lisas (alinhe x, y, w, h com as colunas/linhas passadas em op.cartela)."""


def palco(pid, conteudo="", grao=True):
    return (f'<div class="e-palco e-azulejo" id="{pid}"><canvas id="{pid}-c"></canvas>{conteudo}'
            + ('<div class="e-grao"></div>' if grao else "") + "</div>")


def cartela(cid, titulo, x, y, w, h, sub=""):
    """titulo aceita *itálico* com <em>. Texto em cobalto, serifado, dentro do vazio da cartela."""
    partes = titulo.split("*")
    t = "".join(f"<em>{p}</em>" if i % 2 else p for i, p in enumerate(partes))
    s = f'<div class="e-azu-sub"><span class="e-m"><span>{sub}</span></span></div>' if sub else ""
    return (f'<div class="e-azu-cartela" id="{cid}" style="left:{x}px; top:{y}px; width:{w}px; height:{h}px">'
            f'<div class="e-azu-tit"><span class="e-m"><span>{t}</span></span></div>{s}</div>')

"""Peças do estilo VIDRO ESCURO. palco() = fundo frio com grade e vinheta; orbe() = luz da marca atrás do produto;
painel() = vidro; titulo() = cromado (palavra entre ** vira a cor da marca: use só na palavra que É o produto)."""


def palco(pid, conteudo="", grao=True):
    return (f'<div class="e-palco e-vidro" id="{pid}"><div class="e-vidro-fundo" id="{pid}-fundo"></div>{conteudo}'
            '<div class="e-vinheta"></div>' + ('<div class="e-grao"></div>' if grao else "") + "</div>")


def orbe(oid, x="50%", y="50%"):
    return f'<div class="e-vidro-orbe" id="{oid}" style="left:{x}; top:{y}"></div>'


def painel(pid, conteudo, x, y, w, h):
    return f'<div class="e-vidro-painel" id="{pid}" style="left:{x}px; top:{y}px; width:{w}px; height:{h}px">{conteudo}</div>'


def titulo(tid, texto, top=160):
    partes = texto.split("**")
    h = "".join(f"<em>{p}</em>" if i % 2 else p for i, p in enumerate(partes))
    return f'<div class="e-vidro-tit" id="{tid}" style="top:{top}px">{h}</div>'

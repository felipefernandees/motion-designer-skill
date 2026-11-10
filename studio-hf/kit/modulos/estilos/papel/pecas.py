"""Peças do estilo PAPEL RECORTADO. O mundo é desenhado no anima.js com PAPEL.palco (folhas em canvas);
aqui ficam a tela, a faixa de título e as placas num palito (DOM de papel, abrem com PAPEL.abre)."""


def _it(texto):
    partes = texto.split("**")
    return "".join(f"<i>{p}</i>" if i % 2 else p for i, p in enumerate(partes))


def palco(pid, camadas=""):
    """camadas = HTML que anda com a câmera (placas, faixa). Cada grupo pode ganhar PAPEL.segue(sel, chaves, z)."""
    return f'<div class="e-palco e-papel" id="{pid}"><canvas id="{pid}-c"></canvas>{camadas}</div>'


def camada(cid, conteudo):
    return f'<div class="e-papel-cam" id="{cid}">{conteudo}</div>'


def placa(pid, texto, x, y, rotulo="", pau=120):
    """Placa de papel num palito, com o pé do palito em (x, y). **palavra** em itálico na cor da marca."""
    r = f"<small>{rotulo}</small>" if rotulo else ""
    return (f'<div class="e-papel-placa" id="{pid}" style="left:{x}px; top:{y}px; translate:-50% -100%; --pau:{pau}px">'
            f'<div class="pl">{r}{_it(texto)}</div><div class="pau"></div></div>')


def faixa(fid, texto, top=72):
    return f'<div class="e-papel-faixa" id="{fid}" style="top:{top}px">{_it(texto)}</div>'

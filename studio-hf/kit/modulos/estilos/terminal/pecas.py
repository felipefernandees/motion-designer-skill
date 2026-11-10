"""Peças do estilo TERMINAL CRT. A tela (tubo, scanline, reflexo, varredura) + linhas de texto que o TERM anima:
digitar (só dentro do terminal, onde digitar é a interface), aparecer de uma vez, barra ASCII, banner gigante."""
import html


def tela(pid, linhas, fosforo="marca", grao=True):
    """fosforo = "marca" (deriva da cor de destaque), "ambar" ou "verde"."""
    return (f'<div class="e-palco e-term" id="{pid}" data-fosforo="{fosforo}"><div class="e-term-tela" id="{pid}-tela">'
            f'<div class="e-term-varre"></div><div class="e-term-conteudo" id="{pid}-c">{linhas}</div>'
            f'<div class="e-term-scan"></div><div class="e-term-reflexo"></div></div>' + ('<div class="e-grao"></div>' if grao else "") + "</div>")


def comando(lid, texto, de, cps=42, prompt="$ "):
    """Linha de comando digitada em ritmo de máquina (cps = caracteres por segundo), com cursor de bloco."""
    return (f'<div id="{lid}" data-term-digita="{de}" data-cps="{cps}" data-texto="{html.escape(texto)}">'
            f'<span class="dim">{prompt}</span><span class="tx"></span><i class="e-term-cur"></i></div>')


def linha(lid, conteudo, em, cls=""):
    """Saída que aparece de uma vez no instante em (terminal não faz fade). conteudo aceita HTML (span.dim/.bri/.inv)."""
    return f'<div id="{lid}" class="{cls}" data-term-em="{em}">{conteudo}</div>'


def barra(bid, rotulo, de, ate, largura=9, fim=" ok", em=None):
    """Barra ASCII que enche de `de` a `ate`: rótulo [██████░░░░]  64%, e no fim o texto `fim`."""
    return (f'<div id="{bid}" data-term-barra="{de},{ate}" data-larg="{largura}" data-fim="{html.escape(fim)}" data-term-em="{em if em is not None else de}">'
            f'{rotulo}<span class="b"></span></div>')


def gigante(gid, texto, em, sub=""):
    """Banner gigante (o herói da tela), aparece seco com o clarão do fósforo."""
    s = f'<div class="bri" style="font-size:110px; margin-top:40px">{sub}</div>' if sub else ""
    return f'<div id="{gid}" class="e-term-heroi" data-term-em="{em}"><div class="e-term-gigante">{texto}</div>{s}</div>'

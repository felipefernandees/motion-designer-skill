"""Peças do estilo SUÍÇO. Tudo posicionado na grade de 12 colunas (margem 96, calha 24, em 1920 de largura):
col(c) devolve o x da coluna c (1..12) e larg(n) a largura de n colunas. Texto em linhas: cada linha é uma máscara."""

MARGEM, CALHA, LARGURA = 96, 24, 1920
COL = (LARGURA - 2 * MARGEM - 11 * CALHA) / 12


def col(c):
    return round(MARGEM + (c - 1) * (COL + CALHA))


def larg(n):
    return round(n * COL + (n - 1) * CALHA)


def palco(pid, conteudo="", guias=False):
    g = '<div class="e-sui-guia">' + "<i></i>" * 12 + "</div>"
    return f'<div class="e-palco e-suico" id="{pid}" style="--e-guias:{1 if guias else 0}">{g}{conteudo}</div>'


def texto(tid, linhas, c, span, top, tam=""):
    """linhas: lista de strings (cada uma sobe sozinha). tam: "" (64 px), "g" (150 px, 800) ou "p" (26 px).
    Palavra entre ** vira a cor da marca (o único sinal)."""
    def m(s):
        p = s.split("**")
        return "".join(f"<b>{x}</b>" if i % 2 else x for i, x in enumerate(p))
    ls = "".join(f'<span class="e-m"><span class="l">{m(s)}</span></span>' for s in linhas)
    return f'<div class="e-sui-txt {tam}" id="{tid}" style="left:{col(c)}px; top:{top}px; width:{larg(span)}px">{ls}</div>'


def numero(nid, valor, c, top):
    return f'<div class="e-sui-num" id="{nid}" style="left:{col(c) - 20}px; top:{top}px"><span class="e-m"><span class="l">{valor}</span></span></div>'


def faca(fid, top, c=1, span=12):
    return f'<div class="e-sui-faca" id="{fid}" style="left:{col(c)}px; top:{top}px; width:{larg(span)}px"></div>'


def bloco(bid, c, span, top, alto):
    return f'<div class="e-sui-bloco" id="{bid}" style="left:{col(c)}px; top:{top}px; width:{larg(span)}px; height:{alto}px"></div>'

"""COMPONENTES DE INTERFACE (HTML). Cada peça nasce centrada em (x, y) do quadro e é animada no anima.js por UI.<peça>:

    toggle   UI.toggle("#t1", 1.2)                                  liga (a ponta da frente estica antes)
    pilula   UI.pilula("#p1", [[1.0, "construindo"], [2.6, "no-ar"]]) troca de estado (texto com desfoque, ponto que pulsa)
    botao    UI.botao("#b1", 1.0, 2.2)                              clique → spinner → check → texto final
    progresso UI.progresso("#g1", 1.0, 3.2)                         enche com pausas realistas, 100 % vira "concluído"
    toast    UI.toast("#n1", 3.0, {sai: 5.2})                       entra com mola, ícone estala, sai pra cima
    player   UI.player("#m1", {play: 1, pausa: 4, scrub: [2.4, .62]}) play/pause que se transforma, barra arrastada
    cursor   UI.cursor("#c1", [{t: 0, x, y}, {t: 1, x, y, clique: true}])

Estados da pílula: fila, construindo, no-ar, erro (textos trocáveis em `estados`). tema="escuro" troca a pele.
"""

_ICONES = {
    "check": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><path class="ui-traco" d="M5 12.5l4.5 4.5L19 7.5"/></svg>',
    "sino": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 8a6 6 0 1112 0c0 7 3 9 3 9H3s3-2 3-9"/><path d="M10.3 21a1.94 1.94 0 003.4 0"/></svg>',
    "dinheiro": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="6" width="20" height="12" rx="3"/><circle cx="12" cy="12" r="2.6"/><path d="M6 12h.01M18 12h.01"/></svg>',
    "raio": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M13 2L4 14h7l-1 8 9-12h-7z"/></svg>',
}
ESTADOS = {"fila": "Na fila", "construindo": "Construindo", "no-ar": "No ar", "erro": "Erro"}


def _pos(x, y, extra=""):
    return f'style="left:{x}px; top:{y}px;{extra}"'


def _tema(tema):
    return " ui-escuro" if tema == "escuro" else ""


def toggle(tid, x, y, rotulo="", tema="claro"):
    """(x, y) = centro da linha toda (trilho + rótulo)."""
    r = f'<span class="ui-rot">{rotulo}</span>' if rotulo else ""
    return f'<div class="ui ui-tg-linha{_tema(tema)}" id="{tid}" {_pos(x, y)}><div class="ui-toggle"><i class="ui-tg-knob"></i></div>{r}</div>'


def pilula(pid, x, y, estados=None, inicial="fila", meta="", tema="claro"):
    """estados: dict estado -> texto (padrão ESTADOS). meta: texto mono à direita (ex.: "main · 42s")."""
    est = estados or ESTADOS
    txt = "".join(f'<span data-e="{k}">{v}</span>' for k, v in est.items())
    m = f'<span class="ui-pil-meta">{meta}</span>' if meta else ""
    return (f'<div class="ui ui-pil{_tema(tema)}" id="{pid}" data-inicial="{inicial}" {_pos(x, y)}>'
            f'<span class="ui-pil-dot"><i></i></span><span class="ui-pil-txt">{txt}</span>{m}</div>')


def botao(bid, x, y, texto, final="Pronto", largura=380, tema="claro"):
    spin = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round">'
            '<circle cx="12" cy="12" r="9" opacity=".28"/><path d="M21 12a9 9 0 00-9-9"/></svg>')
    return (f'<div class="ui ui-btn{_tema(tema)}" id="{bid}" data-larg="{largura}" {_pos(x, y, f" width:{largura}px")}>'
            f'<span class="ui-btn-txt">{texto}</span><span class="ui-btn-spin">{spin}</span><span class="ui-btn-ok">{_ICONES["check"]}</span>'
            f'<span class="ui-btn-fim">{_ICONES["check"]}{final}</span></div>')


def progresso(gid, x, y, rotulo="Enviando", final="Concluído", tema="claro"):
    return (f'<div class="ui ui-prog{_tema(tema)}" id="{gid}" {_pos(x, y)}><div class="ui-prog-topo">'
            f'<span class="ui-prog-rot"><span class="a">{rotulo}</span><span class="b">{final}</span></span><span class="pct">0%</span></div>'
            '<div class="ui-prog-trilho"><div class="ui-prog-barra"><i></i></div></div></div>')


def toast(nid, x, y, titulo, texto="", icone="check", hora="agora", tema="claro"):
    return (f'<div class="ui ui-toast{_tema(tema)}" id="{nid}" {_pos(x, y)}><span class="ui-toast-ico">{_ICONES.get(icone, icone)}</span>'
            f'<div><b>{titulo}</b><span>{texto}</span></div><span class="ui-toast-hora">{hora}</span></div>')


def player(mid, x, y, titulo, artista, total="3:24", tema="claro"):
    barras = "".join(f'<i style="left:{26 + k * 22}px; height:{40 + (k * 37) % 60}px"></i>' for k in range(7))
    return (f'<div class="ui ui-player{_tema(tema)}" id="{mid}" data-total="{total}" {_pos(x, y)}><div class="ui-pl-capa">{barras}</div><div>'
            f'<div class="ui-pl-tit">{titulo}</div><div class="ui-pl-art">{artista}</div><div class="ui-pl-linha">'
            '<div class="ui-pl-play"><svg viewBox="0 0 24 24"><path class="a" fill="var(--ui-sup)"/><path class="b" fill="var(--ui-sup)"/></svg></div>'
            '<div class="ui-pl-barra"><div class="ui-pl-trilho"><div class="ui-pl-cheio"></div><div class="ui-pl-pino"></div></div>'
            f'<div class="ui-pl-tempos"><span class="ag">0:00</span><span>{total}</span></div></div></div></div></div>')


def cursor(cid, x=960, y=540):
    seta = ('<svg viewBox="0 0 28 28"><path d="M4 2.5v20.2l5.6-5.3 3.6 8.1 3.7-1.6-3.6-8h7.7z" fill="#111" stroke="#fff" stroke-width="1.8" stroke-linejoin="round"/></svg>')
    return f'<div class="ui-cursor" id="{cid}" style="left:{x}px; top:{y}px"><i class="ui-cur-anel"></i>{seta}</div>'

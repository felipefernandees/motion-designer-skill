"""Peças do estilo SYNTHWAVE. palco() = canvas da paisagem (SYNTH.cena("#<pid>-c", op) no anima.js) + scanline;
titulo() = cromado (data-texto alimenta a varredura de luz); neon() = letreiro serifado; mono() = linha espaçada."""


def palco(pid, conteudo="", grao=True):
    return (f'<div class="e-palco e-synth" id="{pid}"><canvas id="{pid}-c"></canvas>{conteudo}<div class="e-synth-scan"></div>'
            + ('<div class="e-grao"></div>' if grao else "") + "</div>")


def titulo(tid, texto, top=120):
    return f'<div class="e-synth-tit" id="{tid}" data-texto="{texto}" style="top:{top}px">{texto}</div>'


def neon(nid, texto, top=330, rot=-6):
    return f'<div class="e-synth-neon" id="{nid}" style="top:{top}px; rotate:{rot}deg">{texto}</div>'


def mono(mid, texto, top=60):
    return f'<div class="e-synth-mono" id="{mid}" style="top:{top}px">{texto}</div>'

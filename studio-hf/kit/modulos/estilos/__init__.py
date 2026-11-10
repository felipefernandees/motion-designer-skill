"""Módulo ESTILOS: estilo visual TRAVADO com receita (em vez de inventar um visual genérico a cada motion)
e componentes de interface consagrados (toggle, pílula de status, botão com estado, progresso, notificação, player).

Uso no montar.py de um vídeo:

    import sys, pathlib
    sys.path.insert(0, str(next(p for p in pathlib.Path(__file__).resolve().parents if (p / "kit" / "video.py").exists())))
    from kit import Video
    from kit.modulos.estilos import usar, ui

    v = Video(__file__, formato="horizontal", duracao=6, branding="apple")
    E = usar(v, "isometrico")                 # injeta base + estilo (CSS, JS, fontes) e devolve as peças do estilo
    v.cena("c1", 0, 6, E.palco("iso1") + ui.pilula("p1", [(1.0, "construindo"), (2.4, "no ar")]))

Estilos (receita de cada um em skill/motion-designer/referencias/modulos/estilos.md):
    isometrico, papel, nanquim, terminal, azulejo, vidro, pontos, suico, blueprint, synthwave
Cada pasta tem estilo.css (fundo, textura, materiais, escopo .e-<nome>), estilo.js (motor do estilo, global)
e pecas.py (HTML das peças). A paleta deriva do branding (--dest, --bg, --fg); nada fixo de criador.
"""
import importlib
import shutil
from pathlib import Path

AQUI = Path(__file__).resolve().parent
NODE = AQUI.parents[2] / "node_modules" / "@fontsource"
ESTILOS = ("isometrico", "papel", "nanquim", "terminal", "azulejo", "vidro", "pontos", "suico", "blueprint", "synthwave")

# fontes que os estilos usam além das do branding: família -> (pasta do @fontsource, [(peso, estilo)])
FONTES = {
    "Instrument Serif": ("instrument-serif", [(400, "normal"), (400, "italic")]),
    "VT323": ("vt323", [(400, "normal")]),
    "Inter Tight": ("inter-tight", [(400, "normal"), (500, "normal"), (800, "normal"), (900, "normal"), (800, "italic")]),
    "Geist": ("geist", [(300, "normal"), (400, "normal"), (500, "normal"), (600, "normal"), (700, "normal"), (800, "normal")]),
    "Geist Mono": ("geist-mono", [(400, "normal"), (500, "normal"), (700, "normal")]),
}
# fontes de cada estilo (o fallback já está no CSS: sem a fonte instalada, cai em Geist / Inter Tight / Geist Mono)
FONTES_DO_ESTILO = {
    "isometrico": ["Geist"], "papel": ["Instrument Serif", "Geist"], "nanquim": ["Instrument Serif", "Geist"],
    "terminal": ["VT323", "Geist Mono"], "azulejo": ["Instrument Serif", "Geist"], "vidro": ["Inter Tight", "Geist", "Geist Mono"],
    "pontos": ["Geist", "Geist Mono"], "suico": ["Inter Tight"], "blueprint": ["Geist Mono", "Geist"],
    "synthwave": ["Inter Tight", "Instrument Serif"], "ui": ["Geist", "Geist Mono"],
}


def _ler(rel):
    p = AQUI / rel
    return p.read_text(encoding="utf-8") if p.exists() else ""


def _fontes(v, familias):
    """Copia pra assets/fontes do vídeo só as fontes pedidas e devolve as @font-face."""
    faces, destino = [], v.pasta / "assets" / "fontes"
    for fam in familias:
        pasta, variantes = FONTES[fam]
        base = NODE / pasta / "files"
        if not base.exists():
            continue  # o CSS do estilo tem fallback
        for peso, est in variantes:
            arq = base / f"{pasta}-latin-{peso}-{est}.woff2"
            if not arq.exists():
                continue
            destino.mkdir(parents=True, exist_ok=True)
            if not (destino / arq.name).exists():
                shutil.copy2(arq, destino / arq.name)
            faces.append(f'@font-face {{ font-family:"{fam}"; font-weight:{peso}; font-style:{est}; src:url(assets/fontes/{arq.name}) format("woff2"); }}')
    return "\n".join(faces)


def _base(v):
    if getattr(v, "_estilos_base", False):
        return
    v._estilos_base, v._estilos_fontes = True, set()
    v.extra(css=_ler("base.css"), js=_ler("base.js"))


def usar(v, *nomes):
    """Liga um ou mais estilos no vídeo. Devolve as peças do PRIMEIRO estilo (module pecas.py); os outros ficam
    acessíveis por estilo(nome). Use um estilo por peça (a regra do módulo): dois só em transição de um pro outro."""
    _base(v)
    pecas = None
    for nome in nomes:
        if nome not in ESTILOS and nome != "ui":
            raise SystemExit(f"estilo desconhecido: {nome} (use um de {', '.join(ESTILOS)})")
        novas = [f for f in FONTES_DO_ESTILO.get(nome, []) if f not in v._estilos_fontes]
        v._estilos_fontes.update(novas)
        v.extra(css=_fontes(v, novas) + "\n" + _ler(f"{nome}/estilo.css"), js=_ler(f"{nome}/estilo.js"))
        m = estilo(nome)
        pecas = pecas or m
    return pecas


def estilo(nome):
    """Peças (HTML) de um estilo, sem injetar nada (pra quem já chamou usar)."""
    return importlib.import_module(f"{__name__}.{nome}.pecas")


class _UI:
    """Atalho: `ui.toggle(...)` liga o CSS/JS dos componentes na primeira vez que o vídeo é montado com usar(v, "ui")."""
    def __getattr__(self, k):
        return getattr(estilo("ui"), k)


ui = _UI()

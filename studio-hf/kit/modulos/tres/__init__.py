"""Módulo TRES: cena Three.js dentro da composição HyperFrames, determinística (guiada pela timeline pausada).

Uso no montar.py de um vídeo (depois de criar o Video e as cenas, ANTES de v.montar()):

    from kit.modulos import tres
    v.cena("c1", 0, 8, tres.tela("palco") + "<div id='rotulos'></div>", sem_saida=True)
    tres.liga(v, "cena3d.js")      # copia three + addons + este módulo pra assets/ e carrega o script da cena

O `cena3d.js` (na pasta do vídeo) é um ES module:

    import { palco, THREE } from "tres";
    import { barras } from "tres/barras.js";
    const p = palco("#palco", { fundo: "#0b0b0d" });
    barras(p, { valores: [...] });
    p.pronto();

Tudo que se mexe é função do tempo `t` (segundos do vídeo): nada de relógio, nada de Math.random sem semente.
Licenças: three.js (MIT) e postprocessing (zlib) vêm do node_modules do studio-hf; ver NOTICE.
"""
import json
from pathlib import Path

AQUI = Path(__file__).resolve().parent
KIT = AQUI.parents[1]
STUDIO = KIT.parent
NM = STUDIO / "node_modules"
# arquivos de terceiros usados (só os que os presets importam; o importmap resolve "three" e "three/addons/")
VENDOR = {
    "three.module.js": NM / "three" / "build" / "three.module.js",
    "postprocessing.js": NM / "postprocessing" / "build" / "index.js",
    "jsm/environments/RoomEnvironment.js": NM / "three" / "examples" / "jsm" / "environments" / "RoomEnvironment.js",
    "jsm/loaders/SVGLoader.js": NM / "three" / "examples" / "jsm" / "loaders" / "SVGLoader.js",
    "jsm/geometries/RoundedBoxGeometry.js": NM / "three" / "examples" / "jsm" / "geometries" / "RoundedBoxGeometry.js",
    "jsm/utils/BufferGeometryUtils.js": NM / "three" / "examples" / "jsm" / "utils" / "BufferGeometryUtils.js",
}


def _liga(orig, dest):
    from kit.video import _liga as liga_kit
    liga_kit(orig, dest)


def tela(cid="palco", cls=""):
    """Canvas do Three.js, do tamanho do palco da cena (100% x 100%). Vai DENTRO do conteúdo de uma v.cena."""
    return f'<canvas id="{cid}" class="{("t3-tela " + cls).strip()}"></canvas>'


def _copia_modulos(assets):
    """Copia os JS deste módulo e (se existir) do módulo luz pra assets/modulos/."""
    for nome in ("tres", "luz"):
        pasta = KIT / "modulos" / nome
        for js in pasta.glob("*.js"):
            _liga(js, assets / "modulos" / nome / js.name)


def liga(v, *scripts, inline=None, chave="tres"):
    """Liga o Three.js na composição (pode chamar uma vez por cena 3D, com `chave` diferente em cada uma): copia os motores pra assets/, escreve o importmap e carrega os scripts
    da cena (ES modules na pasta do vídeo). `inline` = código JS de módulo direto, sem arquivo.
    Imports disponíveis no script: "three", "three/addons/...", "postprocessing", "tres", "tres/<preset>.js",
    "luz3d" (pós-processamento das cenas 3D, módulo luz)."""
    assets = v.pasta / "assets"
    falta = [str(o) for o in VENDOR.values() if not o.exists()]
    if falta:
        raise SystemExit("módulo tres: falta no node_modules do studio-hf (cd studio-hf && npm install): " + ", ".join(falta))
    for dest, orig in VENDOR.items():
        _liga(orig, assets / "m3d" / dest)
    _copia_modulos(assets)
    mapa = {"imports": {
        "three": "./assets/m3d/three.module.js",
        "three/addons/": "./assets/m3d/jsm/",
        "postprocessing": "./assets/m3d/postprocessing.js",
        "tres": "./assets/modulos/tres/tres.js",
        "tres/": "./assets/modulos/tres/",
        "luz3d": "./assets/modulos/luz/luz3d.js",
    }}
    tags = []
    for s in scripts:
        if not (v.pasta / s).exists():
            raise SystemExit(f"módulo tres: script da cena não encontrado: {v.pasta / s}")
        tags.append(f'<script type="module" src="{s}"></script>')
    if inline:
        tags.append(f'<script type="module">\n{inline}\n</script>')
    # buildReady: o runtime do HyperFrames espera a cena ficar desenhável antes de capturar o 1º quadro
    # várias cenas 3D no mesmo vídeo: chame liga() uma vez por cena com `chave` diferente (e palco(..., {chave})).
    # O importmap só pode existir UMA vez no documento (tem que vir antes de qualquer módulo): vai só na 1ª chamada.
    primeira = not getattr(v, "_tres_ligado", False)
    v._tres_ligado = True
    imp = f'<script type="importmap">{json.dumps(mapa)}</script>\n' if primeira else ""
    v.solto(f'''{imp}<script>window.__hf = window.__hf || {{}}; window.__hf.buildReady = window.__hf.buildReady || {{}};
window.__t3pronto = window.__t3pronto || {{}};
window.__hf.buildReady["{chave}"] = new Promise(r => {{ window.__t3pronto["{chave}"] = r; setTimeout(r, 20000); }});</script>
{chr(10).join(tags)}''')
    if primeira:
        v.extra(css=(AQUI / "tres.css").read_text(encoding="utf-8"))

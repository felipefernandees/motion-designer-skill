"""Módulo PIXEL: pixel art de verdade (grade nítida, paleta da marca, efeitos com semente) numa cena HyperFrames.

Uso no montar.py (depois de criar o Video e as cenas, ANTES de v.montar()):

    from kit.modulos import pixel
    v.cena("p1", 0, 6, pixel.tela("tela"), sem_saida=True)   # canvas 320x180 (16:9) ou 180x320 (vertical)
    pixel.liga(v, "cena_pixel.js")                              # empacota a cena + motor + efeitos usados

O `cena_pixel.js` (na pasta do vídeo) é um ES module:

    import { palco } from "pixel";
    import * as chuva from "pixelfx/fx/weather/rain.js";       # qualquer um dos 244 efeitos (catálogo no doc)
    const P = palco("#tela");
    P.ceu("noite").camada("montanhas", { fator: .2 }).efeito(chuva, { x: 160, y: 170 });

Tudo é função do tempo da timeline (segundos do vídeo inteiro). O esbuild do studio-hf (vem com o hyperframes)
empacota só o que a cena importa e o resultado entra inline no index.html (v.extra), depois do kit.js.
Licença: pixelfx (MIT, Patch e Hugo Duprez), ver NOTICE e vendor/pixelfx/.
"""
import shutil
import subprocess
from pathlib import Path

AQUI = Path(__file__).resolve().parent
KIT = AQUI.parents[1]
STUDIO = KIT.parent
VENDOR = AQUI / "vendor" / "pixelfx" / "src"

RES = {"horizontal": (320, 180), "vertical": (180, 320), "quadrado": (240, 240)}


def _esbuild():
    for p in (STUDIO / "node_modules" / ".bin" / "esbuild", STUDIO / "node_modules" / "esbuild" / "bin" / "esbuild"):
        if p.exists():
            return str(p)
    achado = shutil.which("esbuild")
    if achado:
        return achado
    raise SystemExit("pixel: esbuild não encontrado em studio-hf/node_modules (ele vem com o hyperframes: cd studio-hf && npm install)")


def empacota(entrada, aliases):
    """Empacota um ES module (e tudo que ele importa) num script IIFE. aliases = {"nome": caminho}."""
    cmd = [_esbuild(), str(entrada), "--bundle", "--format=iife", "--minify", "--target=es2020", "--log-level=warning",
           "--legal-comments=none"]
    for nome, alvo in aliases.items():
        cmd.append(f"--alias:{nome}={alvo}")
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=str(Path(entrada).parent))
    if r.returncode != 0:
        raise SystemExit(f"pixel: o esbuild falhou ao empacotar {entrada}:\n{r.stderr}")
    # dentro de <script> inline, "</script" fecharia a tag antes da hora
    return r.stdout.replace("</script", "<\\/script")


CSS = """
.px-tela { position:absolute; left:0; top:0; width:100%; height:100%; display:block;
  image-rendering:pixelated; image-rendering:crisp-edges; }
"""


def tela(cid="tela", formato="horizontal", res=None, cls="", estilo=""):
    """Canvas do palco de pixel. formato: horizontal (320x180), vertical (180x320) ou quadrado (240x240);
    res=(w, h) força outra resolução lógica (escolha uma que divida a tela por inteiro: 1920/320 = 6)."""
    w, h = res or RES[formato]
    st = f' style="{estilo}"' if estilo else ""
    classes = f"px-tela {cls}".strip()
    return f'<canvas id="{cid}" class="{classes}" width="{w}" height="{h}"{st}></canvas>'


def liga(v, cena="cena_pixel.js"):
    """Empacota `cena` (arquivo da pasta do vídeo) com o motor e injeta na composição. Chame antes de v.montar()."""
    entrada = Path(v.pasta) / cena
    if not entrada.exists():
        raise SystemExit(f"pixel: cena não encontrada: {entrada}")
    js = empacota(entrada, {"pixel": AQUI / "motor.js", "pixelfx": VENDOR})
    v.extra(css=CSS, js=js)
    return v

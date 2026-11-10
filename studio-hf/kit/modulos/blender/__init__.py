"""Módulo BLENDER do kit (motion-designer): objeto 3D de verdade renderizado no Blender sem interface (bpy), que entra
na composição do HyperFrames como camada de vídeo com transparência.

Fluxo: o montar.py chama uma receita -> o Blender roda headless (`-b -P cena.py`) -> sequência PNG com alfa ->
ffmpeg faz o .webm VP9 com alfa (camada da composição) e, se pedir, o .mov ProRes 4444 (pro editor) -> `camada()`
põe o vídeo na cena. O resultado fica em cache (assets/blender/<nome>-<hash>/): só renderiza de novo se algo mudar.

Uso no montar.py:
    from kit.modulos import blender as B
    r = B.heroi(v, "chip", texto="CORE", duracao=4)               # roda o Blender (cache depois da 1a vez)
    v.cena("c1", 0, 4, "<h1 class='titulo'>...</h1>")             # cena do kit por baixo
    B.camada(v, r, de=0.3, x=960, y=540, largura=1100)             # o objeto por cima, no centro

Receitas: heroi, explodido, comparacao. Custo e pegadinhas: referencias/modulos/blender.md.
Sem Blender instalado: SystemExit com o caminho esperado (defina MOTION_BLENDER=/caminho/do/blender)."""
import hashlib
import html
import json
import os
import shutil
import subprocess
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
STUDIO = AQUI.parents[2]
CENA = AQUI / "cena.py"
CANDIDATOS = ["/Applications/Blender.app/Contents/MacOS/Blender", "/usr/bin/blender", "/snap/bin/blender",
              r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"]
CSS = """
.bl-camada { position:absolute; pointer-events:none; }
.bl-camada video { position:absolute; left:0; top:0; width:100%; height:100%; }
.bl-rotulos { position:absolute; left:0; top:0; width:100%; height:100%; pointer-events:none; }
.bl-rot { position:absolute; left:0; top:0; white-space:nowrap; will-change:transform,opacity; }
.bl-rot .bl-linha { position:absolute; left:0; top:0; height:2px; background:var(--fg); opacity:.55; transform-origin:0 50%; }
.bl-rot .bl-ponto { position:absolute; left:-6px; top:-6px; width:12px; height:12px; border-radius:50%; background:var(--dest); box-shadow:0 0 0 4px color-mix(in srgb, var(--dest) 25%, transparent); }
.bl-rot .bl-txt { position:absolute; top:0; font:600 var(--bl-tam,40px)/1.1 var(--f-texto, system-ui); color:var(--fg); letter-spacing:-0.01em; }
.bl-rot .bl-txt small { display:block; font:500 calc(var(--bl-tam,40px)*0.62)/1.2 var(--f-texto, system-ui); color:var(--fg); opacity:.6; margin-top:6px; }
.bl-topo { position:absolute; left:0; top:0; transform:translate(-50%,-100%); text-align:center; white-space:nowrap; font:700 var(--bl-tam,46px)/1 var(--f-numero, var(--f-texto, system-ui)); color:var(--fg); letter-spacing:-0.02em; }
.bl-topo small { display:block; font:500 calc(var(--bl-tam,46px)*0.52)/1.3 var(--f-texto, system-ui); opacity:.62; margin-top:8px; letter-spacing:0; }
"""
# rótulos que seguem um ponto do 3D quadro a quadro (posições exportadas pelo Blender), guiados pelo tempo do hf-seek
JS = r"""
window.__blRot = window.__blRot || [];
if (!window.__blRotOk) { window.__blRotOk = true;
  const ease = t => (t <= 0 ? 0 : t >= 1 ? 1 : 1 - Math.pow(1 - t, 4));
  const atualiza = t => { for (const R of window.__blRot) {
    const tl = t - R.de, f = Math.max(0, Math.min(R.n - 1, Math.round(tl * R.fps)));
    R.els.forEach((el, i) => { const p = R.pts[i][f]; if (!p) return;
      const k = ease((tl - R.quando[i]) / 0.55), x = R.x0 + p[0] * R.esc, y = R.y0 + p[1] * R.esc;
      el.style.opacity = R.fora && tl > R.fora ? Math.max(0, 1 - (tl - R.fora) / 0.35) : k;
      if (R.tipo === "topo") { el.style.transform = `translate(${x}px, ${y - 52 + 16 * (1 - k)}px)`; return; }
      el.style.transform = `translate(${x}px, ${y}px)`;
      // texto numa faixa fixa da coluna (não encavala); a linha sai da peça inclinada até o texto
      const L = el.querySelector(".bl-linha"), T = el.querySelector(".bl-txt"), dx = R.colX - x, dy = R.faixas[i] - y;
      L.style.width = Math.max(0, Math.hypot(dx, dy) - 16) + "px"; L.style.transform = `rotate(${Math.atan2(dy, dx)}rad) scaleX(${k})`;
      T.style.left = dx + "px"; T.style.top = dy + "px"; T.style.transform = `translate(${24 * (1 - k)}px, -50%)`; }); } };
  window.addEventListener("hf-seek", e => atualiza(e.detail.time));
  window.__blAtualiza = atualiza;
}
"""


def _blender():
    for c in [os.environ.get("MOTION_BLENDER"), shutil.which("blender"), *CANDIDATOS]:
        if c and Path(c).exists():
            return c
    raise SystemExit("blender: Blender não encontrado. Instale (blender.org, 4.2 ou mais novo) ou defina MOTION_BLENDER=/caminho/do/blender")


def _fonte(v, familia=None, peso=700):
    """Fonte do branding (display) em woff2 do @fontsource, que o Blender lê direto."""
    fam = familia or v.b.get("fonte", {}).get("display") or "Geist"
    slug = fam.lower().replace(" ", "-")
    arq = STUDIO / "node_modules" / "@fontsource" / slug / "files" / f"{slug}-latin-{peso}-normal.woff2"
    return str(arq) if arq.exists() else None


def _cores(v, cores):
    c = v.b["cor"]
    base = {"fundo": c["fundo"], "destaque": c["destaque"], "tinta": c.get("sobreDestaque", "#FFFFFF"), "texto": c["tinta"]}
    base.update(cores or {})
    return base


def _roda(v, receita, nome, duracao, tamanho, motor, amostras, cores, quadros, mov, extra, comuns):
    w, h = tamanho or (v.larg, v.alt)
    args = {"receita": receita, "duracao": float(duracao), "largura": int(w), "altura": int(h), "fps": v.fps, "motor": motor,
            "amostras": amostras, "cores": _cores(v, cores), "escuro": not v.claro, receita: extra, **comuns}
    if quadros:
        args["quadros"] = list(quadros)
    # o hash cobre os argumentos, o script do Blender e os arquivos de entrada (svg, glb, fonte)
    hs = hashlib.sha1(json.dumps(args, sort_keys=True).encode() + CENA.read_bytes())
    for k in ("logo", "arquivo", "fonte"):
        if extra.get(k) and Path(extra[k]).exists():
            hs.update(Path(extra[k]).read_bytes())
    pasta = v.pasta / "assets" / "blender" / f"{nome}-{hs.hexdigest()[:8]}"
    webm, mov_arq, meta_arq = pasta / f"{nome}.webm", pasta / f"{nome}.mov", pasta / "meta.json"
    pronto = meta_arq.exists() and (quadros or webm.exists()) and (not mov or mov_arq.exists())
    if not pronto:
        pasta.mkdir(parents=True, exist_ok=True)
        args["saida"] = str(pasta)
        (pasta / "args.json").write_text(json.dumps(args, ensure_ascii=False, indent=1), encoding="utf-8")
        t0 = time.time()
        print(f"blender: {receita} '{nome}' · {motor} · {w}x{h} · {duracao}s · renderizando (cache em {pasta.relative_to(v.pasta)})", flush=True)
        p = subprocess.run([_blender(), "-b", "--factory-startup", "-noaudio", "-P", str(CENA), "--", str(pasta / "args.json")],
                           capture_output=True, text=True)
        (pasta / "blender.log").write_text(p.stdout + p.stderr, encoding="utf-8")
        if p.returncode != 0 or not meta_arq.exists():
            cauda = "\n".join((p.stdout + p.stderr).strip().splitlines()[-25:])
            raise SystemExit(f"blender: falhou ({receita} '{nome}'). Log: {pasta / 'blender.log'}\n{cauda}")
        if not quadros:
            png = str(pasta / "quadros" / "%04d.png")
            # camada da composição: VP9 com alfa (o Chrome do preview e o extrator do render leem)
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(v.fps), "-start_number", "1", "-i", png, "-c:v", "libvpx-vp9",
                            "-pix_fmt", "yuva420p", "-b:v", "0", "-crf", "16", "-row-mt", "1", "-auto-alt-ref", "0", str(webm)], check=True)
            if mov:  # pro editor (Premiere, After Effects, Resolve, Final Cut): ProRes 4444 com alfa
                subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(v.fps), "-start_number", "1", "-i", png, "-c:v", "prores_ks",
                                "-profile:v", "4444", "-pix_fmt", "yuva444p10le", "-vendor", "apl0", str(mov_arq)], check=True)
        m = json.loads(meta_arq.read_text(encoding="utf-8"))
        print(f"blender: ok em {time.time() - t0:.0f} s ({m['seg_por_quadro']} s/quadro no {m['motor']})", flush=True)
    m = json.loads(meta_arq.read_text(encoding="utf-8"))
    rel = pasta.relative_to(v.pasta).as_posix()
    return {"pasta": pasta, "webm": f"{rel}/{nome}.webm", "mov": mov_arq if mov else None, "quadros": pasta / "quadros", "meta": m,
            "nome": nome, "duracao": float(duracao), "largura": int(w), "altura": int(h)}


def _comuns(motor="eevee", amostras=None, tamanho=None, cores=None, quadros=None, mov=False, ocupa=None, lente=None,
            elevacao=None, giro=None, sombra=True, foco=True, tom="Khronos PBR Neutral"):
    """Opções que valem pra toda receita.
    motor     "eevee" (rápido, padrão) ou "cycles" (traçado de raio, vidro e metal mais ricos; ~3 a 6x mais lento).
    amostras  qualidade (eevee 64, cycles 96 com denoise). tamanho = (largura, altura) do render em px (padrão: o quadro do vídeo).
    cores     troca cores só aqui: {"fundo", "destaque", "tinta" (cor da marca sobre o objeto)}.
    quadros   [1, 60, 120]: renderiza só esses (pra conferir luz e enquadramento sem pagar o vídeo inteiro).
    mov       True também gera o .mov ProRes 4444 com alfa (pra levar a camada pro editor).
    ocupa     fração da altura do quadro que o objeto ocupa. lente (mm), elevacao e giro (graus de órbita da câmera no clipe).
    sombra    chão que só guarda a sombra (vem junto na camada transparente).
    foco      profundidade de campo. tom = transformação de cor ("Khronos PBR Neutral" mantém a cor da marca; "AgX" é mais filme)."""
    c = {"sombra": bool(sombra), "foco": bool(foco), "tom": tom}
    for k, val in (("ocupa", ocupa), ("lente", lente), ("elevacao", elevacao), ("giro", giro)):
        if val is not None:
            c[k] = float(val)
    return dict(motor=motor, amostras=amostras, tamanho=tamanho, cores=cores, quadros=quadros, mov=mov), c


def heroi(v, objeto="ladrilho", nome=None, duracao=4.0, logo=None, texto=None, fonte=None, material="brilhante", cor=None,
          cor_logo=None, entrada=1.0, arquivo=None, **op):
    """Objeto herói com luz de estúdio, entrada que assenta e câmera orbitando devagar.
    objeto    "ladrilho" (ícone de app em pé, marca em relevo), "chip" (chip de produto, marca gravada na tampa de metal),
              "logo" (o próprio logo/texto grosso e chanfrado), "esfera", "toro", "capsula" ou "arquivo" (glb, gltf, obj, fbx, stl, blend).
    logo      caminho de um SVG ou nome de public/logos ("claude"). texto = marca em texto (fonte do branding).
    material  "brilhante", "fosco", "metal", "metal_escovado", "vidro" (use motor="cycles"), "ceramica".
    cor       cor do corpo (padrão: destaque do branding). cor_logo (padrão: sobreDestaque).
    entrada   segundos da entrada (0 = já começa pousado)."""
    o, c = _comuns(**op)
    extra = {"objeto": objeto, "material": material, "entrada": float(entrada)}
    if logo:
        extra["logo"] = _acha_logo(logo)
    if texto:
        extra["texto"], extra["fonte"] = str(texto), fonte or _fonte(v)
    if arquivo:
        extra["arquivo"] = str(Path(arquivo).resolve())
    if cor:
        extra["cor"] = cor
    if cor_logo:
        extra["cor_logo"] = cor_logo
    return _roda(v, "heroi", nome or f"heroi-{objeto}", duracao, o["tamanho"], o["motor"], o["amostras"], o["cores"], o["quadros"], o["mov"], extra, c)


def explodido(v, nome="explodido", duracao=5.0, rotulos=None, arquivo=None, logo=None, texto=None, abre=0.7, duracao_abre=1.5,
              espaco=0.75, angulo=-52, material="brilhante", cor=None, **op):
    """Produto que se abre em camadas (vista explodida), com a posição 2D de cada peça por quadro pra legenda.
    Sem arquivo: aparelho genérico em 6 camadas (vidro, tela, moldura, placa, bateria, tampa). Com arquivo (glb...):
    cada malha vira uma camada, de frente pra trás. rotulos = um texto por camada, na mesma ordem.
    abre = segundo em que começa a abrir; duracao_abre; espaco = distância entre camadas; angulo = giro do produto."""
    o, c = _comuns(**{"lente": 50, "elevacao": 16, "giro": 16, "ocupa": 0.8, **op})
    extra = {"abre": float(abre), "duracao_abre": float(duracao_abre), "espaco": float(espaco), "angulo": float(angulo), "material": material}
    if rotulos:
        extra["rotulos"] = list(rotulos)
    if arquivo:
        extra["arquivo"] = str(Path(arquivo).resolve())
    if logo:
        extra["logo"] = _acha_logo(logo)
    if texto:
        extra["texto"], extra["fonte"] = str(texto), _fonte(v)
    if cor:
        extra["cor"] = cor
    return _roda(v, "explodido", nome, duracao, o["tamanho"], o["motor"], o["amostras"], o["cores"], o["quadros"], o["mov"], extra, c)


def comparacao(v, valores, rotulos=None, nome="comparacao", duracao=4.0, estilo="colunas", destaque=None, inicio=0.3,
               cresce=1.1, cascata=0.12, cor=None, **op):
    """Colunas (ou prédios) que crescem do chão na proporção dos números, uma em destaque.
    valores   [12, 30, 85]. rotulos = texto embaixo do número de cada uma (o número vem de `valores` se faltar).
    estilo    "colunas" ou "predios" (janelas acesas). destaque = índice em cor de destaque (padrão: o maior)."""
    o, c = _comuns(**{"lente": 50, "elevacao": 14, "giro": 18, "ocupa": 0.78, **op})
    extra = {"valores": [float(x) for x in valores], "estilo": estilo, "inicio": float(inicio), "cresce": float(cresce), "cascata": float(cascata)}
    if rotulos:
        extra["rotulos"] = list(rotulos)
    if destaque is not None:
        extra["destaque"] = int(destaque)
    if cor:
        extra["cor"] = cor
    return _roda(v, "comparacao", nome, duracao, o["tamanho"], o["motor"], o["amostras"], o["cores"], o["quadros"], o["mov"], extra, c)


def _acha_logo(logo):
    p = Path(logo)
    if p.suffix.lower() == ".svg" and p.exists():
        return str(p.resolve())
    for base in (STUDIO / "public" / "logos",):
        for cand in (f"{logo}.svg", f"{logo}-color.svg"):
            if (base / cand).exists():
                return str(base / cand)
    raise SystemExit(f"blender: logo '{logo}' não encontrado (caminho de .svg ou nome de public/logos)")


_n = [0]


def camada(v, r, de, x=None, y=None, largura=None, ate=None, fade=0.25, id=None, z=6):
    """Põe o vídeo do Blender na composição, por cima das cenas (camada solta, com transparência).
    de/ate   segundos do vídeo (ate padrão: de + duração do render). x, y = CENTRO da camada em px (padrão: centro do quadro).
    largura  largura em px (padrão: a do render). fade = segundos de entrada e saída suaves (0 desliga).
    Regra do HyperFrames: o <video> não pode ficar dentro de um elemento com data-start (a cena); por isso a camada é solta."""
    _prepara(v)
    _n[0] += 1
    cid = id or f"bl{_n[0]}"
    w = largura or r["largura"]
    h = w * r["altura"] / r["largura"]
    cx, cy = x if x is not None else v.larg / 2, y if y is not None else v.alt / 2
    dur = round(min(r["duracao"], (ate or de + r["duracao"]) - de), 3)
    v.solto(f'<div id="{cid}" class="bl-camada" style="left:{cx - w / 2:.1f}px;top:{cy - h / 2:.1f}px;width:{w:.1f}px;height:{h:.1f}px;z-index:{z};opacity:0">'
            f'<video id="{cid}v" class="clip" src="{r["webm"]}" data-start="{round(de, 3)}" data-duration="{dur}" data-track-index="{3 + _n[0] % 4}" muted playsinline></video></div>')
    if fade:
        v.extra(js=f'tl.set("#{cid}", {{opacity: 0}}, 0); tl.to("#{cid}", {{opacity: 1, duration: {fade}, ease: "power2.out"}}, {de});'
                   f'tl.to("#{cid}", {{opacity: 0, duration: {fade}, ease: "power2.in"}}, {de + dur - fade});')
    else:
        v.extra(js=f'tl.set("#{cid}", {{opacity: 1}}, {de}); tl.set("#{cid}", {{opacity: 0}}, {de + dur});')
    return {"id": cid, "x0": cx - w / 2, "y0": cy - h / 2, "esc": w / r["largura"], "de": de, "dur": dur}


def rotulos(v, r, cam, textos=None, quando=None, tipo=None, coluna=None, tamanho=None, sai=None, faixa=(0.2, 0.8)):
    """Legendas que seguem as peças do render quadro a quadro (posições 2D que o Blender exportou).
    r, cam   o resultado da receita e o retorno de camada(). textos = [(titulo, subtitulo), ...] ou [titulo, ...]
             (padrão: os nomes das peças / os rótulos da comparação).
    quando   [segundo DA CAMADA em que cada uma entra] (padrão: explodido = cascata depois de abrir; comparacao = fim do crescer).
    tipo     "linha" (explodido: ponto + linha até uma coluna de texto à direita) ou "topo" (comparacao: número em cima).
    coluna   x (px do vídeo) da coluna de texto no tipo "linha" (padrão: 74% da largura). tamanho = px da fonte (mínimo 32;
             padrão 40 na linha e 64 no topo). faixa = (de, até) da altura do quadro onde os textos da coluna se distribuem."""
    _prepara(v)
    m = r["meta"]
    nomes = list(m["pontos"].keys())
    tipo = tipo or ("topo" if m["receita"] == "comparacao" else "linha")
    n = len(nomes)
    if quando is None:
        if tipo == "topo":
            quando = [1.2 + 0.12 * i for i in range(n)]
        else:
            quando = [1.9 + 0.16 * i for i in range(n)]
    textos = textos or nomes
    tamanho = tamanho or (64 if tipo == "topo" else 40)
    # faixas da coluna em leque: a âncora mais perto da coluna (mais à direita no quadro final) pega a faixa de cima,
    # a mais longe a de baixo; assim as linhas não se cruzam
    fim = [m["pontos"][k][-1][0] for k in nomes]
    ordem = sorted(range(n), key=lambda i: -fim[i])
    ys = [v.alt * (faixa[0] + (faixa[1] - faixa[0]) * (j / max(1, n - 1))) for j in range(n)]
    faixas = [0.0] * n
    for j, i in enumerate(ordem):
        faixas[i] = round(ys[j], 1)
    els = []
    for i, nome in enumerate(nomes):
        t = textos[i] if i < len(textos) else nome
        tit, sub = (t if isinstance(t, (list, tuple)) else (t, None))
        sub_html = f"<small>{html.escape(str(sub))}</small>" if sub else ""
        if tipo == "topo":
            els.append(f'<div class="bl-topo" style="opacity:0">{html.escape(str(tit))}{sub_html}</div>')
        else:
            els.append(f'<div class="bl-rot" style="opacity:0"><div class="bl-linha"></div><div class="bl-ponto"></div>'
                       f'<div class="bl-txt">{html.escape(str(tit))}{sub_html}</div></div>')
    rid = f'{cam["id"]}r'
    v.solto(f'<div id="{rid}" class="bl-rotulos" style="--bl-tam:{max(32, int(tamanho))}px;z-index:7">{"".join(els)}</div>')
    dado = {"de": cam["de"], "fps": m["fps"], "n": m["quadros"], "x0": cam["x0"], "y0": cam["y0"], "esc": cam["esc"], "tipo": tipo,
            "quando": quando, "colX": coluna or v.larg * 0.74, "faixas": faixas, "fora": (cam["dur"] - 0.35) if sai is None else sai,
            "pts": [m["pontos"][k] for k in nomes]}
    v.extra(js=f'(() => {{ const R = {json.dumps(dado, separators=(",", ":"))}; R.els = [...document.querySelectorAll("#{rid} > div")]; '
               f'window.__blRot.push(R); window.__blAtualiza && window.__blAtualiza(window.__hfThreeTime || 0); }})();')


def _prepara(v):
    if getattr(v, "_blender_ok", False):
        return
    v.extra(css=CSS, js=JS)
    v._blender_ok = True


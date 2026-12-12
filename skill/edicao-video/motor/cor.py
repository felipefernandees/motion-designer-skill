#!/usr/bin/env python3
"""Etapa 04 (cor): trata a cor da câmera UMA vez, antes de qualquer motion, com o look do preset.

Uso:
  cor.py look <preset>                       gera presets/<preset>/look.cube (65 pontos) a partir do cor.json do preset
  cor.py aplicar <id> [--bruto <arq>] [--entrada auto|dlog|normal] [--prova <pasta ou .jpg>] [--ajuste "<filtros ffmpeg em 16 bits>"] [--forcar]
                                             PADRÃO desde 2026-12-04: preset com cor.ligada false NÃO trata (marca a etapa como pulada e,
                                             se o proxy já tinha cor, volta pro sem cor). --forcar trata, só quando o criador pedir color grading.
                                             refaz o vídeo do proxy a partir do BRUTO de 10 bits com o look, guarda o
                                             proxy sem cor em brutos/<id>.sem-cor.mp4, roda o portão e marca o estado
  cor.py conferir <id> [--prova <pasta ou .jpg>]   só o portão (12 quadros) + folha de prova bruto | tratado
  cor.py quadro <video> <segundo> <saida.png> [--preset <nome>] [--entrada ...]   um quadro tratado (cena nova, teste)
  cor.py detectar <video>                    diz se o vídeo é D-Log (log) ou Normal, com os números

Como funciona:
  - O look é uma LUT 3D (.cube) gerada do cor.json: a cadeia de filtros (curva neutra N, curvas do look A, máscara que
    devolve a cor da luz colorida do cenário) é rodada pelo próprio ffmpeg numa grade de 65x65x65 cores. Resultado:
    a cor roda igual em qualquer máquina, só com o filtro lut3d do ffmpeg.
  - aplicar decodifica o bruto em 10 bits, reduz pro tamanho do proxy em 16 bits por canal, aplica a LUT (tetraédrica)
    e a vinheta, e só no fim converte pra 8 bits. Mesmo enquadramento, mesmos quadros (fps=30 igual ao preparar.py),
    um keyframe por segundo e o ÁUDIO DO PROXY ATUAL copiado sem mexer (pode já ter passado pela etapa de voz).
  - Entrada Normal (não log) não recebe a curva de log: recebe só a parte criativa do look (o que o look faz a mais
    que a neutra), na intensidade de cor.json -> normal.intensidade (0 = não trata). Preset com cor.look null = não trata.
  - Igualar (2026-11-24): com "igualar" no cor.json, o aplicar mede a assinatura do vídeo tratado e, se a luz da sala
    fugir do alvo, aplica uma LUT de sala (conhecida em presets/<nome>/salas/ ou calibrada na hora). Ver etapas/04-cor.md.
  - Entrada: preset.json -> cor.entrada força dlog|normal quando o --entrada é auto.
Contrato do bloco cor do preset.json: presets/LEIA.md. Receita (curvas, máscara, vinheta): presets/<nome>/cor.json."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

from comum import PUBLIC, duracao, falha, precisa

AQUI = Path(__file__).resolve().parent
PRESETS = Path(os.environ.get("EDICAO_PRESETS", AQUI.parent / "presets"))
PONTOS = 65

# Faixas do portão, medidas em 2026-11-22 (12 quadros espalhados por fonte; luma Rec.709 0..255; saturação HSV média 0..1;
# preto = luma do 0,5 % mais escuro; estourado/esmagado = pior quadro):
#   look aprovado (LUT da v3) no 0129: brilho 51 a 55, sat 0,53, preto ~0, estourado 0 %, esmagado até 0,6 %
#   look aprovado no 0130 (mesmo cenário):   brilho 53 a 56, sat 0,50, estourado 0 %, esmagado até 0,2 %
#   referência (Jason Cooperson):             brilho 28 a 47 (média 34), sat 0,24, estourado até 0,2 %, esmagado até 3,5 %
#   neutra N sozinha (cara da v1 REPROVADA, "estourado, pele branca"): brilho 70, sat 0,63 -> reprova por brilho e saturação
#   log sem tratar: brilho 87, preto ~25 -> reprova por brilho e preto levantado
# Saturação baixa NÃO serve pra pegar log: a referência é bem dessaturada (0,24) de propósito. Quem pega log é o preto.
PORTAO = {"estourado_max": 1.0,      # % de pixels com os três canais >= 250 num quadro (pele branca, janela queimada)
          "esmagado_max": 5.0,       # % de pixels com os três canais <= 3 num quadro (preto sem detalhe)
          "brilho": (30, 65),        # luma média dos 12 quadros
          "saturacao": (0.15, 0.60),  # abaixo = sem cor; acima = cor de desenho (a N pura dá 0,63)
          "preto_max": 12}            # preto acima disso = log sem tratar (o D-Log M tem preto em ~25)


# ---------- preset e receita ----------
def carrega_preset(nome):
    """preset.json do preset (presets/<nome> ou presets/pessoais/<nome>), com o bloco cor herdado do neutro."""
    base = json.loads((PRESETS / "neutro" / "preset.json").read_text(encoding="utf-8"))
    for d in (PRESETS / nome, PRESETS / "pessoais" / nome):
        if (d / "preset.json").exists():
            p = json.loads((d / "preset.json").read_text(encoding="utf-8"))
            p["cor"] = {**base.get("cor", {}), **p.get("cor", {})}
            p["nome"], p["pasta"] = nome, d
            return p
    falha(f"preset não encontrado: {nome} (procurei em {PRESETS} e {PRESETS / 'pessoais'})")


def receita(p):
    """cor.json do preset (ou None se o preset não trata cor)."""
    if not p["cor"].get("look"):
        return None
    arq = p["pasta"] / p["cor"].get("receita", "cor.json")
    if not arq.exists():
        falha(f"{arq} não existe (o bloco cor do preset aponta pra ele)")
    return json.loads(arq.read_text(encoding="utf-8"))


def _pts(lista):
    return " ".join(f"{x:g}/{y:g}" for x, y in lista)


def filtro_neutra(r):
    n = r["neutra"]
    return f"curves=master='{_pts(n['curva'])}',eq=saturation={n['saturacao']}"


def filtro_look(r):
    lk, c = r["look"], r["look"]["curvas"]
    f = f"curves=r='{_pts(c['r'])}':g='{_pts(c['g'])}':b='{_pts(c['b'])}'"
    if lk.get("huesaturation"):
        f += ",huesaturation=" + ":".join(f"{k}={v}" for k, v in lk["huesaturation"].items())
    return f


# ---------- a grade de cores (LUT) ----------
def _ffmpeg_cores(rgb, filtro):
    """Passa uma lista de cores (N x 3, float 0..1) por uma cadeia de filtros do ffmpeg e devolve o resultado.
    É o mesmo ffmpeg que trata o vídeo, então a LUT reproduz a cadeia exatamente (inclusive o eq e o huesaturation)."""
    n = len(rgb)
    w = 65
    h = -(-n // w)
    buf = np.zeros((h * w, 3), np.uint16)
    buf[:n] = np.round(np.clip(rgb, 0, 1) * 65535)
    r = subprocess.run(["ffmpeg", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb48le", "-s", f"{w}x{h}", "-i", "-",
                        "-vf", f"format=gbrp16le,{filtro},format=rgb48le", "-f", "rawvideo", "-pix_fmt", "rgb48le", "-"],
                       input=buf.tobytes(), capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.uint16).reshape(-1, 3)[:n].astype(np.float64) / 65535


def _smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def _grade(n=PONTOS):
    """Cores da grade na ordem do .cube (vermelho varia mais rápido, depois verde, depois azul)."""
    i = np.arange(n) / (n - 1)
    b, g, r = np.meshgrid(i, i, i, indexing="ij")
    return np.stack([r.ravel(), g.ravel(), b.ravel()], 1)


def _transforma_log(x, r):
    """A v3 aprovada como função da cor: N (neutra), A (look), máscara da luz colorida calculada na N."""
    neu = _ffmpeg_cores(x, filtro_neutra(r))
    a = _ffmpeg_cores(x, filtro_look(r))
    m = r["luz_colorida"]
    y = neu @ np.array([0.2126, 0.7152, 0.0722])
    mask = _smooth(neu[:, 2] - neu[:, 0], *m["azul_menos_vermelho"]) * _smooth(y, *m["luma"])
    return a * (1 - mask[:, None]) + neu * mask[:, None], neu


def _inversa_neutra(y, r):
    """Desfaz a neutra N numa imagem já em Rec.709 (perfil Normal): tira a saturação a mais e inverte a curva master.
    Assim o look aplicado em cima dá só a parte CRIATIVA (o que A faz além de N)."""
    s = r["neutra"]["saturacao"]
    y = _ffmpeg_cores(y, f"eq=saturation={1 / s:.6f}")
    rampa = np.linspace(0, 1, 4097)
    curva = _ffmpeg_cores(np.repeat(rampa[:, None], 3, 1), f"curves=master='{_pts(r['neutra']['curva'])}'")[:, 0]
    curva = np.maximum.accumulate(curva)
    return np.stack([np.interp(y[:, c], curva, rampa) for c in range(3)], 1)


def le_cube(arq):
    linhas = Path(arq).read_text(encoding="utf-8", errors="replace").splitlines()
    n = next(int(l.split()[1]) for l in linhas if l.startswith("LUT_3D_SIZE"))
    v = np.array([[float(t) for t in l.split()[:3]] for l in linhas if l.strip() and (l.strip()[0].isdigit() or l.strip()[0] in "-.")])
    return v.reshape(n, n, n, 3)  # [b][g][r]


def aplica_cube(lut, x):
    """Interpolação trilinear de uma LUT [b][g][r] em cores N x 3 (pra base 'dji')."""
    n = lut.shape[0]
    p = np.clip(x, 0, 1) * (n - 1)
    i0 = np.minimum(np.floor(p).astype(int), n - 2)
    f = p - i0
    out = np.zeros_like(x)
    for db in (0, 1):
        for dg in (0, 1):
            for dr in (0, 1):
                w = (f[:, 0] if dr else 1 - f[:, 0]) * (f[:, 1] if dg else 1 - f[:, 1]) * (f[:, 2] if db else 1 - f[:, 2])
                out += w[:, None] * lut[i0[:, 2] + db, i0[:, 1] + dg, i0[:, 0] + dr]
    return out


def calcula_lut(p, entrada, n=PONTOS):
    """Cores de saída da LUT efetiva (N^3 x 3) pro preset e o tipo de entrada; None = não trata."""
    r = receita(p)
    if r is None:
        return None
    i = float(p["cor"].get("intensidade", 1.0))
    x = _grade(n)
    if entrada == "dlog" and r.get("base", "n") == "n":
        out, neu = _transforma_log(x, r)
        return neu + i * (out - neu)
    # entrada já em Rec.709 (perfil Normal ou saída da LUT da DJI): só a parte criativa do look
    if entrada == "normal":
        i = float(r.get("normal", {}).get("intensidade", 0))
        if i <= 0:
            return None
        y = x
    else:  # dlog com base dji: a LUT oficial faz o papel da neutra
        y = aplica_cube(le_cube(_caminho_base(p, r)), x)
    out, _ = _transforma_log(_inversa_neutra(y, r), r)
    return y + i * (out - y)


def _caminho_base(p, r):
    arq = Path(r.get("base_lut", ""))
    arq = arq if arq.is_absolute() else p["pasta"] / arq
    if not arq.exists():
        falha(f"cor.json pede base 'dji' mas a LUT base não existe: {arq}")
    return arq


def grava_cube(cores, arq, titulo):
    n = round(len(cores) ** (1 / 3))
    corpo = "\n".join(f"{a:.6f} {b:.6f} {c:.6f}" for a, b, c in np.clip(cores, 0, 1))
    Path(arq).write_text(f'TITLE "{titulo}"\n# gerado por motor/cor.py a partir do cor.json; não editar à mão\nLUT_3D_SIZE {n}\n'
                         f"DOMAIN_MIN 0 0 0\nDOMAIN_MAX 1 1 1\n{corpo}\n", encoding="utf-8")


def look(nome):
    """Gera presets/<nome>/look.cube (entrada D-Log, intensidade do preset)."""
    p = carrega_preset(nome)
    if receita(p) is None:
        falha(f"o preset {nome} não trata cor (cor.look null)")
    t = time.time()
    arq = p["pasta"] / p["cor"]["look"]
    grava_cube(_ajuste_final(p, calcula_lut(p, "dlog")), arq, f"{nome} D-Log M")
    print(f"ok · {arq} · {PONTOS} pontos · {time.time() - t:.1f}s")
    return arq


def _ajuste_final(p, cores):
    """Curva 1D aprovada depois do look (cor.json -> ajuste_final, .cube na pasta do preset). Sem a chave, não muda nada."""
    nome = (receita(p) or {}).get("ajuste_final")
    if not nome:
        return cores
    arq = p["pasta"] / nome
    if not arq.exists():
        falha(f"cor.json pede ajuste_final mas o arquivo não existe: {arq}")
    curva = np.array([[float(v) for v in l.split()] for l in arq.read_text(encoding="utf-8").splitlines() if l[:1].isdigit()])
    x = np.linspace(0, 1, len(curva))
    return np.stack([np.interp(cores[:, k], x, curva[:, k]) for k in range(3)], 1)


def _lut_efetiva(p, entrada, pasta_tmp):
    """Arquivo .cube pra entrada: o look.cube do preset (refeito sozinho se o cor.json ou o preset.json mudou) ou uma
    LUT temporária pra entrada Normal. None = não tratar."""
    if receita(p) is None:
        return None
    if entrada == "dlog":
        arq = p["pasta"] / p["cor"]["look"]
        fontes = [p["pasta"] / p["cor"].get("receita", "cor.json"), p["pasta"] / "preset.json"]
        if not arq.exists() or any(f.stat().st_mtime > arq.stat().st_mtime for f in fontes):
            print("look.cube ausente ou mais velho que o cor.json/preset.json: gerando de novo")
            look(p["nome"])
        return arq
    cores = calcula_lut(p, entrada)
    if cores is None:
        return None
    arq = Path(pasta_tmp) / "look-normal.cube"
    grava_cube(cores, arq, f"{p['nome']} Normal")
    return arq


# ---------- vinheta e cadeia de filtros ----------
def vinheta_png(p, w, h, arq):
    """Vinheta como imagem cinza de 16 bits: 1 - forca * smoothstep(raio, ini, fim), raio normalizado por eixo."""
    forca = float(p["cor"].get("vinheta", 0) or 0)
    if forca <= 0:
        return None
    from PIL import Image
    r = receita(p) or {}
    a, b = r.get("vinheta_raio", [0.55, 1.35])
    yy, xx = np.mgrid[0:h, 0:w]
    raio = np.hypot((xx - w / 2) / (w / 2), (yy - h / 2) / (h / 2))
    v = 1 - forca * _smooth(raio, a, b)
    Image.fromarray(np.round(v * 65535).astype(np.uint16)).save(arq)
    return arq


def _esc(arq):
    return str(arq).replace("\\", "/").replace(":", "\\:").replace("'", "\\'")


def cadeia(lut, vin, w, h, fps=True, sala=None, ajuste=""):
    """filter_complex: bruto -> tamanho do proxy em 16 bits -> LUT -> vinheta -> sala -> 8 bits Rec.709. [0]=bruto, [1]=vinheta.
    sala = LUT da luz da sala (igualar): entra DEPOIS da vinheta, porque foi medida e calibrada no quadro já com vinheta."""
    f = f"[0:v:0]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}" + (",fps=30" if fps else "") + ",format=gbrp16le"
    if lut:
        f += f",lut3d=file='{_esc(lut)}':interp=tetrahedral"
    if vin:
        f += "[c];[1:v]format=gbrp16le[v];[c][v]blend=all_mode=multiply:shortest=1"
    if sala:
        f += f",lut3d=file='{_esc(sala)}':interp=tetrahedral"
    if ajuste:  # ajuste fino deste vídeo (pedido do criador na prévia), ainda em 16 bits, depois da sala
        f += "," + ajuste
    return f + ",scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[o]"


def _entrada_vin(vin):
    return ["-loop", "1", "-framerate", "30", "-i", str(vin)] if vin else []


# ---------- igualar a luz da sala (2026-11-24) ----------
# Problema que resolve: o look do preset foi aprovado numa luz (manhã de 23/11). Gravado na mesma sala com outra luz
# (noite de 23/11), o MESMO look deixa parede e pele mais escuras e frias (medido no 0133: pele 132 contra 145, parede
# 39 contra 64). Solução: medir a "assinatura" do vídeo já tratado (pele, fundo escuro, fundo claro) e, se ela fugir do
# alvo do preset (cor.json -> igualar.alvo), aplicar uma LUT de sala depois da vinheta. Salas conhecidas moram em
# presets/<nome>/salas/<sala>.cube + <sala>.json (assinatura de quando a sala foi calibrada). Luz nova: calibra sozinho,
# grava a sala nova e avisa (pede OK do criador na folha de prova).
def _pele(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return (r > 85) & (r > g * 1.12) & (g > b * 0.98) & (r < 235)


def _assinatura_img(q):
    """pele (mediana no centro), fundo escuro e fundo claro (média das duas metades, pela luma, do fundo no terço de cima)."""
    h, w = q.shape[:2]
    pele = _pele(q)
    centro = np.zeros((h, w), bool)
    centro[int(.2 * h):int(.69 * h), int(.22 * w):int(.83 * w)] = True
    alto = np.zeros((h, w), bool)
    alto[:int(.35 * h)] = True
    y = q @ np.array([0.2126, 0.7152, 0.0722])
    led = (q[..., 2] > q[..., 0] * 1.25) & (q[..., 2] > 60)
    f = q[alto & ~pele & ~led & (y > 6) & (y < 200)]
    yf = f @ np.array([0.2126, 0.7152, 0.0722])
    meio = np.median(yf)
    pm = q[pele & centro]
    return {"pele": np.median(pm, 0) if len(pm) > 50 else np.full(3, np.nan), "escuro": f[yf <= meio].mean(0), "claro": f[yf > meio].mean(0)}


def _quadros_tratados(bruto, lut, vin, w, h, sala=None, k=6):
    sw, sh = (270, 480) if h > w else (480, 270)
    fc = cadeia(lut, vin, w, h, fps=False, sala=sala).replace(",scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", f",scale={sw}:{sh},format=rgb24")
    out = []
    for t in tempos(bruto, k):
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", str(bruto)] + _entrada_vin(vin) +
                           ["-filter_complex", fc, "-map", "[o]", "-frames:v", "1", "-f", "rawvideo", "-"], capture_output=True, check=True)
        out.append(np.frombuffer(r.stdout, np.uint8).reshape(sh, sw, 3).astype(np.float64))
    return out


def assinatura(bruto, lut, vin, w, h, sala=None):
    ims = _quadros_tratados(bruto, lut, vin, w, h, sala)
    a = [_assinatura_img(q) for q in ims]
    return {k: np.nanmedian(np.stack([x[k] for x in a]), 0) for k in ("pele", "escuro", "claro")}


def distancia(a, b):
    """Maior diferença média por canal entre duas assinaturas (0..255). Pele ausente (sem rosto) não conta."""
    d = [float(np.mean(np.abs(np.asarray(a[k]) - np.asarray(b[k])))) for k in ("pele", "escuro", "claro")]
    return max(x for x in d if not np.isnan(x))


def _fmt(s):
    return " · ".join(f"{k} {np.round(np.asarray(s[k])).astype(int).tolist()}" for k in ("pele", "escuro", "claro"))


def _smooth_np(x, a, b):
    u = np.clip((x - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


def _cube_sala(s0, alvo, n=PONTOS):
    """LUT de sala: curva por canal que leva a pele ao alvo + ganho no fundo (escuro e claro, misturados pela luma),
    só nos tons do fundo da sala (nem pele, nem LED azul). Mesma conta da v4 da publi MCP (2026-11-23), generalizada."""
    p0, e0, c0 = (np.asarray(s0[k], float) for k in ("pele", "escuro", "claro"))
    pa, ea, ca = (np.asarray(alvo[k], float) for k in ("pele", "escuro", "claro"))
    expo = np.log(np.clip(pa, 1, 254) / 255) / np.log(np.clip(p0, 1, 254) / 255)
    base = lambda v: 255 * np.clip(np.asarray(v, float) / 255, 0, 1) ** expo
    e = np.linspace(0, 1, n)
    bb, gg, rr = np.meshgrid(e, e, e, indexing="ij")
    x = base(np.stack([rr.ravel(), gg.ravel(), bb.ravel()], 1) * 255)
    e1, c1 = base(e0), base(c0)
    lum = lambda v: v[..., 0] * 0.2126 + v[..., 1] * 0.7152 + v[..., 2] * 0.0722
    br, l = x[:, 2] / np.maximum(x[:, 0], 1), lum(x)
    chave = _smooth_np(br, 0.72, 0.84) * (1 - _smooth_np(br, 1.32, 1.6)) * _smooth_np(l, 11, 20) * (1 - _smooth_np(l, 50, 96))
    m = _smooth_np(l, float(lum(e1)) - 1, float(lum(c1)) + 1)[:, None]
    ganho = (ea / np.maximum(e1, 1)) * (1 - m) + (ca / np.maximum(c1, 1)) * m
    return np.clip(x * (1 + chave[:, None] * (ganho - 1)) / 255, 0, 1)


def salas(p):
    """Salas conhecidas do preset: [(nome, cube, assinatura)]."""
    pasta = p["pasta"] / "salas"
    out = []
    for js in sorted(pasta.glob("*.json")) if pasta.exists() else []:
        cube = js.with_suffix(".cube")
        if cube.exists():
            out.append((js.stem, cube, json.loads(js.read_text(encoding="utf-8"))["assinatura"]))
    return out


def igualar(p, vid, bruto, lut, vin, w, h):
    """Escolhe (ou calibra) a LUT de sala. Devolve (cube ou None, nota, conhecida)."""
    r = (receita(p) or {}).get("igualar")
    if not r:
        return None, "", True
    alvo, tol = r["alvo"], float(r.get("tolerancia", 4))
    s0 = assinatura(bruto, lut, vin, w, h)
    d0 = distancia(s0, alvo)
    print(f"igualar · só o preset: {_fmt(s0)} · distância do alvo {d0:.1f} (tolerância {tol})")
    if d0 <= tol:
        return None, f"luz igual à do preset (distância {d0:.1f})", True
    conhecidas = sorted(((distancia(s0, a), n, c) for n, c, a in salas(p)), key=lambda x: x[0])
    for d, n, c in conhecidas[:1]:
        if d <= tol * 1.5:
            s1 = assinatura(bruto, lut, vin, w, h, sala=c)
            d1 = distancia(s1, alvo)
            print(f"igualar · sala conhecida {n} (assinatura a {d:.1f}): {_fmt(s1)} · distância do alvo {d1:.1f}")
            if d1 <= tol * 1.5:
                return c, f"sala {n} (distância {d0:.1f} -> {d1:.1f})", True
    # luz nova: calibra, confere e grava a sala nova
    pasta = p["pasta"] / "salas"
    pasta.mkdir(exist_ok=True)
    nome = f"auto-{time.strftime('%Y-%m-%d')}-{vid}"
    cube = pasta / f"{nome}.cube"
    ef = {k: np.asarray(alvo[k], float) for k in alvo}
    melhor = None
    for _ in range(3):
        grava_cube(_cube_sala(s0, ef), cube, f"sala {nome}")
        s1 = assinatura(bruto, lut, vin, w, h, sala=cube)
        d1 = distancia(s1, alvo)
        print(f"igualar · calibrando {nome}: {_fmt(s1)} · distância do alvo {d1:.1f}")
        if melhor is None or d1 < melhor[0]:
            melhor = (d1, {k: v.copy() for k, v in ef.items()})
        if d1 <= tol:
            break
        for k in ef:
            if not np.isnan(s1[k]).any():
                ef[k] = ef[k] * np.clip(np.asarray(alvo[k], float) / np.maximum(s1[k], 1), 0.85, 1.18)
    d1, ef = melhor
    grava_cube(_cube_sala(s0, ef), cube, f"sala {nome}")
    cube.with_suffix(".json").write_text(json.dumps({"assinatura": {k: np.round(v, 1).tolist() for k, v in s0.items()},
                                                     "criada": time.strftime("%Y-%m-%d %H:%M"), "video": vid, "distancia_final": round(d1, 1)},
                                                    ensure_ascii=False, indent=1), encoding="utf-8")
    aviso = "" if d1 <= tol * 1.5 else f" · AINDA LONGE do alvo ({d1:.1f}): conferir a folha com atenção"
    print(f"igualar · sala NOVA gravada em {cube.name} (distância {d0:.1f} -> {d1:.1f}){aviso}")
    return cube, f"sala nova {nome} (distância {d0:.1f} -> {d1:.1f}){aviso}", False


# ---------- leitura de quadros e medidas ----------
def quadro_rgb(video, t, w=960):
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", str(video), "-frames:v", "1", "-vf", f"scale={w}:-2",
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True)
    hgt = len(r.stdout) // (w * 3)
    return np.frombuffer(r.stdout, np.uint8).reshape(hgt, w, 3)


def medidas(img):
    f = img.reshape(-1, 3).astype(np.float64)
    mx, mn = f.max(1), f.min(1)
    y = f @ np.array([0.2126, 0.7152, 0.0722])
    return {"estourado": 100 * float(np.mean(mn >= 250)), "esmagado": 100 * float(np.mean(mx <= 3)),
            "brilho": float(np.mean(y)), "preto": float(np.percentile(y, 0.5)),
            "saturacao": float(np.mean(np.where(mx > 0, (mx - mn) / np.maximum(mx, 1), 0)))}


def tempos(video, k):
    d = duracao(video)
    return [d * (i + 0.5) / k for i in range(k)]


def detectar(video):
    """'dlog' ou 'normal'. Quem decide é o preto: D-Log M tem o 0,5 % mais escuro em ~25/255, perfil Normal em 1 a 4
    (medido em 2026-11-22: 0129 e 0130 em 25 e 26; 0121, 0125, 0128 e a referência entre 1 e 3,4). A saturação só
    desempata a faixa do meio (a cena azul do 0129 em log já dá 0,35, então ela sozinha não separa)."""
    ims = [quadro_rgb(video, t, 480) for t in tempos(video, 6)]
    luma = np.concatenate([im.reshape(-1, 3) @ np.array([0.2126, 0.7152, 0.0722]) for im in ims])
    preto = float(np.percentile(luma, 0.5))
    sat = float(np.mean([medidas(im)["saturacao"] for im in ims]))
    tipo = "dlog" if preto >= 15 or (preto >= 10 and sat < 0.45) else "normal"
    return tipo, preto, sat


def _hdr(video):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=color_transfer", "-of", "csv=p=0", str(video)],
                       capture_output=True, text=True)
    return r.stdout.strip() in ("arib-std-b67", "smpte2084")


# ---------- portão e folha de prova ----------
def folha(sem_cor, tratado, arq):
    from PIL import Image, ImageDraw
    ts = tempos(tratado, 3)
    w = 960
    linhas = [(quadro_rgb(sem_cor, t, w), quadro_rgb(tratado, t, w)) for t in ts]
    h = linhas[0][0].shape[0]
    c = Image.new("RGB", (2 * w, 3 * h))
    d = ImageDraw.Draw(c)
    for i, (a, b) in enumerate(linhas):
        c.paste(Image.fromarray(a), (0, i * h))
        c.paste(Image.fromarray(b), (w, i * h))
        for x, txt in ((0, "bruto"), (w, "tratado")):
            d.rectangle([x + 10, i * h + 10, x + 150, i * h + 34], fill=(0, 0, 0))
            d.text((x + 16, i * h + 14), f"{txt} {ts[i]:.1f}s", fill=(255, 255, 255))
    Path(arq).parent.mkdir(parents=True, exist_ok=True)
    c.save(arq, quality=92)
    return arq


def portao(video):
    """Mede 12 quadros espalhados; devolve (passou, medidas médias, lista de problemas)."""
    ms = [medidas(quadro_rgb(video, t)) for t in tempos(video, 12)]
    med = {k: float(np.mean([m[k] for m in ms])) for k in ms[0]}
    pior = {"estourado": max(m["estourado"] for m in ms), "esmagado": max(m["esmagado"] for m in ms)}
    erros = []
    if pior["estourado"] > PORTAO["estourado_max"]:
        erros.append(f"estourado {pior['estourado']:.2f} % num quadro (máx {PORTAO['estourado_max']} %): pele ou fundo queimando, baixar a curva alta")
    if pior["esmagado"] > PORTAO["esmagado_max"]:
        erros.append(f"esmagado {pior['esmagado']:.2f} % num quadro (máx {PORTAO['esmagado_max']} %): preto sem detalhe, subir o pé da curva")
    lo, hi = PORTAO["brilho"]
    if not lo <= med["brilho"] <= hi:
        erros.append(f"brilho médio {med['brilho']:.1f} fora de {lo} a {hi} ({'escuro demais' if med['brilho'] < lo else 'claro demais, cara de estourado'})")
    if med["preto"] > PORTAO["preto_max"]:
        erros.append(f"preto em {med['preto']:.0f}/255 (máx {PORTAO['preto_max']}): preto levantado, cara de log sem tratar")
    lo, hi = PORTAO["saturacao"]
    if not lo <= med["saturacao"] <= hi:
        erros.append(f"saturação média {med['saturacao']:.2f} fora de {lo} a {hi} ({'sem cor' if med['saturacao'] < lo else 'saturado demais, cara de desenho'})")
    return not erros, {**med, "estourado_pior": pior["estourado"], "esmagado_pior": pior["esmagado"]}, erros


def _arquivos(vid):
    proxy = PUBLIC / "brutos" / f"{vid}.mp4"
    return proxy, proxy.with_name(f"{vid}.sem-cor.mp4")


def _caminho_prova(vid, e, prova):
    if prova:
        p = Path(prova).expanduser()
        return p if p.suffix.lower() in (".jpg", ".jpeg", ".png") else p / f"{vid}-cor-prova.jpg"
    if e and e.get("pasta"):
        return Path(e["pasta"]).expanduser() / f"{vid}-cor-prova.jpg"
    return PUBLIC / "edicoes" / f"{vid}.cor-prova.jpg"


def conferir(vid, prova="", marcar=True, nota_extra="", conhecido=False):
    import estado
    proxy, sem_cor = _arquivos(vid)
    if not proxy.exists():
        falha(f"proxy não existe: {proxy} (rode preparar.py antes)")
    e = estado.le(vid)
    passou, med, erros = portao(proxy)
    arq = folha(sem_cor if sem_cor.exists() else proxy, proxy, _caminho_prova(vid, e, prova))
    linha = (f"brilho {med['brilho']:.1f} · saturação {med['saturacao']:.2f} · preto {med['preto']:.1f} · estourado {med['estourado']:.2f} % (pior {med['estourado_pior']:.2f} %)"
             f" · esmagado {med['esmagado']:.2f} % (pior {med['esmagado_pior']:.2f} %)")
    print(f"portão de cor · {vid} · {linha}\nfolha de prova: {arq}")
    if not passou:
        print("REPROVADO:\n  - " + "\n  - ".join(erros), file=sys.stderr)
        return False
    if marcar and e:
        insumos = [e["bruto"]]
        p = carrega_preset(e["preset"])
        if p["cor"].get("look"):
            insumos += [p["pasta"] / p["cor"]["look"], p["pasta"] / p["cor"].get("receita", "cor.json")]
        estado.marca(vid, "cor", insumos=[i for i in insumos if Path(i).exists()], nota=(nota_extra + " · " if nota_extra else "") + linha, prova=arq, pede_ok=not conhecido, bloco="cor")
    print("APROVADO no portão automático." + ("" if conhecido else f" Falta o OK do criador na folha (cenário ou luz ainda não aprovados): estado.py {vid} aprovar cor. "
          "Cenário já aprovado antes (memoria.md do preset)? Rode com --cenario-conhecido."))
    return True


# ---------- aplicar ----------
def _maquina():
    """Encoder e decodificação por hardware do motor/maquina.py (outro terminal mantém); sem ele, libx264 no processador."""
    try:
        from maquina import args_decodificacao, args_encoder
        enc = list(args_encoder("h264"))
        dec = list(args_decodificacao())
        return enc, dec, f"maquina.py ({enc[1]}" + (f", decodificação {dec[1]})" if dec else ")")
    except (ImportError, RuntimeError, KeyError, ValueError) as erro:
        if not isinstance(erro, ImportError):
            print(f"AVISO: maquina.py falhou ({erro}); usando libx264", file=sys.stderr)
    return ["-c:v", "libx264", "-crf", "18", "-preset", "fast", "-pix_fmt", "yuv420p"], [], "padrão (libx264)"


def _probe(arq, entradas):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries",
                        f"stream={entradas}", "-of", "json", str(arq)], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)["streams"][0]


def aplicar(vid, bruto="", entrada="auto", prova="", conhecido=False, ajuste="", forcar=False):
    import estado
    precisa("ffmpeg", "ffprobe")
    estado.exige(vid, "cor")
    e = estado.le(vid)
    bruto = Path(bruto or (e or {}).get("bruto", "")).expanduser()
    if not bruto.is_file():
        falha(f"bruto não encontrado: '{bruto}' (passe --bruto ou abra o estado com estado.py {vid} abrir ...)")
    if not e:
        falha(f"{vid} não tem estado: o preset vem dele (estado.py {vid} abrir --preset <nome> --bruto ...)")
    p = carrega_preset(e["preset"])
    proxy, sem_cor = _arquivos(vid)
    if not proxy.exists():
        falha(f"proxy não existe: {proxy} (rode preparar.py antes)")
    if not forcar and not p["cor"].get("ligada", True):
        # Cor DESLIGADA por padrão (Felipe, 2026-12-04): o bruto já chega com a cor original da DJI. Só trata com --forcar,
        # quando o criador pedir color grading. Se o proxy já tinha cor, volta pro vídeo sem cor mantendo o áudio atual.
        if sem_cor.exists():
            tmp = proxy.with_name(f"{vid}.semcor-tmp.mp4")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(sem_cor), "-i", str(proxy), "-map", "0:v:0", "-map", "1:a:0?",
                            "-c", "copy", "-movflags", "+faststart", str(tmp)], check=True)
            os.replace(tmp, proxy)
            print(f"proxy voltou pro vídeo sem cor ({sem_cor.name}), áudio atual mantido")
        print(f"cor desligada no preset {p['nome']} (padrão desde 2026-12-04): proxy fica com a cor original. Color grading só com --forcar")
        estado.marca(vid, "cor", status="pulado", motivo="cor desligada por padrão (Felipe, 2026-12-04); --forcar trata quando ele pedir")
        return True
    if not sem_cor.exists():
        shutil.copy2(proxy, sem_cor)  # o proxy sem cor fica guardado pra poder refazer
    if _hdr(bruto):
        falha("bruto em HDR (HLG/PQ, típico do iPhone): cor.py não trata HDR. Grave em SDR ou converta antes")
    if entrada == "auto":
        det, preto, sat = detectar(sem_cor)
        entrada = p["cor"].get("entrada") or det  # preset que grava sempre em D-Log força "dlog" (a detecção já errou no 0131)
        print(f"entrada: {entrada} (detecção: {det}, preto em {preto:.0f}/255, saturação {sat:.2f})"
              + (" · preset força a entrada" if p["cor"].get("entrada") else ""))
    info = _probe(proxy, "width,height,nb_read_packets")
    w, h, nq = int(info["width"]), int(info["height"]), int(info["nb_read_packets"])
    enc, dec, de_onde = _maquina()
    from fila import vaga
    with tempfile.TemporaryDirectory() as tmp:
        lut = _lut_efetiva(p, entrada, tmp)
        vin = vinheta_png(p, w, h, Path(tmp) / "vinheta.png") if lut else None
        if not lut:
            print(f"preset {p['nome']} não trata entrada {entrada}: proxy fica como está")
            estado.marca(vid, "cor", status="pulado", motivo=f"entrada {entrada} sem tratamento no preset {p['nome']}")
            return True
        sala, nota_sala, sala_ok = igualar(p, vid, bruto, lut, vin, w, h) if entrada == "dlog" else (None, "", True)
        conhecido = conhecido and sala_ok
        saida = proxy.with_name(f"{vid}.cor-tmp.mp4")
        cmd = (["ffmpeg", "-v", "error", "-stats", "-y"] + dec + ["-i", str(bruto)] + _entrada_vin(vin) + ["-i", str(proxy),
               "-filter_complex", cadeia(lut, vin, w, h, sala=sala, ajuste=ajuste), "-map", "[o]", "-map", f"{2 if vin else 1}:a:0?", "-c:a", "copy"] + enc + ["-g", "30", "-force_key_frames", "expr:gte(t,n_forced)",
               "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-movflags", "+faststart", str(saida)])
        with vaga("gpu"):
            t0 = time.time()
            subprocess.run(cmd, check=True)
            dt = time.time() - t0
    novo = _probe(saida, "width,height,nb_read_packets,r_frame_rate")
    if int(novo["nb_read_packets"]) != nq or (int(novo["width"]), int(novo["height"])) != (w, h):
        saida.unlink(missing_ok=True)
        falha(f"o vídeo tratado não bate com o proxy ({novo['nb_read_packets']} quadros {novo['width']}x{novo['height']} contra {nq} {w}x{h}); proxy intacto")
    os.replace(saida, proxy)
    dur = duracao(proxy)
    print(f"cor aplicada · {vid} · entrada {entrada} · {nq} quadros · {dur:.1f}s de vídeo em {dt:.1f}s ({dur / dt:.2f}x tempo real) · encoder {de_onde}")
    ok = conferir(vid, prova, nota_extra=f"entrada {entrada}, LUT {Path(lut).name}" + (f", {nota_sala}" if nota_sala else "") + (f", ajuste {ajuste}" if ajuste else "") + f", {dt:.0f}s", conhecido=conhecido)
    if not ok:
        print(f"proxy sem cor guardado em {sem_cor}; ajuste o cor.json (cor.py look {p['nome']}) e rode aplicar de novo", file=sys.stderr)
    return ok


def quadro(video, t, saida, preset, entrada="auto"):
    p = carrega_preset(preset)
    if entrada == "auto":
        entrada = detectar(video)[0]
    with tempfile.TemporaryDirectory() as tmp:
        lut = _lut_efetiva(p, entrada, tmp)
        lados = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", str(video)],
                               capture_output=True, text=True).stdout.strip().split(",")
        w, h = (1080, 1920) if int(lados[1]) > int(lados[0]) else (1920, 1080)  # bruto em pé não pode ser achatado em 16:9
        vin = vinheta_png(p, w, h, Path(tmp) / "vinheta.png") if lut else None
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", str(video)] + _entrada_vin(vin) +
                       ["-filter_complex", cadeia(lut, vin, w, h, fps=False).replace(",scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", ",format=rgb24"),
                        "-map", "[o]", "-frames:v", "1", str(saida)], check=True)
    print(f"ok · {saida} · entrada {entrada}")


def _opt(args, nome, padrao=""):
    return next((args[i + 1] for i, a in enumerate(args) if a == nome and i + 1 < len(args)), padrao)


if __name__ == "__main__":
    a = sys.argv[1:]
    pos = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or not a[i - 1].startswith("--"))]
    if len(pos) < 2:
        sys.exit(__doc__)
    cmd = pos[0]
    ent = _opt(a, "--entrada", "auto")
    if ent not in ("auto", "dlog", "normal"):
        falha("--entrada é auto, dlog ou normal")
    if cmd == "look":
        look(pos[1])
    elif cmd == "aplicar":
        sys.exit(0 if aplicar(pos[1], _opt(a, "--bruto"), ent, _opt(a, "--prova"), conhecido="--cenario-conhecido" in a, ajuste=_opt(a, "--ajuste"), forcar="--forcar" in a) else 1)
    elif cmd == "conferir":
        sys.exit(0 if conferir(pos[1], _opt(a, "--prova"), conhecido="--cenario-conhecido" in a) else 1)
    elif cmd == "quadro" and len(pos) >= 4:
        quadro(pos[1], float(pos[2]), pos[3], _opt(a, "--preset", "youtube-premium"), ent)
    elif cmd == "detectar":
        tipo, preto, sat = detectar(pos[1])
        print(f"{tipo} · preto (0,5 % mais escuro) em {preto:.1f}/255 · saturação média {sat:.2f}" + (" · HDR: não tratável" if _hdr(pos[1]) else ""))
    else:
        sys.exit(__doc__)

"""Módulo FÍSICA do kit (motion-designer): física real (Rapier) desenhada em 3D (three.js), ASSADA.

A simulação roda inteira com passo fixo quando a página carrega, guarda posição e rotação de cada corpo
e a timeline só toca de volta. O render do HyperFrames busca qualquer quadro (hf-seek) e o resultado é
sempre o mesmo: nada de relógio, requestAnimationFrame ou sorteio sem semente.

Uso no montar.py de um vídeo:
    from kit.modulos import fisica as F
    v.cena("f1", 0, 6, F.dominos(v, "CORE"), sem_saida=True)
    v.cena("f2", 6, 12, F.torre(v, andares=14, impacto=1.4))
    v.cena("f3", 12, 19, F.chuva(v, objeto="moeda", quantidade=90))
    v.cena("f4", 19, 27, F.galton(v, bolinhas=260))

Toda peça aceita as opções comuns (ver `_comuns`). Receita, pegadinhas e custo: referencias/modulos/fisica.md.
"""
import json
import os
import re
import shutil
from pathlib import Path

AQUI = Path(__file__).resolve().parent
STUDIO = AQUI.parents[2]
NM = STUDIO / "node_modules"
# bibliotecas copiadas pra assets/fisica/ (sem CDN: o render não depende de internet)
VENDOR = {
    "three.module.min.js": NM / "three" / "build" / "three.module.min.js",
    "rapier.es.js": NM / "@dimforge" / "rapier3d-compat" / "rapier.es.js",
}
# addons do three: importam de 'three'; reescritos pra import relativo (sem importmap, que é um só por página)
# arquivo único que importa de 'three': também reescrito (profundidade de campo, vinheta, tone mapping)
REESCREVE = {"postprocessing.js": NM / "postprocessing" / "build" / "index.js"}
ADDONS = {
    "RoomEnvironment.js": "environments/RoomEnvironment.js",
    "RoundedBoxGeometry.js": "geometries/RoundedBoxGeometry.js",
    "Reflector.js": "objects/Reflector.js",
}
PROPRIOS = ["fisica.js", "fonte.js"]
CSS = """
.fis { position:absolute; left:0; top:0; overflow:hidden; }
.fis canvas { display:block; width:100%; height:100%; }
.fis .fis-erro { position:absolute; inset:0; display:flex; align-items:center; justify-content:center; font:600 28px var(--f-mono); color:#ff453a; }
"""
# a prontidão é registrada num script comum (roda durante a leitura da página, antes do módulo ES),
# assim o runtime do HyperFrames já enxerga a promessa na primeira checagem
JS = """
window.__hf = window.__hf || {}; window.__hf.buildReady = window.__hf.buildReady || {};
if (!window.__hf.buildReady.fisica) window.__hf.buildReady.fisica = new Promise(r => { window.__fisicaPronta = r; });
"""


def _liga(orig, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        if dest.stat().st_size == orig.stat().st_size and int(orig.stat().st_mtime) <= int(dest.stat().st_mtime):
            return
        dest.unlink()
    try:
        os.link(orig, dest)
    except OSError:
        shutil.copy2(orig, dest)


def _prepara(v):
    """Copia as bibliotecas pro assets/ do vídeo e liga CSS, prontidão e o módulo ES (uma vez por vídeo)."""
    if getattr(v, "_fisica_ok", False):
        return
    dest = v.pasta / "assets" / "fisica"
    dest.mkdir(parents=True, exist_ok=True)
    for nome, orig in VENDOR.items():
        if not orig.exists():
            raise SystemExit(f"física: falta {orig} (cd studio-hf && npm install)")
        _liga(orig, dest / nome)
    for nome, rel in ADDONS.items():
        txt = (NM / "three" / "examples" / "jsm" / rel).read_text(encoding="utf-8")
        txt = re.sub(r"from\s+['\"]three['\"]", "from './three.module.min.js'", txt)
        alvo = dest / nome
        if not alvo.exists() or alvo.read_text(encoding="utf-8") != txt:
            alvo.write_text(txt, encoding="utf-8")
    for nome, orig in REESCREVE.items():
        txt = re.sub(r"from\s+['\"]three['\"]", "from './three.module.min.js'", orig.read_text(encoding="utf-8"))
        alvo = dest / nome
        if not alvo.exists() or alvo.read_text(encoding="utf-8") != txt:
            alvo.write_text(txt, encoding="utf-8")
    for nome in PROPRIOS:
        _liga(AQUI / nome, dest / nome)
    v.extra(css=CSS, js=JS)
    v.solto('<script type="module" src="assets/fisica/fisica.js"></script>')
    v._fisica_ok = True


def _area(v, area):
    if isinstance(area, (tuple, list)):
        return int(area[0]), int(area[1])
    if area == "cheia" or v.formato == "horizontal" or getattr(v, "deitado", False):
        return v.larg, v.alt
    return v.larg, v.topo


def _comuns(v, preset, op, area="painel", fundo=True, cores=None, camera=None, atraso=0.0, velocidade=1.0,
            exposicao=1.0, reflexo=0.12, sombra=2048, semente=7, luz="estudio", foco=True):
    """Opções que valem pra toda peça de física.
    area       "painel" (topo do reels / quadro do 16:9), "cheia" (tela cheia) ou (largura, altura) em px.
    fundo      True: palco próprio (cor --bg do branding, chão com reflexo e poço de luz).
               False: canvas transparente, só a sombra no chão (entra por cima de outra coisa / overlay).
    cores      troca cores do branding só nesta peça: {"fundo", "corpo", "destaque", "chao"} em #hex.
    camera     [[t, [x,y,z] posição, [x,y,z] alvo, fov], ...] em segundos DA CENA; sem isso, a câmera da receita.
    atraso     segundos da cena antes de a física começar (o mundo fica parado e montado).
    velocidade 1 = tempo real; 0.5 = câmera lenta (a física é a mesma, só toca mais devagar). Nos dominós o padrão é
               "auto": a escrita termina em ~74% da cena.
    exposicao  brilho geral (1 = neutro). reflexo = quanto o chão reflete (0 a 0.35).
    sombra     resolução do mapa de sombra (1024 rascunho, 2048 padrão, 4096 close).
    semente    muda o sorteio (posição de queda, variação de cor), sempre reprodutível.
    luz        "estudio" (poço de luz de cima) ou "suave" (mais aberta, quase sem contraste).
    foco       profundidade de campo leve atrás do alvo da câmera (False desliga)."""
    w, h = _area(v, area)
    cfg = {"preset": preset, "w": w, "h": h, "fundo": bool(fundo), "cores": cores or {}, "atraso": float(atraso),
           "velocidade": velocidade if isinstance(velocidade, str) else float(velocidade), "exposicao": float(exposicao), "reflexo": float(reflexo), "sombra": int(sombra),
           "semente": int(semente), "luz": luz, "foco": bool(foco)}
    if camera:
        cfg["camera"] = [[float(k[0]), list(k[1]), list(k[2]), float(k[3]) if len(k) > 3 else 32.0] for k in camera]
    cfg.update(op)
    return cfg


def _peca(v, cfg, cls=""):
    _prepara(v)
    dado = json.dumps(cfg, ensure_ascii=False, separators=(",", ":")).replace("'", "&#39;")
    return f"<div class=\"fis {cls}\" style=\"width:{cfg['w']}px;height:{cfg['h']}px\" data-fisica='{dado}'></div>"


def dominos(v, palavra, tamanho=1.3, espaco=0.55, escala_real=0.05, ordem="escrita", toques=None, revela=True, **op):
    """Dominós em pé desenhando as letras; a corrente derruba traço por traço e a face de trás de cada peça
    (a que fica pra cima quando cai) acende na cor de destaque: no fim, a palavra está escrita no chão.
    palavra      até ~8 caracteres (A-Z, 0-9, espaço, . ! ?); acento é ignorado.
    tamanho      altura da letra em alturas de dominó / 6 (1.3 = letra de ~8 dominós).
    espaco       distância entre dominós em alturas de dominó (0.45 a 0.7; mais perto = corrente mais rápida).
    escala_real  altura real do dominó em metros (0.05 = dominó de mesa); define a velocidade da queda.
    ordem        "escrita" (um traço puxa o próximo, como caneta) ou "letras" (todas as letras juntas).
    toques       [segundo, ...] em que cada LETRA começa (substitui a ordem; bom pra cair na batida).
    revela       False mantém as faces na cor do corpo."""
    op.setdefault("velocidade", "auto")  # a escrita termina em ~74% da cena (a física é a mesma, só toca mais rápido ou mais devagar)
    extra = {"palavra": str(palavra), "tamanho": tamanho, "espaco": espaco, "escala_real": escala_real, "ordem": ordem,
             "toques": toques, "revela": revela}
    return _peca(v, _comuns(v, "dominos", extra, **op))


def torre(v, andares=14, impacto=1.2, altura_impacto=0.35, bola=0.55, lado="esquerda", **op):
    """Torre de blocos (3 por andar, cruzados) que desaba quando uma bola de aço acerta.
    impacto        segundo DA CENA em que a bola encosta na torre (cai na palavra da fala).
    altura_impacto onde a bola acerta (0 = base, 1 = topo).
    bola           raio da bola (o bloco mede 1,5 x 0,3 x 0,5; 0,55 acerta uns 3 andares).
    lado           de onde a bola vem: "esquerda" ou "direita"."""
    extra = {"andares": int(andares), "impacto": float(impacto), "altura_impacto": float(altura_impacto), "bola": float(bola), "lado": lado}
    return _peca(v, _comuns(v, "torre", extra, **op))


def chuva(v, objeto="moeda", quantidade=80, inicio=0.3, fim=3.2, recipiente="pote", logos=None, textos=None, card=None,
          ondas=None, por_onda=6, rajadas=None, heroi=None, golpes=None, limpa=None, espalha=None, altura_queda=None,
          monte=None, elevacao=None, adianta=0.3, **op):
    """Chuva de objetos que empilha dentro de um recipiente (ou no chão).
    objeto      "moeda" (metal), "cubo" (na cor de destaque), "bola", "icone" (ladrilho com logo; passar logos) ou
                "card" (thumbnail de vídeo 16:9: face escura, borda, título, play na cor de destaque; passar textos).
    quantidade  quantos caem. inicio/fim = janela (segundos da cena) em que eles soltam.
    recipiente  "pote" (vidro), "tigela" (cerâmica) ou "nenhum" (empilha no chão).
    logos       ["claude", "notion", ...] nomes de public/logos (só com objeto="icone").
    textos      títulos dos cards; repetem embaralhados com a semente.
    card        cores do card: {"face", "borda", "texto", "play", "aceso", "fonte"} (padrão: escuro + destaque do branding).
    ondas       [s, ...] segundos DA CENA em que cai um punhado (na batida); por_onda = quantos (número ou lista).
                Com ondas ou rajadas, quantidade/inicio/fim são ignorados.
    rajadas     [[de, ate, n], ...] janelas densas; caem em anel, sem enterrar o centro.
    heroi       {"texto", "quando", "x", "z", "giro", "intensidade"}: um card que cai sozinho, quase plano, no centro,
                com a borda acesa (cor "aceso") e uma luz de verdade que ilumina os vizinhos.
    golpes      [[s, x, z, forca], ...] algo pesado cai no monte e espalha (forca ~3 a 8).
    limpa       segundo DA CENA em que o chão abre: o monte cai e sai de quadro, a sombra some.
    espalha     raio do monte (padrão 2.4 no card). altura_queda = de onde soltam.
    monte       altura do monte no quadro (0 topo, 1 base; 0.72 = metade de baixo). elevacao = graus da câmera.
    adianta     solta isso antes do segundo pedido, pra o objeto ENCOSTAR no tempo (batida)."""
    extra = {"objeto": objeto, "quantidade": int(quantidade), "inicio": float(inicio), "fim": float(fim), "recipiente": recipiente,
             "adianta": float(adianta), "por_onda": por_onda}
    if logos:
        extra["logos"] = _logos(v, logos)
    for k, val in (("textos", textos), ("card", card), ("ondas", ondas), ("rajadas", rajadas), ("heroi", heroi), ("golpes", golpes),
                   ("limpa", limpa), ("espalha", espalha), ("altura_queda", altura_queda), ("monte", monte), ("elevacao", elevacao)):
        if val is not None:
            extra[k] = val
    return _peca(v, _comuns(v, "chuva", extra, **op))


def galton(v, bolinhas=220, fileiras=11, abre=0.4, curva=True, **op):
    """Tabuleiro de Galton: as bolinhas descem por pinos e formam a curva normal nas canaletas.
    bolinhas  quantas (120 a 400). fileiras = linhas de pinos (8 a 14).
    abre      segundo DA CENA em que a comporta do funil abre.
    curva     desenha a curva normal por cima quando as canaletas enchem.
    Velocidade padrão "auto": a curva fecha em ~70% do tempo depois de abrir. Cada bolinha sorteia (com semente) o lado
    em cada pino e uma mola fraca a guia; o choque é real e o resultado é sempre binomial."""
    op.setdefault("velocidade", "auto")
    extra = {"bolinhas": int(bolinhas), "fileiras": int(fileiras), "abre": float(abre), "curva": bool(curva)}
    return _peca(v, _comuns(v, "galton", extra, **op))


def _logos(v, nomes):
    """Copia as logos pedidas pro assets/fisica/logos/ e devolve os caminhos relativos."""
    out = []
    for n in nomes:
        orig = None
        for base in (STUDIO / "public" / "logos", STUDIO.parent / "studio" / "public" / "logos"):
            for cand in (f"{n}-color.svg", f"{n}.svg"):
                if (base / cand).exists():
                    orig = base / cand
                    break
            if orig:
                break
        if not orig:
            raise SystemExit(f"física: logo '{n}' não está em public/logos")
        _liga(orig, v.pasta / "assets" / "fisica" / "logos" / orig.name)
        out.append(f"assets/fisica/logos/{orig.name}")
    return out

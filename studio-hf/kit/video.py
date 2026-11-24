"""Montador do motor HyperFrames da skill motion-designer.

Um vídeo = uma pasta com `montar.py` (este Video + as cenas), `estilo.css` (o que é só deste vídeo)
e `anima.js` (o movimento que não vem das peças prontas). `python3 montar.py` escreve o `index.html`
(a composição HyperFrames), copia pra `assets/` só o que o vídeo usa e grava `video.json`
(formato, tamanho, duração) pro render e pra folha de conferência.

Formatos:
  editado     vídeo gravado com fala, editado inteiro. A orientação vem da edição (preparar.py olha o bruto):
              vertical   1080x1920  reels: câmera cortada embaixo, painel de motion no topo (0 a 900px),
                                    até 2 telas cheias, legenda, som de interface e trilha. Sai .mp4.
              horizontal 1920x1080  vídeo longo / YouTube: câmera no quadro inteiro, motion em tela cheia
                                    (cobre a câmera) ou por cima dela (cena sem fundo); legenda e trilha opcionais.
                                    Sai .mp4.
  overlay     1080x1920  só o motion, fundo TRANSPARENTE fora do painel. Sai .mov ProRes 4444 com alfa
                         (abre no Premiere/After/CapCut por cima do vídeo). Sem câmera, legenda nem som.
  horizontal  1920x1080  YouTube e publi. Sai .mp4.
"""
import html
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parent
STUDIO = KIT.parent
# onde procurar brutos, edições, trilhas, logos e sons: primeiro no studio-hf, depois no studio legado (Remotion)
PUBLICOS = [STUDIO / "public", STUDIO.parent / "studio" / "public"]
FORMATOS = {"editado": (1080, 1920), "overlay": (1080, 1920), "horizontal": (1920, 1080)}
TOPO = {"editado": 900, "overlay": 810}
DESLOC_CAMERA = 300
ALTURA_LEGENDA = {"div": 948, "peito": 1470, "cheio": 1600}
ALTURA_LEGENDA_H = 930  # editado horizontal: uma altura só, no terço de baixo
VOLUME_TRILHA = 0.14
MANTER = {"EDITOR", "DM", "A", "Z", "IA"}
# banco aprovado: só som de INTERFACE. Nomes antigos são redirecionados; whoosh/impacto/riser ficam mudos.
SONS = {"ui-pop": "pop-leve", "ui-clique": "click-select", "ui-notificacao": "pop-notificacao", "ui-mensagem": "msg-pop",
        "ui-digitando": "digitando-celular", "ui-clique-suave": "hf-click-soft", "ui-pop-grave": "hf-pop", "ui-tecla": "hf-key-press"}
REDIRECIONA = {"clique": "ui-clique", "pop": "ui-pop", "tecla1": "ui-tecla", "tecla2": "ui-tecla", "tecla3": "ui-tecla",
               "ding": "ui-notificacao", "notificacao": "ui-notificacao", "ilha": "ui-pop-grave", "tique": "ui-clique-suave",
               "whoosh": None, "swoosh": None, "impacto": None, "riser": None}
DUR_SOM = {"pop-leve": .18, "click-select": .35, "pop-notificacao": .3, "msg-pop": .6, "digitando-celular": 1.3,
           "hf-click-soft": .3, "hf-pop": .4, "hf-key-press": .25}
PESOS = {"Geist": (500, 600, 700), "Inter Tight": (600, 700, 800), "Geist Mono": (400, 500, 600)}


def acha(rel):
    """Primeiro caminho existente de `rel` nas pastas public (studio-hf e depois o studio legado)."""
    for p in PUBLICOS:
        if (p / rel).exists():
            return p / rel
    return None


def _funde(base, extra):
    out = dict(base)
    for k, v in extra.items():
        out[k] = _funde(base[k], v) if isinstance(v, dict) and isinstance(base.get(k), dict) else v
    return out


def carrega_branding(nome):
    """Carrega um branding: `apple` (neutro, no repositório) ou um pessoal de kit/brandings/pessoais/<nome>.json."""
    base = json.loads((KIT / "brandings" / "apple.json").read_text(encoding="utf-8"))
    if nome in (None, "apple", "geral"):
        return base
    arq = KIT / "brandings" / "pessoais" / f"{nome}.json"
    if not arq.exists():
        raise SystemExit(f"branding não encontrado: {arq} (crie a partir do LEIA.md da pasta)")
    b = _funde(base, json.loads(arq.read_text(encoding="utf-8")))
    b["nome"] = nome
    return b


def pasta_presets():
    """Onde moram os presets de estilo: EDICAO_PRESETS ou skill/edicao-video/presets do repositório."""
    return Path(os.environ.get("EDICAO_PRESETS", KIT.parents[1] / "skill" / "edicao-video" / "presets"))


def carrega_preset(nome):
    """Preset de estilo = TODO o gosto de um tipo de vídeo num lugar só (visual, legenda, voz, cor, som, densidade de motion,
    componentes próprios). Procura presets/<nome>/preset.json (público) e presets/pessoais/<nome>/preset.json (fora do Git).
    Contrato do arquivo: skill/edicao-video/presets/LEIA.md."""
    base = pasta_presets()
    for d in (base / nome, base / "pessoais" / nome):
        if (d / "preset.json").exists():
            p = json.loads((d / "preset.json").read_text(encoding="utf-8"))
            p["nome"], p["pasta"] = nome, str(d)
            return p
    tem = sorted(x.parent.name for x in base.glob("**/preset.json"))
    raise SystemExit(f"preset não encontrado: {nome} (existem: {', '.join(tem) or 'nenhum'}; contrato em {base / 'LEIA.md'})")


def _modulo_do_preset(pasta):
    """Carrega presets/<nome>/componentes.py (peças próprias do preset) como módulo; None se o preset não tiver."""
    arq = Path(pasta) / "componentes.py"
    if not arq.exists():
        return None
    import importlib.util
    spec = importlib.util.spec_from_file_location(f"preset_{Path(pasta).name.replace('-', '_')}", arq)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _liga(orig, dest):
    """Põe `orig` em `dest` sem duplicar disco quando dá (hardlink); senão copia. Funciona em Windows."""
    orig, dest = Path(orig), Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        a, b = orig.stat(), dest.stat()
        if a.st_size == b.st_size and int(a.st_mtime) <= int(b.st_mtime):
            return
        dest.unlink()
    try:
        os.link(orig, dest)
    except OSError:
        shutil.copy2(orig, dest)


def _claro(cor):
    m = re.fullmatch(r"#([0-9a-fA-F]{6})", cor.strip())
    if not m:
        return True
    r, g, b = (int(m.group(1)[i:i + 2], 16) for i in (0, 2, 4))
    return (r * 299 + g * 587 + b * 114) / 1000 > 136


class Video:
    def __init__(self, arquivo, formato="editado", edicao=None, branding=None, destaque=None, destaque_escuro=None,
                 modos=None, manter=(), sem_legenda=(), max_palavras=None, legenda=None, som=None,
                 trilha=None, trilha_inicio=0, trilha_volume=None, duracao=None, palavras=None,
                 brilho=None, bruto=None, orientacao=None, preset=None):
        """arquivo = __file__ do montar.py. edicao = id gerado por motor/preparar.py (public/edicoes/<id>.json).
        modos = altura da legenda por fala ("div" abaixo da divisa, "peito", "cheio" embaixo na tela cheia).
        manter = palavras que ficam em MAIÚSCULA na legenda (CTA, siglas). sem_legenda = índices de falas sem legenda
        (texto que já está na tela não ganha legenda repetida). overlay/horizontal: passe duracao (s) e, se quiser
        sincronizar pela fala, palavras = caminho do JSON de motor/transcrever.py.
        orientacao = "vertical" | "horizontal" força o editado; sem ela, vale a do preparar.py (que olha o bruto)."""
        if formato not in FORMATOS:
            raise SystemExit(f"formato desconhecido: {formato} (use editado, overlay ou horizontal)")
        self.pasta = Path(arquivo).resolve().parent
        self.formato = formato
        self.larg, self.alt = FORMATOS[formato]
        self.fps = 30
        # preset de estilo: dá o padrão de tudo que o vídeo não disser na mão (argumento explícito sempre vence o preset)
        self.preset = carrega_preset(preset) if preset else None
        pv = self.preset or {}
        self.b = carrega_branding(branding or pv.get("branding") or "apple")
        if pv.get("visual"):
            self.b = _funde(self.b, pv["visual"])
        pl = pv.get("legenda", {})
        if legenda is None and "ligada" in pl:
            legenda = pl["ligada"]
        max_palavras = max_palavras or pl.get("max_palavras", 3)
        if trilha_volume is None:
            trilha_volume = pv.get("som", {}).get("trilha_volume", VOLUME_TRILHA)
        destaque = destaque or pv.get("destaque")
        self.C = _modulo_do_preset(pv["pasta"]) if self.preset else None  # peças próprias do preset: v.C.<peca>(...)
        if destaque:
            self.b["cor"]["destaque"] = destaque
            self.b["cor"]["destaqueEscuro"] = destaque_escuro or destaque
        self.claro = _claro(self.b["cor"]["fundo"])
        self.topo = TOPO.get(formato, self.alt)
        self.deitado = False
        self.som_ligado = (formato == "editado") if som is None else som
        self._legenda_pedida = legenda
        self.modos, self.manter, self.sem_legenda, self.max_palavras = modos or [], set(manter), set(sem_legenda), max_palavras
        self.trilha, self.trilha_inicio, self.trilha_volume = trilha, trilha_inicio, trilha_volume
        if formato != "overlay" and not trilha and pv.get("som", {}).get("trilha") == "sempre":
            # 2026-11-24: trilha é inegociável no preset que pede "sempre" (bem baixa, um detalhe); falha antes de montar
            raise SystemExit(f"o preset {pv['nome']} exige trilha (som.trilha = sempre): passe trilha=\"<slug>\" no Video(...); "
                             "escolha em public/trilhas/CATALOGO.md sem repetir trilha do mesmo lote")
        self._brilho_pedido = brilho
        self.segs, self.words, self.edicao, self.bruto = [], [], edicao, None
        if edicao:
            arq = acha(f"edicoes/{edicao}.json")
            if not arq:
                raise SystemExit(f"edição não encontrada: public/edicoes/{edicao}.json (rode motor/preparar.py {edicao} <bruto> <cortes.json>)")
            e = json.loads(arq.read_text(encoding="utf-8"))
            self.segs, self.words = e["segs"], e["words"]
            if formato == "editado":
                self.deitado = (orientacao or e.get("orientacao", "vertical")) == "horizontal"
            self.bruto = Path(bruto) if bruto else acha(f"brutos/{edicao}.mp4")
            if formato == "editado" and not self.bruto:
                raise SystemExit(f"bruto não encontrado: public/brutos/{edicao}.mp4")
        if formato == "editado" and orientacao and not edicao:
            self.deitado = orientacao == "horizontal"
        if self.deitado:  # editado horizontal: quadro 16:9, câmera inteira, painel transparente por cima
            self.larg, self.alt, self.topo = 1920, 1080, 1080
        self.com_legenda = (formato == "editado" and not self.deitado) if legenda is None else legenda
        self.brilho = (not self.deitado) if brilho is None else brilho
        if palavras:  # overlay sincronizado: [{p, ini, fim}] do transcrever.py
            self.words = [{"w": x["p"], "t": x["ini"], "seg": 0} for x in json.loads(Path(palavras).read_text(encoding="utf-8"))]
        self.S = [(s["start"], s["end"]) for s in self.segs]
        if duracao is not None:
            self.DUR = round(float(duracao), 2)
        elif self.segs:
            self.DUR = round(self.segs[-1]["end"] + 0.05, 2)
        else:
            raise SystemExit("sem edição: passe duracao=<segundos> (no overlay, a duração EXATA do vídeo gravado)")
        self.T, self._cenas, self._cheias, self._soltos, self._sons, self._audios, self._zooms, self._trocas = {}, [], [], [], [], [], [], []
        self._faixas_cheias = []  # (de, ate) das telas cheias: no horizontal a legenda escurece em cima delas
        self._css_extra, self._js_extra = [], []  # camada de um FORMATO (ex.: kit/mascote.py), entra entre o kit e o projeto
        if self.preset:  # estilo.css e componentes.js do preset entram sozinhos, entre o kit e o projeto
            for nome_arq, lista in (("estilo.css", self._css_extra), ("componentes.js", self._js_extra)):
                arq = Path(self.preset["pasta"]) / nome_arq
                if arq.exists():
                    lista.append(arq.read_text(encoding="utf-8"))
            if self.C and hasattr(self.C, "ao_abrir"):
                self.C.ao_abrir(self)

    # ---------- tempo ----------
    def W(self, palavra, fala=None, n=1):
        """Segundo da n-ésima vez que a palavra é falada (opcionalmente dentro de uma fala).
        Sincronia da doutrina: a ação da tela acontece NA palavra que ela ilustra."""
        k, alvo = 0, palavra.lower()
        for w in self.words:
            if re.sub(r"[,.!?]+$", "", w["w"]).lower() == alvo and (fala is None or w["seg"] == fala):
                k += 1
                if k == n:
                    return w["t"]
        raise KeyError(f"palavra não encontrada: {palavra}" + (f" (fala {fala})" if fala is not None else ""))

    def batidas(self, trilha=None, js=True):
        """Ritmo da trilha no tempo do vídeo (módulo batida): R.b(n), R.forte(n), R.perto(t), R.plano([...]), R.impactos().
        Põe const B + batida()/forte()/naBatida()/pulsoNaBatida() no anima.js. Doc: doutrina/modulos/batida.md."""
        from .modulos.batida.ritmo import Ritmo
        return Ritmo.do_video(self, trilha=trilha, js=js)

    def tempos(self, **kw):
        """Dá nome aos momentos (vão pro anima.js como T.nome)."""
        self.T.update({k: round(float(v), 3) for k, v in kw.items()})
        return self.T

    # ---------- cenas ----------
    def _clip(self, cid, de, ate, inner, cls, sem_saida):
        ex = " data-sem-saida" if sem_saida else ""
        return (f'<div id="{cid}" class="clip {cls}" data-start="{round(de, 2)}" data-duration="{round(ate - de, 2)}" '
                f'data-track-index="2"{ex}><div class="stage">{inner}</div></div>')

    def cena(self, cid, de, ate, conteudo, zoom=None, sem_saida=False, cls=""):
        """Cena do painel (topo no reels, quadro inteiro no 16:9). zoom = (origem, quando, volta ou None, escala):
        câmera aproxima no ponto da ação (escala 1,14 a 1,2) e volta a 1 antes da próxima."""
        self._cenas.append(self._clip(cid, de, ate, conteudo, f"scene {cls}".strip(), sem_saida))
        if zoom:
            self._zooms.append([f"#{cid} .stage", zoom[0], round(zoom[1], 3), None if zoom[2] is None else round(zoom[2], 3), zoom[3] if len(zoom) > 3 else 1.15])

    def tela_cheia(self, cid, de, ate, conteudo, zoom=None, sem_saida=False, cls=""):
        """Trecho em tela cheia (o motion cobre a câmera; a fala continua). Regra: até 2 por reels (no horizontal,
        onde o motion explica algo; a câmera cheia sem motion é o padrão do vídeo longo)."""
        self._cheias.append(self._clip(cid, de, ate, conteudo, f"scene full {cls}".strip(), sem_saida))
        self._faixas_cheias.append((de, ate))
        if zoom:
            self._zooms.append([f"#{cid} .stage", zoom[0], round(zoom[1], 3), None if zoom[2] is None else round(zoom[2], 3), zoom[3] if len(zoom) > 3 else 1.15])

    def solto(self, conteudo):
        """HTML direto na raiz da composição (por cima do painel e da câmera). Use com parcimônia."""
        self._soltos.append(conteudo)

    def extra(self, css="", js=""):
        """CSS e JS de um formato reaproveitável (kit/mascote.py). O CSS entra depois do kit.css e antes do estilo.css
        do vídeo; o JS entra depois do kit.js e antes do anima.js (já enxerga tl, M, mola, $$)."""
        if css:
            self._css_extra.append(css)
        if js:
            self._js_extra.append(js)

    def trocas(self, lista):
        """Overlay: [(segundo, "topo" | "cheio"), ...]. O painel troca de altura com mola; fora dele é transparente."""
        self._trocas = [[round(t, 3), m] for t, m in lista]

    # ---------- som ----------
    def som(self, nome, t, volume=0.2):
        """Efeito de INTERFACE (banco ui-*), colado no instante da ação. Volume máximo 0,3."""
        nome = REDIRECIONA.get(nome, nome)
        if nome is None or not self.som_ligado:
            return
        arq = SONS.get(nome, nome)
        self._sons.append((round(float(t), 2), arq, min(float(volume), 0.3)))

    def audio(self, src, t, dur, volume=1.0, inicio=0):
        """Áudio qualquer do projeto (caminho relativo à pasta do vídeo), ex.: narração num 16:9."""
        self._audios.append((src, round(t, 2), round(dur, 2), volume, inicio))

    # ---------- legenda ----------
    def _legendas(self):
        fixo = MANTER | self.manter
        grupos, atual = [], []
        for i, w in enumerate(self.words):
            atual.append(w)
            prox = self.words[i + 1] if i + 1 < len(self.words) else None
            if len(atual) == self.max_palavras or re.search(r"[,.!?]$", w["w"]) or prox is None or prox["seg"] != w["seg"]:
                grupos.append(atual)
                atual = []
        out = []
        for gi, g in enumerate(grupos):
            si = g[0]["seg"]
            if si in self.sem_legenda:
                continue
            fala = self.segs[si]
            prox = grupos[gi + 1][0]["t"] if gi + 1 < len(grupos) else self.segs[-1]["end"]
            ps = [re.sub(r"[,.]$", "", x["w"]) for x in g]
            txt = " ".join(p if re.sub(r"[^A-Za-zÀ-ú]", "", p) in fixo else p.lower() for p in ps)
            de, ate = g[0]["t"], min(prox, fala["end"] + 0.25)
            modo = self.modos[si] if si < len(self.modos) else "div"
            out.append({"id": f"cap{gi}", "t": round(de, 2), "d": round(max(0.2, ate - de), 2), "txt": txt, "modo": modo})
        return out

    def _escura(self, c):
        """Legenda escura quando cai em cima de fundo claro: no vertical, nas falas marcadas "cheio";
        no horizontal, quando o começo dela está dentro de uma tela cheia."""
        if not self.claro:
            return False
        if self.deitado:
            return any(de <= c["t"] < ate for de, ate in self._faixas_cheias)
        return c["modo"] == "cheio"

    # ---------- montagem ----------
    def _fontes(self, familias, assets):
        faces = []
        for fam in familias:
            slug = fam.lower().replace(" ", "-")
            base = STUDIO / "node_modules" / "@fontsource" / slug / "files"
            if not base.exists():
                print(f"  ! fonte '{fam}' não instalada (cd studio-hf && npm install @fontsource/{slug}); caiu na fonte do sistema", file=sys.stderr)
                continue
            do_preset = ((self.preset or {}).get("fontes") or {}).get(fam, {})  # {"pesos": [...], "italico": [...]}
            pedidos = [(peso, "normal") for peso in do_preset.get("pesos", PESOS.get(fam, (400, 500, 600, 700)))] + [(peso, "italic") for peso in do_preset.get("italico", ())]
            for peso, estilo in pedidos:
                arq = base / f"{slug}-latin-{peso}-{estilo}.woff2"
                if arq.exists():
                    _liga(arq, assets / "fontes" / arq.name)
                    faces.append(f'@font-face {{ font-family:"{fam}"; font-weight:{peso}; font-style:{estilo}; src:url(assets/fontes/{arq.name}) format("woff2"); }}')
                else:
                    print(f"  ! fonte '{fam}' {peso} {estilo} não existe em @fontsource/{slug}", file=sys.stderr)
        return "\n".join(faces)

    def _trilha(self, assets):
        orig = acha(f"trilhas/{self.trilha}.mp3")
        if not orig:
            raise SystemExit(f"trilha não encontrada: public/trilhas/{self.trilha}.mp3 (entre com motor/trilha.py)")
        dest, chave = assets / "trilha.mp3", assets / "trilha.txt"
        k = f"{self.trilha}|{self.trilha_inicio}|{self.DUR}|{orig.stat().st_mtime_ns}"
        if not (dest.exists() and chave.exists() and chave.read_text() == k):
            fo = max(0, self.DUR - 1.5)  # entra com fade de 0,6s, sai com fade de 1,5s; o volume fica no data-volume
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(self.trilha_inicio), "-t", str(self.DUR), "-i", str(orig),
                            "-af", f"afade=t=in:d=0.6,afade=t=out:st={fo:.2f}:d=1.5", "-ar", "48000", "-b:a", "192k", str(dest)], check=True)
            chave.write_text(k)
        return f'<audio id="trilha" src="assets/trilha.mp3" data-start="0" data-duration="{self.DUR}" data-track-index="20" data-volume="{self.trilha_volume}"></audio>'

    def montar(self):
        assets = self.pasta / "assets"
        assets.mkdir(exist_ok=True)
        avisos, media_v, media_a = [], [], []
        if len(self._cheias) > 2 and self.formato == "editado" and not self.deitado:
            avisos.append(f"{len(self._cheias)} telas cheias (a regra é até 2 por reels)")

        # câmera: a imagem do último corte vai até o fim da composição; o som para no fim da fala
        if self.formato == "editado":
            _liga(self.bruto, assets / "bruto.mp4")
            for i, s in enumerate(self.segs):
                d = round(s["end"] - s["start"] - 0.02, 3)
                dv = round((self.DUR if i == len(self.segs) - 1 else s["end"]) - s["start"], 3)
                media_v.append(f'<video id="v{i}" class="clip cam-shot" src="assets/bruto.mp4" data-start="{s["start"]}" data-duration="{dv}" data-media-start="{s["media_start"]}" data-track-index="0" muted playsinline></video>')
                media_a.append(f'<audio id="a{i}" src="assets/bruto.mp4" data-start="{s["start"]}" data-duration="{d}" data-media-start="{s["media_start"]}" data-track-index="10" data-volume="1"></audio>')

        corpo = "\n".join(self._cenas + self._cheias + self._soltos)
        # sons declarados pelas peças: data-som="nome@segundo@volume"
        for nome, t, vol in re.findall(r'data-som="([\w-]+)@([\d.]+)@([\d.]+)"', corpo):
            self.som(nome, float(t), float(vol))
        for k, (t, arq, vol) in enumerate(sorted(self._sons)):
            orig = acha(f"sfx/ui/{arq}.mp3")
            if not orig:
                avisos.append(f"som '{arq}' não está em public/sfx/ui (rode instalar.sh); ficou mudo")
                continue
            _liga(orig, assets / "sfx" / f"{arq}.mp3")
            d = min(DUR_SOM.get(arq, 0.5), round(self.DUR - t, 2))
            if d > 0.02:
                media_a.append(f'<audio id="sfx{k}" src="assets/sfx/{arq}.mp3" data-start="{t}" data-duration="{d}" data-track-index="{11 + k % 4}" data-volume="{vol}"></audio>')
        for k, (src, t, d, vol, ini) in enumerate(self._audios):
            media_a.append(f'<audio id="aud{k}" src="{src}" data-start="{t}" data-duration="{d}" data-media-start="{ini}" data-track-index="{16 + k % 3}" data-volume="{vol}"></audio>')
        if self.trilha and self.formato != "overlay":
            media_a.append(self._trilha(assets))

        caps = self._legendas() if self.com_legenda and self.words and self.segs else []
        cap_html = "\n".join(
            f'<div id="{c["id"]}" class="clip cap{" escura" if self._escura(c) else ""}" data-start="{c["t"]}" data-duration="{c["d"]}" '
            f'data-track-index="5" style="top:{ALTURA_LEGENDA_H if self.deitado else ALTURA_LEGENDA[c["modo"]]}px"><span>{html.escape(c["txt"])}</span></div>' for c in caps)

        # logos usadas: copia só elas
        css_proj = (self.pasta / "estilo.css").read_text(encoding="utf-8") if (self.pasta / "estilo.css").exists() else ""
        js_proj = (self.pasta / "anima.js").read_text(encoding="utf-8") if (self.pasta / "anima.js").exists() else ""
        for nome in sorted(set(re.findall(r"assets/logos/([\w.-]+?)\.svg", corpo + css_proj))):
            orig = acha(f"logos/{nome}.svg")
            if orig:
                _liga(orig, assets / "logos" / f"{nome}.svg")
            else:
                avisos.append(f"logo '{nome}' não está em public/logos (baixe a oficial; nunca desenhar à mão)")
        for arq in sorted(set(re.findall(r'(?:src="|url\()(midia/[^")]+)', corpo + css_proj))):
            if not (self.pasta / arq).exists():
                avisos.append(f"mídia do projeto não encontrada: {arq}")

        c, f = self.b["cor"], self.b["fonte"]
        familias = list(dict.fromkeys(["Geist", f["texto"], f["display"], f.get("numero", "Inter Tight"), f.get("mono", "Geist Mono")] + list(((self.preset or {}).get("fontes") or {}))))
        faces = self._fontes(familias, assets)
        r, sb = self.b["raio"], self.b["sombra"]
        variaveis = (f'--bg:{c["fundo"]}; --sup:{c["superficie"]}; --agr:{c["superficieAgrupada"]}; --fg:{c["tinta"]}; --mut:{c["tintaSecundaria"]}; --sep:{c["separador"]}; '
                     f'--dest:{c["destaque"]}; --dest-esc:{c["destaqueEscuro"]}; --ok:{c["sucesso"]}; --sobre-dest:{c["sobreDestaque"]}; '
                     f'--f-texto:"{f["texto"]}", sans-serif; --f-display:"{f["display"]}", sans-serif; --f-num:"{f.get("numero", "Inter Tight")}", sans-serif; --f-mono:"{f.get("mono", "Geist Mono")}", monospace; '
                     f'--r-tela:{r["tela"]}px; --r-card:{r["card"]}px; --r-controle:{r["controle"]}px; --r-celula:{r["celula"]}px; '
                     f'--sombra-aparelho:{sb["aparelho"]}; --sombra-card:{sb["card"]}; --sombra-flut:{sb["flutuante"]}; --topo:{self.topo}px; --cam-y:{DESLOC_CAMERA}px;')

        gsap = STUDIO / "node_modules" / "gsap" / "dist" / "gsap.min.js"
        if gsap.exists():  # GSAP local: o render não depende de internet
            _liga(gsap, assets / "gsap.min.js")
            gsap_src = "assets/gsap.min.js"
        else:
            gsap_src = "https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"

        trocas = self._trocas or ([[0, "topo"]] if self.formato == "overlay" else [])
        D = {"S": self.S, "T": self.T, "dur": self.DUR, "fps": self.fps, "formato": self.formato, "zooms": self._zooms,
             "trocas": trocas, "topo": self.topo, "alt": self.alt}
        painel_ini = f' style="height:{self.alt if trocas and trocas[0][1] == "cheio" else self.topo}px"' if self.formato == "overlay" else ""
        glow = '<div class="glow pglow"></div>' if self.brilho else ""
        cam = f'<div id="cam">\n{chr(10).join(media_v)}\n</div>' if media_v else ""
        orient = "landscape" if self.larg > self.alt else "portrait"
        page = f'''<!doctype html>
<html lang="pt-BR" data-resolution="{orient}">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width={self.larg}, height={self.alt}" />
<script src="{gsap_src}"></script>
<style>
{faces}
#root {{ {variaveis} }}
{(KIT / "kit.css").read_text(encoding="utf-8")}
{chr(10).join(self._css_extra)}
{css_proj}
</style>
</head>
<body>
<div id="root" class="{self.formato}{" deitado" if self.deitado else ""}{" claro" if self.claro else " escuro"}" data-composition-id="main" data-start="0" data-duration="{self.DUR}" data-width="{self.larg}" data-height="{self.alt}">
{cam}
<div id="panel"{painel_ini}>
{glow}
{chr(10).join(self._cenas)}
</div>
{chr(10).join(self._cheias)}
{chr(10).join(self._soltos)}
{cap_html}
{chr(10).join(media_a)}
</div>
<script>
const D = {json.dumps(D, ensure_ascii=False)};
{(KIT / "kit.js").read_text(encoding="utf-8")}
(D.zooms || []).forEach(z => zoom(z[0], z[1], z[2], z[3], z[4]));
{chr(10).join(self._js_extra)}
{js_proj}
tl.seek(0);
window.__timelines["main"] = tl;
</script>
</body>
</html>
'''
        (self.pasta / "index.html").write_text(page, encoding="utf-8")
        meta = {"formato": self.formato, "orientacao": "horizontal" if self.larg > self.alt else "vertical", "largura": self.larg, "altura": self.alt, "duracao": self.DUR, "fps": self.fps,
                "saida": "mov" if self.formato == "overlay" else "mp4", "edicao": self.edicao, "branding": self.b["nome"], "trilha": self.trilha, "preset": self.preset["nome"] if self.preset else None}
        (self.pasta / "video.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"ok · {self.pasta.name} · {self.formato}{' horizontal' if self.deitado else ''} {self.larg}x{self.alt} · {self.DUR}s · {len(self._cenas)} cenas + {len(self._cheias)} telas cheias · "
              f"{len(caps)} legendas · {len(self._sons)} sons" + (f" · trilha {self.trilha}" if self.trilha and self.formato != "overlay" else ""))
        for a in avisos:
            print(f"  ! {a}", file=sys.stderr)
        return self.pasta / "index.html"

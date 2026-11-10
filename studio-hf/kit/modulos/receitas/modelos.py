"""Receitas IMPLEMENTADAS como modelo (HTML genérico; movimento em receitas.js, visual em receitas.css).

    from kit.modulos.receitas import modelos as RC
    RC.usar(v)                                   # injeta receitas.css + receitas.js (uma vez por vídeo)
    v.cena("heroi", de, ate, RC.revelacao_heroi(meu_html, cenas, largura=1240, altura=720, macros=[...], R=R)
                             + RC.trio_recursos([...], em=[...], fecha=...), sem_saida=True)

Tudo usa as variáveis do branding (--bg, --sup, --fg, --mut, --dest...): troca de marca não mexe aqui.
Os tempos vêm do plano da receita (catalogo.plano) em segundos do vídeo; R (Ritmo) opcional encaixa as trocas
internas nos tempos fortes.
"""
import html as _html
import json as _json
from pathlib import Path

AQUI = Path(__file__).resolve().parent


def usar(v):
    """Põe o CSS e o JS das receitas na composição (depois do kit, antes do estilo.css/anima.js do vídeo)."""
    if getattr(v, "_receitas_ok", False):
        return
    v.extra(css=(AQUI / "receitas.css").read_text(encoding="utf-8"), js=(AQUI / "receitas.js").read_text(encoding="utf-8"))
    v._receitas_ok = True


def _t(x):
    return round(float(x), 3)


def ambiente(grao=True, cone=True):
    """Ambiente escuro com luz (nasce antes do objeto): poço de luz de cima, atmosfera desfocada, vinheta e grão.
    Vai como primeiro filho da cena; o fundo da cena continua sendo o --bg do branding."""
    return ('<div class="rc-amb">'
            + ('<div class="rc-cone"></div>' if cone else "")
            + '<div class="rc-atmos a1"></div><div class="rc-atmos a2"></div>'
            + '<div class="rc-vinheta"></div>' + ('<div class="rc-grao"></div>' if grao else "") + '</div>')


def revelacao_heroi(heroi, cenas, largura=1200, altura=700, macros=((30, 30, 2.4), (72, 62, 2.2)), R=None,
                    linha=None, linha_em=None, brilho_em=None, raio=None, ambiente_junto=True, grao=True):
    """Receita `revelacao-heroi`: antecipação em macro (detalhes do herói no escuro, um por tempo forte) →
    revelação NO drop (câmera recua do macro pro herói inteiro, luz acende, um quique só) → segura (brilho
    especular passa uma vez, `linha` entra por máscara).
      heroi   HTML do herói (janela de app, celular, card, produto), com o tamanho largura x altura.
      cenas   {"antecipacao": (de, ate), "revelacao": (de, ate), "segura": (de, ate)} (catalogo.plano).
      macros  [(x%, y%, escala), ...] pontos do herói que a câmera mostra antes do drop. A troca acontece nos
              tempos fortes da antecipação (com R) ou em partes iguais (sem R).
      linha   HTML curto (benefício em até 6 palavras) que entra por máscara na segura; linha_em = segundo.
      grao    False quando o módulo luz estiver ligado (luz.liga já põe grão; dobrar suja).
    """
    a0, a1 = cenas["antecipacao"]
    r0 = cenas["revelacao"][0]
    s0, s1 = cenas["segura"]
    if R is not None:
        trocas = [a0] + [t for t in R.entre(a0 + 0.1, a1 - 0.1, "forte")]
    else:
        trocas = [a0 + i * (a1 - a0) / len(macros) for i in range(len(macros))]
    ms = [[x, y, s, _t(trocas[i % len(trocas)] if i < len(trocas) else trocas[-1])] for i, (x, y, s) in enumerate(macros[:max(1, len(trocas))])]
    if linha_em is None:
        linha_em = (R.depois(s0 + 0.05) if R is not None else s0 + 0.5) or s0 + 0.5
    if brilho_em is None:
        brilho_em = r0 + 0.35
    raio_css = f"border-radius:{raio}px;" if raio is not None else ""
    lin = (f'<div class="rc-linha" data-layout-allow-occlusion><div class="rc-linha-in">{linha}</div></div>' if linha else "")
    return (f'<div class="rc-palco" data-rc="heroi" data-ant="{_t(a0)},{_t(a1)}" data-rev="{_t(r0)}" data-seg="{_t(s0)},{_t(s1)}" '
            f"data-macros='{_json.dumps(ms)}' data-linha-em=\"{_t(linha_em)}\" data-brilho-em=\"{_t(brilho_em)}\">"
            + (ambiente(grao=grao) if ambiente_junto else "")
            + '<div class="rc-flash"></div>'
            + f'<div class="rc-cam" data-layout-allow-overflow style="width:{largura}px;height:{altura}px">'
            + f'<div class="rc-sombra"></div>'
            + f'<div class="rc-h" style="width:{largura}px;height:{altura}px;{raio_css}"><div class="rc-h-in">{heroi}</div>'
            + '<div class="rc-sheen"></div><div class="rc-borda"></div></div></div>'
            + lin + '</div>')


def trio_recursos(itens, em, fecha=None, posicoes=((-560, -250), (600, -10), (-470, 255)), recua=0.86, destaque=None):
    """Receita `trio-recursos`: 3 recursos NASCEM do herói (um por batida), um aceso por vez, e voltam pra ele.
      itens     [(icone_html, "2 a 3 palavras"), ...] (até 4). Ícone = SVG de traço ou P.logo(...) oficial.
      em        [segundo de cada um] (na batida: R.plano ou R.entre(de, ate)).
      fecha     segundo em que voltam pro herói (None = ficam).
      posicoes  [(x, y)] em px a partir do centro do palco; os cards ficam POR CIMA da borda do herói (profundidade).
      recua     escala do herói enquanto os recursos estão na tela (abre espaço sem tirar ele de cena).
      destaque  [segundo em que cada um acende] (padrão: quando ele chega).
    Coloque DENTRO da mesma cena da revelacao_heroi (o herói recua e os cards saem dele)."""
    destaque = destaque or em
    cards = []
    for i, ((ic, txt), (x, y)) in enumerate(zip(itens, posicoes)):
        cards.append(f'<div class="rc-item" data-em="{_t(em[i])}" data-acende="{_t(destaque[i])}" data-x="{x}" data-y="{y}">'
                     f'<div class="rc-item-in"><i class="rc-ic">{ic}</i><span data-layout-allow-overlap>{_html.escape(txt)}</span></div></div>')
    f = f' data-fecha="{_t(fecha)}"' if fecha is not None else ""
    return f'<div class="rc-trio" data-rc="trio" data-recua="{recua}"{f}>' + "".join(cards) + "</div>"


# ícones de traço genéricos (24x24, stroke=currentColor) pra recurso sem logo oficial
ICONES = {
    "check": '<path d="M5 12.5l4.2 4.2L19 7"/>',
    "grafico": '<path d="M4 19V5"/><path d="M4 19h16"/><path d="M7 15l4-4 3 3 5-6"/>',
    "sino": '<path d="M6 16V11a6 6 0 1112 0v5l1.5 2h-15z"/><path d="M10 20.5a2 2 0 004 0"/>',
    "raio": '<path d="M13 3L5 13.5h6L10 21l8-10.5h-6z"/>',
    "cadeado": '<rect x="5" y="10.5" width="14" height="10" rx="2.5"/><path d="M8 10.5V8a4 4 0 118 0v2.5"/>',
    "relogio": '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>',
    "sync": '<path d="M19.5 8.5A8 8 0 006 6.3L4.5 8"/><path d="M4.5 4v4h4"/><path d="M4.5 15.5A8 8 0 0018 17.7l1.5-1.7"/><path d="M19.5 20v-4h-4"/>',
    "estrela": '<path d="M12 3.8l2.5 5.2 5.7.8-4.1 4 1 5.6L12 16.7l-5.1 2.7 1-5.6-4.1-4 5.7-.8z"/>',
}


def icone(nome):
    return f'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">{ICONES[nome]}</svg>'

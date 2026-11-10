"""Catálogo de RECEITAS de vídeo de lançamento e promo, cena a cena, com duração em BATIDAS.

Receita fechada em vez de inventar a estrutura a cada pedido (ideia do video-shotcraft, Apache-2.0: cartas de plano,
arco de energia de promo e regras de ritmo; reescrito e adaptado ao kit, ver NOTICE). Esta lista é a FONTE: o
catálogo em `referencias/modulos/receitas.md` sai daqui (`python3 catalogo.py --md`).

Uso no montar.py:
    from kit.modulos.receitas.catalogo import RECEITAS, plano
    cenas = plano("revelacao-heroi", R, de=R.forte(0))   # R = Ritmo.do_video(v); {papel: (de, ate)} nas batidas

Cada cena: papel, batidas (duração), energia (baixa | media | alta | pico), o que se vê, ação herói, onde cai na
música (sinc) e os módulos que ajudam. Batidas a 120 BPM: 4 batidas = 2 s; a 90 BPM: 4 batidas = 2,7 s.
Sem trilha (ou trilha sem pulso): vale a mesma receita com 1 batida = 0,5 s.
"""
from dataclasses import dataclass, field


@dataclass
class Cena:
    papel: str
    batidas: float
    energia: str
    ve: str
    heroi: str
    sinc: str
    modulos: tuple = ()


@dataclass
class Receita:
    slug: str
    nome: str
    quando: str
    nao: str
    cenas: list
    implementada: str = ""          # função em modelos.py, quando existe
    carta: str = ""                 # cartas do shotcraft que inspiraram (pra quem quiser estudar o original)
    notas: list = field(default_factory=list)

    @property
    def batidas(self):
        return sum(c.batidas for c in self.cenas)


C = Cena
RECEITAS = {r.slug: r for r in [
    Receita("revelacao-heroi", "Revelação do herói",
            "lançamento de UM produto, recurso ou tela; trilha com drop ou subida clara",
            "lista de recursos (use trio-recursos); vídeo sem trilha forte; fala contínua por cima",
            [C("antecipacao", 8, "baixa", "macro do herói no escuro, luz de recorte varrendo; 2 detalhes diferentes",
               "o detalhe que só o produto tem (o número, a curva, o botão)", "troca de detalhe no tempo forte; nada no contratempo", ("luz", "estilos")),
             C("revelacao", 4, "pico", "câmera recua do macro pro herói inteiro, que assenta com um único quique",
               "o herói inteiro, grande, no centro", "impacto NO drop (único impacto de quadro inteiro da receita)", ("luz", "tres")),
             C("segura", 4, "alta", "herói parado e legível, um brilho especular passa uma vez; nome entra por máscara",
               "ler o produto", "nome no 3º tempo; nada pulsando", ("luz",))],
            implementada="revelacao_heroi", carta="spotlight-hero-card, crash-zoom-punch, light-play-moves (sheen)",
            notas=["A antecipação nunca mostra o herói inteiro: o drop é a primeira vez.",
                   "Sem drop na trilha: Ritmo.inicio_para(trilha, alvo, 'forte', n) e o impacto vai num tempo forte de energia alta."]),
    Receita("trio-recursos", "Trio de recursos",
            "mostrar 3 recursos de um produto já apresentado, rápido e com hierarquia",
            "mais de 3 recursos (use grade-recursos); recurso que precisa de demonstração (use demo-fluxo)",
            [C("nascem", 3, "alta", "os 3 recursos saem do herói, um por batida, cada um com ícone real e 2 a 3 palavras",
               "o recurso da vez (os outros já assentados, menores)", "um por batida a partir do tempo forte", ("estilos",)),
             C("destaque", 3, "alta", "câmera passeia: cada recurso cresce e acende quando é o da vez",
               "um recurso aceso por vez", "troca de destaque na batida", ()),
             C("fecha", 2, "alta", "os 3 voltam pro herói (ou viram a próxima cena)", "o herói de novo",
               "volta no tempo forte seguinte", ())],
            implementada="trio_recursos", carta="doc-park-left-pill-deal, card-stack, list-reveal",
            notas=["Entradas diferentes por recurso ou a mesma nascendo do herói: nunca 3 fades iguais (A2).",
                   "Texto do recurso ≥ 5% da altura do quadro (54 px em 1080p)."]),
    Receita("antes-depois", "Antes e depois",
            "transformação visível: foto, layout, código, planilha, áudio",
            "quando a diferença não aparece em 1 quadro parado",
            [C("antes", 4, "media", "o ANTES inteiro, cru, um pouco sem cor", "o problema legível", "entra no tempo forte", ("estilos",)),
             C("varredura", 4, "alta", "o divisor cruza a tela: rápido no começo, devagar no fim; o DEPOIS revela por trás",
               "a linha do divisor", "começa no tempo forte, assenta no próximo", ("luz",)),
             C("depois", 4, "alta", "o DEPOIS inteiro, com um detalhe aproximado", "o ganho", "zoom no detalhe no 3º tempo", ())],
            carta="before-after-slider-scrub"),
    Receita("contagem", "Contagem regressiva",
            "lançamento com data, abertura de evento, vinheta de estreia",
            "promo de produto sem data (vira enfeite)",
            [C("numeros", 6, "media", "3, 2, 1 gigantes, um por batida (ou um por compasso em trilha lenta), cada um saindo diferente",
               "o número da vez", "um número por batida; o último puxa a respiração", ("estilos", "fisica")),
             C("respira", 2, "baixa", "meio segundo de quase nada: luz apagando", "o vazio antes", "no respiro da trilha, se houver", ("luz",)),
             C("estreia", 4, "pico", "o produto ou a data explode na tela", "o que estreia", "impacto no drop", ("luz", "fisica"))],
            carta="countdown-arc-scatter, trailer-grammar-moves"),
    Receita("prova-numeros", "Prova em números",
            "resultado mensurável: usuários, faturamento, tempo economizado, estrelas",
            "número inventado ou sem fonte (V2 do anti-IA)",
            [C("numero-1", 4, "alta", "número gigante rolando até o valor, com o rótulo de 2 palavras embaixo",
               "o número", "termina de rolar no tempo forte", ("tres", "estilos")),
             C("numero-2", 4, "alta", "segundo número nasce do primeiro (mesmo lugar, outro valor)", "o número", "idem", ()),
             C("numero-3", 4, "pico", "o maior número por último, com o objeto 3D que ele mede (pilha de notas, barra)",
               "o maior número", "impacto no tempo forte de energia mais alta", ("tres", "fisica"))],
            carta="chart-live-moves, gauge-readout-moves, score-slam",
            notas=["Número rola, não troca (doutrina). Em trecho curto, degraus.", "Valor e fonte reais; mostre onde o número vive (painel, print)."]),
    Receita("depoimento", "Depoimento",
            "prova social: frase de cliente, aluno, review de loja",
            "trecho de energia alta da trilha (depoimento pede leitura); frase com mais de 14 palavras",
            [C("foto", 2, "media", "avatar real + nome + cargo chegam", "a pessoa", "no tempo forte", ()),
             C("frase", 8, "media", "a frase entra inteira por máscara (nunca letra a letra) e fica parada pra leitura",
               "a frase, 1 trecho em destaque", "entra no forte; o destaque acende 2 batidas depois", ("estilos",)),
             C("selo", 2, "media", "estrelas ou logo da empresa assentam", "a prova", "na batida", ())],
            carta="paper-title-card, marker-underline-title",
            notas=["Tempo de leitura: 0,3 s por palavra + 1 s; se não couber nas batidas, a frase encolhe, não o tempo."]),
    Receita("demo-fluxo", "Demo de fluxo",
            "mostrar o produto sendo usado: 3 passos de um app com cursor real",
            "app que não existe ou interface inventada (use print real)",
            [C("passo-1", 4, "media", "janela do app, cursor vai ao primeiro controle e clica", "o controle",
               "clique na batida; câmera aproxima no 3º tempo", ()),
             C("passo-2", 4, "alta", "a tela reage (lista filtra, card abre)", "a reação", "a reação cai no tempo forte", ()),
             C("passo-3", 4, "alta", "resultado final com check", "o resultado", "check na batida", ()),
             C("respiro", 2, "media", "zoom volta, tela inteira legível", "ler o resultado", "segura", ())],
            carta="cursor-flyover, type-and-filter, segmented-thumb-hero",
            notas=["Ação de arrastar ≥1,2 s (doutrina). Cursor anda entre batidas; o CLIQUE é que cai nela."]),
    Receita("logo-final", "Logo final (assinatura)",
            "fim de todo promo, vinheta e publi",
            "meio do vídeo",
            [C("chega", 4, "alta", "o último objeto do vídeo vira a marca (transição por portador)", "a marca",
               "a marca assenta no tempo forte", ("luz",)),
             C("assina", 4, "media", "nome + frase curta; hold parado ≥1 s; luz respira uma vez", "ler a marca",
               "frase no 3º tempo; fim no último tempo forte antes do fade da trilha", ())],
            carta="logo-shrink-wordmark-lockup, ui-to-brand-morph, outro-group-photo-launch",
            notas=["Hold mínimo de 1 s com a marca resolvida (shotcraft R1).", "A trilha fecha junto: corte o vídeo no tempo forte."]),
    Receita("abertura-marca", "Abertura de marca",
            "vinheta de canal, começo de publi, abertura de série",
            "reels com fala no primeiro segundo (o gancho é a fala)",
            [C("desenha", 4, "baixa", "a marca se desenha (traço, máscara ou partes que se encaixam)", "a marca nascendo",
               "termina de desenhar no tempo forte", ("estilos", "luz")),
             C("segura", 4, "media", "marca parada, luz passa uma vez; sai entregando pro primeiro objeto do vídeo",
               "a marca", "sai no tempo forte", ())],
            carta="brand-ink-open, letterspace-materialize, stroke-segment-build"),
    Receita("problema-solucao", "Problema → solução",
            "produto que resolve uma dor clara (bagunça, demora, erro)",
            "quando a dor não dá pra mostrar em imagem",
            [C("caos", 8, "media", "a dor em imagem: abas demais, notificações empilhando, planilha quebrada",
               "o acúmulo", "elementos entram no CONTRATEMPO (incômodo de propósito)", ("fisica",)),
             C("silencio", 2, "baixa", "tudo congela e escurece", "o vazio", "no respiro/quebra da trilha", ("luz",)),
             C("solucao", 6, "pico", "o produto limpa a tela (o caos é varrido ou vira o produto)", "o produto",
               "impacto no drop; daí em diante tudo no tempo forte", ("luz", "fisica"))],
            carta="rhythm-interrupt-moves, transition-hidden-cut",
            notas=["Única receita em que se usa o contratempo de propósito: o caos não respeita a batida; a solução sim."]),
    Receita("grade-recursos", "Grade de recursos (bento)",
            "produto com 4 a 9 recursos; visão geral antes de aprofundar em um",
            "quando cada recurso precisa ser lido (vira lista de slides)",
            [C("acende", 8, "alta", "grade bento: cada célula acende numa batida, da maior pra menor", "a célula da vez",
               "uma por batida; a maior no tempo forte", ("estilos",)),
             C("mergulho", 4, "pico", "câmera mergulha numa célula, que vira a próxima cena", "a célula escolhida",
               "mergulho no tempo forte", ("tres",))],
            carta="wall-reveal-moves, icon-field-colorize, mosaic-reframe"),
    Receita("integracoes", "Integrações (hub)",
            "produto que conecta outros apps",
            "menos de 3 integrações",
            [C("centro", 2, "media", "o produto no centro", "o produto", "no tempo forte", ()),
             C("conecta", 8, "alta", "logos oficiais chegam em volta, um por batida; a linha nasce DEPOIS do logo",
               "o logo da vez", "logo na batida, linha no contratempo seguinte", ("luz",)),
             C("pulso", 2, "pico", "um pulso de luz corre por todas as linhas ao mesmo tempo", "a rede viva",
               "no tempo forte (impacto se for o drop)", ("luz",))],
            carta="integration-hub-map, bezier-source-converge-merge, glow-flyline-moves",
            notas=["Logo oficial na cor original (doutrina). Fio só depois do que ele liga."]),
    Receita("oferta-preco", "Oferta e preço",
            "fim de publi com preço, plano, cupom, CTA",
            "vídeo de marca sem venda",
            [C("plano", 4, "alta", "o card do plano chega; o preço antigo risca", "o preço", "risco no tempo forte", ()),
             C("preco", 4, "pico", "o preço novo rola até o valor e estala", "o número", "estala no tempo forte", ("fisica",)),
             C("cta", 4, "media", "botão + endereço, parados pra leitura", "o CTA", "entra no forte, segura", ())],
            carta="product-card-progressive-assemble, chip-grid-single-select-blackout",
            notas=["CTA ≤ 25% da peça (portões); preço real."]),
    Receita("comparativo", "Comparativo",
            "nós contra o jeito antigo / concorrente genérico",
            "citar concorrente real pelo nome sem autorização",
            [C("colunas", 4, "media", "duas colunas: o jeito antigo (apagado) e o produto (aceso)", "as duas colunas",
               "no tempo forte", ()),
             C("linhas", 8, "alta", "cada linha entra numa batida: x cinza de um lado, check do outro", "o check da vez",
               "check na batida", ()),
             C("vence", 4, "pico", "a coluna do produto cresce e a outra some", "o produto", "impacto no tempo forte", ())],
            carta="card-flip-reveal, list-stack-press"),
    Receita("montagem-rapida", "Montagem rápida",
            "mostrar volume (muitas telas, muitos clientes, muitos templates) no trecho mais forte da trilha",
            "trilha calma; telas que precisam ser lidas",
            [C("rajada", 8, "pico", "uma tela por batida (ou por meia batida no fim), mesma moldura, conteúdo trocando",
               "o volume", "troca na batida; acelera pra meia batida nas 2 últimas", ()),
             C("para", 4, "alta", "a última tela fica e assenta; respiração", "a tela final", "assenta no tempo forte", ())],
            carta="beat-cut-moves, trailer-grammar-moves, page-waterfall-wall",
            notas=["Única receita em que quase tudo cai na batida; por isso dura no máximo 2 compassos."]),
    Receita("lancamento-15s", "Lançamento de 15 s (sequência)",
            "promo curto completo: abre, revela, prova, assina",
            "vídeo com fala (vira pauta da edicao-video)",
            [C("abertura", 4, "baixa", "abertura-marca curta ou antecipação do herói", "a promessa", "", ()),
             C("heroi", 8, "pico", "revelacao-heroi (revelação no drop)", "o herói", "drop", ()),
             C("recursos", 8, "alta", "trio-recursos", "os 3 recursos", "", ()),
             C("assinatura", 8, "media", "logo-final", "a marca", "", ())],
            notas=["Arco de energia do shotcraft: baixo → herói → recursos alternando → pico/assinatura.",
                   "Uma técnica só é protagonista UMA vez no vídeo (sem repetir o mesmo truque)."]),
    Receita("lancamento-30s", "Lançamento de 30 s (sequência)",
            "promo completo de produto com vários recursos",
            "produto com 1 recurso só (use lancamento-15s)",
            [C("abertura", 8, "baixa", "abertura-marca", "a marca", "", ()),
             C("heroi", 12, "pico", "revelacao-heroi", "o herói", "drop", ()),
             C("demo", 14, "alta", "demo-fluxo", "o produto em uso", "", ()),
             C("respiro", 4, "media", "frase-chave sozinha (uma linha), sem efeito", "a frase", "no respiro da trilha", ()),
             C("prova", 12, "alta", "prova-numeros ou trio-recursos", "a prova", "", ()),
             C("assinatura", 8, "media", "logo-final", "a marca", "", ())],
            notas=["Entre 2 trechos de energia alta, uma cena calma: alternar é o ritmo."]),
]}


def plano(receita, R, de=None):
    """{papel: (de, ate)} das cenas da receita nas batidas do Ritmo R, a partir de `de` (padrão: 1º tempo forte)."""
    r = RECEITAS[receita] if isinstance(receita, str) else receita
    inicio = R.fortes[0] if de is None and R.fortes else de
    return dict(zip([c.papel for c in r.cenas], R.plano([c.batidas for c in r.cenas], de=inicio)))


def em_markdown():
    out = []
    for i, r in enumerate(RECEITAS.values(), 1):
        imp = f" · **implementada:** `modelos.{r.implementada}()`" if r.implementada else ""
        out.append(f"### {i}. {r.nome} (`{r.slug}`, {r.batidas:g} batidas){imp}")
        out.append(f"Quando: {r.quando}. Não: {r.nao}.")
        out.append("")
        out.append("| cena | batidas | energia | o que se vê | ação herói | na música | módulos |")
        out.append("|---|---|---|---|---|---|---|")
        for c in r.cenas:
            out.append(f"| {c.papel} | {c.batidas:g} | {c.energia} | {c.ve} | {c.heroi} | {c.sinc or '-'} | {', '.join(c.modulos) or '-'} |")
        for n in r.notas:
            out.append(f"- {n}")
        if r.carta:
            out.append(f"- Cartas do shotcraft: {r.carta}.")
        out.append("")
    return "\n".join(out)


if __name__ == "__main__":
    import sys
    if "--md" in sys.argv:
        print(em_markdown())
    else:
        for r in RECEITAS.values():
            print(f"{r.slug:<18} {r.batidas:>4g} batidas  {r.nome}" + ("  [modelo]" if r.implementada else ""))

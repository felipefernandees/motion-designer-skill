#!/usr/bin/env python3
"""MODELO de reels EDITADO inteiro (câmera embaixo, motion no topo, 1 tela cheia, legenda, som de interface).
Roda com a demo (motor/hf/demo.py gera public/edicoes/exemplo.json + public/brutos/exemplo.mp4).
Pra um vídeo seu: motor/hf/novo.py modelo-editado <topico>/<slug>, troque edicao= pelo id do preparar.py e monte as cenas.
Mostra as peças: logo + Clawd (só no gancho), janela, cursor com clique, check, frase palavra por palavra,
celular no palco, zoom na ação. Rodar: python3 montar.py"""
import sys, pathlib
sys.path.insert(0, str(next(p for p in pathlib.Path(__file__).resolve().parents if (p / "kit" / "video.py").exists())))
from kit import Video, P

v = Video(__file__, formato="editado", edicao="exemplo", branding="apple", destaque="#D97757", destaque_escuro="#B4502C",
          modos=["div", "peito", "cheio", "div"], manter=["MOTION", "IA"])
          # trilha="<slug>"  → trilha de fundo do acervo (public/trilhas/CATALOGO.md); todo reels editado leva uma
S, W = v.S, v.W
T = v.tempos(cortes=W("cortes", 1), legendas=W("legendas", 1), motion=W("motion", 1), duas=W("duas", 2), cta=W("MOTION", 3), mando=W("mando", 3))

# 1 · gancho: logo do Claude + Clawd acenando (única aparição do mascote)
v.cena("m1", 0, S[1][0], f'''
  <div class="gancho"><div class="g-logo">{P.logo("claude-color", 230)}</div>
    <div class="g-clawd">{P.clawd(tamanho=300, tchau=1.0, pisca=[0.9, 2.3])}</div></div>''')
v.som("ui-pop", 0.27)

# 2 · interface real: a lista da edição; cada item ganha o check NA palavra dele, o cursor clica em Exportar
linhas = "".join(f'<div class="item"><span>{nome}</span>{P.check(T[k], 54, som=False)}</div>' for nome, k in [("Cortes", "cortes"), ("Legendas", "legendas"), ("Motion", "motion")])
fim2 = S[2][0]
v.cena("m2", S[1][0], fim2, P.janela("reels-exemplo.mp4", f'<div class="lista">{linhas}</div>',
        '<div class="btn-exp">Exportar</div>', "ed", f'data-entra="{S[1][0] + .02}" data-flutua="{S[1][0] + .9},{fim2 - S[1][0] - .9}"')
       + P.cursor([(T["motion"] - .2, 900, 760), (T["motion"] + .55, 832, 258)], cliques=[T["motion"] + .7], etiqueta="Opus 5.5", etiqueta_logo="claude-color", esquerda=True),
       zoom=("66% 28%", T["motion"] + .2, None, 1.14))
for k in ("cortes", "legendas", "motion"):
    v.som("ui-pop", T[k], .22)

# tela cheia · frase entre atos, palavra por palavra; "duas" entra quando ele fala
v.tela_cheia("f1", S[2][0], S[3][0], P.cena_texto("Só duas coisas.", 1, em=S[2][0] + .1, tamanho=120, destaque_em=T["duas"]))

# 3 · CTA: celular no palco, o comentário é digitado, enviado, e o check confirma
tela = f'''
  <div class="ig-h">Comentários</div>
  <div class="ig-c"><i class="av"></i><div><b>voce.criador</b><span>isso é real?</span></div></div>
  <div class="campo">{P.digitando("MOTION", "ig-dig")}<i class="enviar"></i></div>
  <div class="ok">{P.check(T["mando"], 84)}</div>'''
v.cena("m3", S[3][0], v.DUR, P.palco(P.celular(tela, sobre=P.cursor([(T["cta"] + .5, 300, 520), (T["cta"] + 1.0, 322, 306)], cliques=[T["cta"] + 1.1])),
                                     em=S[3][0], ate=v.DUR, escala=1.5, topo=60, diametro=860),
       zoom=("50% 44%", T["cta"] - .1, None, 1.16), sem_saida=True)
v.som("ui-digitando", T["cta"], .14)

v.montar()

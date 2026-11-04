#!/usr/bin/env python3
"""MODELO de vídeo HORIZONTAL editado inteiro (YouTube, aula, publi 16:9): câmera no quadro todo, motion só onde explica.
Roda com a demo horizontal (motor/hf/demo.py --horizontal gera public/edicoes/exemplo-h.json + public/brutos/exemplo-h.mp4).
Pra um vídeo seu: motor/hf/novo.py modelo-editado-horizontal <topico>/<slug>, troque edicao= pelo id do preparar.py
(ele já marca a edição como horizontal quando o bruto é deitado) e monte as cenas da pauta.
Os três jeitos do vídeo longo, nesta ordem de frequência:
  1. câmera cheia (sem nada: é o padrão; fala solta, transição e comentário ficam só na câmera)
  2. sobreposição: v.cena(...) desenha por cima da câmera, no lado livre do quadro, sem fundo
  3. tela cheia: v.tela_cheia(...) cobre a câmera quando o motion explica um conceito
Legenda e trilha são opcionais no horizontal (legenda=True, trilha="<slug>"). Rodar: python3 montar.py"""
import sys, pathlib
sys.path.insert(0, str(next(p for p in pathlib.Path(__file__).resolve().parents if (p / "kit" / "video.py").exists())))
from kit import Video, P

v = Video(__file__, formato="editado", edicao="exemplo-h", branding="apple", destaque="#D97757", destaque_escuro="#B4502C",
          legenda=True, manter=["MOTION", "IA"])
          # trilha="<slug>"  → trilha de fundo do acervo (opcional no vídeo longo; declarar na pauta)
S, W = v.S, v.W
T = v.tempos(cortes=W("cortes", 1), legendas=W("legendas", 1), motion=W("motion", 1), duas=W("duas", 2), cta=W("MOTION", 3))

# fala 0 · câmera cheia: nada por cima (o padrão do vídeo longo)

# fala 1 · sobreposição no lado livre do quadro: a lista da edição, cada item ganha o check NA palavra dele
linhas = "".join(f'<div class="item"><span>{nome}</span>{P.check(T[k], 50, som=False)}</div>' for nome, k in [("Cortes", "cortes"), ("Legendas", "legendas"), ("Motion", "motion")])
v.cena("s1", S[1][0], S[2][0], f'<div class="lado">{P.janela("edicao.mp4", f"<div class=\"lista\">{linhas}</div>", "", "ed", f"data-entra=\"{S[1][0] + .02}\"")}</div>')
for k in ("cortes", "legendas", "motion"):
    v.som("ui-pop", T[k], .2)

# fala 2 · tela cheia: o conceito ("duas coisas") vira objeto, os dois ícones chegam e o segundo acende NA palavra
v.tela_cheia("f1", S[2][0], S[3][0], f'''<div class="duas">
  {P.icone_app("claude-color", 220, em=S[2][0] + .15, legenda="a IA")}
  {P.icone_app("hyperframes-color", 220, em=S[2][0] + .35, legenda="o motor", sel=T["duas"])}</div>''',
             zoom=("50% 50%", T["duas"], None, 1.08))

# fala 3 · câmera cheia com uma notificação no canto livre (CTA), sem cobrir o rosto
v.cena("s2", S[3][0], v.DUR, f'<div class="canto">{P.notificacao("Comentário novo", "MOTION", quando="agora", attrs=f"data-chega=\"{T["cta"]}\"")}</div>',
       sem_saida=True)
v.som("ui-notificacao", T["cta"], .2)

v.montar()

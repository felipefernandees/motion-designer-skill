#!/usr/bin/env python3
"""MODELO do formato MASCOTE: reels 100% animado, sem câmera, narrado pela voz do criador (padrão aprovado).
Roda com a demo (edição "exemplo", 15s). Pra um vídeo seu: motor/hf/novo.py modelo-mascote <topico>/<slug>,
troque edicao= pelo id do preparar.py, o rótulo, a trilha e escreva as telas a partir da pauta.
Regras do formato: edicao-video/referencias/formato-mascote.md. Rodar: python3 montar.py"""
import sys, pathlib
sys.path.insert(0, str(next(p for p in pathlib.Path(__file__).resolve().parents if (p / "kit" / "video.py").exists())))
from kit import Video
from kit.mascote import Mascote, card, cc, janela, prompt, linha, pasta, pilula, barra, comentario

MASCOTE = "meu-mascote"  # pasta em public/pessoal/mascotes/ (o perfil.md do criador diz qual; gere com motor/hf/mascote_sprites.py)
BRANDING = "mascote" if (pathlib.Path(__file__).resolve().parents[3] / "kit" / "brandings" / "pessoais" / "mascote.json").exists() else "apple"  # o branding do formato é pessoal
v = Video(__file__, formato="editado", edicao="exemplo", branding=BRANDING, legenda=False, brilho=False)
# trilha="<slug>" → trilha de fundo baixa (public/trilhas/); todo vídeo do formato leva uma
m = Mascote(v, MASCOTE, rotulo="motion / <b>exemplo</b>")
S, W = v.S, v.W

# 01 · gancho: manchete sozinha e grande, mascote apontando pra quem assiste
m.tela("p1a", 0, W("editado"), 1, "Esse vídeo", "foi editado", W("editado"), solo=True, pose="voce")
v.som("ui-pop", .04, .2)
t_ia = W("inteligência")
m.tela("p1b", W("editado"), S[1][0], 1, "Editado por", "IA", t_ia,
       cc(prompt("Edita meu vídeo inteiro", W("editado") + .2, t_ia - .1) + linha("Vídeo editado", t_ia + .3)), pose="aponta")
v.som("ui-digitando", W("editado") + .2, .1)

# 02 · um card de interface; cada item ganha o ✓ NA palavra dele
s1 = S[1][0]
itens = linha("Cortes", W("cortes")) + linha("Legendas", W("legendas")) + linha("Motion", W("motion"))
m.tela("p2", s1, S[2][0], 2, "Cortes, legenda", "e motion", W("motion"), janela("edicao", itens + barra(s1 + .1, S[2][0] - .3, "exportando")), pose="ok")
v.som("ui-pop", W("motion"), .18)

# 03 · número na fala = número na tela
s2 = S[2][0]
t_d = W("duas")
duas = card(f'<div class="fd-h"><span class="fold-mini"></span><b>o que você precisa</b></div>'
            f'<div class="duas">{pasta("roteiro", t_d)}{pasta("sua voz", t_d + .15)}</div>', 900, 690)
m.tela("p3", s2, S[3][0], 3, "Só precisa de", "duas coisas", t_d, duas, pose="dois")
v.som("ui-pop", t_d, .18)

# 04 · CTA: a palavra é digitada na hora que é falada; joinha no "te mando"
s3 = S[3][0]
m.tela("p4", s3, v.DUR, 4, "Comenta", "MOTION", W("MOTION"), comentario("MOTION", W("MOTION")) + f'<div class="mando" data-surge="{W("mando"):.3f}">Te mando o passo a passo</div>', pose="orelha")
m.pose(W("mando"), "joinha")
v.som("ui-digitando", W("MOTION") - .12, .12)

m.fechar()

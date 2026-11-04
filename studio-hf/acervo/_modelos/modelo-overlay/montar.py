#!/usr/bin/env python3
"""MODELO de OVERLAY: só o motion, fundo TRANSPARENTE fora do painel. O render sai .mov ProRes 4444 com alfa
pra jogar por cima do vídeo no Premiere, After Effects ou CapCut (alinhado no início do clipe).
O painel ocupa a faixa de cima (810px) ou a tela inteira e troca com mola. Sem câmera, sem legenda, sem som
(o criador mixa no editor dele). Num vídeo real: duracao = duração EXATA do vídeo gravado e os tempos vêm de
motor/hf/transcrever.py (palavras="<arquivo>.palavras.json" e v.W("palavra")). Rodar: python3 montar.py"""
import sys, pathlib
sys.path.insert(0, str(next(p for p in pathlib.Path(__file__).resolve().parents if (p / "kit" / "video.py").exists())))
from kit import Video, P

v = Video(__file__, formato="overlay", duracao=8.0, branding="apple", destaque="#D97757", destaque_escuro="#B4502C")
v.trocas([(0, "topo"), (4.6, "cheio"), (6.4, "topo")])

MODELOS = [("claudecode-color", "Claude Code", 0.4, 1.8), ("gemini-color", "Gemini", 1.8, 3.2), ("openai", "ChatGPT", 3.2, None)]
def carrossel(em):
    icones = "".join(P.icone_app(lg, 180, em + .2 + i * .13, nome, em + ini, None if fim is None else em + fim, cor="#1D1D1F") for i, (lg, nome, ini, fim) in enumerate(MODELOS))
    return f'<div class="carr"><div class="cab" data-entra="{em + .07}"><small>CLAUDE CODE · TROCA DE MODELO</small><b>Trocando de modelo</b></div><div class="icones">{icones}</div></div>'

v.cena("o1", 0, 4.87, carrossel(0))
v.cena("o2", 4.67, 6.6, P.cena_texto("Sem trocar de ferramenta.", 3, em=4.75, tamanho=110))
v.cena("o3", 6.33, 8.0, '<div class="carr"><div class="cab" data-entra="6.4"><small>CLAUDE CODE · TROCA DE MODELO</small><b>Pronto.</b></div>'
       f'<div class="icones">{P.check(6.7, 150, som=False)}</div></div>', sem_saida=True)
v.montar()

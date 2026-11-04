#!/usr/bin/env python3
"""MODELO HORIZONTAL (16:9, 1920x1080) pra YouTube e publi. Sai .mp4.
Ciclo "frase curta → app sendo usado → marca": frase palavra por palavra, celular no palco com o valor rolando,
cursor clicando, check, zoom na ação, encerramento com a marca. App de demonstração = fictício.
Rodar: python3 montar.py"""
import sys, pathlib
sys.path.insert(0, str(next(p for p in pathlib.Path(__file__).resolve().parents if (p / "kit" / "video.py").exists())))
from kit import Video, P

v = Video(__file__, formato="horizontal", duracao=9.0, branding="apple", som=True)

v.cena("h1", 0, 1.7, P.cena_texto("Converta em um toque.", 3, em=0.1, tamanho=150))

tela = f'''
  <div class="app-t">Converter</div>
  <div class="card"><small>Você envia</small><div class="valor">R$ {P.roll("rv", ["0", "250", "1.000"], passos=[(2.9, 1), (3.4, 2)])}</div></div>
  <div class="card"><small>Você recebe</small><div class="valor dest">US$ {P.roll("ru", ["0", "45", "181"], passos=[(3.0, 1), (3.5, 2)])}</div></div>
  <div class="botao">Converter agora</div>
  <div class="ok">{P.check(5.3, 96)}</div>'''
v.cena("h2", 1.6, 7.0, P.palco(P.celular(tela, sobre=P.cursor([(3.9, 330, 700), (4.7, 200, 468)], cliques=[4.85], some=5.6)),
                               em=1.6, ate=7.0, largura=1920, altura=1080, escala=1.5, topo=60, diametro=1000),
       zoom=("50% 52%", 4.3, 6.0, 1.16))
v.som("ui-pop", 2.9, .2)

v.cena("h3", 6.9, 9.0, P.marca("studio", 6.95, frase="motion em código", cobre=2300), sem_saida=True)
v.montar()

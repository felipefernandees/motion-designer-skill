"""Alinha o texto EXATO de uma fala com os tokens do whisper e devolve o tempo de cada palavra.

O texto vem do cortes.json (certo), o tempo vem do whisper (que erra nomes, junta e quebra palavras:
"o Opus" vira "OPPO", "editei" vira 'de "T"'). Em vez de distribuir os tempos por posição, casa letra a letra
(sem acento, sem pontuação, sem caixa) o texto com a transcrição. A palavra que casa bem vira ÂNCORA e leva o
tempo real do token onde ela começa. Só as palavras que não casaram são interpoladas, e só dentro do buraco
entre as duas âncoras vizinhas, proporcional ao tamanho das palavras."""
import re
import unicodedata
from difflib import SequenceMatcher

BLOCO_MIN = 3     # casamento de letra só conta se fizer parte de um trecho igual de pelo menos 3 letras
COBERTURA = 0.5   # fração mínima das letras da palavra casadas pra ela virar âncora


def norm(s):
    s = unicodedata.normalize("NFKD", s.lower())
    return re.sub(r"[^a-z0-9]", "", "".join(c for c in s if not unicodedata.combining(c)))


def alinhar(palavras, tokens, ini=0.0, fim=None):
    """palavras: lista de str (texto certo). tokens: lista de (texto, ini_s, fim_s) do whisper, em ordem.
    ini/fim: limites do trecho de áudio (pra interpolar as pontas). Devolve [(tempo_s, ancora_bool), ...]."""
    tokens = [(norm(t), a, b) for t, a, b in tokens]
    tokens = [x for x in tokens if x[0]]
    if fim is None:
        fim = tokens[-1][2] if tokens else ini + 0.3 * len(palavras)
    T, dono = [], []   # letras do texto e (palavra, posição na palavra)
    for i, p in enumerate(palavras):
        for k, ch in enumerate(norm(p)):
            T.append(ch); dono.append((i, k))
    W, onde = [], []   # letras da transcrição e (token, posição no token)
    for j, (tx, _, _) in enumerate(tokens):
        for k, ch in enumerate(tx):
            W.append(ch); onde.append((j, k))
    casa = {}          # índice da letra no texto -> índice da letra na transcrição
    for a, b, n in SequenceMatcher(None, T, W, autojunk=False).get_matching_blocks():
        if n >= BLOCO_MIN:
            for d in range(n):
                casa[a + d] = b + d
    tam = [len(norm(p)) for p in palavras]
    prim = [None] * len(palavras)   # (letra do texto, letra da transcrição) da 1ª letra casada da palavra
    conta = [0] * len(palavras)
    for ti in sorted(casa):
        i, _ = dono[ti]
        conta[i] += 1
        if prim[i] is None:
            prim[i] = (ti, casa[ti])
    anc = {}
    for i in range(len(palavras)):
        if not tam[i] or prim[i] is None or conta[i] < COBERTURA * tam[i]:
            continue
        ti, wi = prim[i]
        j, kw = onde[wi]
        tx, a, b = tokens[j]
        dl = (b - a) / max(1, len(tx))           # duração de uma letra dentro do token
        anc[i] = a + kw * dl - dono[ti][1] * dl  # recua as letras da palavra que ficaram antes da 1ª casada
    # âncoras têm que andar pra frente: fica a maior sequência crescente, o resto vira buraco
    idx = sorted(anc)
    melhor, prev = [1] * len(idx), [-1] * len(idx)
    for x in range(len(idx)):
        for y in range(x):
            if anc[idx[y]] < anc[idx[x]] and melhor[y] + 1 > melhor[x]:
                melhor[x], prev[x] = melhor[y] + 1, y
    fica, x = set(), (max(range(len(idx)), key=lambda q: melhor[q]) if idx else -1)
    while x >= 0:
        fica.add(idx[x]); x = prev[x]
    anc = {i: max(ini, min(fim, t)) for i, t in anc.items() if i in fica}
    # interpola os buracos entre âncoras pelo tamanho das palavras (palavra longa leva mais tempo)
    out, pontos = [None] * len(palavras), [(-1, ini)] + sorted(anc.items()) + [(len(palavras), fim)]
    for (i0, t0), (i1, t1) in zip(pontos, pontos[1:]):
        if 0 <= i0:
            out[i0] = (round(t0, 3), True)
        peso = [tam[k] + 1 for k in range(i0 + 1, i1)]
        tot = sum(peso) + (tam[i0] + 1 if i0 >= 0 else 0)
        acc = tam[i0] + 1 if i0 >= 0 else 0
        for k, w in zip(range(i0 + 1, i1), peso):
            out[k] = (round(t0 + (t1 - t0) * acc / max(1, tot), 3), False)
            acc += w
    return out

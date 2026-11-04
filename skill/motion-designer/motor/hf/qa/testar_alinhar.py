#!/usr/bin/env python3
"""Testes do alinhador palavra a palavra (motor/hf/alinhar.py). Uso: python3 qa/testar_alinhar.py"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from alinhar import alinhar  # noqa: E402


def tk(*pares):
    """('texto', ini) -> token de 0,1 s (ou até o próximo token)."""
    out = []
    for i, (t, a) in enumerate(pares):
        b = pares[i + 1][1] if i + 1 < len(pares) else a + .3
        out.append((t, a, b))
    return out


class Alinhar(unittest.TestCase):
    def tempos(self, texto, toks, fim=None):
        return [t for t, _ in alinhar(texto.split(), toks, 0.0, fim)]

    def test_tudo_certo_usa_o_tempo_real(self):
        r = alinhar("Esse vídeo mesmo".split(), tk((" Esse", .09), (" vídeo", .21), (" mesmo", .53)), 0, 1)
        self.assertEqual(r, [(.09, True), (.21, True), (.53, True)])

    def test_palavra_juntada(self):
        # "o Opus" virou "OPPO": "acabou" continua no tempo real, o par juntado fica dentro do token juntado
        t = self.tempos("foi o Opus acabou", tk((" foi", 1.0), (" OPPO", 1.3), (" acabou", 1.8)), 2.2)
        self.assertAlmostEqual(t[0], 1.0)
        self.assertAlmostEqual(t[3], 1.8)
        self.assertTrue(1.0 < t[1] < t[2] < 1.8)
        self.assertLess(t[1], 1.4)

    def test_palavra_errada(self):
        # "editei" virou 'de "T"': as vizinhas ficam no tempo real e "editei" cai no buraco entre elas
        t = self.tempos("que editei foi o", tk((" que", 1.21), (" de", 1.36), (' "', 1.47), ("T", 1.52), ('"', 1.57), (" foi", 1.69), (" o", 1.84)), 2.0)
        self.assertAlmostEqual(t[0], 1.21)
        self.assertAlmostEqual(t[2], 1.69)
        self.assertTrue(1.21 < t[1] < 1.69)

    def test_palavra_faltando(self):
        # o whisper não ouviu "muito": ela é interpolada entre "ficou" e "bonito", sem empurrar as outras
        r = alinhar("ficou muito bonito hoje".split(), tk((" ficou", .5), (" bonito", 1.1), (" hoje", 1.6)), 0, 2)
        self.assertEqual([a for _, a in r], [True, False, True, True])
        self.assertEqual((r[0][0], r[2][0], r[3][0]), (.5, 1.1, 1.6))
        self.assertTrue(.5 < r[1][0] < 1.1)

    def test_acento_e_caixa_nao_atrapalham(self):
        t = self.tempos("Você já está", tk((" voce", .2), (" JA", .5), (" esta", .7)), 1)
        self.assertEqual(t, [.2, .5, .7])

    def test_ancora_fora_de_ordem_e_descartada(self):
        # um casamento espúrio que volta no tempo não pode virar âncora
        t = self.tempos("abacate banana cereja", tk((" abacate", 1.0), (" banana", .2), (" cereja", 1.6)), 2)
        self.assertEqual(t, sorted(t))
        self.assertAlmostEqual(t[0], 1.0)
        self.assertAlmostEqual(t[2], 1.6)

    def test_sem_transcricao_distribui_no_trecho(self):
        t = self.tempos("um dois tres", [], 1.5)
        self.assertEqual(t, sorted(t))
        self.assertTrue(0 <= t[0] < t[2] < 1.5)


if __name__ == "__main__":
    unittest.main(verbosity=2)

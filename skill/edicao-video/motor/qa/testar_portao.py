"""Ensaios de comportamento com vídeos sintéticos temporários, sem arquivos do usuário.
Testes do quadro_parado.py, adaptação de métricas do motionmaxxing (Tejas Makwana),
commit 8c8ec0f2a6f6c9a0da15cd24f7b1298ab298368c, Apache-2.0. Escrito em 2026-10-14. Veja NOTICE."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from quadro_parado import analisar


class Portao(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.pasta = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def gravar(self, quadros):
        destino = self.pasta / 'ensaio.mkv'
        subprocess.run(['ffmpeg', '-v', 'error', '-f', 'rawvideo', '-pixel_format', 'gray',
            '-video_size', '96x54', '-framerate', '30', '-i', '-', '-c:v', 'ffv1', str(destino)],
            input=b''.join(quadros), check=True)
        return destino

    @staticmethod
    def imagem(i):
        return bytes((x*7 + y*11 + i*17) % 256 for y in range(54) for x in range(96))

    def test_movimento_passa(self):
        r = analisar(self.gravar([self.imagem(i) for i in range(60)]))
        self.assertEqual((r['quadro_parado'], r['campo_vazio']), ('PASSA', 'PASSA'))

    def test_imagem_detalhada_parada_nao_e_vazia(self):
        r = analisar(self.gravar([self.imagem(0)]*60))
        self.assertEqual(r['quadro_parado'], 'REPROVA')
        self.assertEqual(r['campo_vazio'], 'PASSA')
        self.assertAlmostEqual(r['parados'][0]['duracao_s'], 2, places=2)

    def test_tres_vazios_passam_quatro_reprovam(self):
        for n in (3, 4):
            with self.subTest(n=n):
                arq = self.gravar([self.imagem(i) for i in range(20)] + [bytes(96*54)]*n + [self.imagem(i) for i in range(20)])
                r = analisar(arq)
                self.assertEqual(r['campo_vazio'], 'REPROVA' if n == 4 else 'PASSA')
                arq.unlink()

    def test_camera_mascara_topo(self):
        fixo = self.imagem(0)[:96*27]
        r = self.gravar([fixo + self.imagem(i)[96*27:] for i in range(60)])
        self.assertEqual(analisar(r)['quadro_parado'], 'PASSA')
        self.assertEqual(analisar(r, [0,0,96,27])['quadro_parado'], 'REPROVA')

    def test_cli_estrita_e_erro(self):
        r = self.gravar([self.imagem(0)]*60)
        script = Path(__file__).with_name('quadro_parado.py')
        saida = self.pasta / 'resultado.json'
        cmd = [sys.executable, str(script), str(r), '--json', str(saida), '--estrito']
        self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 3)
        self.assertEqual(subprocess.run(cmd + ['--regiao', '0,0,900,900'], capture_output=True).returncode, 2)
        self.assertIn('erro', json.loads(saida.read_text())['resultados'][0])

    def test_arquivo_invalido(self):
        arq = self.pasta / 'invalido.mp4'
        arq.write_bytes(b'nao e video')
        with self.assertRaises(subprocess.CalledProcessError):
            analisar(arq)


if __name__ == '__main__':
    unittest.main(verbosity=2)

#!/usr/bin/env python3
"""Detecta pouca mudança temporal e campos vazios no render, sem alterar o vídeo.
Adaptação de métricas de scripts/look.py, motionmaxxing, Tejas Makwana.
Origem: 8c8ec0f2a6f6c9a0da15cd24f7b1298ab298368c, Apache-2.0.
Modificado em 2026-10-14: PTS reais, região, erros de decode, JSON e portão
separado de congelamento. Não certifica qualidade editorial. Veja NOTICE.
"""
import argparse
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile


def sequencias(marcas):
    inicio = None
    for i, marca in enumerate([*marcas, False]):
        if marca and inicio is None:
            inicio = i
        elif not marca and inicio is not None:
            yield inicio, i
            inicio = None


def analisar(arquivo, regiao=None, limiar=0.35, minimo=0.6):
    cmd = ['ffprobe', '-v', 'error', '-select_streams', 'v:0',
           '-show_streams', '-show_frames', '-show_entries',
           'stream=width,height,avg_frame_rate,duration,nb_frames:frame=best_effort_timestamp_time,pkt_duration_time,duration_time',
           '-of', 'json', str(arquivo)]
    r = subprocess.run(cmd, capture_output=True, text=True, check=True)
    dados = json.loads(r.stdout)
    fluxo = dados['streams'][0]
    quadros = dados['frames']
    pts = [float(q['best_effort_timestamp_time']) for q in quadros]
    if len(pts) < 2 or any(b <= a for a, b in zip(pts, pts[1:])):
        raise ValueError('Vídeo curto demais ou PTS não crescentes.')
    origem = pts[0]
    pts = [t - origem for t in pts]
    ultimo = quadros[-1]
    passo = float(ultimo.get('duration_time') or ultimo.get('pkt_duration_time') or (pts[-1] - pts[-2]))
    if passo <= 0:
        raise ValueError('Duração inválida do último quadro.')
    limites = pts + [pts[-1] + passo]
    largura, altura = fluxo['width'], fluxo['height']
    filtros = []
    if regiao:
        x, y, w, h = regiao
        if min(x, y) < 0 or min(w, h) <= 0 or x + w > largura or y + h > altura:
            raise ValueError('Região fora do quadro.')
        filtros.append(f'crop={w}:{h}:{x}:{y}:exact=1')
    filtros += ['scale=96:54:flags=area', 'format=gray']
    diffs, vazios = [], []
    anterior = None
    tamanho = 96 * 54
    with tempfile.TemporaryFile() as erros:
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-xerror', '-noautorotate',
            '-i', str(arquivo), '-map', '0:v:0', '-an', '-vf', ','.join(filtros),
            '-fps_mode', 'passthrough', '-f', 'rawvideo', '-'], stdout=subprocess.PIPE, stderr=erros)
        try:
            while True:
                quadro = p.stdout.read(tamanho)
                if not quadro:
                    break
                if len(quadro) != tamanho:
                    raise ValueError('Quadro incompleto no decode.')
                media = sum(quadro) / tamanho
                desvio = math.sqrt(max(0, sum(v*v for v in quadro) / tamanho - media*media))
                vazios.append(desvio < 1.5 and max(quadro) - min(quadro) < 8)
                diffs.append(None if anterior is None else sum(abs(a-b) for a,b in zip(quadro, anterior)) / tamanho)
                anterior = quadro
            codigo = p.wait()
            erros.seek(0)
            erro = erros.read().decode(errors='replace')
            if codigo:
                raise ValueError(f'Falha de decode ({codigo}): {erro[-1000:]}')
        finally:
            p.stdout.close()
            if p.poll() is None:
                p.kill()
                p.wait()
    if len(diffs) != len(pts):
        raise ValueError(f'Contagem divergente: {len(diffs)} decodificados, {len(pts)} PTS.')

    def intervalo(i, fim, tipo):
        return {'tipo': tipo, 'quadro_inicial': i, 'quadro_final_exclusivo': fim,
                'inicio_s': round(limites[i], 6), 'fim_s': round(limites[fim], 6),
                'duracao_s': round(limites[fim] - limites[i], 6), 'quadros': fim-i}

    parados = []
    # A diferença em i compara i com i-1. Incluímos o quadro de referência.
    for i, fim in sequencias([d is not None and d < limiar for d in diffs]):
        trecho = intervalo(i-1, fim, 'pouca_mudanca')
        if limites[fim] - limites[i-1] + 1e-9 >= minimo:
            parados.append(trecho)
    campos = [intervalo(i, fim, 'campo_vazio') for i, fim in sequencias(vazios) if fim-i > 3]
    hold = 0.0
    for i, fim in sequencias([d is not None and d < limiar for d in diffs]):
        if fim == len(diffs):
            hold = limites[fim] - limites[i-1]
    return {'arquivo': str(arquivo.resolve()), 'resolucao': [largura, altura],
        'fps_medio': fluxo['avg_frame_rate'], 'quadros': len(diffs), 'duracao_s': limites[-1],
        'regiao_xywh': regiao or [0, 0, largura, altura], 'analise_px': [96, 54],
        'limiar_diff_255': limiar, 'minimo_parado_s': minimo,
        'mudanca_media_255': round(sum(diffs[1:]) / (len(diffs)-1), 6),
        'hold_final_s': round(hold, 6), 'parados': parados, 'campos_vazios': campos,
        'quadro_parado': 'REPROVA' if parados else 'PASSA',
        'campo_vazio': 'REPROVA' if campos else 'PASSA',
        'observacao': 'Candidatos para revisão: pausa de leitura, fundo, grão e câmera exigem contexto. Sem análise de áudio, alfa ou semântica.'}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('arquivos', nargs='+', type=Path)
    ap.add_argument('--regiao', help='x,y,largura,altura em pixels do vídeo codificado')
    ap.add_argument('--limiar', type=float, default=0.35)
    ap.add_argument('--minimo', type=float, default=0.6)
    ap.add_argument('--json', type=Path, required=True, help='Relatório de saída')
    ap.add_argument('--estrito', action='store_true', help='Retorna 3 se algum portão reprovar')
    a = ap.parse_args()
    if not math.isfinite(a.limiar) or not math.isfinite(a.minimo) or a.limiar <= 0 or a.minimo <= 0:
        ap.error('Limiar e mínimo devem ser positivos e finitos.')
    regiao = None
    if a.regiao:
        try:
            regiao = [int(v) for v in a.regiao.split(',')]
            if len(regiao) != 4:
                raise ValueError()
        except ValueError:
            ap.error('Região deve conter quatro inteiros: x,y,largura,altura.')
    resultados = []
    for arquivo in a.arquivos:
        try:
            item = analisar(arquivo, regiao, a.limiar, a.minimo)
            print(f'{arquivo.name}: parado={item["quadro_parado"]}, vazio={item["campo_vazio"]}, '
                  f'trechos={len(item["parados"])}, hold final={item["hold_final_s"]:.3f}s', flush=True)
        except (OSError, ValueError, KeyError, IndexError, subprocess.SubprocessError) as e:
            item = {'arquivo': str(arquivo), 'erro': str(e)}
            print(f'{arquivo.name}: ERRO: {e}', file=sys.stderr, flush=True)
        resultados.append(item)
    a.json.parent.mkdir(parents=True, exist_ok=True)
    a.json.write_text(json.dumps({'versao': 1, 'resultados': resultados}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    if any('erro' in r for r in resultados):
        return 2
    if a.estrito and any(r['parados'] or r['campos_vazios'] for r in resultados):
        return 3
    return 0


if __name__ == '__main__':
    sys.exit(main())

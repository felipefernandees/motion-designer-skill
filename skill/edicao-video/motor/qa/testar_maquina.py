#!/usr/bin/env python3
"""Testa as decisões do maquina.py com máquinas FALSAS (Windows com RTX 5070, NVENC quebrado, PC sem placa, Mac de 16 GB)
e confere a API na máquina de verdade. Não precisa do Windows: a coleta é trocada por dados inventados.
Uso: python3 motor/qa/testar_maquina.py   (sai com código 1 se algum teste falhar)"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import maquina  # noqa: E402

ENC_WIN = ["libx264", "libx265", "h264_nvenc", "hevc_nvenc", "av1_nvenc", "h264_amf", "h264_qsv", "prores_ks"]
HW_WIN = ["cuda", "dxva2", "qsv", "d3d11va", "opencl", "vulkan", "d3d12va"]


def pc_windows(**muda):
    c = {"sistema": "Windows", "versao_sistema": "11", "arquitetura": "AMD64",
         "cpu": {"nome": "AMD Ryzen 7 7800X3D 8-Core Processor", "logicos": 16, "fisicos": None}, "memoria_gb": 31.9,
         "gpus": [{"nome": "NVIDIA GeForce RTX 5070", "fabricante": "nvidia", "vram_gb": 12.0, "driver": "576.88"}],
         "ffmpeg": {"caminho": r"C:\ffmpeg\bin\ffmpeg.exe", "versao": "ffmpeg version 7.1.1-full_build", "encoders": ENC_WIN, "hwaccels": HW_WIN},
         "whisper": {"bin": r"C:\Program Files\whisper cpp\whisper-cli.exe", "cuda": True, "faster_whisper": False}}
    c.update(muda)
    return c


def mac16():
    return {"sistema": "Darwin", "versao_sistema": "25.6.0", "arquitetura": "arm64", "cpu": {"nome": "Apple M4", "logicos": 10, "fisicos": 10}, "memoria_gb": 16.0,
            "gpus": [{"nome": "Apple M4", "fabricante": "apple", "nucleos": 10}],
            "ffmpeg": {"caminho": "/opt/homebrew/bin/ffmpeg", "versao": "ffmpeg version 8.1.1", "encoders": ["libx264", "libx265", "h264_videotoolbox", "hevc_videotoolbox"], "hwaccels": ["videotoolbox"]},
            "whisper": {"bin": "/opt/homebrew/bin/whisper-cli", "cuda": False, "faster_whisper": False}}


OK = lambda n: True  # noqa: E731
NAO = lambda n: False  # noqa: E731
falhas = []


def confere(nome, cond, detalhe=""):
    print(f"  {'ok ' if cond else 'FALHOU'} {nome}" + (f"  ({detalhe})" if detalhe and not cond else ""))
    if not cond:
        falhas.append(nome)


def com_perfil(p, f):
    """Roda a API (args_encoder etc.) com um perfil falso no lugar do detectado."""
    antigo = maquina.perfil
    maquina.perfil = lambda: p
    try:
        return f()
    finally:
        maquina.perfil = antigo


print("Windows, RTX 5070, NVENC funcionando, whisper.cpp com CUDA")
p = maquina.decide(pc_windows(), OK, OK, local={})
d = p["decisao"]
confere("H.264 na placa (h264_nvenc)", d["encoder_h264"] == "h264_nvenc", d["encoder_h264"])
confere("HEVC na placa (hevc_nvenc)", d["encoder_hevc"] == "hevc_nvenc", d["encoder_hevc"])
confere("decodifica com cuda", d["decodificacao"] == "cuda", d["decodificacao"])
confere("6 workers com 32 GB e 16 threads", d["workers_render"] == 6, d["workers_render"])
confere("4 tarefas leves", d["paralelos_leve"] == 4, d["paralelos_leve"])
confere("2 tarefas pesadas", d["paralelos_pesado"] == 2, d["paralelos_pesado"])
confere("transcrição na cuda", d["transcritor"]["aceleracao"] == "cuda", d["transcritor"])
enc = com_perfil(p, lambda: maquina.args_encoder("h264", "alta"))
confere("args NVENC: qualidade constante + yuv420p, sem -g", enc[:2] == ["-c:v", "h264_nvenc"] and "-cq" in enc and enc[-2:] == ["-pix_fmt", "yuv420p"] and "-g" not in enc, enc)
confere("args HEVC com tag hvc1", "hvc1" in com_perfil(p, lambda: maquina.args_encoder("hevc", "proxy")))
confere("decodificação ['-hwaccel', 'cuda']", com_perfil(p, maquina.args_decodificacao) == ["-hwaccel", "cuda"])
confere("sem avisos", not p["avisos"], p["avisos"])

print("Windows, RTX 5070, ffmpeg ANTIGO (lista NVENC mas falha no teste) e whisper sem CUDA")
p = maquina.decide(pc_windows(whisper={"bin": "whisper-cli.exe", "cuda": False, "faster_whisper": True}), NAO, NAO, local={})
d = p["decisao"]
confere("cai pro libx264", d["encoder_h264"] == "libx264", d["encoder_h264"])
confere("cai pro libx265", d["encoder_hevc"] == "libx265", d["encoder_hevc"])
confere("decodifica na CPU", d["decodificacao"] == "nenhuma", d["decodificacao"])
confere("transcrição na CPU", d["transcritor"]["aceleracao"] == "cpu")
confere("avisa do NVENC que falhou", any("h264_nvenc" in a for a in p["avisos"]), p["avisos"])
confere("avisa do whisper sem CUDA", any("CUDA" in a for a in p["avisos"]), p["avisos"])
confere("API devolve libx264 crf 18", com_perfil(p, lambda: maquina.args_encoder("h264"))[:4] == ["-c:v", "libx264", "-crf", "18"])

print("PC sem placa dedicada, 4 threads, 8 GB")
p = maquina.decide(pc_windows(cpu={"nome": "x", "logicos": 4, "fisicos": None}, memoria_gb=8, gpus=[{"nome": "Intel UHD", "fabricante": "intel"}]), OK, OK, local={})
d = p["decisao"]
confere("libx264", d["encoder_h264"] == "libx264", d["encoder_h264"])
confere("1 worker", d["workers_render"] == 1, d["workers_render"])
confere("pelo menos 1 tarefa de cada", d["paralelos_leve"] >= 1 and d["paralelos_pesado"] >= 1)

print("Mac M4 de 16 GB (o deste repositório)")
p = maquina.decide(mac16(), OK, OK, local={})
d = p["decisao"]
confere("VideoToolbox", d["encoder_h264"] == "h264_videotoolbox", d["encoder_h264"])
confere("decodifica com videotoolbox", d["decodificacao"] == "videotoolbox")
confere("2 workers (o valor que já não estourava)", d["workers_render"] == 2, d["workers_render"])
confere("transcrição no Metal", d["transcritor"]["aceleracao"] == "metal")

print("Sobrescrita manual (maquina/local.json)")
p = maquina.decide(pc_windows(), OK, OK, local={"encoder_h264": "libx264", "workers_render": 3, "transcritor": {"args": ["-t", "8"]}, "inventada": 1})
d = p["decisao"]
confere("encoder trocado", d["encoder_h264"] == "libx264")
confere("workers trocados", d["workers_render"] == 3)
confere("transcritor mesclado (mantém a aceleração)", d["transcritor"]["args"] == ["-t", "8"] and d["transcritor"]["aceleracao"] == "cuda")
confere("avisa da chave desconhecida", any("inventada" in a for a in p["avisos"]))
p = maquina.decide(mac16(), OK, OK, local={"encoder_h264": "h264_nvenc"})
confere("encoder que não existe é recusado", p["decisao"]["encoder_h264"] == "h264_videotoolbox" and p["avisos"])

print("API na máquina de verdade")
real = maquina.perfil()
confere("perfil() tem detectado e decisao", {"detectado", "decisao"} <= set(real))
for q in ("alta", "proxy"):
    a = maquina.args_encoder("h264", q)
    confere(f"args_encoder h264 {q} roda no ffmpeg desta máquina", a[-2:] == ["-pix_fmt", "yuv420p"] and maquina.testa_encoder(a[1]), a)
confere("args_decodificacao é lista", isinstance(maquina.args_decodificacao(), list))
confere("workers_render >= 1", maquina.workers_render() >= 1)
confere("paralelos >= 1", maquina.paralelos("leve") >= 1 and maquina.paralelos("pesado") >= 1)
confere("transcritor com args", isinstance(maquina.transcritor().get("args"), list))
try:
    maquina.args_encoder("vp9")
    confere("codec inválido dá erro", False)
except ValueError:
    confere("codec inválido dá erro", True)

print(f"\n{'TUDO OK' if not falhas else f'{len(falhas)} FALHA(S): ' + '; '.join(falhas)}")
sys.exit(1 if falhas else 0)

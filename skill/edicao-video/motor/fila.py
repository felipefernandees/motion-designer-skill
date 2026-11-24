#!/usr/bin/env python3
"""Fila entre terminais: quantos trabalhos PESADOS rodam ao mesmo tempo nesta máquina, não importa quantos terminais.

Uso no código:
    from fila import vaga
    with vaga("render"):      # espera a vez; o lugar é liberado sozinho no fim (ou se o processo morrer)
        ...
Uso na linha de comando:
    fila.py                    mostra quem está ocupando cada fila agora

Filas e limites (2026-11-24, PC Ryzen 7 7800X3D + RTX 5070 + 32 GB; perfil em motor/maquina.py):
    render   1   render final ou de rascunho (raea ou Chrome): já usa a máquina inteira sozinho
    gpu      2   codificação pesada na placa (proxy do preparar.py, cor.py aplicar): 2 juntos ainda rendem, 3 brigam
    whisper  2   transcrição com o modelo na placa (takes.py, preparar.py)
FILA_<NOME>=N muda o limite (ex.: FILA_GPU=1 numa máquina fraca). Trabalho leve (voz, pauta, escrever motion) não entra em fila.

Como funciona: cada lugar é um arquivo travado pelo sistema operacional (msvcrt no Windows, flock no Mac/Linux).
A trava some sozinha quando o processo acaba, mesmo se ele quebrar: não sobra fila presa."""
import os
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

if os.name == "nt":  # importado aqui: o lugar é solto também no fim do Python, quando import já não funciona
    import msvcrt
else:
    import fcntl

LIMITES = {"render": 1, "gpu": 2, "whisper": 2}
PASTA = Path(os.environ.get("FILA_PASTA", Path(tempfile.gettempdir()) / "edicao-video-fila"))


def limite(nome):
    return max(1, int(os.environ.get(f"FILA_{nome.upper()}", LIMITES.get(nome, 1))))


def _trava(fd):
    if os.name == "nt":
        os.lseek(fd, 0, os.SEEK_SET)
        msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
    else:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)


def _solta(fd):
    try:
        if os.name == "nt":
            os.lseek(fd, 0, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
        else:
            fcntl.flock(fd, fcntl.LOCK_UN)
    finally:
        os.close(fd)


def _tenta(nome):
    PASTA.mkdir(parents=True, exist_ok=True)
    for i in range(limite(nome)):
        arq = PASTA / f"{nome}-{i}.trava"
        fd = os.open(arq, os.O_RDWR | os.O_CREAT, 0o644)
        try:
            _trava(fd)
        except OSError:
            os.close(fd)
            continue
        (PASTA / f"{nome}-{i}.quem").write_text(f"{os.getpid()} {time.strftime('%H:%M:%S')} {' '.join(sys.argv)[:160]}", encoding="utf-8")
        return fd
    return None


@contextmanager
def vaga(nome, aviso=True):
    fd = _tenta(nome)
    if fd is None and aviso:
        print(f"fila {nome}: {limite(nome)} ocupado(s) por outro terminal; esperando a vez (python3 motor/fila.py mostra quem)", file=sys.stderr)
    t0 = time.time()
    while fd is None:
        time.sleep(3)
        fd = _tenta(nome)
    if aviso and time.time() - t0 > 3:
        print(f"fila {nome}: liberou depois de {time.time() - t0:.0f}s", file=sys.stderr)
    try:
        yield
    finally:
        _solta(fd)


def mostra():
    for nome in LIMITES:
        ocup = []
        for i in range(limite(nome)):
            arq = PASTA / f"{nome}-{i}.trava"
            if not arq.exists():
                continue
            fd = os.open(arq, os.O_RDWR)
            try:
                _trava(fd)
                _solta(fd)
            except OSError:
                os.close(fd)
                q = PASTA / f"{nome}-{i}.quem"
                ocup.append(q.read_text(encoding="utf-8") if q.exists() else "?")
        print(f"{nome}: {len(ocup)}/{limite(nome)} ocupado(s)" + "".join(f"\n  - {o}" for o in ocup))


if __name__ == "__main__":
    mostra()

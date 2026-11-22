#!/usr/bin/env python3
"""Perfil da máquina: detecta UMA vez (por execução) o que este computador tem e decide o que os scripts do motor usam.

Uso: maquina.py            resumo em português (o que foi detectado e o que foi decidido)
     maquina.py --json     o perfil inteiro em JSON

API (combinada com os outros scripts, não mude os nomes):
  perfil()                               dict com tudo que foi detectado e decidido
  args_encoder("h264"|"hevc", qualidade="alta"|"proxy")   argumentos de vídeo do ffmpeg, sempre com -pix_fmt yuv420p.
                                         Não traz -g: quem precisa de keyframe por segundo passa "-g" depois.
                                         "alta" = imagem que vai pro vídeo final (o proxy da câmera do preparar.py);
                                         "proxy" = leve, só pra prévia e rascunho.
  args_decodificacao()                   ["-hwaccel", "..."] (vai ANTES do -i) ou []
  workers_render()                       quantos Chromes o HyperFrames abre no render
  paralelos(peso="leve"|"pesado")        quantas tarefas ao mesmo tempo (leve: transcrição de trecho; pesado: um render por arquivo)
  transcritor()                          motor de transcrição e argumentos extras (whisper.cpp com Metal, CUDA ou CPU)

Sobrescrita manual: maquina/local.json (fora do Git), por exemplo
  {"encoder_h264": "libx264", "decodificacao": "nenhuma", "workers_render": 3, "paralelos_leve": 2}
Chaves aceitas: as de perfil()["decisao"]. Guia de instalação (Windows com NVIDIA): maquina/LEIA.md."""
import ctypes
import functools
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PASTA = Path(__file__).resolve().parents[1] / "maquina"
LOCAL = PASTA / "local.json"
MAX_WORKERS = 6  # teto do render: acima disso o ganho some (o encode e o disco viram o gargalo) e o risco de estourar a RAM cresce


def _roda(cmd, timeout=20):
    """stdout de um comando, ou '' se ele não existir, falhar ou travar (detecção nunca derruba o script)."""
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, encoding="utf-8", errors="replace")
        return r.stdout if r.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


# ---------- detecção (o que a máquina TEM) ----------
def _memoria_gb():
    s = platform.system()
    try:
        if s == "Darwin":
            return int(_roda(["sysctl", "-n", "hw.memsize"]).strip()) / 2**30
        if s == "Windows":
            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong), ("ullTotalPhys", ctypes.c_ulonglong),
                            ("ullAvailPhys", ctypes.c_ulonglong), ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong), ("sullAvailExtendedVirtual", ctypes.c_ulonglong)]
            m = MEMORYSTATUSEX()
            m.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            return m.ullTotalPhys / 2**30
        for linha in Path("/proc/meminfo").read_text().splitlines():
            if linha.startswith("MemTotal:"):
                return int(linha.split()[1]) / 2**20
    except Exception:
        pass
    return 0.0


def _cpu():
    s = platform.system()
    logicos = os.cpu_count() or 1
    fisicos, nome = None, platform.processor() or ""
    if s == "Darwin":
        fisicos = int(_roda(["sysctl", "-n", "hw.physicalcpu"]).strip() or 0) or None
        nome = _roda(["sysctl", "-n", "machdep.cpu.brand_string"]).strip() or nome
    elif s == "Linux":
        try:
            info = Path("/proc/cpuinfo").read_text()
            nome = next((l.split(":", 1)[1].strip() for l in info.splitlines() if l.startswith("model name")), nome)
            pares = set()
            for bloco in info.split("\n\n"):
                f = dict((k.strip(), v.strip()) for k, _, v in (l.partition(":") for l in bloco.splitlines()))
                if "core id" in f:
                    pares.add((f.get("physical id", "0"), f["core id"]))
            fisicos = len(pares) or None
        except Exception:
            pass
    return {"nome": nome, "logicos": logicos, "fisicos": fisicos}


def _gpus():
    """Placas de vídeo. NVIDIA pelo nvidia-smi (Windows e Linux); Mac pelo system_profiler; Windows sem NVIDIA pelo PowerShell (só informativo)."""
    out = []
    smi = _roda(["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader,nounits"])
    for linha in smi.strip().splitlines():
        p = [x.strip() for x in linha.split(",")]
        if len(p) >= 3:
            try:
                vram = round(float(p[1]) / 1024, 1)
            except ValueError:
                vram = None
            out.append({"nome": p[0], "fabricante": "nvidia", "vram_gb": vram, "driver": p[2]})
    if out:
        return out
    s = platform.system()
    if s == "Darwin":
        try:
            for g in json.loads(_roda(["system_profiler", "SPDisplaysDataType", "-json"]) or "{}").get("SPDisplaysDataType", []):
                out.append({"nome": g.get("sppci_model", g.get("_name", "")), "fabricante": "apple" if "Apple" in g.get("sppci_model", "") else g.get("spdisplays_vendor", ""),
                            "nucleos": int(g["sppci_cores"]) if str(g.get("sppci_cores", "")).isdigit() else None, "metal": g.get("spdisplays_mtlgpufamilysupport", "")})
        except (ValueError, TypeError):
            pass
    elif s == "Windows":
        for nome in _roda(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_VideoController).Name"]).strip().splitlines():
            if nome.strip():
                fab = "amd" if re.search(r"AMD|Radeon", nome, re.I) else "intel" if "Intel" in nome else "nvidia" if "NVIDIA" in nome.upper() else ""
                out.append({"nome": nome.strip(), "fabricante": fab})
    return out


def _ffmpeg():
    b = shutil.which("ffmpeg")
    if not b:
        return {"caminho": None, "versao": "", "encoders": [], "hwaccels": []}
    versao = (_roda([b, "-hide_banner", "-version"]).splitlines() or [""])[0]
    enc = re.findall(r"^\s*V\S*\s+(\S+)", _roda([b, "-hide_banner", "-encoders"]), re.M)
    hw = [l.strip() for l in _roda([b, "-hide_banner", "-hwaccels"]).splitlines()[1:] if l.strip()]
    return {"caminho": b, "versao": versao, "encoders": enc, "hwaccels": hw}


def _whisper():
    b = os.environ.get("WHISPER_BIN") or shutil.which("whisper-cli") or shutil.which("whisper-cpp") or shutil.which("main")
    d = Path(b).resolve().parent if b else None
    # o release do whisper.cpp pra Windows com CUDA traz ggml-cuda.dll (e cublas) ao lado do whisper-cli.exe
    cuda = bool(d and (any(d.glob("ggml-cuda*")) or any(d.glob("cublas64*")) or any(d.glob("libggml-cuda*"))))
    try:
        import importlib.util
        fw = importlib.util.find_spec("faster_whisper") is not None
    except Exception:
        fw = False
    return {"bin": b, "cuda": cuda, "faster_whisper": fw}


def coleta():
    """Tudo que a máquina TEM (sem decidir nada). Os testes trocam isto por dados falsos."""
    return {"sistema": platform.system(), "versao_sistema": platform.release(), "arquitetura": platform.machine(), "cpu": _cpu(),
            "memoria_gb": round(_memoria_gb(), 1), "gpus": _gpus(), "ffmpeg": _ffmpeg(), "whisper": _whisper()}


# ---------- testes rápidos (o encoder listado pode não funcionar: driver velho, ffmpeg antigo pra placa nova) ----------
def testa_encoder(nome, ffmpeg="ffmpeg"):
    """Codifica 5 quadros minúsculos com o encoder. RTX série 50 com ffmpeg antigo LISTA h264_nvenc mas falha aqui."""
    cmd = [ffmpeg, "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=320x240:r=30:d=0.2", "-c:v", nome, "-pix_fmt", "yuv420p", "-f", "null", "-"]
    try:
        return subprocess.run(cmd, capture_output=True, timeout=30).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def testa_hwaccel(nome, ffmpeg="ffmpeg"):
    """Decodifica um H.264 minúsculo pela aceleração. Falha de inicialização aparece como 'Failed setup' no log."""
    try:
        with tempfile.TemporaryDirectory() as tmp:
            arq = Path(tmp) / "t.mp4"
            if subprocess.run([ffmpeg, "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=320x240:r=30:d=0.2", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(arq)],
                              capture_output=True, timeout=30).returncode != 0:
                return False
            r = subprocess.run([ffmpeg, "-v", "warning", "-hwaccel", nome, "-i", str(arq), "-f", "null", "-"], capture_output=True, text=True, timeout=30)
            return r.returncode == 0 and not re.search(r"Failed setup|hwaccel initiali[sz]ation returned error|Could not dynamically load", r.stderr)
    except (OSError, subprocess.SubprocessError):
        return False


# ---------- decisão (o que os scripts USAM) ----------
def _le_local():
    if not LOCAL.exists():
        return {}
    try:
        return json.loads(LOCAL.read_text(encoding="utf-8"))
    except ValueError as e:
        print(f"AVISO: {LOCAL} inválido ({e}); ignorado", file=sys.stderr)
        return {}


def decide(c, testa_enc=None, testa_hw=None, local=None):
    """Perfil a partir da coleta. testa_enc/testa_hw/local são injetáveis pros testes (simular Windows com RTX)."""
    ff = c["ffmpeg"].get("caminho") or "ffmpeg"
    testa_enc = testa_enc or (lambda n: testa_encoder(n, ff))
    testa_hw = testa_hw or (lambda n: testa_hwaccel(n, ff))
    local = _le_local() if local is None else local
    enc, hw = set(c["ffmpeg"]["encoders"]), set(c["ffmpeg"]["hwaccels"])
    nvidia = any(g.get("fabricante") == "nvidia" for g in c["gpus"])
    mac = c["sistema"] == "Darwin"
    logicos, mem = c["cpu"]["logicos"], round(c["memoria_gb"] or 8)  # arredonda: 32 GB aparece como 31,9 no Windows
    avisos = []

    def escolhe(codec):
        candidatos = ([f"{codec}_nvenc"] if nvidia else []) + ([f"{codec}_videotoolbox"] if mac else []) + ["libx264" if codec == "h264" else "libx265"]
        for e in candidatos:
            if e in enc and (e.startswith("lib") or testa_enc(e)):
                return e
            if e in enc and not e.startswith("lib"):
                avisos.append(f"{e} aparece no ffmpeg mas falhou no teste (driver da placa ou ffmpeg antigo demais pra ela); caindo pro próximo")
        return None

    dec = {"encoder_h264": escolhe("h264"), "encoder_hevc": escolhe("hevc")}
    if dec["encoder_h264"] is None:
        avisos.append("o ffmpeg desta máquina não tem nenhum encoder H.264 (nem libx264): instale um build completo")
    # decodificação: o bruto 4K HEVC 10 bits é o gargalo do proxy. Medido no M4 em 2026-11-22: 2,7x mais rápido e quadro idêntico
    acel = "cuda" if nvidia and "cuda" in hw else "videotoolbox" if mac and "videotoolbox" in hw else None
    if acel and not testa_hw(acel):
        avisos.append(f"aceleração de decodificação '{acel}' listada mas falhou no teste; decodificando na CPU")
        acel = None
    dec["decodificacao"] = acel or "nenhuma"
    # render: cada worker é um Chrome de ~1,5 a 2 GB. Reserva ~10 GB pro sistema, o ffmpeg do encode e o Node.
    # 16 GB -> 2 (o "auto" do HyperFrames abria 5 e estourava um Mac de 16 GB); 32 GB com 16 threads -> 6.
    dec["workers_render"] = max(1, min(MAX_WORKERS, logicos // 2, int((mem - 10) / 2.5)))
    # paralelos: leve = trechos de transcrição (whisper pequeno, ~1 GB cada); pesado = render ou encode 4K por arquivo.
    # Medido no M4 (takes.py, 120 s, saída idêntica): 1 trecho por vez 9,9 s; 2: 6,6 s; 3: 5,4 s; 4: 4,5 s
    dec["paralelos_leve"] = max(1, min(4, logicos // 2, int(mem // 4)))
    dec["paralelos_pesado"] = max(1, min(logicos // 8, int(mem // 16)))
    w = c["whisper"]
    if mac and any(g.get("fabricante") == "apple" for g in c["gpus"]):
        tacel, nota = "metal", "whisper.cpp do Homebrew já usa a GPU (Metal) sozinho"
    elif nvidia and w.get("cuda"):
        tacel, nota = "cuda", "whisper.cpp compilado com CUDA (ggml-cuda ao lado do executável)"
    elif nvidia:
        tacel, nota = "cpu", ("whisper.cpp SEM CUDA numa máquina com NVIDIA: baixe o release cublas do whisper.cpp (maquina/LEIA.md)"
                              + ("; faster-whisper está instalado, mas o motor ainda não fala com ele" if w.get("faster_whisper") else ""))
        avisos.append(nota)
    else:
        tacel, nota = "cpu", "whisper.cpp na CPU"
    # threads por processo: 4 (o padrão do whisper.cpp). Medido no M4 com 4 trechos juntos: -t 2 4,0 a 4,8 s; -t 3 3,6 a 4,3 s; -t 4 3,6 a 4,0 s
    threads = max(1, min(4, logicos))
    dec["transcritor"] = {"motor": "whisper.cpp", "bin": w.get("bin"), "aceleracao": tacel, "args": ["-t", str(threads)], "nota": nota}

    for k, v in local.items():  # sobrescrita manual
        if k not in dec:
            avisos.append(f"maquina/local.json: chave desconhecida '{k}' (aceitas: {', '.join(dec)})")
        elif k.startswith("encoder_") and v not in enc:
            avisos.append(f"maquina/local.json: {k}={v} não existe neste ffmpeg; mantido {dec[k]}")
        elif k == "transcritor" and isinstance(v, dict):
            dec[k] = {**dec[k], **v}
        else:
            dec[k] = v
    return {"detectado": c, "decisao": dec, "local": local, "avisos": avisos}


@functools.lru_cache(maxsize=1)
def _perfil_cache():
    return decide(coleta())


def perfil():
    return _perfil_cache()


# ---------- API ----------
QUALIDADE = {  # medido no M4 (2026-11-22, 15 s do bruto D-Log 4K -> 1080p): x264 crf 18 SSIM 0,9922; VideoToolbox q 80 SSIM 0,9927 em 1/5 do tempo
    "libx264": {"alta": ["-crf", "18", "-preset", "fast"], "proxy": ["-crf", "23", "-preset", "veryfast"]},
    "libx265": {"alta": ["-crf", "20", "-preset", "fast", "-tag:v", "hvc1"], "proxy": ["-crf", "26", "-preset", "veryfast", "-tag:v", "hvc1"]},
    "h264_videotoolbox": {"alta": ["-q:v", "80"], "proxy": ["-q:v", "60"]},
    "hevc_videotoolbox": {"alta": ["-q:v", "75", "-tag:v", "hvc1"], "proxy": ["-q:v", "55", "-tag:v", "hvc1"]},
    # NVENC: qualidade constante (vbr + cq com -b:v 0). NÃO testado numa placa real (só no teste com dados falsos)
    "h264_nvenc": {"alta": ["-preset", "p5", "-tune", "hq", "-rc", "vbr", "-cq", "19", "-b:v", "0", "-spatial-aq", "1"],
                   "proxy": ["-preset", "p3", "-rc", "vbr", "-cq", "25", "-b:v", "0"]},
    "hevc_nvenc": {"alta": ["-preset", "p5", "-tune", "hq", "-rc", "vbr", "-cq", "21", "-b:v", "0", "-spatial-aq", "1", "-tag:v", "hvc1"],
                   "proxy": ["-preset", "p3", "-rc", "vbr", "-cq", "27", "-b:v", "0", "-tag:v", "hvc1"]},
}


def args_encoder(codec="h264", qualidade="alta"):
    if codec not in ("h264", "hevc") or qualidade not in ("alta", "proxy"):
        raise ValueError(f"args_encoder: codec h264|hevc e qualidade alta|proxy (veio {codec!r}, {qualidade!r})")
    e = perfil()["decisao"][f"encoder_{codec}"]
    if e is None:
        raise RuntimeError(f"nenhum encoder {codec} neste ffmpeg (python3 motor/maquina.py)")
    return ["-c:v", e] + QUALIDADE.get(e, QUALIDADE["libx264"])[qualidade] + ["-pix_fmt", "yuv420p"]


def args_decodificacao():
    d = perfil()["decisao"]["decodificacao"]
    return [] if d in (None, "", "nenhuma") else ["-hwaccel", d]


def workers_render():
    return int(perfil()["decisao"]["workers_render"])


def paralelos(peso="leve"):
    if peso not in ("leve", "pesado"):
        raise ValueError("paralelos: peso leve|pesado")
    return int(perfil()["decisao"][f"paralelos_{peso}"])


def transcritor():
    return dict(perfil()["decisao"]["transcritor"])


def resumo(p):
    c, d = p["detectado"], p["decisao"]
    g = ", ".join(f"{x['nome']}" + (f" ({x['vram_gb']} GB)" if x.get("vram_gb") else "") + (f" ({x['nucleos']} núcleos)" if x.get("nucleos") else "") for x in c["gpus"]) or "nenhuma detectada"
    cpu = c["cpu"]
    linhas = [
        "Máquina",
        f"  sistema       {c['sistema']} {c['versao_sistema']} ({c['arquitetura']})",
        f"  processador   {cpu['nome'] or '?'}: {cpu['logicos']} threads" + (f", {cpu['fisicos']} núcleos" if cpu.get("fisicos") else ""),
        f"  memória       {c['memoria_gb']} GB",
        f"  placa         {g}",
        f"  ffmpeg        {c['ffmpeg']['versao'] or 'NÃO ENCONTRADO'}",
        f"  aceleração    {', '.join(c['ffmpeg']['hwaccels']) or 'nenhuma'}",
        f"  whisper       {c['whisper']['bin'] or 'NÃO ENCONTRADO'}",
        "Decidido (o que os scripts usam)",
        f"  vídeo H.264   {d['encoder_h264']}   ({' '.join(args_encoder('h264')) if d['encoder_h264'] else '-'})",
        f"  vídeo HEVC    {d['encoder_hevc']}",
        f"  decodificar   {d['decodificacao']}" + ("   (bruto 4K HEVC decodificado na placa)" if d["decodificacao"] != "nenhuma" else "   (na CPU)"),
        f"  render        {d['workers_render']} Chromes ao mesmo tempo (render.py --workers)",
        f"  paralelo      {d['paralelos_leve']} tarefas leves (transcrição), {d['paralelos_pesado']} pesadas (render por arquivo)",
        f"  transcrição   {d['transcritor']['motor']} na {d['transcritor']['aceleracao']} {' '.join(d['transcritor']['args'])}  ({d['transcritor']['nota']})",
    ]
    if p["local"]:
        linhas.append(f"Sobrescrito por {LOCAL.name}: {', '.join(p['local'])}")
    linhas += [f"AVISO: {a}" for a in p["avisos"]]
    return "\n".join(linhas)


if __name__ == "__main__":
    p = perfil()
    print(json.dumps(p, ensure_ascii=False, indent=1) if "--json" in sys.argv else resumo(p))

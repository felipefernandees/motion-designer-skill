"""Base dos scripts do motor HyperFrames (motor/). Tudo em Python pra rodar igual em macOS, Windows e Linux."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

RAIZ = next((p for p in Path(__file__).resolve().parents if (p / "studio-hf").exists()), Path(__file__).resolve().parents[3])  # raiz do repositório (o link em .claude/skills resolve pra cá)
STUDIO = Path(os.environ.get("MOTION_STUDIO_HF", RAIZ / "studio-hf")).resolve()
PUBLIC = STUDIO / "public"
WIN = os.name == "nt"


def falha(msg):
    print(f"ERRO: {msg}", file=sys.stderr)
    sys.exit(1)


def precisa(*binarios):
    for b in binarios:
        if not shutil.which(b):
            falha(f"'{b}' não está instalado ou não está no PATH (veja PORTABILIDADE.md na raiz do repositório)")


def _versao_node(node):
    try:
        return int(subprocess.run([node, "-p", "process.versions.node.split('.')[0]"], capture_output=True, text=True).stdout.strip())
    except Exception:
        return 0


def ambiente_node():
    """Ambiente com Node 22+ na frente do PATH (o HyperFrames exige). Procura o node do PATH e, se for antigo,
    as versões do nvm (macOS/Linux), do nvm-windows e do fnm."""
    env = dict(os.environ)
    atual = shutil.which("node")
    if atual and _versao_node(atual) >= 22:
        return env
    candidatos = []
    casa = Path.home()
    for base, padrao in [(casa / ".nvm" / "versions" / "node", "v*/bin"), (Path(os.environ.get("NVM_HOME", casa / "AppData" / "Roaming" / "nvm")), "v*"),
                         (casa / ".local" / "share" / "fnm" / "node-versions", "v*/installation/bin"), (casa / "Library" / "Application Support" / "fnm" / "node-versions", "v*/installation/bin")]:
        if base.exists():
            candidatos += sorted(base.glob(padrao), reverse=True)
    for d in candidatos:
        node = d / ("node.exe" if WIN else "node")
        if node.exists() and _versao_node(str(node)) >= 22:
            env["PATH"] = str(d) + os.pathsep + env.get("PATH", "")
            return env
    falha("o HyperFrames precisa de Node 22 ou mais novo. Instale (https://nodejs.org) ou, com nvm: nvm install 22")


def hyperframes(args, cwd, quieto=False):
    """Roda a CLI do HyperFrames instalada no studio-hf (versão fixada no package.json)."""
    bin_ = STUDIO / "node_modules" / ".bin" / ("hyperframes.cmd" if WIN else "hyperframes")
    if not bin_.exists():
        falha(f"HyperFrames não instalado em {STUDIO} (rode instalar.sh ou: cd studio-hf && npm install)")
    r = subprocess.run([str(bin_)] + [str(a) for a in args], cwd=str(cwd), env=ambiente_node(), capture_output=quieto, text=True)
    if r.returncode != 0:
        if quieto:
            sys.stderr.write((r.stdout or "")[-3000:] + (r.stderr or "")[-3000:])
        falha(f"hyperframes {args[0]} falhou (código {r.returncode})")
    return r


def projeto(arg):
    """Acha a pasta do vídeo: caminho direto, caminho dentro de studio-hf/acervo, ou só o nome da pasta."""
    for p in (Path(arg), STUDIO / "acervo" / arg, STUDIO / arg):
        if (p / "montar.py").exists():
            return p.resolve()
    achados = [p.parent for p in (STUDIO / "acervo").rglob("montar.py") if p.parent.name == arg]
    if len(achados) == 1:
        return achados[0].resolve()
    falha(f"vídeo não encontrado: {arg} (esperava uma pasta com montar.py em {STUDIO / 'acervo'})" + (f"; nome ambíguo: {achados}" if achados else ""))


def montar(pasta):
    # carrega o kit DESTE estúdio antes de rodar o montar.py do vídeo: a pasta do vídeo pode ser um link pra outro
    # repositório (acervo pessoal) e, sem isso, o montar.py acharia o kit de lá pelo caminho resolvido
    codigo = ("import sys, runpy; sys.path.insert(0, sys.argv[1]); import kit; sys.argv = ['montar.py'] + sys.argv[2:]; "
              "runpy.run_path('montar.py', run_name='__main__')")
    r = subprocess.run([sys.executable, "-c", codigo, str(STUDIO)], cwd=str(pasta))
    if r.returncode != 0:
        falha("montar.py falhou")


def meta(pasta):
    import json
    return json.loads((pasta / "video.json").read_text(encoding="utf-8"))


def whisper():
    """Binário e modelo do whisper.cpp. WHISPER_BIN / WHISPER_MODELO sobrescrevem."""
    b = os.environ.get("WHISPER_BIN") or shutil.which("whisper-cli") or shutil.which("whisper-cpp") or shutil.which("main")
    if not b:
        falha("whisper-cli não encontrado (macOS: brew install whisper-cpp; Windows: baixe o whisper.cpp e aponte WHISPER_BIN)")
    m = os.environ.get("WHISPER_MODELO", str(Path.home() / ".cache" / "whisper-cpp" / "ggml-base.bin"))
    if not Path(m).exists():
        falha(f"modelo do whisper não encontrado: {m} (o instalar.sh baixa; ou aponte WHISPER_MODELO)")
    return b, m


def whisper_alinhamento():
    """Modelo do alinhamento palavra a palavra (preparar.py) e o preset de DTW dele no whisper.cpp.
    Padrão: ggml-small.bin (medido em 2026-10-14: o small com DTW acerta mais que o turbo e que o base).
    WHISPER_ALINHAR sobrescreve. Sem o small, cai no modelo da transcrição com aviso."""
    import re
    b, m = whisper()
    a = os.environ.get("WHISPER_ALINHAR", str(Path.home() / ".cache" / "whisper-cpp" / "ggml-small.bin"))
    if Path(a).exists():
        m = a
    else:
        print(f"AVISO: {a} não existe, alinhando com {Path(m).name} (pior; rode o instalar.py pra baixar o small)", file=sys.stderr)
    nome = Path(m).name.lower()
    preset = next((p for k, p in [("large-v3-turbo", "large.v3.turbo"), ("large-v3", "large.v3"), ("large-v2", "large.v2"), ("medium", "medium"),
                                  ("small", "small"), ("base", "base"), ("tiny", "tiny")] if re.search(rf"ggml-{k}(\.en)?[-_.]", nome + ".")), None)
    return b, m, preset


def duracao(arq):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(arq)], capture_output=True, text=True, check=True).stdout.strip())


def orientacao(arq):
    """'vertical' (em pé, reels) ou 'horizontal' (deitado, YouTube) do vídeo, já girando quando a câmera gravou de lado
    (rotação nos metadados, comum no iPhone)."""
    import json
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:stream_tags=rotate:stream_side_data=rotation",
                        "-of", "json", str(arq)], capture_output=True, text=True, check=True)
    s = json.loads(r.stdout)["streams"][0]
    w, h = s["width"], s["height"]
    rot = abs(int(float(s.get("tags", {}).get("rotate", 0) or next((d.get("rotation", 0) for d in s.get("side_data_list", []) if "rotation" in d), 0))))
    if rot % 180 == 90:
        w, h = h, w
    return "vertical" if h > w else "horizontal"

#!/usr/bin/env python3
"""Instala o kit de edição de vídeo (skill edicao-video: edição + motion design, e o motor HyperFrames).
Pode rodar de novo quando quiser (é idempotente).
Uso: python3 instalar.py --pasta <segundo cérebro>   liga a skill DENTRO dessa pasta, em .claude/skills/ (Claude Code)
                                                     e .agents/skills/ (Codex e Antigravity). É o jeito recomendado.
     python3 instalar.py              liga a skill no seu usuário (~/.claude/skills/), pra valer em qualquer pasta
     python3 instalar.py --sem-link   instala sem ligar as skills
     python3 instalar.py --legado     instala também o motor antigo (Remotion, pasta studio/)
No macOS e no Linux, ./instalar.sh faz a mesma coisa. No Windows: py instalar.py"""
import json
import os
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
STUDIO, LEGADO, SKILL = RAIZ / "studio-hf", RAIZ / "studio", RAIZ / "skill" / "edicao-video"
sys.path.insert(0, str(SKILL / "motor"))
import comum  # noqa: E402

WIN = os.name == "nt"
COR = sys.stdout.isatty() and not WIN
faltou = []


def ok(m):
    print(("  \033[32m✓\033[0m " if COR else "  ok  ") + m)


def falta(m):
    print(("  \033[31m✗\033[0m " if COR else "  FALTA  ") + m)
    faltou.append(m)


def baixa(url, dest):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (motion-designer instalar.py)"})
    with urllib.request.urlopen(req, timeout=120) as r, open(dest, "wb") as f:
        shutil.copyfileobj(r, f)


if "--pasta" in sys.argv:  # confere a pasta ANTES dos downloads (o passo 6 usa)
    _i = sys.argv.index("--pasta")
    _p = Path(sys.argv[_i + 1]).expanduser().resolve() if _i + 1 < len(sys.argv) else None
    if not _p or not _p.is_dir():
        sys.exit(f"--pasta precisa de uma pasta que exista (recebi: {_p})")
BREW = "brew install" if sys.platform == "darwin" else ("winget install" if WIN else "instale pelo gerenciador de pacotes:")
print("1/7 · Dependências do sistema")
env = None
try:
    env = comum.ambiente_node()
    v = subprocess.run(["node", "-v"], capture_output=True, text=True, env=env, shell=WIN).stdout.strip()
    ok(f"Node {v}")
except SystemExit:
    falta("Node 22 ou mais novo (https://nodejs.org; com nvm: nvm install 22)")
ok("ffmpeg") if shutil.which("ffmpeg") and shutil.which("ffprobe") else falta(f"ffmpeg ({BREW} ffmpeg)")
ok(f"python {sys.version.split()[0]}")
# a etapa de cor (motor/cor.py) e o portão qa/cor_camera.py precisam de numpy e Pillow
for _mod, _pip in (("numpy", "numpy"), ("PIL", "pillow")):
    try:
        __import__(_mod)
        ok(f"python: {_pip}")
    except ImportError:
        falta(f"{_pip} ({'py' if WIN else 'python3'} -m pip install {_pip})")
wb =os.environ.get("WHISPER_BIN") or shutil.which("whisper-cli") or shutil.which("whisper-cpp")
ok("whisper-cli (transcrição local)") if wb else falta("whisper.cpp (macOS: brew install whisper-cpp; Windows: baixe o release do whisper.cpp e aponte WHISPER_BIN pro whisper-cli.exe)")
print("  · yt-dlp (opcional, baixar vídeo de referência): " + ("ok" if shutil.which("yt-dlp") else f"{BREW} yt-dlp"))
print("  · gh (opcional, mandar/receber melhorias): " + ("ok" if shutil.which("gh") else f"{BREW} gh"))
if faltou:
    sys.exit("Instale o que falta e rode de novo.")

print("2/7 · Pacotes do estúdio (HyperFrames, GSAP, fontes, logos)")
subprocess.run(["npm", "install", "--no-fund", "--no-audit", "--loglevel=error"], cwd=STUDIO, env=env, check=True, shell=WIN)
ok("npm install em studio-hf/")
if "--legado" in sys.argv:
    subprocess.run(["npm", "install", "--no-fund", "--no-audit", "--loglevel=error"], cwd=LEGADO, env=env, check=True, shell=WIN)
    ok("npm install em studio/ (motor legado Remotion)")

print("3/7 · Modelos do whisper (transcrição ~150 MB + alinhamento por palavra ~470 MB)")
mod = Path(os.environ.get("WHISPER_MODELO", Path.home() / ".cache" / "whisper-cpp" / "ggml-base.bin"))
if mod.exists():
    ok(f"já existe: {mod}")
else:
    mod.parent.mkdir(parents=True, exist_ok=True)
    baixa("https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-base.bin", mod)
    ok(f"baixado: {mod}")
ali = Path(os.environ.get("WHISPER_ALINHAR", Path.home() / ".cache" / "whisper-cpp" / "ggml-small.bin"))
if ali.exists():
    ok(f"já existe: {ali}")
else:
    baixa("https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-small.bin", ali)  # ~470 MB: tempo por palavra do preparar.py
    ok(f"baixado: {ali}")
print("     (qualidade melhor: baixe ggml-large-v3-turbo-q5_0.bin do mesmo repositório e exporte WHISPER_MODELO=<caminho>)")

print("4/7 · Logos oficiais (~950 apps e IAs, pacote aberto @lobehub/icons + oficiais extras)")
logos = STUDIO / "public" / "logos"
logos.mkdir(parents=True, exist_ok=True)
for svg in (STUDIO / "node_modules" / "@lobehub" / "icons-static-svg" / "icons").glob("*.svg"):
    if not (logos / svg.name).exists():
        shutil.copy2(svg, logos / svg.name)
HF = "https://raw.githubusercontent.com/heygen-com/hyperframes/main/docs/logo"
try:
    if not (logos / "hyperframes-color.svg").exists():
        baixa(f"{HF}/symbol-dark.svg", logos / "hf.tmp")
        txt = (logos / "hf.tmp").read_text(encoding="utf-8").replace('<rect width="100" height="100" fill="black"/>', "")
        (logos / "hyperframes-color.svg").write_text(txt, encoding="utf-8")
        (logos / "hf.tmp").unlink()
        baixa(f"{HF}/light.svg", logos / "hyperframes-text.svg")
        baixa(f"{HF}/dark.svg", logos / "hyperframes-text-branco.svg")
except Exception as e:
    print(f"  · logo do HyperFrames não baixou ({e}); o resto segue")
ok(f"{len(list(logos.glob('*.svg')))} logos em studio-hf/public/logos")

print("5/7 · Sons de interface (gravados; Mixkit, licença gratuita pra uso comercial)")
ui = STUDIO / "public" / "sfx" / "ui"
ui.mkdir(parents=True, exist_ok=True)
for mk, nome, dur in [(3005, "pop-leve", .18), (1109, "click-select", .35), (2356, "pop-notificacao", .3), (2354, "msg-pop", .6),
                      (1393, "digitando-celular", 1.3), (275, "hf-click-soft", .3), (2364, "hf-pop", .4), (1386, "hf-key-press", .25)]:
    dest = ui / f"{nome}.mp3"
    if dest.exists():
        continue
    tmp = ui / f"_{nome}.mp3"
    try:
        baixa(f"https://assets.mixkit.co/active_storage/sfx/{mk}/{mk}-preview.mp3", tmp)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(tmp), "-af", f"silenceremove=start_periods=1:start_threshold=-45dB,atrim=0:{dur},afade=t=out:st={max(0, dur - .12):.2f}:d=0.12",
                        "-ar", "44100", str(dest)], check=True)
    except Exception as e:
        print(f"  · som {nome} não baixou ({e}); fica mudo até rodar de novo")
    finally:
        tmp.unlink(missing_ok=True)
(ui / "LICENCA.txt").write_text("Sons: Mixkit (https://mixkit.co/license/#sfxFree), uso comercial liberado, sem atribuição.\n", encoding="utf-8")
ok(f"{len(list(ui.glob('*.mp3')))} sons em studio-hf/public/sfx/ui")

print("6/7 · Ligar a skill (edicao-video)")
for nome in ("edicao-video",):  # memória pessoal começa do modelo (fica fora do Git)
    if not (SKILL.parent / nome / "MEMORY.md").exists() and (SKILL / "MEMORY.exemplo.md").exists():
        shutil.copy2(SKILL / "MEMORY.exemplo.md", SKILL.parent / nome / "MEMORY.md")


def liga(orig, alvo):
    """Link da pasta da skill (symlink; no Windows sem permissão, junção). Não mexe no que já existe."""
    alvo.parent.mkdir(parents=True, exist_ok=True)
    if alvo.is_symlink() or alvo.exists():
        if alvo.resolve() == orig.resolve():
            ok(f"já ligada: {alvo}")
        else:
            print(f"  · já existe {alvo} apontando pra outro lugar (não mexi; apague ou renomeie se quiser trocar)")
        return
    try:
        os.symlink(orig, alvo, target_is_directory=True)
    except OSError:  # Windows sem permissão de symlink: junção de diretório
        subprocess.run(["cmd", "/c", "mklink", "/J", str(alvo), str(orig)], check=True)
    ok(f"ligada: {alvo}")


pasta = None
if "--pasta" in sys.argv:
    i = sys.argv.index("--pasta")
    if i + 1 >= len(sys.argv):
        sys.exit("--pasta precisa do caminho da pasta do segundo cérebro")
    pasta = Path(sys.argv[i + 1]).expanduser().resolve()
    if not pasta.is_dir():
        sys.exit(f"pasta não existe: {pasta}")
    if pasta == RAIZ or RAIZ in pasta.parents:
        sys.exit("a pasta do segundo cérebro não pode ser a do repositório (clone o repositório FORA dela)")
if "--sem-link" not in sys.argv:
    destinos = [pasta / ".claude" / "skills", pasta / ".agents" / "skills"] if pasta else [Path.home() / ".claude" / "skills"]
    for d in destinos:
        for nome in ("edicao-video",):  # um repo, uma skill (edição + motion), um motor
            liga(SKILL.parent / nome, d / nome)

print("7/7 · Demo (bruto de teste com voz sintetizada + edição de exemplo) e checagem")
py = sys.executable
for ident, extra, modelo in (("exemplo", [], "modelo-editado"), ("exemplo-h", ["--horizontal"], "modelo-editado-horizontal")):
    if (STUDIO / "public" / "edicoes" / f"{ident}.json").exists() and (STUDIO / "public" / "brutos" / f"{ident}.mp4").exists():
        ok(f"demo já existe ({modelo})")
        continue
    r = subprocess.run([py, str(SKILL / "motor" / "demo.py")] + extra, capture_output=True, text=True)
    if r.returncode == 0:
        ok(f"demo gerada ({modelo}: bruto com 1 take errado, já cortado)")
    else:
        sys.exit("demo.py falhou:\n" + r.stdout[-1500:] + r.stderr[-1500:])
for modelo in ("modelo-editado", "modelo-editado-horizontal", "modelo-overlay", "modelo-horizontal"):
    r = subprocess.run([py, str(SKILL / "motor" / "montar.py"), modelo], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"{modelo} não montou:\n" + r.stdout[-1500:] + r.stderr[-1500:])
for modelo in ("modelo-editado", "modelo-editado-horizontal"):
    r = subprocess.run([str(STUDIO / "node_modules" / ".bin" / ("hyperframes.cmd" if WIN else "hyperframes")), "lint", "--json"],
                       cwd=STUDIO / "acervo" / "_modelos" / modelo, env=env, capture_output=True, text=True)
    try:
        erros = json.loads(r.stdout[r.stdout.index("{"):]).get("errorCount")
    except Exception:
        erros = None if r.returncode else 0
    if not (erros in (0, None) and r.returncode == 0):
        sys.exit(f"lint do HyperFrames acusou erro no {modelo}:\n" + r.stdout[-2000:])
ok("os 4 modelos montam e os 2 editados (vertical e horizontal) passam no lint do HyperFrames")

m = "python3" if not WIN else "py"
hf = SKILL / "motor"
onde = f"{pasta / '.claude' / 'skills'} e {pasta / '.agents' / 'skills'}" if pasta and "--sem-link" not in sys.argv else ("~/.claude/skills" if "--sem-link" not in sys.argv else "nenhum lugar (--sem-link)")
print(f"""
TUDO OK. Skills edicao-video e motion-designer ligadas em {onde}.
Próximos passos:
  1. Abra uma sessão NOVA da sua IA nessa pasta (skill nova só carrega em sessão nova).
  2. Veja a demo no navegador:  {m} "{hf / 'previa.py'}" modelo-editado              (reels, take errado já cortado)
                                {m} "{hf / 'previa.py'}" modelo-editado-horizontal   (16:9)
     ou renderize:              {m} "{hf / 'render.py'}" modelo-editado "{STUDIO / 'out' / 'demo'}"
     (o primeiro render baixa o navegador do HyperFrames, ~1 min)
  3. Peça: "configura a skill de vídeo comigo" (questionário do seu perfil) e depois "edita esse vídeo: <caminho do bruto>".""")

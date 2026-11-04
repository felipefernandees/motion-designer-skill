#!/bin/bash
# Instala o kit de edição de vídeo (edicao-video + motion-designer + motor HyperFrames). Idempotente.
# Uso: ./instalar.sh --pasta <segundo cérebro>  (liga as 2 skills em <pasta>/.claude/skills e <pasta>/.agents/skills)
#      ./instalar.sh            (liga as 2 skills em ~/.claude/skills)
#      ./instalar.sh --sem-link (instala sem ligar as skills)
#      ./instalar.sh --legado   (instala também o motor antigo, Remotion, em studio/)
# A instalação de verdade está em instalar.py (Python, roda igual em macOS, Linux e Windows).
set -euo pipefail
command -v python3 >/dev/null || { echo "Falta python3 (macOS: brew install python)"; exit 1; }
exec python3 "$(cd "$(dirname "$0")" && pwd -P)/instalar.py" "$@"

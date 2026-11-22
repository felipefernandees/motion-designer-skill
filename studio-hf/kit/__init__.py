"""Kit do motor HyperFrames da skill motion-designer.

    from kit import Video, P          # P = peças prontas (celular, palco, cena_texto, cursor, check, clawd, logo...)

Para o `import kit` funcionar de qualquer pasta de vídeo, o montar.py começa com:

    import sys, pathlib
    sys.path.insert(0, str(next(p for p in pathlib.Path(__file__).resolve().parents if (p / "kit" / "video.py").exists())))
"""
from . import pecas as P  # noqa: F401
from .video import Video, acha, carrega_branding, carrega_preset, pasta_presets, ALTURA_LEGENDA, TOPO, DESLOC_CAMERA, VOLUME_TRILHA  # noqa: F401

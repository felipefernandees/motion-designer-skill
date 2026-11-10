"""Peças do estilo ISOMÉTRICO. O mundo (placa, blocos, rota, pinos, pessoas) é desenhado no anima.js com ISO.palco;
o Python só põe a tela e as camadas de texto (título por máscara e legenda de mapa)."""


def palco(pid, titulo="", legenda="", grao=True):
    """Tela do diorama. titulo aceita **palavra** pra a palavra-chave na cor de destaque. data-e-mascara anima o título."""
    tit = ""
    if titulo:
        partes = titulo.split("**")
        html = "".join(f"<b>{p}</b>" if i % 2 else p for i, p in enumerate(partes))
        tit = f'<div class="e-iso-tit" id="{pid}-tit"><span class="e-m"><span>{html}</span></span></div>'
    leg = (f'<div class="e-iso-leg" id="{pid}-leg"><svg class="e-iso-cubo" viewBox="0 0 30 30"><path d="M15 2 28 9.5 15 17 2 9.5z" fill="var(--dest)"/>'
           f'<path d="M2 9.5 15 17v12L2 21.5z" fill="var(--dest-esc)"/><path d="M28 9.5 15 17v12l13-7.5z" fill="color-mix(in srgb, var(--dest-esc) 70%, #000)"/></svg>{legenda}</div>') if legenda else ""
    return (f'<div class="e-palco e-iso" id="{pid}"><canvas id="{pid}-c"></canvas>{tit}{leg}'
            + ('<div class="e-grao"></div>' if grao else "") + "</div>")

# Etapa 01 · Entrada

**Entra:** o bruto e o pedido. **Sai:** pasta do vídeo, formato, preset e estado aberto.

1. **Perguntar o que faltar** (só o que o `perfil.md` não responde): destino (YouTube, comunidade, reels), resolução de saída, roteiro ou lista de tópicos, referência de edição.
2. **Pasta do vídeo:** criar no padrão do `perfil.md` ("Pastas de vídeo") e mover o bruto pra ela. Vídeo pesado nunca na pasta de notas.
3. **Olhar o bruto:** `ffprobe` (tamanho, quadros por segundo, 8 ou 10 bits) e UM quadro. Em pé = vertical, deitado = horizontal (o `preparar.py` detecta sozinho). Bruto com cara lavada e cinza = perfil log (D-Log): anotar, a etapa 04 trata.
4. **Áudio separado?** Se o criador gravou o microfone por fora, sincronizar antes do corte (`motor/bruto_de_audio.py` cobre o caso de só áudio).
5. **Preset:** o que o criador disser; senão o do perfil pro formato. Ler `presets/<nome>/estilo.md` e `memoria.md`.
6. **Abrir o estado:** `python3 motor/estado.py <id> abrir --preset <nome> --bruto "<arquivo>" --pasta "<pasta do vídeo>"`.

**Portão:** `motor/estado.py <id>` mostra `entrada` feita e o preset certo.

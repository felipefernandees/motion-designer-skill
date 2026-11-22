# Etapa 03 · Voz

**Entra:** o proxy da etapa 02. **Sai:** o mesmo proxy com a voz polida (vídeo copiado sem recodificar; a voz original fica guardada em `brutos/<id>.voz-original.m4a`).
A receita vem do preset (`preset.json`, bloco `voz`): `alvo_lufs` (volume), `teto_db` (pico real), `limpeza` = `nenhuma | leve | forte`.

1. **Rodar:** `python3 motor/voz.py <id>` (preset do estado; outro com `--preset <nome>`; só medir com `--sem-gravar`).
   Cadeia: corte de grave em 80 Hz, redução de ruído pelo ruído medido nos trechos sem fala, compressor suave (só acima da fala), ganho até o alvo com limiter, `loudnorm` em duas passadas no modo linear (um ganho só, sem bombear) e limiter no teto.
2. **Ler a tabela:** volume, pico real, faixa dinâmica, ruído sem fala e amostras, antes e depois; timbre por faixa de frequência; sincronia.
3. **Avisos que pedem ouvido:** timbre mudando mais de 3 dB numa faixa (voz metálica ou abafada) ou `loudnorm` em modo `dynamic` (pode bombear). Ouvir um trecho antes de seguir; se incomodar, baixar a `limpeza` no preset.
4. **Rodar de novo é seguro:** sempre parte da voz original, então dá o mesmo resultado. Trocou o preset? Só rodar de novo. O `preparar.py` refez o proxy? O script percebe e guarda o áudio novo como original.

**Portão (o script reprova com código 1 e não troca o proxy):** volume a no máximo 1 LU do alvo, pico real abaixo do teto, mesmo número de amostras e deslocamento de no máximo 1 amostra (a legenda por palavra depende do tempo). Passou: marca a etapa `voz` no estado, com as medidas em `edicoes/<id>.voz.json`.

**Limpeza por IA (ClearerVoice):** ainda não existe. Recomendação pro PC com placa NVIDIA em `maquina/LEIA.md` (fim do arquivo).

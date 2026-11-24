# Etapa 05 · Pauta (PORTÃO do criador)

**Entra:** a edição pronta (falas e tempo por palavra) + o preset. **Sai:** `pauta.md` aprovada na pasta do vídeo.
**Ler antes:** `presets/<nome>/estilo.md` (densidade e peças do estilo), `doutrina/contrato.md` (formato da tabela) e, se o estilo usar módulos, `doutrina/modulos/seletor.md`.

0. **Ilustração própria (regra do Felipe, 2026-11-24, YouTube e Instagram):** cada vídeo ilustra muito, cada um do seu jeito. Referência e preset dão o gosto, não as cenas. Ler as pautas dos últimos vídeos (`~/Videos/2 Editando/*/pauta.md` e a da semana) e não repetir a cena marcante de outro vídeo, a não ser que case muito com a fala (dizer isso na pauta).
1. **Decidir, fala por fala:** o que a tela mostra, em que modo (vertical: `topo` ou `cheio`; horizontal: `cam`, `sobre` ou `cheio`) e em que PALAVRA cada ação cai (`v.W`).
2. **Densidade é do preset.** Sem regra no preset: motion só onde explica algo que a câmera e a tela não mostram.
3. **Conferir o tempo:** quanto existe entre as palavras antes de pedir a ação (arrastar pede 1,2 s ou mais; número em trecho curto vira degraus).
4. **Escrever a pauta:** tabela `| id | de | ate | modo | fala | palavra-gatilho → segundo | ação herói | peça | assets |` + 1 linha com preset, som, trilha e duração. Texto que já está na tela não ganha legenda repetida.
5. **Mostrar e esperar o OK.** Depois: `python3 motor/estado.py <id> aprovar pauta`.

**Portão:** OK do criador. Sem ele, nada de construir cena.

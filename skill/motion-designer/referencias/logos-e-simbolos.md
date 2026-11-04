# Logos de apps e IAs + símbolos

- ~950 logos em `studio-hf/public/logos/` (pacote aberto @lobehub/icons, instalado pelo `instalar.sh`) + os que a gente acrescenta (ex.: `hyperframes-color.svg`). Listar: `ls studio-hf/public/logos | grep -i <nome>`. No vídeo: `P.logo("claude-color", 120)`; o kit copia pra pasta do vídeo só as logos usadas.
- Variantes: `<nome>-color.svg` (cor original, preferir), `<nome>.svg` (mono, pinta com `cor`), `<nome>-text.svg` (palavra).
- **Toda ferramenta citada no vídeo aparece com a logo OFICIAL.** Faltou no pacote: baixar o SVG oficial (repositório/press kit da marca) pra `studio-hf/public/logos/<nome>-color.svg`. Nunca desenhar à mão nem gerar por IA, nunca trocar por um `</>` genérico.
- **Claude:** a logo (`claude-color`) é a predominante. O mascote pixel **Clawd** (`P.clawd()`) aparece SÓ no gancho, fazendo algo junto da logo. Clawd é mascote da Anthropic: uso editorial, sem sugerir parceria.

## Peças prontas
- `P.icone_app`: ícone estilo Icon Composer (vidro, especular, sombra de contato), com anel de destaque na seleção (`sel=`). Base do carrossel "troca de modelo" (`_modelos/modelo-overlay`).

## Efeitos a construir conforme a demanda (gramática SF Symbols, recriada com ícone livre)
bounce (quica no lugar), pulse/breathe (IA pensando), wiggle (chama atenção), replace (um logo vira outro), draw on (traço se desenhando), variable color (barras acendendo em sequência), órbita de logos, logo "passando a vez" pro outro. Cada um que nascer vira peça do kit e entra na tabela do CLAUDE.md.

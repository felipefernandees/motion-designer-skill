# Etapa 02 · Corte

**Entra:** bruto + roteiro. **Sai:** `cortes.json`, proxy e `edicoes/<id>.json` (falas e tempo por palavra).
Proxy 4K (3840x2160): `preparar.py ... --4k` ou preset com `saida.resolucao: "4k"`; proxy em outro tamanho é refeito e voz e cor voltam a pendente (não testado ainda).
**Ler antes:** `doutrina/edicao.md` (obrigatório) e o do formato: `doutrina/vertical.md` OU `doutrina/horizontal.md`.

1. **Roteiro aberto ao lado.** No vídeo longo ele é o MAPA do corte (ordem dos tópicos), não o texto.
2. **Takes:** `python3 motor/takes.py "<bruto>"` (um trecho de fala por linha). Ler a lista INTEIRA antes de escolher: instrução de corte falada pode vir minutos depois.
3. **Escolher:** o ÚLTIMO take de cada fala; murmúrio ensaiando não é take; ouvir na dúvida.
4. **`cortes.json`:** `[[inicio, fim, "texto exato"], ...]` na ordem do bruto, folga de ~0,08 s antes e ~0,1 s depois.
5. **Preparar:** `python3 motor/preparar.py <id> "<bruto>" cortes.json` (marca a etapa no estado).
6. **Buracos:** `python3 motor/qa/buracos.py <id>`. Silêncio de 0,6 s ou mais dentro de um corte = partir o corte e preparar de novo.

**Portão:** 0 buracos; nenhuma fala repetida; falas do roteiro não gravadas listadas como pendência pro criador.

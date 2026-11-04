# Brandings de motion

Ficam em `studio-hf/kit/brandings/`. O padrão é o que usar quando o criador não disser (definido no `perfil.md`; o de fábrica é `apple`, claro). Uso: `Video(__file__, branding="<nome>")`.

**Branding é pessoal.** No repositório vai só o neutro `apple` (`apple.json`). Os de cada criador moram em `studio-hf/kit/brandings/pessoais/<nome>.json` (fora do Git) e são carregados sozinhos, sem registrar em lugar nenhum. Liste os seus no `perfil.md`.

| Nome | Visual | Fontes | Onde |
|---|---|---|---|
| `apple` (arquivo `apple.json`) | off-white #F5F5F7, tinta #1D1D1F, 1 cor de destaque, vidro só em controle | Geist (texto) + Inter Tight (números/títulos) | repositório (padrão de fábrica) |
| `mundi` | apple com vermelho iOS #FF383C | Inter | marca do app fictício da demo, só no motor legado (`studio/src/acervo/demo-app/mundi-completo/branding.ts`) |

## Criar branding novo
1. Criar `pessoais/<nome>.json` só com o que muda em relação ao neutro (modelo em `pessoais/LEIA.md`). O nome do arquivo vira o nome do branding.
2. Fonte: só livre (Google Fonts), instalada com `npm install @fontsource/<nome>` em `studio-hf/` e citada pelo nome no JSON (`"fonte": {"texto": "DM Sans"}`); o kit gera o `@font-face` sozinho. Fonte de marca real é licenciada: nunca baixar da LP de referência, achar a equivalente livre.
3. Branding de cliente/marca: tirar cor e clima da referência, nunca a logo nem a fonte licenciada.
4. **Cor de destaque = a da marca do ASSUNTO** do vídeo (laranja Claude #D97757 em vídeo de Claude). Uma só por vídeo. Troca sem criar branding: `Video(..., destaque="#D97757", destaque_escuro="#B4502C")`.

# Brandings pessoais (fora do Git)

Cada arquivo `<nome>.json` desta pasta vira um branding com esse nome, carregado sozinho pelo kit.
Ele herda o neutro `apple` e troca só o que muda:

```json
{
  "cor": {"fundo": "#F3F1EC", "destaque": "#E4322B", "destaqueEscuro": "#B81F19"},
  "fonte": {"texto": "DM Sans", "display": "Bricolage Grotesque"}
}
```

Uso no `montar.py` do vídeo: `Video(__file__, branding="minhamarca", ...)`. O padrão de cada criador fica no `perfil.md` da skill.

Fonte nova: só livre (Google Fonts), instalada com `npm install @fontsource/<nome-da-fonte>` dentro de `studio-hf/`.
Fonte de marca real é licenciada: nunca baixar da LP de referência, achar a equivalente livre.

A cor de destaque do vídeo (a da marca do ASSUNTO) pode ser trocada sem criar branding:
`Video(__file__, destaque="#D97757", destaque_escuro="#B4502C")`.

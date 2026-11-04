# Formatos, saída e ficha do acervo

| Formato | Tamanho | Uso | Saída |
|---|---|---|---|
| reels · **editado inteiro** | 1080x1920; painel de motion 0-900px, câmera deslocada +300px embaixo | a skill entrega o reels pronto (cortes + câmera + motion + legenda + SFX + trilha) | `.mp4` H.264 (`formato="editado"`) |
| reels · topo (overlay) | 1080x1920, painel 1080x810 no topo, resto transparente | só o motion, o criador junta no editor dele (Premiere, After Effects, CapCut) | `.mov` ProRes 4444 com alfa (`formato="overlay"`); `--webm` gera também VP9 com alfa |
| reels · cheio | 1080x1920 inteiro | animação que pede espaço; narração por cima | dentro da mesma composição (troca com mola) |
| horizontal | 1920x1080 | YouTube, publi, comercial | `.mp4` H.264 (`formato="horizontal"`) |

- **Editado inteiro:** `Video(formato="editado", edicao="<id>")` (ver `studio-hf/acervo/_modelos/modelo-editado/`). Duração = soma dos takes escolhidos. Até 2 `v.tela_cheia(...)` por reels.
- **Overlay:** `Video(formato="overlay", duracao=<s>)` + `v.trocas([(segundo, "topo" | "cheio"), ...])` (ver `_modelos/modelo-overlay/`); a composição tem a DURAÇÃO EXATA do vídeo gravado, motion posicionado pelos tempos de `motor/hf/transcrever.py`. O criador arrasta o `.mov` por cima, alinhado no início. No Premiere: importar o `.mov`, pôr na trilha de vídeo acima da câmera; o alfa (ProRes 4444, direto, sem pré-multiplicar) é reconhecido sozinho.
- **Render:** `python3 motor/hf/render.py <slug> <saida>` escolhe o formato pelo `video.json` e confere com ffprobe que o `.mov` tem canal alfa. 30 fps (`--fps 60` se o editor pedir).
- **Área segura do Reels:** o Instagram corta as bordas. Nada importante a menos de ~90px das laterais nem colado no topo; conteúdo largo até ~840px no painel de 1080; o zoom também respeita isso.

## Modelo de guia de estilo da série (`style_guide.md`)
Escrito antes do roteiro, lido por todo terminal que trabalha na série (fonte: artigo do @0xMovez, passos 05 e 10). Pega a GRAMÁTICA da referência, nunca o conteúdo.
```
# Guia de estilo · <série>
Referência: <branding, vídeos aprovados, quadros>  · Motor: <HyperFrames | Remotion> · Formato: <16:9 ...>
## Modos de tela      (cheio, dividida, por cima: quando usar cada um)
## Paleta              (hex e papel de cada cor; cor de destaque única)
## Tipografia          (display e interface: família, peso, espaçamento, tamanho mínimo)
## Fundo               (o que fica atrás de tudo e como se mexe)
## Linguagem           (como objeto e texto entram e saem, câmera, transição entre motions)
## Peças que voltam    (objeto que atravessa vários motions e onde está o código)
## Câmera do criador   (como entra e sai; regra de cor intocada)
## Proibidos da série  (além dos de fábrica)
## Inventário de assets (por motion: logo, print, foto, caminho, conferido)
```

## Modelo de ficha (na pasta de acervo definida no `perfil.md`)
```
---
type: motion
status: rascunho | aprovado
updated: YYYY-MM-DD
formato: reels-editado | reels-topo | horizontal
duracao: Xs
branding: apple | creme | ...
codigo: studio-hf/acervo/<topico>/<slug>/
---
# <Nome>
**Caso de uso:** (genérico, pra achar de novo: "mostrar troca entre ferramentas", "ação única num app"...)
**Roteiro de motion:** ...
**Peças reaproveitáveis:** ...
**O que o criador achou:** ...
```
E uma linha no catálogo do acervo.

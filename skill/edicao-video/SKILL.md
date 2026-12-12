---
name: edicao-video
description: Edição de vídeo + motion design numa skill só, no HyperFrames. Edita vídeo GRAVADO com fala do bruto ao arquivo pronto (escolhe o último take, corta, tira buraco mudo, polimento de voz, tratamento de cor inclusive D-Log, pauta de motion com portão, legenda, som, trilha, revisão e export) e cria motion design em código (cenas, gráficos de tela cheia, vinheta, demo de app, peça 16:9, overlay transparente). Todo o gosto vem de um PRESET de estilo escolhido por vídeo (ex.: youtube-premium, reels-3d, reels-tambara, reels-jake, reels-neon, mascote). Detecta o formato pelo bruto (em pé = reels/shorts, deitado = YouTube, aula, publi 16:9). Use quando o criador mandar um bruto e disser "edita esse vídeo", "edita esse reels", "edita esse bruto", "corta esse vídeo", "escolhe os takes", "trata a cor", "melhora o áudio", "põe legenda e trilha", "edita esse vídeo do YouTube", "edita igual a referência", "formato mascote", "formato Opus Jake", "estilo Jake", "igual ao 144", "formato Neon", "estilo Neon", "Neon 3D", "igual ao 133"; quando pedir motion ("anima isso", "faz uma vinheta", "motion pro YouTube", "motion pra publi", "faz o motion desse vídeo", "quero um motion igual a esse", "cria uma peça nova no kit"); quando pedir preset ("cria um preset desse vídeo", "edita no preset X", "grava isso no preset"); ou "configura a skill de vídeo comigo". NÃO use para projeto .screenstudio (isso é screen-studio), vídeo gerado por IA, thumbnail ou carrossel.
---

# Skill: edicao-video (edição + motion design)

Uma skill, um motor (HyperFrames + scripts em `motor/`), um estúdio (`studio-hf/` na raiz do repositório ou `MOTION_STUDIO_HF`). O trabalho anda por ETAPAS com portão, o gosto vem de um PRESET, e cada vídeo tem um ARQUIVO DE ESTADO que diz onde ele parou. A composição é sempre a do kit; no PC com NVIDIA, o render de vídeo longo sai pela raea (`motor/render_raea.py`, ver `maquina/LEIA.md`), sem navegador.

## Antes de qualquer coisa (nesta ordem)
1. `perfil.md` (pessoal). Não existe? Rodar `modos/perfil.md` antes.
2. **Qual trabalho é?** Tabela abaixo. Ler SÓ o arquivo do trabalho e os das etapas em que for entrar.
3. **Qual preset?** O que o criador disser; senão o do `perfil.md` pro formato (em pé ou deitado). Ler `presets/<nome>/estilo.md` e `memoria.md` INTEIROS. Contrato de preset: `presets/LEIA.md`. "Formato Opus Jake", "estilo Jake", "igual ao 144" ou "igual ao 120" = `reels-jake` (dividida 40/60, card claro, pixel art, tarja mono na divisa). "Formato Neon", "estilo Neon", "Neon 3D" ou "igual ao 133" = `reels-neon` (mundo 3D noturno com neon, câmera flutuando, elenco 2D, legenda de 1 a 2 palavras; faceless por padrão).
4. **Estado:** `python3 motor/estado.py <id>`. Existe = retomar da etapa que ele apontar. Não existe = abrir na etapa 01.

| Trabalho | Leia |
|---|---|
| Bruto gravado com fala (reels ou 16:9) | as etapas, na ordem |
| Motion sem vídeo gravado (vinheta, demo, peça 16:9, motion pra site) | `modos/motion-solo.md`, depois etapas 06, 08 e 09 |
| Vídeo já editado por outra pessoa, só falta o motion | `modos/overlay.md` |
| Vídeo 100% animado com o mascote | `modos/mascote.md` |
| Criar ou mudar um preset, "grava isso no preset" | `presets/LEIA.md` |
| Vários vídeos de uma vez (lote, "tenho 7 pra editar") | `modos/lote.md` (ordem, o que roda em paralelo, terminais) |
| Questionário de perfil | `modos/perfil.md` |
| Trocar melhoria com o time (PR) | `COLABORACAO.md` na raiz |

## As etapas (cada uma: o que entra, o que sai, o portão)
| # | Etapa | Arquivo | Portão pra passar |
|---|---|---|---|
| 01 | Entrada | `etapas/01-entrada.md` | pasta do vídeo criada, formato e preset definidos, estado aberto |
| 02 | Corte | `etapas/02-corte.md` | último take de cada fala, `qa/buracos.py` com 0 buracos |
| 03 | Voz | `etapas/03-voz.md` | volume e pico medidos dentro do alvo do preset |
| 04 | Cor | `etapas/04-cor.md` | **desligada por padrão** (`cor.py aplicar <id>` só marca pulada); color grading só quando o criador pedir (`--forcar`) |
| 05 | Pauta | `etapas/05-pauta.md` | **OK do criador** na pauta |
| 06 | Motion | `etapas/06-motion.md` | `montar.py --checar` com 0 erros + loop de crítica 8+ |
| 07 | Som | `etapas/07-som.md` | trilha abaixo da voz, só som de interface |
| 08 | Revisão | `etapas/08-revisao.md` | portões medidos + **OK do criador** na prévia |
| 09 | Export | `etapas/09-export.md` | arquivo conferido na pasta final, aprendizado gravado no preset |

Etapa que termina marca o estado (`motor/estado.py <id> ok <etapa>`; os scripts do motor marcam sozinhos). Portão do criador fecha com `aprovar`. O render final recusa vídeo com portão aberto ou etapa velha.

## Regras que valem em todas as etapas
- Pauta antes de gerar. Nada de render final sem OK.
- O gosto mora no preset. Achou algo que deveria sair assim sempre? Grava no preset na hora (etapa 09), não na memória da conversa.
- Cor: por padrão NÃO trata (Felipe, 2026-12-04: o bruto já vem com a cor original da DJI e o tratamento saturava). Só com "faça color grading" (`cor.py aplicar <id> --forcar`). Quando tratar, é UMA vez (etapa 04) e nunca muda quando o motion entra (`qa/cor_camera.py`).
- Interface real e fiel em vez de símbolo; logo oficial na cor original; nunca marca, logo ou fonte licenciada de empresa real como se fosse do app mostrado.
- Antes de entregar, varrer a tela gravada atrás de dado sensível e AVISAR com o tempo (não borrar por conta própria).
- Regras de texto, pastas e resolução do criador: `perfil.md`.
- Máquina: `python3 motor/maquina.py` diz o que este computador aguenta (placa de vídeo, núcleos, memória) e os scripts usam sozinhos. Detalhe em `maquina/LEIA.md`.

## Mudanças recentes
`MUDANCAS.md` (o que mudou, quem mexeu, o que ficou pendente). Ler antes de mexer no motor.

## Onde mora cada coisa
`MAPA.md` (arquitetura do kit, peças prontas, pegadinhas). Doutrina em `doutrina/` (ler sob demanda, cada etapa diz qual). Memória geral em `MEMORY.md`; a de cada estilo em `presets/<nome>/memoria.md`. Motor antigo (Remotion): `motor-legado/` + `studio/`, só pra reabrir motion antigo.

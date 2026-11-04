# Questionário de primeira vez (gera o `perfil.md`)

Rode UMA vez, quando `perfil.md` não existir (ou quando o criador pedir "refaz meu perfil"). Pergunte em blocos curtos, aceite "tanto faz" (usa o padrão de fábrica) e grave as respostas em `perfil.md` seguindo `perfil.exemplo.md`. Não pergunte o que já dá pra descobrir sozinho (ex.: se existe um CLAUDE.md de segundo cérebro dizendo onde ficam os conteúdos, leia antes).

## 1. Quem é você
- Nome/@ que aparece nos vídeos (vai pra telas recriadas, ex.: comentário do Instagram).
- Uma foto de perfil (arquivo) pra usar nas telas recriadas.
- Nicho e tom (técnico, divertido, direto...).

## 2. De onde vem o conteúdo (integração com seu segundo cérebro)
- Onde ficam seus roteiros? (Notion, Obsidian/pasta, Google Docs, cola na conversa, não tenho roteiro)
  - Se for base de dados: nome da base e quais campos têm título, roteiro, referência e status.
- Você costuma mandar um vídeo de referência pra copiar a edição? (sempre / às vezes / nunca → aí a skill faz briefing)
- Onde ficam os brutos gravados? (pasta, cartão SD da câmera, celular). Câmera e resolução.
- Onde guardar os vídeos prontos e o acervo de motions? (pasta + se quer ficha e catálogo)

## 3. Como você quer o vídeo
- Modo padrão: editado inteiro (a skill entrega o .mp4 pronto) ou overlay (só o motion, em .mov com transparência, pra você juntar no seu editor)? Se overlay: qual editor (Premiere, After Effects, CapCut, DaVinci) e em que sistema (Mac ou Windows).
- Formato: reels 9:16, YouTube 16:9, os dois.
- Vídeo longo (16:9): quer legenda? Trilha de fundo? Resolução de saída padrão (1080p, 2K ou 4K)?
- Branding: tema claro Apple (padrão) ou seu branding (cores + fonte livre), criado em `studio-hf/kit/brandings/pessoais/` (fica só na sua máquina).
- Cor de destaque padrão (ou "a da marca do assunto de cada vídeo", que é o padrão).
- Legenda: estilo padrão (minúscula, branca, sem caixa, 2-3 palavras, altura variável) ou o seu (fonte, caixa, cor, posição). Quem põe a legenda: a skill ou você no editor?
- Efeitos sonoros de interface: sim (padrão, baixinhos) / não.
- Trilha sonora: quer que a skill ponha? Se sim, mande as músicas e rode `motor/hf/trilha.py` em cada uma (acervo pessoal, fora do Git).
- Mascote/personagem: usa o Clawd no gancho quando falar de Claude? Tem mascote próprio?

## 4. Regras suas
- Palavras, pontuações ou estilos proibidos em texto na tela (ex.: travessão, gírias).
- Área segura extra (se posta em outra rede além do Reels).
- Algo que você já sabe que odeia em motion.

## 5. Time
- Seu nome no time (vira o prefixo das branches: `<nome>/<assunto>`).
- Com quem você troca melhorias da skill (nomes/@ do GitHub).

Fechou: mostre o `perfil.md` gerado e peça OK.

# motor/hf/qa · portões de qualidade (DIAGNÓSTICO)

Material adaptado do motionmaxxing (Tejas Makwana, Apache-2.0): licença em `LICENSE`, atribuição em `NOTICE`, aviso de modificação no cabeçalho de cada arquivo. Só os arquivos desta pasta seguem a Apache-2.0; o resto do repositório mantém a licença própria.

- `quadro_parado.py`: aponta trechos de pouca mudança (diferença média de luma < 0,35/255 por ≥ 0,6 s) e campo vazio (> 3 quadros) num render. Roda como DIAGNÓSTICO: sem `--estrito`, sai 0 e só lista os trechos pra revisão na folha. Ainda não conhece pausas de leitura autorizadas, então NÃO reprova sozinho. Erro de arquivo ou região sai 2.
- `testar_portao.py`: 6 testes do detector (`python3 testar_portao.py`).

Uso no fluxo da motion-designer (entre a folha e o render final):
`python3 motor/hf/qa/quadro_parado.py <render-rascunho.mp4> --regiao 0,0,1080,900 --json <saida.json>`
(região 0,0,1080,900 = painel de motion do reels editado; sem `--regiao` mede o quadro inteiro, onde a câmera do criador esconde a UI parada).

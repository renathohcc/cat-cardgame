# A1/A2: busto do Tonho com 4 expressões (proposta, aguarda OK do Renatho)

## O que foi feito
- `assets/_proposta/tonho/busto_{normal,provocando,atingido,desesperado}.png`: 200x260, fundo transparente, pixel 1:1 para a tela de 960x540 (não ampliar).
- `assets/_proposta/tonho/preview_tonho.png`: as 4 recomendadas, o retrato atual e 2 alternativas de busto normal (A e B), em 2x.
- Fontes em `_raw/` (inclui as variações não escolhidas: `prov2`, `ating2`, `desesp2`, `cand_D`).
- Remontar: `python assets/_proposta/tonho/build_busto.py`. Origem registrada em `assets/LICENSES.md`.
- Nenhuma arte existente foi sobrescrita. Sem commit.

## Gerações
99 gastas, saldo 1901 de 2000 (`get_balance`). Antes da assinatura, 2 tentativas foram recusadas pela fila do plano de teste, sem cobrança.
- 4 candidatos de busto normal: `create_image_pro` x2, `edit_image` x1, `create_image_pro_flash` x1 (39).
- 6 expressões com `edit_image` a partir do candidato C, 2 por expressão (60).

## Ajustes por script (sem IA)
- Mesmo quadril (tirado do `provocando`) por trás das quatro, para todas tocarem a borda de baixo.
- Patinho do `normal` trocado pelo do `provocando` (o gerado tinha uma asa branca).
- Nuvem de azar desenhada por código, a mesma do retrato atual.
- Nenhum rosto foi redesenhado à mão (a versão à mão do plano de teste foi descartada por ficar bem pior).

## Limitações
- Corpo não é idêntico pixel a pixel: cada expressão é uma edição, então dobras da jaqueta, mão solta e brilho dos olhos variam um pouco. Chapéu e cabeça ficam na mesma posição; numa troca rápida de expressão o tronco pode "tremer" um pouco.
- As mãos do `normal` e do `atingido` encostam na borda de baixo e ficam parcialmente cortadas.
- A nuvem está gravada na imagem; se a interface for animá-la, dá para gerar os bustos sem ela (retirar o `cloud` do script).
- O busto é um pouco menos "chibi" que os gatos; a alternativa B tem cabeça maior, mas o chapéu corta nas laterais.

## Dúvidas para o Renatho
- Aprova o conjunto recomendado, ou prefere A/B como base (as expressões seriam refeitas, cerca de 60 gerações)?

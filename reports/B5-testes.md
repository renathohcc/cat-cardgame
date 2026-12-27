# B5 (testes): Primeira Noite

## Resultado
`py -m pytest -q -p no:cacheprovider`: **4818 passaram, 2 pulados, 1 falha esperada (xfail), 0 falhas** (6 min 24 s).
Os 2 pulados são antigos (`test_economia_migracao.py:210`, não há mais save v1 real). `saves/` não mudou.

## Bug (interface)
**B5-1: falha no backup ou na gravação do NOVO JOGO não aparece na noite.**
Passos: ter um `save.json`, criar uma **pasta** chamada `save.json.bak` ao lado, NOVO JOGO e confirmar.
`start_new_game` põe o aviso em `col.toast`, mas a noite só desenha `hub.toast`, e `_check_night` recria o `col`: o aviso se perde.
O save antigo é substituído sem o jogador saber que não há cópia.
Teste: `test_noite_ui.py::test_falha_no_backup_do_novo_jogo_aparece_para_o_jogador` (xfail estrito; tirar a marca ao corrigir).

## Testes novos
- `test_noite_core.py`: ordem das cenas, salvar e retomar, revanche, roteiro e lições, baralhos, prêmios iguais aos da Estreia, "Pular", vira-lata no deck.
- `test_noite_dados.py`: schema, exemplos inválidos, `check_first_night`, `save.first_night`, falas de até 8 palavras.
- `test_noite_ui.py`: noite inteira por cliques e arrastos sem janela, trava do duelo 1, revanche, menu e CONTINUAR, PULAR, loop real, intro opcional, áudio ausente.
- `test_sim_noite.py` e `sim/noite.py`; atalho em `noite_helpers.py`.

## Testes antigos: o que mudou
- Testes de meta (hub, adoção, economia, quintal) saem da noite **sem prêmios**, com `estreia_vencida` verdadeira (`noite_helpers.sair_da_noite`).
- Removidos (o tutorial não aparece mais no jogo), em `test_ui_progressao.py`: `test_entendi_marca_a_frase...`, `test_o_tutorial_vai_para_o_save...`, `test_pular_tutorial_vale...`, `test_depois_de_vencer_a_estreia_nao_ha_mais_tutorial`. No lugar, um teste de que ele não aparece. Os de desenho da caixa continuam.
- `antes_da_estreia_..._so_com_a_estreia` virou `depois_da_noite_o_torneio_so_oferece_a_liga`.
- "Comprar HP antes da Estreia" é forçado no save (inalcançável pela interface; a regra do core segue).
- `test_ui_fluxo_economia.py`: joga a Liga no lugar da Estreia (até 40 runs, e não 15, para juntar a área; sem exigir que a 1ª conte). O aviso de backup v1 agora é conferido no CONTINUAR, que já grava.
- Palco: `berenice-da-matilha` é o rival sem palco; há teste de que os Pimenta têm o telhado.
- Layout: os Pimenta podem passar por baixo só dos slots da coluna 0, em no máximo 1/4 da largura. Tonho continua sem sobreposição.

## Metas (seção 3)
`py -m sim.noite --noites 4000 --seed 1 --saida sim/noite_resultado.md` (cerca de 3 min). Time fixo, então não há quebra por raça, IV ou natureza.

| Jogador simples | Meta | Medido |
| --- | --- | --- |
| Duelo 1 | 100% | 100% |
| Duelo 2 | >= 98% | 100% |
| Final de primeira | 75% | 81,1% |
| Final com até 2 revanches | >= 98% | 99,9% |

Novato = em cada ação, com chance p, faz uma jogada legal ao acaso. "Passa à toa" inclui encerrar o turno no sorteio; a confirmação "há jogadas" da interface deve deixar o real mais perto de "sem passar".

| Novato | Duelo 2 | Final de primeira | Com até 2 revanches | 5 de 5 sem revanche | 5 de 5 com até 2 |
| --- | --- | --- | --- | --- | --- |
| 25%, sem passar à toa | 97,4% | 68,3% | 99,4% | 15% | 97% |
| 50%, sem passar à toa | 95,7% | 54,1% | 96,5% | 5% | 84% |
| 25%, passa à toa | 82,2% | 52,8% | 96,7% | 4% | 84% |
| 50%, passa à toa | 61,7% | 30,1% | 82,7% | 0,2% | 39% |

Todos vencem a final em até 10 tentativas. O risco do critério "5 de 5" é o novato **desistir**: depende de ele aceitar a revanche. Se "sem ajuda" incluir vencer de primeira, o critério tende a falhar. Os números do novato são um modelo, não substituem o teste com pessoas. A duração alvo (90 s, 2 e 3 min) não é medida aqui (turnos médios do jogador: 3 / 6,6 / 6,1). Nenhum dado foi alterado.

## Para o Renatho confirmar
- **Vira-lata no deck:** quando os vira-latas sem mania estão fora do deck (ex.: seeds 15, 20, 26), sai do deck e **da coleção** um gato sem mania de outra raça (Siamês, Sphynx). O contrato diz "de preferência outro vira-lata"; a alternativa seria remover o vira-lata da reserva e só tirar o outro do deck. O teste aceita o comportamento atual.
- **Jogadores antigos com save v1 ou sem Estreia vencida** veem a noite e perdem um gato para o vira-lata (já anotado no B1).

## Pendente
Nada foi ouvido nem visto em janela real, e o build web não foi testado.

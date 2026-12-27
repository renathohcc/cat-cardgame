# B4 (interface): as telas da Primeira Noite

## Como ver
- `py -m ui --primeira-noite`: joga a noite do começo, com save temporário (o save real não é tocado).
- Uma cena por vez, em memória: `py -m ui.demo noite_beco` (ou `noite_nome`, `noite_duelo1`, `noite_truque`, `noite_duelo2`, `noite_final`, `noite_revanche`, `noite_festa`).
- Capturas: `reports/ui/b_*.png`.

## O que mudou (só `ui/`)
- Novos: `night_controller.py`, `render_night.py`, `layout_night.py`, `scenes_noite.py`.
- NOVO JOGO (e CONTINUAR de um save sem a Estreia vencida) vai para a noite; o save é gravado a cada passo. Pausa: PULAR e SAIR PARA O MENU.
- A Estreia some da tela de torneio depois de vencida, e o tutorial antigo não aparece mais (o código continua em `tutorial.py`).
- Irmãos Pimenta: telhado, 4 expressões, busto em `posicao_x`, balão com uma cor por irmão.
- Trilha por rival (`musica.camadas`) com `musica.intro` opcional: a introdução toca uma vez em cada duelo (inclusive revanche) e emenda no laço. Sem os arquivos, vale a música global.

## Conferido
- Noite inteira pelo loop real do app, com eventos de mouse e teclado e sem janela: vitória, derrota com revanche, PULAR, e menu + CONTINUAR no meio. `saves\` ficou igual.
- Emenda da introdução: gravei a saída do mixer (driver `disk`, sons de teste): sem silêncio, três camadas juntas, volumes mantidos, e a intro repete no duelo seguinte.

## Não verificado
- Nada foi ouvido, e não testei em janela real.
- **Build web não foi gerado.** A introdução depende de `Channel.queue`; precisa ser ouvida no navegador. Se a aba ficar parada mais de uma volta do laço, as camadas religam sem a introdução.

## Testes (para o agente de testes)
`py -m pytest`: 4366 passaram, 2 pulados, 126 falhas e 78 erros. Rodando a mesma suíte com a noite desligada e o tutorial antigo ligado (só para o diagnóstico): **4564 passaram, 6 falhas**. Ou seja, o resto vem de testes que esperam NOVO JOGO no quintal, a Estreia ou o tutorial.

Dependem da Estreia/tutorial antigo (falhas e erros juntos):

| Arquivo | Qtde |
| --- | --- |
| `test_ui_economia_breed_run.py` | 38 |
| `test_ui_economia_loja.py` | 34 |
| `test_ui_hub.py` | 29 |
| `test_ui_economia_gatil.py` | 25 |
| `test_ui_adocao.py` | 21 |
| `test_ui_areas_conteudo.py` | 18 |
| `test_ui_progressao.py` | 11 |
| `test_ui_settle_e_textos_t13.py` | 10 |
| `test_ui_sair_na_run.py` | 8 |
| `test_ui_fluxo_economia.py` | 4 |

Ajuda que costuma bastar: depois do NOVO JOGO, chamar `hub.skip_night()` (ou montar o save já com a Estreia vencida). O tutorial antigo não tem mais como aparecer no jogo.

As 6 que sobram:
- 2 já conhecidas (`test_etapaA_palco.py` e `test_etapaA_duelo.py`, só o Tonho com palco).
- 4 novas: `test_etapaA_layout.py::test_rival_grande_nao_invade_slots...[irmaos-pimenta-*]`. Com `posicao_x = -6` o busto passa da coluna e fica por baixo do 1º slot, como a arte aprovada; o teste precisa permitir isso para quem tem `posicao_x`.

## Para o orquestrador e o Renatho
- No duelo 1, "só a ação pedida funciona"; no duelo 2 a mão e o balão apenas sugerem.
- Contra os Pimenta na Liga também toca a trilha deles (antes: faixa de chefe).
- O irmão da direita passa da coluna do rival e fica por baixo do 1º slot, como na prévia aprovada.
- A taça não fica no quintal depois da cena 6 (não há onde guardar isso no save).
- A tela de adoção depois da noite diz "3 nós vencidos" (texto que já existia).

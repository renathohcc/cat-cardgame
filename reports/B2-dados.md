# B2 (dados): Primeira Noite

## O que mudou
- Novos: `data/primeira_noite.json`, o schema, 1 exemplo válido e 4 inválidos.
- `data/schemas/save.schema.json`: campo opcional `first_night`.
- `data/validate_data.py`: `check_first_night` (usa `core.night_check` e confere rival com palco, mão do duelo 2, ordens completas).
- `data/stage.json` e schema: trilha por rival, Irmãos Pimenta, falas da noite do Tonho.

## Formato novo do stage.json (interface)
- `rivais.<id>.musica.camadas` `{base, percussao, tensao}`: obrigatório. A interface deve usar a trilha do rival; hoje `ui/stage.py` e `ui/audio.py` só leem a global e tocariam a do Tonho nos Pimenta.
- `musica` global: igual a antes (parâmetros e camadas padrão).
- `rivais.tonho-sem-sorte.falas_noite`: `noite_provoca`, `noite_gato`, `noite_truque`, `noite_revanche`, no formato de um momento, 1 linha cada, até 8 palavras. Separado de `falas`.
- `linhas[].partes` (opcional, só Pimenta): `[{"voz": 1|2|"juntos", "texto": ...}]`, para gerar as duas vozes. `texto` é a junção das partes.
- Vozes: `voz/tonho/noite_provoca_1.ogg` (e as outras 3), `voz/irmaos-pimenta/<momento>_<n>.ogg`.
- Pimenta não estão no `audio.json`: registrar as 3 faixas quando a trilha for escolhida.
- `validate_data.py`: o que falta dos Pimenta e das falas da noite sai como "pendente" (`PENDING_RIVALS`); tirar o id quando os arquivos chegarem.

## Taxas simuladas (core, 4000 noites por linha; jogador simples = IA do core)
| Truque | Duelo 1 | Duelo 2 | Final de primeira | Final com até 2 revanches |
| --- | --- | --- | --- | --- |
| Arranhão | 100% | 100% | 79% | 99,9% |
| Lambida | 100% | 100% | 82% | 99,9% |

Seguindo as lições o resultado é o mesmo; todas as lições foram cumpríveis. Turnos médios do jogador: 3 / 6 / 6.
Jogador que joga ao acaso (só informativo): duelo 2 de 88% a 98%; final 22% a 30% de primeira, 73% a 84% com revanches.

## Testes a atualizar (agente de testes)
Falham porque descrevem o palco antes da D4 (só o Tonho):
- `tests/test_etapaA_palco.py::test_so_o_tonho_tem_palco_os_outros_usam_o_beco[irmaos-pimenta]`: tirar o caso `irmaos-pimenta`.
- `tests/test_etapaA_duelo.py::test_rival_sem_palco_nao_fala`: usar `berenice-da-matilha` no lugar dos Pimenta.

Criar: validação de `primeira_noite.json`, `check_first_night`, save com `first_night` e metas da especificação.

## Escolhas provisórias para o Renatho
1. Nomes dos 7 gatos (Canela, Algodão, Nina, Barão, Jujuba, Tapioca, Amora) e sugeridos (Paçoca, Faísca, Mingau, Pipoca, Chico, Feijão).
2. Cartas da noite: Soneca no Sol, Farejar a Despensa, Petisco Surpresa.
3. IV 2 nos gatos, com HP IV 3 em Barão, Jujuba, Tapioca e Amora (para a meta da final). O vira-lata que fica é IV 2/2.
4. Pimenta com as mesmas frequências do Tonho (chances, 1 voz por turno, carta forte a partir de custo 3).
5. Textos das lições e das cenas 1, 3 e 6, e as expressões das falas da noite.
6. A especificação diz que o rival do duelo 1 "não ataca o Líder"; o roteiro dele não ataca nada.

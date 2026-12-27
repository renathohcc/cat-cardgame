# A4: testes da etapa A

## Resultado
`py -m pytest` (2026-12-27): **4562 passaram, 2 pulados, 0 falhas** (5 min 46 s).

Atenção: o `python` do PATH (3.12) e o `.venv` não têm pytest; a suíte rodou com `py` (3.14).

## O que entrou (só `tests/`)
| Arquivo | Cobre |
| --- | --- |
| `test_etapaA_dados.py` | `check_stage`, os 4 `stage.invalid_*`, 14 falas (texto e frequência da especificação, balão até 6 palavras, OGG mono), bustos, fundo, sheets, camadas com a mesma duração |
| `test_etapaA_palco.py` | chances na borda, 1 voz por turno, sem repetir, uma vez, fila de vitória/derrota, níveis 2/3 e 4/5, 30%, DUPLO/TRIPLO, camadas |
| `test_etapaA_duelo.py` | o mesmo pelos eventos de um duelo, expressões, golpe final, música, um número por vez, registro (botão, L, ESC), ritmo do rival |
| `test_etapaA_prefs.py` | `volume_voz`, `reduzir_efeitos` (tremor, clarão, câmera lenta, explosão), tremor e pausa por nível |
| `test_etapaA_layout.py` | palco, balão, botão e tutorial sem cobrir slots, mão e botões, sem posições fixas |
| `etapaA_helpers.py` | áudio falso e cenários |

## Falas novas e duração do áudio
- Tabela `FALAS` atualizada pelo roteiro de voz (sem os colchetes).
- `test_etapaA_duracao_voz.py`: balão, música abaixada e fila de vitória/derrota duram o som inteiro, com `balao.duracao` como mínimo; nada corta a vitória; as 14 falas reais têm duração medida pelo mixer.

## Bugs
Nenhum aberto. **A4-1** (turno do Tonho acima do alvo: mediana 3,75 s) foi corrigido pela `ui/`; o xfail saiu e o limite do teste (mediana até 3,3 s) é o mesmo. Segundo o A3, turnos com muitas ações ainda passam de 3 s (máximo 4,58 s).

O golpe leve no Líder tremendo mais que o médio também está corrigido; o teste fica como regressão.

## Dúvidas para o Renatho
- A especificação diz que o golpe final fala "sempre"; os contratos o colocam no limite de 1 voz por turno. Se ele já disse "carta forte" no turno, o golpe final sai calado. Os testes seguem os contratos.
- O chefe mantém a música própria, sem as 3 camadas (decisão do A3; a especificação não abre exceção). Não testei esse caso.

## Não coberto
- A3 (sentado, olhos fechados, caixa), A6 (efeito por raça na tela) e o atraso de 0,2 s da mania: só a existência dos assets foi conferida.
- A10 (build web) e qualquer coisa ouvida ou vista em janela real.
- Balão cobrindo o rosto do rival: precisa de olho.
- Simulador não rodado: nenhuma regra de combate mudou.

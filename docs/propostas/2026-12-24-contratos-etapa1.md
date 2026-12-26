# Contratos técnicos da etapa 1

2026-12-24 · orquestrador. Complemento de `docs/CONTRATOS.md` (que não foi alterado) para a especificação aprovada em `2026-12-24-especificacao-etapa1.md` (D1 a D4 conforme a recomendação).

**Regra de transição:** a entrada de dados é só aditiva (arquivos e chaves novas, opcionais nos schemas). Valores que mudam o comportamento atual (`stats.atk_iv_divisor`, `duel.deck_size`, energia inicial, efeito da Ração Escolha, mapa fixo) só mudam na tarefa do core que passa a usá-los, junto com os testes.

## `data/manias.json` (novo)

`{"schema_version": 1, "manias": [{"id", "nome", "texto", "params": {}}]}`

| id | params |
| --- | --- |
| derruba-copos | `{"dano": 1}` |
| carente | `{"atk": 2}` |
| antissocial | `{"atk": 1, "hp": 1}` |
| dorminhoco | `{"atk": 3}` |
| ladrao-de-sache | `{"cartas": 1}` |
| ciumento | `{"atk": 1}` |
| sete-vidas | `{"hp": 1, "vezes": 1, "atk_perda": 2, "atk_min": 1}` (perda sobre o ATK fixo; evento `AtkReduced(side, slot, amount, atk)` após `CatSurvived`) |
| zoomies | `{"atk": 1}` |
| amassa-paozinho | `{"cura": 1}` |
| territorial | `{"atk": 2}` |
| fa-de-caixa | `{}` |
| miado-das-tres | `{"atk": 2}` |

## `data/collars.json` (novo)

`{"schema_version": 1, "collars": [{"id", "nome", "texto", "params": {}}]}`

| id | params |
| --- | --- |
| guizo | `{"desconto": 1, "custo_min": 1}` |
| tachinhas | `{"atk": 1}` |
| plaquinha-de-prata | `{"hp_max": 5, "cura": 5}` |
| lacinho | `{"hp": 1}` |
| cone-da-vergonha | `{"hp": 2}` |
| antipulgas | `{"cura": 3}` |
| peitoral | `{"cartas": 1}` |
| coleira-neon | `{}` |

## Chaves novas

- `rules.manias`: `{"per_cat": 1, "mother_chance": 0.45, "father_chance": 0.45, "new_chance": 0.10}`
- `rules.run_hp`: `{"rest_heal": 16, "leader_hp": 40}` (`leader_hp` = Líder do jogador na run; `duel.leader_hp` segue 20)
- `rules.player_deck`: `{"cats": 8, "tricks": ["arranhao-certeiro", "lambida-curativa", "rugido-de-guerra", "petisco-surpresa"]}`
- `rules.stats.hp_iv_divisor` (ausente = 1, a fórmula atual). Valor futuro 2, junto com `atk_iv_divisor` 3.
- `run.mapgen`: `{"layers": 8, "nodes_min": 2, "nodes_max": 3, "links_min": 1, "links_max": 2, "elite_min": 1, "elite_max": 2, "elite_from_layer": 3, "node_weights": {"batalha": 4, "descanso": 1}, "enemies": {"batalha": [...], "elite": [...], "chefe": [...]}, "rest_options": ["curar", "remover", "draft"], "elite_drafts": 1, "elite_collar_options": 3, "draft_skip": true}`
  - Primeira camada: 1 nó de batalha. Penúltima: 1 nó de descanso. Última: 1 nó de chefe.
  - `node_weights` é sugestão do orquestrador; a especificação não fixa a proporção de descansos.
- `enemies[].deck[].mania`: id opcional. Batalha sem mania, elite em cerca de metade dos gatos, chefe em todos.
- Instância de gato: `mania` (id). Obrigatória só a partir do save v3 (tarefa do core).

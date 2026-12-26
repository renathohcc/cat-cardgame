# Contratos da progressão (E1.9)

Complementa `2026-12-25-especificacao-progressao.md` (aprovada em 2026-12-25). Nomes fixos para dados e core trabalharem em paralelo.

## data/progression.json (+ data/schemas/progression.schema.json)

```json
{
  "schema_version": 1,
  "start": {
    "iv_max": 2,
    "cats_with_mania": 4,
    "tricks": ["arranhao-certeiro", "lambida-curativa"],
    "effects": ["arranhao-certeiro", "lambida-curativa", "soneca-no-sol", "farejar-a-despensa"],
    "specials": ["sombra-miuda", "velha-dos-novelos", "soneca-ancestral", "guardiao-bigodudo"],
    "collars": ["tachinhas", "lacinho", "antipulgas"]
  },
  "estreia": {
    "mapgen": { "...": "mesmo formato de run.mapgen, layers 3, sem elite" },
    "leader_hp": {"tonho-sem-sorte": 10, "irmaos-pimenta": 14}
  },
  "hp_upgrades": [
    {"level": 1, "hp": 24, "price": 6}, {"level": 2, "hp": 28, "price": 10},
    {"level": 3, "hp": 32, "price": 15}, {"level": 4, "hp": 36, "price": 20},
    {"level": 5, "hp": 40, "price": 25}
  ],
  "milestones": [
    {"id": "vencer-estreia", "nome": "...", "trigger": {"type": "win_estreia"}, "unlocks": {}},
    {"id": "primeira-elite", "trigger": {"type": "win_elite"}, "unlocks": {"collars": ["peitoral"], "specials": ["trovao-amarelo", "pelo-de-aco"]}},
    {"id": "camada-5", "trigger": {"type": "reach_layer", "value": 5}, "unlocks": {"tricks": ["rugido-de-guerra"], "effects": ["rugido-de-guerra", "cochilo-revigorante"]}},
    {"id": "primeira-ninhada", "trigger": {"type": "first_litter"}, "unlocks": {"collars": ["guizo"]}},
    {"id": "chegar-a-chefe", "trigger": {"type": "reach_boss"}, "unlocks": {"tricks": ["petisco-surpresa"], "collars": ["plaquinha-de-prata"], "effects": ["petisco-surpresa", "bote-no-lider"]}},
    {"id": "seis-runs", "trigger": {"type": "runs_completed", "value": 6}, "unlocks": {"collars": ["cone-da-vergonha", "coleira-neon"], "specials": ["mestre-das-garras", "gata-das-brasas"]}}
  ]
}
```

Confira os ids reais em `data/`. Cada marco tem `id`, `nome`, `trigger`, `unlocks` (textos em português).

## Outros dados

- `rules.run_hp`: `{"leader_hp": 20, "rest_heal": 8}`.
- `enemies.json` (valores da Liga): tonho e irmãos `lider_hp` 16; Berenice 22; Madame Fifi 25 com os IVs de antes do pacote C (commit 9c3eeb5~1: `git show 43cae87:data/enemies.json`; Siamês e Sphynx 5/5; manias atuais ficam).
- `rules.player_deck.tricks` deixa de valer para o jogador: os truques são os desbloqueados. O schema decide se o campo sai.

## Core

- Save v4: `progress = {"estreia_vencida": bool, "hp_level": int, "milestones": [id], "runs_completed": int}`. Migração v3: quem tem alguma run no histórico começa com `estreia_vencida` true; `hp_level` 0; `milestones` vazio; coleção intacta.
- Gato sem mania é válido (só os iniciais). Jogo novo: IV entre 1 e `start.iv_max`; exatamente `cats_with_mania` gatos com mania. Adoção e breed sempre dão mania.
- `core/progression.py`: pools desbloqueados (tricks, effects, specials, collars), HP da run = base ou do nível, `buy_hp_upgrade`, marcos.
- Run tem `stage` = `"estreia"` | `"liga"`. Antes de vencer a Estreia só ela existe; breed e melhorias bloqueados. A final da Estreia é nó `chefe`, mas paga `coins_battle_node`, não dá bônus de 1ª vitória de liga, não conta para Prestígio nem dispara marcos da Liga (`win_elite`, `reach_layer`, `reach_boss`).
- Desbloqueio vale a partir da run seguinte. O core expõe os marcos recém-alcançados para a UI avisar.
- Tutorial: opção na run de Estreia em que a camada 2 é sempre batalha e a mão inicial do 2º duelo tem ao menos um gato com mania.

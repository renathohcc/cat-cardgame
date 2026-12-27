# Etapa B: contratos técnicos

Base: `2026-12-27-especificacao-etapa-b.md` (D1 a D4 aprovadas em 2026-12-27).

## `data/primeira_noite.json` (schema em `data/schemas/`)

```json
{
  "schema_version": 1,
  "gato_do_jogador": {"raca": "vira-lata", "iv_atk": 2, "iv_hp": 2, "nature": "calmo", "sexo": "m",
                      "nomes_sugeridos": ["..."]},
  "time": [ {"id": "noite-1", "raca": "...", "iv_atk": 2, "iv_hp": 2, "nature": "calmo", "sexo": "f", "nome": "...", "mania": null} ],
  "cartas": ["lambida-curativa"],
  "truques_oferecidos": ["arranhao-certeiro", "lambida-curativa"],
  "moedas_por_duelo": 2,
  "duelos": [
    {"id": "duelo-1", "rival": "tonho-sem-sorte", "vida_rival": 6, "revanche_bonus": 0,
     "ordem_jogador": ["gato", "noite-1", "noite-2"], "ordem_rival": ["<carta do deck do rival>"],
     "roteiro_rival": [ [ {"acao": "jogar", "mao": 0, "slot": 2}, {"acao": "atacar", "slot": 2, "alvo": 1} ] ],
     "licoes": [ {"id": "jogar_gato", "exige": {"acao": "jogar", "carta": "gato", "slot": 2}, "fala": "..."} ]},
    {"id": "duelo-2", "rival": "tonho-sem-sorte", "vida_rival": 8, "revanche_bonus": 0, "ordem_jogador": ["..."], "licoes": []},
    {"id": "final", "rival": "irmaos-pimenta", "vida_rival": 10, "revanche_bonus": 5, "licoes": []}
  ],
  "falas": {"cena_1": "...", "cena_6": "..."}
}
```

Regras:

- `"gato"` é o vira-lata que o jogador nomeia. Os ids de `time` valem só na noite.
- Nos três duelos o jogador começa, sem dado.
- `ordem_jogador` / `ordem_rival`: topo do deck primeiro. Ausente = sorteado. No duelo 1 o deck pode ser só o listado.
- `roteiro_rival`: uma lista de ações por turno do rival; `alvo` -1 = Líder. Ação ilegal é pulada; acabado o roteiro, o rival só passa. Ausente = IA do rival.
- O truque escolhido na cena 3 entra no deck do duelo 2 e da final.
- Derrota em qualquer duelo: o mesmo duelo recomeça; o Líder do jogador ganha `revanche_bonus` de vida a mais por derrota naquele duelo. A noite não termina em derrota.
- Ao vencer a final: mesmos efeitos de vencer a Estreia hoje (`estreia_vencida`, marco, moedas, adoção). O vira-lata nomeado entra na coleção e no deck salvo no lugar de um gato inicial sem mania (de preferência outro vira-lata).
- Fechar o jogo no meio volta ao começo do duelo ou cena em que estava.
- `progression.tutorial` e o mapa da Estreia deixam de ser usados pelo jogo.

## `core`

API a definir pelo agente core (registrar no relatório): estado da noite serializável no save, criação de cada duelo, passo do rival roteirizado, escolha do nome e do truque, fechamento com recompensas. Puro, com `random.Random` injetado. Saves com `estreia_vencida` nunca veem a noite.

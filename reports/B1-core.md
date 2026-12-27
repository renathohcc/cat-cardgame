# B1 (core): Primeira Noite

## O que mudou
- Novos: `core/first_night.py` (lógica) e `core/night_check.py` (referências cruzadas do JSON).
- `types.py`: `NightState`, `Content.night`, `DeckSpec.ordered`. `duel.py`: deck `ordered` não é embaralhado.
- `content.py`: carrega `data/primeira_noite.json` se existir. `save.py`: campo opcional `first_night` (versão continua 4).
- `runend.py`: `close_run` usa `settle(...)`, também usado pela noite. Comportamento igual.
- Nada da API atual mudou. `new_game` não começa a noite sozinho.

## API e ordem de chamada (tudo exportado em `core`)

```python
night_available(content, save) -> bool              # noite começada, ou Estreia não vencida
night_begin(content, save) -> NightState            # cria ou devolve o estado salvo
night_suggested_name(content, rng) -> str
night_player_cat(content, name=None) -> Cat         # id "gato", para desenhar
night_set_name(content, save, name)                 # passo "nome" -> "duelo"
night_create_duel(content, save, rng) -> NightDuel  # passo "duelo"
NightDuel.duel | .index | .id | .rival | .lessons | .script
NightDuel.rival_action(rng) -> Action               # no lugar de choose_action
lesson_actions(night_duel, lesson, trick=None) -> list[Action]
night_finish_duel(content, save, night_duel, rng) -> NightResult
night_tricks(content) -> list[Card]
night_pick_trick(content, save, trick_id)           # passo "truque" -> "duelo"
night_end(save)                                     # passo "festa": taça no gramado
night_skip(content, save, rng) -> NightResult       # "Pular" na pausa
night_texts(content) -> dict                        # "falas"
# NightState(step, duel, name, trick, defeats); step: "nome" | "duelo" | "truque" | "festa"
# NightResult(won, settlement, aftermath, cat_id, replaced)
```

Fluxo: `night_available` → `night_begin` → decidir a tela por `save.first_night.step`:
1. `nome`: `night_set_name`.
2. `duelo`: `night_create_duel`; turno do jogador com `apply_action`; turno do rival com `apply_action(duel, nd.rival_action(rng))`; no fim, `night_finish_duel`. Derrota: o passo não muda, é só criar de novo.
3. `truque` (depois do 1º duelo): `night_pick_trick`.
4. `festa`: `night_end`.

Depois de cada passo a interface grava o save (`write_save`). Ao retomar, basta ler o `step`.

Ao vencer a final, o `NightResult` traz `settlement` e `aftermath`, e o `core` já chamou `close_run` (equivalente), `advance_after_run` e `create_adoption`. A interface não repete essas chamadas, só grava e abre a adoção pendente depois da festa.

`rival_action` consome a ação do roteiro: aplicar antes de pedir a seguinte. Se `lesson_actions` voltar vazio, não travar o jogador.

## Save antigo (decisão posterior do dono)
- NOVO JOGO: o gato é substituído e o total fica 12.
- Save antigo (CONTINUAR): o gato só sai do deck e continua na coleção (13 ou mais), também ao pular.
- O `core` distingue sozinho: `new_game` marca o objeto (`SaveData.created_now`, não serializado) e `night_begin` grava `first_night.new_game`. Save lido do arquivo, ou noite sem o campo, conta como antigo. A `ui/` não passa nada, mas precisa continuar chamando `night_begin` no mesmo objeto devolvido por `new_game`.
- `save.schema.json`: acrescentar em `first_night.properties` `"new_game": {"type": "boolean"}`, fora de `required` (o `core` só grava quando é `true`).
- `pen_max_cats` não é aplicado pelo `core`; a `ui/` precisa aguentar 13 ou mais gatos no quintal.

## O que o schema e os dados precisam garantir (agente de dados)

`data/schemas/primeira_noite.schema.json` é obrigatório junto com o JSON.
- Raiz: `schema_version`, `gato_do_jogador`, `time`, `cartas`, `truques_oferecidos`, `moedas_por_duelo` (inteiro >= 0), `duelos` (>= 1), `falas`.
- `gato_do_jogador`: `raca`, `iv_atk` e `iv_hp` (1 a 5), `nature`, `sexo` (`"m"`/`"f"`), `nomes_sugeridos` (>= 1, cada um de 1 a 16 caracteres). Sem `mania`.
- `time[]`: `id`, `raca`, `iv_atk`, `iv_hp`, `nature`, `sexo`, `nome` (1 a 16), `mania` (id ou null).
- `duelos[]`: `id` (kebab-case), `rival`, `vida_rival` (>= 1), `revanche_bonus` (>= 0), `licoes` (lista); opcionais `ordem_jogador`, `ordem_rival`, `roteiro_rival`.
- `roteiro_rival`: lista de turnos, cada um lista de `{"acao": "jogar", "mao", "slot", "alvo"?}` ou `{"acao": "atacar", "slot", "alvo"}`. `slot` 0 a 4; `alvo` -1 a 4.
- `licoes[]`: `id`, `fala`, `exige` opcional `{"acao": "jogar"|"atacar"|"passar", "carta"?, "slot"?, "alvo"?}`.

Formato das ordens (o `core` confere):
- `ordem_jogador`: `"gato"`, ids de `time`, ids de `cartas` e, do 2º duelo em diante, `"truque"` (posição do truque escolhido).
- `ordem_rival`: ids de raça, Especial ou efeito do deck do rival, respeitando `qtd`.
- O deck completo é `gato` + `time` + `cartas` + truque. Para os 8 gatos e 4 cartas da especificação: 7 em `time` e 3 em `cartas`.
- No 1º duelo com ordem, o deck é **só** o listado (os dois lados). Nos demais, o listado vai no topo e o resto do deck vem embaralhado embaixo.
- No duelo 2, listar no topo o vira-lata, o Siamês e `"truque"` (a mão inicial são 4 cartas mais a compra do 1º turno).

`data/schemas/save.schema.json` também precisa do campo opcional `first_night` (sem isso, um save com a noite em andamento não passa no schema):
`{"step": "nome"|"duelo"|"truque"|"festa", "duel": int>=0, "name": string|null, "trick": id|null, "defeats": {id: int>=0}}`, todos obrigatórios, sem extras.

## Escolhas provisórias para o Renatho confirmar
1. **Deck do duelo 2**: o contrato não diz o que há abaixo do que foi listado. Ficou o resto do deck da noite, embaralhado. A especificação diz "ordem fixa" no duelo 2; para isso os dados precisam listar o deck inteiro.
2. **`"truque"`**: marcador novo, não está no contrato. Se a ordem não o tiver, o truque vai para o topo (mão inicial).
3. **Vida do jogador**: a mesma da Estreia hoje (20), mais `revanche_bonus` por derrota.
4. **Histórico dos gatos**: como na Estreia hoje, os gatos do deck salvo ganham 1 run e 3 duelos vencidos, embora só o vira-lata tenha jogado.
5. **Saves que perderam a Estreia** (sem `estreia_vencida`) também veem a noite, e o vira-lata substitui um gato deles.
6. **Momento dos prêmios**: entregues ao vencer a final, antes da cena 6. Fechar o jogo na festa não perde nem repete.
7. **Pular sem ter nomeado**: sorteia um nome sugerido.
8. **Impasse**: as regras normais (estagnação em 5 rodadas) valem nos duelos da noite. Com o duelo 1 parado numa lição não há efeito; o roteiro precisa terminar antes disso.

## Como testar
`py -m pytest -q -p no:cacheprovider`. A noite foi testada com conteúdo temporário fora de `tests/` (200 seeds: três duelos, revanche, ida e volta do save, prêmios, pular).

## Pendências
- Dados: JSON, os dois schemas e `data/validate_data.py`.
- Testes (B5) e interface (B4).
- `docs/CONTRATOS.md`: incluir a API acima.

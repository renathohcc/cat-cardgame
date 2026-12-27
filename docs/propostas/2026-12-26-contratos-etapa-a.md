# Contratos da etapa A

Complementa `2026-12-26-especificacao-etapa-a.md` (aprovada em 2026-12-26: 4 expressões recomendadas do Tonho, voz A). Nomes fixos para dados, arte, áudio e interface trabalharem em paralelo. **`core/` não muda**: expressões, golpes, falas e sequência são lidos pela interface a partir dos eventos e do estado do duelo.

## Arquivos

| Caminho | Conteúdo | Dono |
| --- | --- | --- |
| `assets/rivals/tonho-sem-sorte/{normal,provocando,atingido,desesperado}.png` | 200x260, fundo transparente, pixel 1:1 | arte |
| `assets/stage/beco/fundo.png` | 960x540, muro e lixeiras à noite, escuro e limpo atrás dos slots | arte |
| `assets/stage/beco/plateia.png` + `plateia.json` | gatos no muro: poses parado e reagindo (spritesheet com frames nomeados) | arte |
| `assets/stage/estados.png` + `estados.json` | frames `caixa` (cobre a parte de baixo de um gato 96x96) e `zzz` | arte |
| `assets/stage/golpes.png` + `golpes.json` | frames de efeito por raça (ids de `breeds.json`): patada, espada, escudo, sumiço, mergulho; mais `garra`, `poeira`, `explosao` | arte |
| `assets/audio/voz/tonho/<momento>_<n>.ogg` | 14 falas com a voz A, mono | áudio |
| `assets/audio/music/duelo_camada_{base,percussao,tensao}.ogg` | mesma duração e andamento, em laço sem emenda | áudio |

## `data/stage.json` (+ `data/schemas/stage.schema.json`)

```json
{
  "version": 1,
  "golpes": {"leve_ate": 2, "medio_ate": 4},
  "desesperado_ate_pct": 30,
  "sequencia": {"2": "DUPLO!", "3": "TRIPLO!"},
  "musica": {
    "camadas": {"base": "music/duelo_camada_base.ogg", "percussao": "music/duelo_camada_percussao.ogg", "tensao": "music/duelo_camada_tensao.ogg"},
    "percussao_a_partir_do_turno": 3,
    "tensao_lider_ate_pct": 30,
    "duck_na_voz": 0.4
  },
  "rivais": {
    "tonho-sem-sorte": {
      "retrato": "rivals/tonho-sem-sorte",
      "cenario": "beco",
      "max_vozes_por_turno": 1,
      "falas": {
        "entrada": {"chance": 1.0, "expressao": "provocando", "linhas": [{"texto": "Hoje a sorte muda, escuta só!", "audio": "voz/tonho/entrada_1.ogg"}]}
      }
    }
  }
}
```

Momentos (chaves de `falas`): `entrada`, `carta_forte`, `golpe_no_lider`, `perde_gato`, `lider_em_perigo`, `golpe_final`, `vitoria`, `derrota`. `vitoria` é quando o rival vence; `derrota`, quando o rival perde. Textos e frequências: tabela da especificação (`sempre` = 1.0, `1 em 3` = 0.33; `lider_em_perigo` uma vez por duelo, com `"uma_vez": true`). Cada `vitoria` e `derrota` tem uma linha; os demais, duas. Balão com no máximo 6 palavras. "Carta forte" = carta de custo 3 ou mais (`"carta_forte_custo": 3` no rival). "Golpe forte no Líder" = dano de `medio_ate`+1 ou mais.

A voz sempre toca em `entrada`, `vitoria` e `derrota`; `max_vozes_por_turno` vale para os outros momentos; nunca repetir a última linha.

Rival sem entrada em `rivais` (os outros três): usa o retrato atual ampliado, o cenário `beco`, sem falas.

## `data/ui_timing.json`

Chaves novas para os 4 níveis de golpe (recuo, investida, pausa, tremor, empurrão, câmera lenta no final), atraso da mania (0,2 s), alvo de 3 s no turno do rival, duração do balão e do texto de sequência. O schema acompanha.

## Preferências (salvas com as atuais)

`volume_voz` (0 a 1, padrão 0,9) e `reduzir_efeitos` (bool: sem tremor, sem clarão, sem câmera lenta).

## Interface

Itens A1 a A11 da especificação. O Registro vira um botão que abre o registro por cima. O palco novo (rival grande à esquerda) vale para todos os duelos, inclusive tutorial, sem cobrir slots, mão ou botões. Sorteios de fala usam `random.Random` injetado. Nada de regra muda.

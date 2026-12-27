# A2: dados da etapa A

## O que mudou
- `data/stage.json` + `data/schemas/stage.schema.json`: limiares de golpe, desespero, sequência, camadas de música e o Tonho (14 falas; áudio em `voz/tonho/<momento>_<n>.ogg`, relativo a `assets/audio/`; `retrato` relativo a `assets/`; `carta_forte_custo: 3`).
- Exemplo válido e 4 inválidos de `stage` (balão com 7 palavras, chance acima de 1, momento ausente, vitória com 2 linhas).
- `data/validate_data.py`: `check_stage` (rival existe em `enemies.json`, `leve_ate < medio_ate`, nome do áudio bate com momento e número). Asset que falta é só aviso.
- `data/ui_timing.json`, schema e exemplos: chaves novas, todas obrigatórias.

- `data/audio.json`: registradas `duelo_camada_base`, `duelo_camada_percussao` e `duelo_camada_tensao` (laço, volume 1.0), sem contexto apontando para elas; a música atual do duelo não mudou. Resolve a falha citada em `reports/A1-voz.md`. O schema não precisou mudar.

## Chaves novas em `ui_timing.json`
Tempos em segundos, distâncias em pixels (inteiros).

| Chave | leve | medio | forte | final |
| --- | --- | --- | --- | --- |
| `golpe.<nivel>.recuo` | 3 | 6 | 10 | 12 |
| `golpe.<nivel>.investida` | 0.22 | 0.25 | 0.3 | 0.35 |
| `golpe.<nivel>.pausa` | 0.04 | 0.07 | 0.14 | 0.2 |
| `golpe.<nivel>.tremor_amplitude` | 0 | 2 | 5 | 6 |
| `golpe.<nivel>.tremor_duracao` | 0.0 | 0.15 | 0.28 | 0.4 |
| `golpe.<nivel>.empurrao` | 0 | 3 | 10 | 16 |

- `golpe.final.camera_lenta_fator`: 0.35 (fração da velocidade normal)
- `golpe.final.camera_lenta_duracao`: 1.2
- `mania.atraso`: 0.2
- `turno_rival.alvo`: 3.0
- `balao.duracao`: 2.2
- `texto_sequencia.duracao`: 1.2

São valores de apresentação, para ajustar depois de ver na tela.

## Como testar
`py data/validate_data.py`, `py data/schemas/validate_examples.py`, `pytest`.

## Pedidos a outros agentes
- Interface: `ui/timing.py` ignora chave desconhecida; acrescentar as chaves acima em `DEFAULTS` com os mesmos valores e tipos.
- Testes: cobrir `check_stage` (rival inexistente, `leve_ate >= medio_ate`, áudio com nome errado, asset ausente sem falha) e os `stage.invalid_*`.
- Áudio: os arquivos usam os nomes dos contratos (`carta_forte_1`), não as chaves curtas de `assets/tools/voz_tonho.json` (`carta_1`); o script precisa gravar com os nomes longos.

## Dúvidas para o Renatho
- A expressão de cada momento não está na especificação. Usei: entrada, carta forte, golpe final e vitória = provocando; golpe no Líder e perde gato = atingido; Líder em perigo e derrota = desesperado.

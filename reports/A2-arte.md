# A2: arte da etapa A (Tonho no beco)

## Entregue
| Arquivo | Conteúdo |
| --- | --- |
| `assets/rivals/tonho-sem-sorte/{normal,provocando,atingido,desesperado}.png` | 200x260, os 4 aprovados. Única mudança: a nuvem foi 23 px para dentro |
| `assets/stage/beco/fundo.png` | 960x540. Substitui o `board_*.png` no duelo: já traz as placas dos Líderes, a faixa da mão e os recortes de turno, info e baralho inimigo |
| `assets/stage/beco/plateia.png/json` | 8 gatos (48x48), `<gato>_parado` e `<gato>_reagindo`; `lugares` dá o canto superior esquerdo de cada um |
| `assets/stage/estados.png/json` | 96x96: `caixa`, `caixa_fundo`, `zzz`, `zzz_0..2` (`anims.zzz`, 250 ms, laço) |
| `assets/stage/golpes.png/json` | 96x96, 6 quadros por efeito; `anims.<chave>` com `frames`, `ms`, `efeito` |
| `assets/_proposta/palco/preview_palco.png` | Duelo calmo, duelo com efeitos e todos os quadros |

Chaves de `golpes`: `vira-lata` (patada), `maine-coon` (espada), `persa` (escudo), `siames` (sumiço), `sphynx` (mergulho), `garra`, `poeira`, `explosao`. O efeito usa o mesmo canto do sprite do gato (96x96).

Remontar: `py assets/tools/build_stage.py` (usa pygame só para ler `ui/layout.py` na prévia). Fontes em `assets/stage/_src/` e `assets/_proposta/tonho/_raw/`.

## Para a interface
- Busto em x = -22, y = 122 (base em 382, na linha da faixa da mão). Desenhar **antes** das cartas. No `desesperado`, o cotovelo esquerdo sai cerca de 20 px da tela e o direito passa 11 px sob o primeiro slot.
- Caixa: desenhar `caixa_fundo`, o gato, `caixa`.
- A mensagem (`message_rect`, y 336) e o Registro ficam em cima do busto; a interface precisa realocar.
- O `escudo` aponta para a direita e o `mergulho` vem do alto à direita: espelhar se o golpe for no outro sentido.
- A passarela da plateia (x 634 a 800) divide espaço com o indicador de Provocar; o indicador deve ser desenhado por cima.

## Gerações
145 nesta tarefa (244 no total com os bustos), saldo 1756 de 2000.

## Limitações
- O fundo é 480x272 ampliado 2x: o pixel dele é maior que o dos gatos.
- Quase todo o miolo do beco fica atrás das cartas; as lixeiras da esquerda ficam atrás do Tonho.
- A plateia é pequena na tela (cerca de 30 px de altura por gato).
- `poeira` é montada por script a partir de imagens paradas (a animação gerada quase não se mexia).

## Dúvidas para o Renatho
Nenhuma.

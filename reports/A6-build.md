# A6 - Builds da etapa A e teste de áudio no navegador (A10)

Árvore de trabalho sobre b90cc5c, com a etapa A **ainda sem commit**. Nada commitado nem publicado. Este build inclui as 4 correções da `ui/` (fim de `reports/A3-ui.md`); esta tarefa não altera `ui/`. `pytest`: 4553 passed, 2 skipped.

## Pacotes
| Pacote | Tamanho | Antes (E1.9) |
| --- | --- | --- |
| `build/out/pc/Chaoscats-windows.zip` (50,4 MB extraído) | 29,1 MB | 26,8 MB |
| `build/out/web/Chaoscats-web.zip` (`app.apk` 11,7 MB) | 11,6 MB | 9,4 MB |

Áudio no `app.apk`: 8,9 MB. `_proposta/` e `_candidatos/` ficaram de fora.

## A10: navegador (Chrome headless, servidor local do pygbag, duelo contra o Tonho na Estreia)
**Passou no que dá para medir sem ouvir.**
- **Entrar no duelo: 0,1 s de travamento** (antes 1,2 s). As camadas já vêm decodificadas.
- **O menu engasga logo que aparece:** três paradas de ~0,39 s seguidas (~1,2 s no total), uma por OGG. O custo só mudou de lugar; acontece em toda abertura do jogo, inclusive na recarga. Um clique nesse intervalo responde com atraso (não testei clicar durante ele).
- Carga até o menu: cache frio 15,7 s (diagnóstico) e 13,2 s (pacote); antes 11,4 e 11,9 s. Cache quente 4,4 e 4,6 s; antes 3,3 e 3,4 s. No frio pesa a rede (runtime de pygame-web.github.io); no quente a diferença bate com as camadas.
- Memória das camadas: 73 s x 48 kHz estéreo 16 bits = ~14 MB cada, ~42 MB no total.
- Mixer 48 kHz/16 bits. Canais 0 a 2 tocando juntos; base a 0,7 desde o início, percussão sobe no turno 3, tensão com o seu Líder em 5/20 (turno 4). Com a fala, a base caiu para 0,27 (duck) e voltou.
- Falas vistas no canal 3: entrada, golpe final e vitória do Tonho. Golpe final parou as camadas.
- Reamostragem do tom (forçada pela instrumentação): 14 ms e 12 ms por som, e funcionou (som alterado). Risco descartado.
- Saída de áudio: AudioContext `running` e sinal não nulo (RMS medido no nó de saída).
- Console: nenhum erro de áudio. Há um 404 e `PyMain: BrowserFS not found` na carga, do servidor/runtime do pygbag, antes de o jogo subir.
- Pacote publicável (sem instrumentação): carrega e roda o mesmo roteiro, com sinal de áudio.
- Modal de DERROTA (diagnóstico e pacote): a frase é a mesma da voz ("Eu ganhei?! Eu ganhei!"), com o balão visível.
- Palco conferido por captura: busto, balão, cenário, plateia, tutorial na coluna direita.

## PC
Exe extraído do zip, save novo em pasta temporária, áudio com `SDL_AUDIODRIVER=dummy`: entrou no duelo do Tonho, palco correto, botão FIM DE TURNO abre a confirmação, com "HÁ JOGADAS" legível na placa escura. Sem `errors.log`.

## Não verificado
- **Ninguém ouviu nada**: qualidade, volume relativo, sincronia audível das camadas, emenda do laço e estalos durante o travamento.
- Autoplay: o teste liberou áudio sem gesto. A liberação no primeiro clique real não foi testada.
- Firefox, Safari, celular, máquina mais fraca (o engasgo de 1,2 s deve crescer), hospedagem real.
- Modal de VITÓRIA (o roteiro só perde) e a sobreposição dos números "-3" corrigida (não capturei o instante).
- Falas de carta forte, golpe no Líder, perda de gato e Líder em perigo (o roteiro só passa turnos). DUPLO/TRIPLO em jogo.
- No PC: turnos completos, travamentos (não instrumentado), modal de fim de duelo e som no dispositivo real.

## Para `ui/`
- Se o engasgo no menu incomodar: camadas em mono ou mais curtas reduzem o tempo de decodificação e a memória; outra opção é uma tela de "carregando" cobrindo o primeiro segundo.

## Mudanças em `build/`
`diag_web.py` e `web/diag.py` (pacote de diagnóstico, fora do zip) e nota no `README.md`. Ver como rodar lá.

Save real e `saves/` com o mesmo hash antes e depois. Durante o teste, na primeira passada, três servidores pygbag meus ficaram abertos (o `kill` só pegava o lançador do venv); foram encerrados por PID.

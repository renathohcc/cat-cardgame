# A7 - Builds de PC e web com db4dbb8 (vozes e música novas)

Nada commitado nem publicado. Mudaram `build/` (nota no README, comando `vozes` no diagnóstico) e este relatório.

## Pacotes
| Pacote | Tamanho | Antes (A6) |
| --- | --- | --- |
| `build/out/pc/Chaoscats-windows.zip` | 30,0 MB | 29,1 MB |
| `build/out/web/Chaoscats-web.zip` | 12,6 MB | 11,6 MB |

## Publicação
Falas do plano gratuito do ElevenLabs: **jogo gratuito e não comercial, com "elevenlabs.io" no título da página**. Registrado em `build/README.md`.

## Testado
- Nos dois pacotes, os 68 OGG são idênticos (SHA-256) aos de `assets/`, incluindo as 14 falas e as 3 camadas. Nada de `_proposta`, `_candidatos` ou `_src`.
- Web (Chrome headless, servidor local): abre, entra no duelo do Tonho, há sinal de áudio e nenhum erro de áudio no console (só o 404 e o `BrowserFS not found` do pygbag na carga). No diagnóstico, as 14 falas decodificam, a de entrada toca e as camadas (71 s) ligam.
- Carga até o menu: 12,4 s com cache frio e 4,5 s com cache quente (pacote). O engasgo de ~1,2 s no menu continua.
- PC: exe extraído do zip, save temporário, entrou no duelo do Tonho, sem `errors.log`. Áudio em driver mudo.
- Save real e `saves/` com o mesmo hash antes e depois.

## Não testado
- Ouvir qualquer som; balão sincronizado com a fala (não medido).
- Duelo completo, turnos no pacote novo, modal de fim de duelo.
- No PC, som em dispositivo real. Outros navegadores, celular, hospedagem real.

`pytest`: 4562 passed, 2 skipped.

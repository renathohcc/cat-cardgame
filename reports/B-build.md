# Build da etapa B (A Primeira Noite), PC e web

Código do working tree sobre 7fc42f3, **sem commit**. Nada commitado nem publicado; mudaram só `build/web/diag.py` e este relatório.

## Pacotes
| Pacote | Tamanho | Antes (db4dbb8) |
| --- | --- | --- |
| `build/out/pc/Chaoscats-windows.zip` | 33,0 MB | 30,0 MB |
| `build/out/web/Chaoscats-web.zip` | 15,6 MB | 12,6 MB |

Publicação: continua valendo a nota do ElevenLabs no `build/README.md` (gratuito, não comercial, "elevenlabs.io" no título).

## Testado
- Conteúdo dos dois zips conferido por SHA-256: `primeira_noite.json`, `assets/stage/noite` (5) e `telhado` (3), `rivals/irmaos-pimenta` (4), 32 vozes, `pimenta_intro` + 3 camadas. Só ficaram de fora os `.gitkeep`; nada de `_proposta`, `_candidatos` ou `_src`.
- PC (exe do zip, save temporário, áudio em driver mudo): NOVO JOGO, beco, nome, duelo 1. A partir de um save preparado na final, CONTINUAR abre o duelo contra os Pimenta. Sem `errors.log`.
- Web (Chrome headless, pacote publicável e diagnóstico): mesmos dois roteiros; há sinal de áudio e nenhum erro de áudio no console (só o 404 e o `BrowserFS not found` do pygbag na carga).
- Web, intro da final: `Channel.queue` funciona. A intro (10,95 s) toca e emenda no laço nos três canais; o laço passou pela primeira volta (54,8 s) sem cair no plano B.
- Web, caminho normal (duelos 1 e 2 jogados pelo diagnóstico): a intro emenda 10,9 s depois de começar e **não há travamento ao entrar na final**.
- Carga até o menu: 13,0 s com cache frio.
- Save real e `saves/` com o mesmo hash antes e depois.

## Achados (para `ui/`)
1. **Retomar direto na final (fechar o jogo e CONTINUAR) trava ~1,1 s** ao entrar, porque as 4 faixas dos Pimenta só são pré-carregadas na cena do truque. Nesse caso a emenda veio 9,9 s depois do início, em vez de 10,95: **provavelmente o primeiro ~1 s da intro é perdido no travamento** (inferência pelo relógio de áudio, não ouvi). Sugestão: pré-carregar também no menu quando o save está no passo da final, ou iniciar a intro um quadro depois de decodificar.
2. Menu do navegador: continuam duas a três paradas de ~0,4 s logo que aparece.
3. Cena do truque: três paradas de ~0,35 s (pré-carga dos Pimenta) enquanto o jogador lê.

## Não testado
- Ouvir qualquer som (emenda, volume, estalos).
- Jogar os duelos com arrasto e lições à mão; revanche, "Pular", festa e premiação nos pacotes.
- Migração de saves antigos nesta build; save na final feito à mão pelo `core`, não por jogo real.
- Outros navegadores, celular, hospedagem real, liberação do áudio no primeiro clique real.
- `pytest` não repetido (4854 verdes informados pelo orquestrador; código fora de `build/` não mudou).

# B3: arte e trilha dos Irmãos Pimenta

**Trilha B e arte entregues.** A arte foi feita numa segunda sessão (seção "Arte", abaixo).

## Trilha no jogo (B, escolhida pelo Renatho)
Para ouvir: `assets/audio/_candidatos/musica-pimenta/previa_B_com_intro.ogg` (intro, base, percussão aos 15 s, tensão aos 33 s). Não ouvi o resultado; conferi volume e junção por medida. Candidatas A e B continuam na mesma pasta (fora do git).

| Arquivo em `assets/audio/music/` | Conteúdo |
| --- | --- |
| `pimenta_intro.ogg` | toca uma vez; 483840 amostras (10,971 s) a 44,1 kHz, 8 compassos a 175 BPM |
| `pimenta_camada_{base,percussao,tensao}.ogg` | cópia sem recodificar da B; laço de 2419200 amostras |

- Refazer: `G:\Gamedev\_ferramentas\piper-venv\Scripts\python.exe assets\tools\gerar_musica_pimenta.py --jogo` (usa as candidatas).
- Interface: as três camadas começam juntas na amostra em que a intro acaba (percussão e tensão mudas até a hora delas). Não usar fade nem espera entre as duas.
- Cauda: nada a sobrepor. O arquivo termina na duração musical; a reverberação que sobraria é descartada (o começo do laço já traz a dele) e os últimos 15 ms fazem a passagem para o laço.

## Arte (aguarda OK do Renatho)
Prévia: `assets/_proposta/pimenta/preview_etapa_b.png`. Remontar: `py assets/tools/build_noite.py`.

| Arquivo | Formato |
| --- | --- |
| `assets/rivals/irmaos-pimenta/{normal,provocando,atingido,desesperado}.png` | 200x260, fundo transparente, pixel 1:1 |
| `assets/stage/telhado/fundo.png` | 960x540, mesmo recorte de placas, mão, turno, info e baralho do beco |
| `assets/stage/telhado/plateia.png/json` | formato do beco (8 gatos 48x48, `_parado`/`_reagindo`, `lugares`); mesmos gatos, lugares na mureta e numa viga |
| `assets/stage/noite/pulo.png/json` | 13 quadros 96x96, `anims.pulo` (70 ms, sem laço); `no_ar: [4, 9]` = quadros em que a interface desloca o gato; `olha_para: "direita"` (espelhar se pular para a esquerda) |
| `assets/stage/noite/taca.png` | 96x96, fundo transparente, parada |
| `assets/stage/noite/mao.png/json` | 80x80, `mao_solta`, `mao_aperta`, `mao_segura`; `ponta` = pixel que fica sobre o alvo; no arrasto, manter `mao_segura` e mover |

### Para a interface
- Os Pimenta ocupam a largura toda do busto. Em x = -22 (posição do Tonho) o da esquerda perde 22 px; recomendo x = -6, y = 122 (as duas posições estão na prévia). O primeiro slot cobre um pouco o irmão da direita.
- O pulo é no lugar: a trajetória até o lado do jogador é da interface.
- Taça e mão não têm coordenadas fixas.

### Gerações
98 gastas; saldo 1756 antes, 1658 depois (`get_balance`). Bustos 50 (2 candidatos e 3 expressões, 10 cada), telhado 25, taça 10, mão 11, pulo 2.

### Limitações
- O telhado é 480x272 ampliado 2x, como o beco; boa parte fica atrás das cartas.
- A lua foi reposicionada por script e ficou um disco quase liso.
- Entre uma expressão e outra, mãos e braços mudam; cabeças e troncos ficam praticamente no lugar.
- Não escolhidos, guardados como fonte: busto `cand_A.png` e `mao_fechada.png`.

## Para o orquestrador
- `data/stage.json` (agente de dados) já usa `rivals/irmaos-pimenta` e `telhado`. Os quatro áudios que ele e `data/audio.json` citam já existem.
- `pytest`: 4562 passaram, 2 pulados (com `py`; o `.venv` não tem pytest). Havia mudanças de outro agente em `core/` durante a execução.
- `assets/LICENSES.md` e `assets/audio/_candidatos/CREDITS.md` atualizados. Sem commit.

## Dúvida para o Renatho
A crescente da intro resolveu o começo?
Arte dos Pimenta, telhado e cena: aprova ou quer ajuste?

`pytest` depois da arte: 4561 passaram, 2 pulados, 1 falhou (`test_validador_de_dados_passa`, com `data/` em edição por outro agente); `tests/test_dados.py` repetido em seguida: 6 de 6.

## Vozes (ElevenLabs, plano gratuito, não comercial)
- 14 falas em `assets/audio/voz/irmaos-pimenta/` e 4 `noite_*` em `assets/audio/voz/tonho/`, -16 LUFS. As 14 antigas do Tonho não mudaram (conferido por SHA-256).
- `importar_voz.py` agora só grava o que falta; `--forcar <personagem>/<nome>` regrava.
- Mais longa: `lider_em_perigo_2`, 5,89 s (pausa interna de 1,6 s); as demais vão até 3,0 s.
- **Regravar:** `pimenta/lider_em_perigo_1_a` ("Plano B!" termina cortado; a transcrição não reconhece). Ouvir: `derrota_1_a` (final seco), `golpe_no_lider_1` ("culpa"), `carta_forte_1_a` ("Olha"), `noite_truque_1` ("Toma"). Depois de regravar, rodar o script com `--forcar`.

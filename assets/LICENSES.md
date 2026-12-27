# Licencas e origem dos assets

## Arte de gatos (`assets/cats/`)
- Gerada com **Pixellab** (IA generativa de pixel art, assinatura Tier 1) via MCP, em 2026-10-28 (racas Siames, Persa, Sphynx, Maine Coon, e Vira-lata em T7.0). Retoques locais por script (`assets/tools/`): reducao de cores, separacao em camadas e palette swap.
- Termos de uso do servico: https://pixellab.ai/termsofservice (consultar o texto vigente para uso comercial; nenhum termo e transcrito ou interpretado aqui).
- **Disclosure de IA na Steam:** o jogo contem arte gerada por IA em tempo de desenvolvimento (sprites dos gatos). Isso deve ser declarado no formulario de conteudo de IA da pagina da Steam, descrevendo a arte pre-gerada (nao ha geracao por IA durante o jogo). O Renatho aprovou o uso de arte por IA em T7.0.

## Scripts
- `assets/tools/*.py`: codigo proprio do projeto (Pillow).

## Espiritos, efeitos e tabuleiro (T7.5)
- `assets/specials/`, `assets/effects/` (48x48) e os fundos em `assets/board/_proposta/*_raw.png` (400x224): gerados com **Pixellab** (create_image_pixflux) em 2026-10-28; mesmos termos e mesmo aviso de disclosure de IA da secao de gatos. Os fundos sao apenas proposta (nao aprovados).
- `assets/icons/` (9x9 e 18x18): desenhados a mao por script (`assets/tools/build_t75.py`), sem IA e sem terceiros.
- Mockups `mock_*.png` e `*_480x270.png`: montagem por script (Pillow) sobre os fundos acima.

## T8.1 / T8.x: arte nativa 96x96 (2026-10-28)
- `assets/specials96/` (8 Espiritos) e `assets/effects96/` (8 efeitos): gerados com **Pixellab** (`create_image_pro_flash`, 96x96) em 2026-10-28; fontes originais em `_src/`. Binarizacao de alfa por script. Mesmos termos (https://pixellab.ai/termsofservice) e mesmo aviso de disclosure de IA da Steam das secoes anteriores.
- `assets/cats96/` e `assets/leaders/` (feitos por outro agente, tambem gerados com **Pixellab** em 2026-10-28): gatos 96x96 e retratos de Lideres. Mesmos termos; entram no disclosure de IA da Steam como arte pre-gerada em desenvolvimento (nao ha geracao durante o jogo). Detalhes de geracao no relatorio daquela tarefa.
- `assets/icons16/` (12 icones 16x16 + sheet x2): desenhados pixel a pixel por script (`assets/tools/build_t81_icons.py`), sem IA e sem terceiros.
- Scripts: `assets/tools/build_t81.py`, `assets/tools/build_t81_icons.py` (Pillow, codigo proprio).

## T8.4: tabuleiro final, pecas de UI e fonte (2026-10-28)
- `assets/board/final/board_taverna.png`, `board_noturno.png` e `assets/ui/*/*.png`: desenhados por script (Pillow, `assets/tools/build_t84_board.py`), sem IA e sem terceiros.
- Fonte `assets/fonts/chaoscats_16|32.png/json`: glifos base (A-Z, a-z, numeros, pontuacao) gerados com **Pixellab** `create_font` (Bold, 16 px) em 2026-10-28; mesmos termos (https://pixellab.ai/termsofservice) e mesmo aviso de disclosure de IA. Acentos pt-BR, cedilha, espaco e simbolos (`[ ] < > | x -> .`) desenhados por script (`assets/tools/build_t84_font.py`). Atlas original em `assets/fonts/_src/atlas.png`. Nenhuma fonte de terceiros.

## Cercado (Criatorio) — estado final (T9.0 a T9.11, 2026-10-29)

Consolida as antigas secoes T9.0, T9.2, T9.4, T9.6, T9.7, T9.8, T9.9 e T9.11. Os textos antigos que citavam `pen_bg.png` e "sem IA" estao superados: `pen_bg.png` nao existe mais e o fundo atual usa IA.

### Origem de cada arquivo em `assets/pen/`
| Arquivo | Origem |
| --- | --- |
| `pen_bg_dia.png`, `pen_bg_amanhecer.png`, `pen_bg_entardecer.png`, `pen_bg_noite.png` | **IA Pixellab (derivado)**: montagem por script a partir de tiles dos tilesets Wang (`create_topdown_tileset`: grama/terra, grama/caminho, grama/piso dos filhotes) e de sprites Pixellab (cerca, arvores, moitas). Postes/trilhos da cerca e postes de portao (T9.9) e sombras sao **por script**. Os 4 periodos saem por tabela de cores (script). |
| `objects.png/json` | **Misto**. Objetos Pixellab (`create_object_pro_flash`, T9.8): camas, casinhas, banco, arranhador, tunel, brinquedos, tigelas, arvores e moitas. Camas: versao Pixellab antiga **sem sombra de contato** (T9.11; sombra opcional por script via `T99_BED_SHADOW=1`). Animacoes, contorno forcado e pos-processo por script. |
| `cats_pen.png/json` | **IA Pixellab (T9.0)**: gatos pacato e filhotes 64x64; bases com `create_image_pro_flash`, animacoes com `animate_image`; frames brutos em `assets/pen/_src/`. Limpeza e montagem por script. |
| `fx.png/json` (coracao, z, nota, brilho, estrela 16x16) | **Script** (`build_t90_bg_fx.py`), sem IA. |
| `ambient.png/json`, `pen.json`, `palette_pen.json`, `PALETA_PEN.md/png` | **Script**, sem IA (paleta PEN de 48 cores). |
| Tapetes/almofadas T9.9 (`_src99/tapete_*.png`, `build_t99_beds.py`) | **Script**, sem IA; **nao usados em producao**. |

### Ids, prompts e logs
- T9.8: `assets/pen/_src98/LOG.md` (todos os ids e prompts Pixellab; originais crus; refs de estilo `ref_cat*.png` = recortes dos gatos de pen). `create_tiles_pro` foi testado para cerca e descartado.
- T9.9: `assets/pen/_src99/LOG.md` (0 geracoes Pixellab; so script).
- T9.6: blocos e objetos em `assets/pen/_src96/` (sem LOG.md proprio). T9.0: frames em `assets/pen/_src/`.
- Creditos Pixellab: T9.8 gastou ~213 geracoes (811.75 -> 598.75); T9.7 e T9.9 gastaram 0.

### Scripts
`assets/tools/build_t90*.py`, `build_t92_*.py`, `build_t94_*.py`, `build_t96_*.py`, `build_t97_*.py`, `build_t98_*.py`, `build_t99_*.py` (Pillow/numpy, codigo proprio). Pos-processo (T9.8): binarizacao de alpha, quantizacao na paleta PEN, contorno #3b2a38, corte ao bbox, montagem por tiles, sem resize.

### Historico resumido (versoes superadas, guardadas em `_v3`..`_v7`)
- T9.2 e T9.4: fundo e objetos 100% por script (sem IA). A imagem `_referencia_renatho.webp` foi so referencia de disposicao (nenhum pixel copiado).
- T9.6: quintal gerado com Pixellab (`create_image_pro`, `create_object_pro_flash`) a partir da referencia do Renatho; guardado em `_v4/`.
- T9.7: refeito 100% por script na paleta PEN (0 creditos); guardado em `_v5/`.
- T9.8: substituiu por sprites e tilesets Pixellab (estado atual); T9.9 trocou postes/cerca por script (backup T9.8 em `_v6/`); T9.11 removeu a sombra das camas.

### Termos e disclosure (PENDENTE para o Renatho)
- Termos: https://pixellab.ai/termsofservice (nenhum termo e transcrito ou interpretado aqui). Creditos: Pixellab, plano Tier 1.
- **PENDENTE:** o Renatho deve confirmar que o plano permite **uso comercial** da arte gerada (revisao da fase 7, item 12) e registrar o resultado aqui.
- **PENDENTE:** declarar no formulario de **disclosure de IA da Steam** que o cercado (fundos, objetos e gatos de pen) contem arte pre-gerada por IA em desenvolvimento (sem geracao durante o jogo).

## Audio (T10.2, 2026-10-29)
- `assets/audio/sfx/*.ogg` e `assets/audio/music/*.ogg`: derivados de arquivos **CC0 1.0 (dominio publico)** baixados do OpenGameArt (Kenney Interface Sounds, UI Audio e RPG Audio; rubberduck "100 CC0 SFX"; Someoneman "Cure Magic"; JaggedStone "Magic Spell SFX"; Kerzoven "Cat Purr & Meow"; IgnasD "Meow"; AntumDeluge "Kitten Mew"; Joth, isaiah658, LordZintick, iamoneabe, Pro Sensory, cynicmusic, Kosmo The Cat e Fupi para musica/jingles). Nenhuma atribuicao e obrigatoria; a tabela completa (arquivo final, fonte/URL, autor, licenca, alteracoes) esta em `assets/audio/CREDITS.md`.
- Brutos em `assets/audio/_src/` (nao sao distribuidos no build). Conversao por `assets/tools/build_audio.py` (dev: numpy, scipy, soundfile, pyloudnorm; nao entram no requirements.txt). Sem IA generativa neste audio.
- **PENDENTE (Renatho):** conferir a licenca na pagina de cada item antes do lancamento; as licencas foram lidas nas paginas do OpenGameArt em 2026-10-29, e o OpenGameArt nao verifica a autoria dos uploads.

## Audio - candidatos (T10.6, ainda nao em producao)
- `assets/audio/_candidatos/` guarda candidatos de substituicao (mapa_run, miados, ronronar, pet, cat_death), todos de fontes CC0 / dominio publico (BigSoundBank/Joseph Sardin, OpenGameArt: Traceletz, Technopeasant, EZduzziteh, MintoDog, johnclark, Holizna) ou sintetizados por script. Tabela em `assets/audio/_candidatos/CREDITS.md`; so entram em `CREDITS.md`/aqui quando aplicados por `assets/tools/apply_audio_candidates.py`.
- BigSoundBank declara "CC0 (public domain)" em cada pagina; o pack "Baby Animals" do OpenGameArt e uma compilacao cujos sons individuais (freesound CC0) nao foram verificados um a um. Conferir antes do lancamento.

## Audio (T10.6, substituicoes)
- Substituidos por candidatos (adopt, cat_death, cat_death_2, kitten_born, kitten_mew, mapa_run, meow_1, meow_2, meow_3, meow_4, pet, pet_2, purr); todos CC0 / dominio publico ou sintetizados por script (sem amostras externas). Nenhuma atribuicao obrigatoria.
- Fontes: BigSoundBank - Cat Purr (s0436); BigSoundBank - Little Meow of a Cat #1 (s0494); BigSoundBank - Little meow of a cat #3 (s1473); BigSoundBank - Meow cat #1 (s1889); BigSoundBank - Small mewing of a cat (s0098); Cozy Puzzle In-Game 3 (OpenGameArt); Kenney - Interface Sounds (glass_003); Sintetizado por script (assets/tools/build_audio_candidates.py), sem amostras externas. Autores: Joseph Sardin; Kenney; MintoDog; projeto Chaoscats.
- Detalhe por arquivo em `assets/audio/CREDITS.md`; licencas lidas nas paginas das fontes em 2026-10-29. Candidatos nao usados continuam em `assets/audio/_candidatos/` (nao entram no build).

## Quintal: bloqueio e desbloqueio de areas (T13.3, 2026-11-03)
- `assets/pen/lock/` (camadas `bloqueio_*.png`, `placa_livre.png`, `placa_bloqueada.png`, `unlock_anim.png`, `icons/*.png`, `icons.png`): arte **100% por script proprio** (Pillow, `assets/tools/build_t13_lock.py`), paleta PEN de 48 cores, sem IA generativa, sem material de terceiros. Previa e checagem de paleta/grade: `assets/tools/build_t13_preview.py`.

## Quintal: conteudo das areas 4 a 6 e animacao de desbloqueio v2 (T13.3b, 2026-11-04)
- `assets/pen/lock/conteudo/*.png`, `assets/pen/lock/conteudo.json` e `assets/pen/lock/unlock_anim.png` (v2): arte **100% por script proprio** (Pillow; `assets/tools/build_t13b_content.py`, `build_t13b_anim.py`; checagem e previa em `build_t13b_preview.py`), paleta PEN, sem IA generativa e sem material de terceiros.

## Voz dos rivais no jogo: ElevenLabs (desde 2026-12-27)
- `assets/audio/voz/tonho/*.ogg` (14 falas; mais 4 `noite_*` e as 14 dos Irmaos Pimenta em `voz/irmaos-pimenta/`, etapa B, 2026-12-27, roteiro `docs/propostas/2026-12-27-roteiro-voz-etapa-b.md`, mesmas condicoes abaixo): **geradas por IA no ElevenLabs** (https://elevenlabs.io) pelo Renatho, no **plano GRATUITO**, a partir de `docs/propostas/2026-12-26-roteiro-voz-tonho.md`. MP3 originais em `assets/audio/_candidatos/voz-eleven/` (fora do git). Convertidas (OGG mono, pontas aparadas, -16 LUFS) por `assets/tools/importar_voz.py`.
- **Licenca: somente uso NAO COMERCIAL e com credito ao ElevenLabs** ("elevenlabs.io" ou "11.ai" no titulo ao publicar). Fonte: https://elevenlabs.io/docs/help-center/legal/can-i-publish-the-content-i-generate-on-the-platform
- **Decisao do dono (2026-12-27):** o jogo fica **gratuito e nao comercial enquanto estas falas estiverem nele**. Antes de qualquer versao paga (ex.: Steam), substituir todas as falas do ElevenLabs.
- **Pendente:** credito no titulo da publicacao; declarar a voz por IA no disclosure.

## Voz do Piper (A8, 2026-12-26; **nao usada no jogo** desde 2026-12-27, so historico)
- Amostras em `assets/audio/_candidatos/voz-tonho/` (fora do jogo). Nenhum audio do Piper vai no build.
- Fala gerada por IA (TTS local, em tempo de desenvolvimento; nada e gerado durante o jogo). Texto proprio do projeto.
- Motor: **Piper** (`piper-tts` 1.9.2, https://github.com/OHF-Voice/piper1-gpl, https://pypi.org/project/piper-tts/), licenca **GPL-3.0-or-later**. E ferramenta de desenvolvimento instalada fora do repositorio; **nao e distribuida com o jogo** (nem ele, nem o espeak-ng que vem junto).
- Vozes, de https://huggingface.co/rhasspy/piper-voices (repositorio marcado como MIT):
  - `pt_BR-cadu-medium` (variacao A): https://huggingface.co/rhasspy/piper-voices/tree/main/pt/pt_BR/cadu/medium
  - `pt_BR-jeff-medium` (variacoes B e C): https://huggingface.co/rhasspy/piper-voices/tree/main/pt/pt_BR/jeff/medium
- Licenca do dataset das duas (MODEL_CARD): **CC0 1.0**, confirmada em https://github.com/OHF-Voice/voice-datasets (pede citacao do repositorio, sem obrigar). Modelo base do ajuste fino: `rdh` (nl_BE), tambem CC0. Uso comercial permitido; atribuicao nao obrigatoria.
- Script: `assets/tools/gerar_voz.py` (falas e variacoes em `assets/tools/voz_tonho.json`).

## Musica do duelo, etapa A (2026-12-26)
- `assets/audio/music/duelo_camada_{base,percussao,tensao}.ogg`: **musica propria**, composicao e sintese por script (`assets/tools/gerar_musica.py`), sem amostras, sem IA generativa e sem material de terceiros (versao atual: 135 BPM, proposta v2 A, desde 2026-12-27); liberada como CC0 (detalhe em `assets/audio/CREDITS.md`).

## Musica dos Irmaos Pimenta, etapa B (2026-12-27; B escolhida pelo Renatho)
- `assets/audio/music/pimenta_camada_{base,percussao,tensao}.ogg` e `pimenta_intro.ogg`: no jogo; mesma origem e liberacao descritas abaixo.
- `assets/audio/_candidatos/musica-pimenta/` (fora do git): **musica propria**, composicao e sintese por script (`assets/tools/gerar_musica_pimenta.py`, que usa primitivas de `gerar_musica.py`), sem amostras, sem IA generativa de audio e sem material de terceiros; mesma liberacao CC0 da musica do duelo.

## Busto do Tonho (etapa A2, 2026-12-26; 4 expressoes aprovadas pelo Renatho)
- `assets/_proposta/tonho/` (`busto_*.png`, fontes em `_raw/`): gerados com **Pixellab** (`create_image_pro`, `create_image_pro_flash`, `edit_image`), plano Tier 1, em 2026-12-26, a partir do retrato `assets/leaders/_src/tonho-sem-sorte_128.png` (tambem Pixellab). Montagem local por script (`build_busto.py`); a nuvem e desenhada por codigo, sem IA. Mesmos termos (https://pixellab.ai/termsofservice) e mesmo aviso de disclosure de IA da Steam. Versoes em uso em `assets/rivals/tonho-sem-sorte/`.

## Palco do duelo, etapa A (2026-12-26)
- `assets/stage/`: gerado com **Pixellab** (plano Tier 1) em 2026-12-26: fundo do beco (`create_image_pro`), plateia (`create_image_pro` e `edit_image`), caixa (`create_image_pro`) e golpes (`create_image_pro` e `animate_image`). Fontes em `assets/stage/_src/`. Mesmos termos e mesmo aviso de disclosure de IA da Steam.
- Por script proprio, sem IA (`assets/tools/build_stage.py`): montagem, veu escuro atras dos slots, passarela da plateia, tinta noturna, `zzz` e poeira (quadros derivados das imagens Pixellab). As placas dos Lideres e a faixa da mao vem de `assets/board/final/board_noturno.png` (arte propria por script).

## Arte da Primeira Noite, etapa B (2026-12-27; aguarda OK do Renatho)
- `assets/rivals/irmaos-pimenta/`, `assets/stage/telhado/fundo.png` e `assets/stage/noite/` (pulo do vira-lata, taca, mao): gerados com **Pixellab** (plano Tier 1) em 2026-12-27: `create_image_pro` (bustos, telhado, taca, mao), `edit_image` (expressoes) e `animate_image` (pulo, a partir de `assets/cats96/vira-lata.png`). Referencias: retrato `assets/leaders/_src/irmaos-pimenta_128.png`, busto do Tonho e fundo do beco (tambem Pixellab). Fontes em `assets/_proposta/pimenta/_raw/`, `assets/stage/_src/bg_telhado.png` e `assets/stage/_src/noite/`. Mesmos termos (https://pixellab.ai/termsofservice) e mesmo aviso de disclosure de IA da Steam.
- Por script proprio, sem IA (`assets/tools/build_noite.py`): montagem do telhado (veu, viga, lua reposicionada), anel de clique da mao; a plateia do telhado reusa os gatos do beco.

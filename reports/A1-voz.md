# A1 (parte de voz): amostra do Tonho com Piper

## O que mudou
- `assets/tools/gerar_voz.py` + `assets/tools/voz_tonho.json` (as 14 falas e 3 variações).
- 12 amostras e `LEIA.md` em `assets/audio/_candidatos/voz-tonho/` (fora do git).
- `assets/LICENSES.md`: voz, licenças e links.

## Como rodar
    G:\Gamedev\_ferramentas\piper-venv\Scripts\python.exe assets\tools\gerar_voz.py
Só a amostra por padrão; `--todas --variacoes X` gera as 14 falas da variação escolhida. Duas rodadas deram áudio idêntico.
Para recriar o ambiente: `py -3.12 -m venv`, `pip install piper-tts==1.9.2 soundfile pyloudnorm scipy` e as vozes em `G:\Gamedev\_ferramentas\piper-voices\<voz>\`.
Nada entrou no `requirements.txt` do jogo.

## Downloads (tudo fora do repositório)
| Arquivo | Tamanho |
| --- | --- |
| piper_tts-1.9.2 (wheel) | 34,80 MB |
| scipy 1.18.1 | 36,66 MB |
| onnxruntime 1.32.0 | 16,70 MB |
| numpy 2.5.5 | 12,58 MB |
| soundfile 0.14.0 | 1,02 MB |
| protobuf 7.37.1 | 0,47 MB |
| cffi, packaging, pycparser, typing_extensions, flatbuffers, pathvalidate, pyloudnorm | menos de 0,6 MB somados |
| pt_BR-cadu-medium.onnx (+ .json, MODEL_CARD) | 63,22 MB (+ 6,7 kB) |
| pt_BR-jeff-medium.onnx (+ .json, MODEL_CARD) | 63,22 MB (+ 6,7 kB) |

Tamanhos dos pacotes são os do PyPI (parte veio do cache do pip). SHA-256 dos .onnx: cadu `d5a662e3…99de`, jeff `82ddcdb0…94e1`, iguais aos do repositório.

## Pendente
- Renatho ouvir e escolher a variação; depois gerar as 14 falas e levar para `assets/audio/voz/`.
- Disclosure de IA da voz (Steam e itch.io).
- Ninguém ouviu as amostras ainda (só conferi duração, volume, canais e tom): pronúncia e atuação precisam do ouvido do Renatho.
- O Piper não tem controle de emoção; a interpretação vem de voz, tom e velocidade.

# A8/A9: falas finais (voz A) e música em 3 camadas

## O que mudou
- 14 falas em `assets/audio/voz/tonho/<momento>_<n>.ogg` (nomes do contrato). As 4 da amostra aprovada são idênticas; `entrada_2` ficou 0,6 dB mais baixa para não passar do pico.
- `assets/tools/gerar_musica.py`: camadas `assets/audio/music/duelo_camada_{base,percussao,tensao}.ogg`. Ré menor, 105 BPM com swing, 32 compassos AABA, 73,1 s, 3225600 amostras cada, laço cíclico. Soma das três: -19,3 LUFS, pico 0,88 (música atual do duelo: -20,1).
- Prévia: `assets/audio/_candidatos/musica/previa_camadas.ogg` (0:00 base, 0:18 +percussão, 0:37 +tensão, 1:13 volta do laço; termina em 1:22).
- `assets/audio/CREDITS.md` atualizado. Nenhum download novo.

## Como rodar
    G:\Gamedev\_ferramentas\piper-venv\Scripts\python.exe assets\tools\gerar_voz.py --jogo
    G:\Gamedev\_ferramentas\piper-venv\Scripts\python.exe assets\tools\gerar_musica.py

## Pendente
- `tests/test_audio_assets.py::test_arquivos_em_sfx_e_music_estao_todos_no_manifesto` falha: as 3 camadas não estão em `data/audio.json` (o contrato as lista em `data/stage.json`). Dono de `data/` registra em `audio.json` ou dono de `tests/` passa a aceitar as de `stage.json`.
- `assets/LICENSES.md`, seção de voz: ainda diz "só amostra"; atualizar quando o arquivo estiver livre, e citar a música própria.
- Ninguém ouviu a música nem as 10 falas novas.

# Música v2: propostas enérgicas (a atual "calma demais")
Em `assets/audio/_candidatos/musica-v2/` (fora do git); as camadas atuais não mudaram.

| Proposta | Clima | BPM | Duração | Prévia |
| --- | --- | --- | --- | --- |
| A | ré menor com swing, baixo andando, melodia de metais, perseguição no beco | 135 | 71,1 s | `previa_A.ogg` |
| B | mi menor reto, ska de beco, baixo em oitavas, riff de onda quadrada | 140 | 68,6 s | `previa_B.ogg` |

As duas: 40 compassos (A A B A B), bateria já na base, camadas em `A/` e `B/` com o mesmo número de amostras. Base -20,5 LUFS, +percussão -18,5, +tensão -17 (a atual soma -19,3; pode baixar pelo volume no jogo se ficar alta).
Na prévia: base, +percussão no compasso 8, +tensão no 16, volta do laço no 40 (A: 0:14, 0:28, 1:11; B: 0:14, 0:27, 1:09).

Recriar: `gerar_musica.py --versao v2`. Sem argumento recria a versão atual (conferido: áudio idêntico).
Para adotar uma: copiar as 3 camadas da pasta escolhida para `assets/audio/music/`, trocar o padrão do script e atualizar os créditos (LUFS e compassos). Ninguém ouviu ainda.

# Música: v2 A adotada (2026-12-27)
As camadas em `assets/audio/music/` agora são a proposta A (135 BPM, 40 compassos, 71,1 s, 3136000 amostras), 1,5 dB abaixo do candidato: base -22, +percussão -20, tudo -18,5 LUFS (no jogo, x0,7: cerca de -21,6).
`gerar_musica.py` sem argumento recria a do jogo; `--versao v1` recria a calma anterior em `_candidatos/musica-v1/`; `--versao v2` as propostas. As linhas acima sobre as camadas de 105 BPM ficam como histórico.

# Falas do ElevenLabs no jogo (2026-12-27)
- 14 OGG em `assets/audio/voz/tonho/` substituídos pelos do ElevenLabs (`assets/tools/importar_voz.py`); textos novos em `data/stage.json`.
- Licença: plano gratuito, **não comercial**, crédito "elevenlabs.io" ou "11.ai" no título. Jogo gratuito enquanto as falas estiverem nele.
- `gerar_voz.py --jogo` agora grava em `_candidatos/voz-piper-tonho/`, para não sobrescrever as falas do jogo.
- Pendente (interface): balão e música abaixada duram 2,2 s fixos; 4 falas são mais longas.

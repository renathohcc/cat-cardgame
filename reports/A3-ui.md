# A3: interface da etapa A

Suíte completa: 4553 passaram, 2 pulados, nenhuma falha.

## Como ver
- `py -m ui --inimigo tonho-sem-sorte` (duelo do Tonho, com som). `L` abre o registro; `ESC` abre a pausa, com VOZ e REDUZIR EFEITOS em Opções.
- `py -m ui --jogo` para a run inteira.
- Capturas: `reports/ui/a_normal.png`, `a_golpe_forte.png`, `a_balao_fala.png`, `a_desesperado.png`, `a_registro.png`.

## O que mudou (só `ui/`)
- Novos: `ui/stage.py` (stage.json, níveis, falas, camadas; puro), `ui/assets.py` (arte do palco, com fallback), `ui/render_stage.py` (rival, plateia, balão, registro, DUPLO/TRIPLO).
- Palco em todos os duelos; Registro virou botão; estados sem rótulo; 4 níveis de golpe; efeito por raça (escudo e mergulho espelhados conforme o lado); um número por vez, mania 0,2 s depois e fora do gato; turno do rival acelera para caber em 3 s (até 2,5x); voz; música em 3 camadas; miado do seu gato por raça.
- Prefs novas: `volume_voz` e `reduzir_efeitos` (sem tremor, clarão, câmera lenta nem explosão).
- A caixa do tutorial no duelo foi para a coluna direita.

## Decisões minhas, para conferir
- As camadas valem para o duelo comum; o chefe mantém a faixa própria.
- Pelo contrato, `golpe_final` conta no limite de 1 voz por turno: se o Tonho já falou "carta forte" no mesmo turno, o golpe final sai calado.
- Ajustes pós-captura: a dica ganhou faixa própria abaixo do Tonho (energia do rival e REGISTRO ficaram compactos e o busto subiu); golpe leve não treme mais (nem quando mata um gato), e a tremida cresce por nível: 0, 2, 5, 6 (`shake.leader_hit` agora é 2).
- O intervalo entre dois números (0,35 s) está no código.

## Pendente
- **Sentado:** não há arte sentada. "Já atacou" é o gato apagado e afundado 10 px.
- **Dormindo:** usa o frame do quintal (olhos fechados, 64x64, estilo um pouco diferente). Espíritos só escurecem, com Zzz.
- Irmãos Pimenta (retrato 2x) ficam cortados nas laterais.
- A caixa do tutorial cobriria as coleiras se o jogador tivesse alguma nos duelos 1 e 2 (hoje não deve acontecer).
- Testes novos para o agente de testes: `VoiceDirector`, camadas e volume de voz, "reduzir efeitos".

## Não verificado
- Nada foi **ouvido**. O mixer foi exercitado com driver mudo (camadas nos 3 canais, voz, tom mais agudo, corte).
- Janela real, mouse, ritmo das animações e a duração do turno do rival: só capturas sem janela.
- **Build web (A10): não foi gerado nem testado.** Só conferi que o staging leva a arte e as vozes (13 MB). No navegador, atenção para a sincronia das camadas e a memória (os 3 OGG decodificados somam cerca de 40 MB; 0,3 s para carregar no PC).

A4-1 (ritmo): no turno do rival, golpe leve e médio não param o jogo e encadeiam (espera entre jogadas de 0,2 s, beats menores); só forte, final e derrota pausam. Em 100 duelos: média 2,33 s, mediana 2,65 s, 90% até 3,52 s, máximo 4,58 s (antes 3,26 / 3,75 / 4,17 / 5,18). Turnos com muitas ações ainda passam de 3 s. O xfail saiu. Não visto em janela real.

Última passada antes do teste do dono: (1) as 3 camadas de música carregam fora do duelo, uma por quadro (`preload_step`); (2) número de dano novo encerra o anterior no mesmo alvo (acabam os "-3" sobrepostos); (3) o painel final mostra a mesma frase que o Tonho fala (`final_text`); (4) "HÁ JOGADAS" ganhou placa escura. Capturas `reports/ui/a_derrota.png` e `a_ha_jogadas.png`. O travamento no navegador não foi medido (sem build web nesta passada); o `python -m ui.app` (duelo direto, sem tela anterior) ainda carrega as camadas na entrada.

Falas do ElevenLabs: o balão (e com ele o duck e a espera de vitória/derrota) dura o som inteiro, com `balao.duracao` como mínimo (sem mixer, vale o mínimo); nenhuma fala nova corta a de vitória/derrota. Testes de UI e da etapa A: 2224 passaram. Não ouvido em janela real.

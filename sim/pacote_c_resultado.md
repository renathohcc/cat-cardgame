# E1.7a: o jogo com o pacote C (seed 1, 2000 runs)

Gerado por `py -m sim.dificuldade pacote-c`. So medicao.

## Pacotes

- **Jogo real (C sem manias)** = `base`: dados atuais (pacote C)
- **C com chefe -0** = `chefe_iv0`: IVs originais do chefe (-0)
- **C medido antes (com manias)** = `pre_c+manias3+hp40+bat_hp12+chefe_iv2+descanso16+elite_hp18`: dados de antes do pacote C; os tres ajustes de manias juntos; Lider do jogador 40; Lider das batalhas comuns 12; IVs originais do chefe -2; descanso cura 16; Lider da elite 18

### Vitoria da run (2000 runs, seed 1; confirmacao com seed 2)

| Pacote | Planejador | Planejador, seed 2 | IA simples |
|---|---|---|---|
| Jogo real (C sem manias) | 37.4% (35.3 a 39.5) | 38.2% | 17.4% |
| C com chefe -0 | 12.2% (10.8 a 13.7) | 13.1% | 4.0% |
| C medido antes (com manias) | 31.6% (29.6 a 33.7) | 33.4% | 16.3% |

### Onde a run morre (% de todas as runs, por camada; planejador)

| Pacote | c1 | c2 | c3 | c4 | c5 | c6 | c7 | c8 | venceu |
|---|---|---|---|---|---|---|---|---|---|
| Jogo real (C sem manias) | 2.1 | 5.4 | 11.1 | 9.2 | 8.9 | 7.3 | 0.0 | 18.7 | 37.4 |
| C com chefe -0 | 2.1 | 5.4 | 11.1 | 9.2 | 8.9 | 7.3 | 0.0 | 43.9 | 12.2 |
| C medido antes (com manias) | 2.7 | 6.5 | 11.4 | 9.8 | 9.8 | 7.5 | 0.0 | 20.8 | 31.6 |

### Onde a run morre (por inimigo): % das runs que morrem nele / vitoria no duelo quando chega / HP medio ao chegar

| Pacote | Tonho Sem-Sorte | Irmãos Pimenta | Berenice da Matilha | Madame Fifi Pelúcia |
|---|---|---|---|---|
| Jogo real (C sem manias) | 11.4% / 94% / 31.1 | 23.4% / 87% / 32.1 | 9.2% / 70% / 28.2 | 18.7% / 67% / 36.4 |
| C com chefe -0 | 11.4% / 94% / 31.1 | 23.4% / 87% / 32.1 | 9.2% / 70% / 28.2 | 43.9% / 22% / 36.4 |
| C medido antes (com manias) | 12.7% / 93% / 30.8 | 25.4% / 86% / 31.9 | 9.6% / 68% / 27.5 | 20.8% / 60% / 36.1 |

### Dificuldade intrinseca: duelo isolado, HP cheio, sem draft (1000 duelos, planejador). Menor = mais dificil

| Pacote | Tonho Sem-Sorte | Irmãos Pimenta | Berenice da Matilha | Madame Fifi Pelúcia |
|---|---|---|---|---|
| Jogo real (C sem manias) | 98% | 97% | 80% | 53% |
| C com chefe -0 | 98% | 97% | 80% | 15% |
| C medido antes (com manias) | 98% | 96% | 76% | 48% |

### Vantagem do time 5/5 (meta 15 a 20 pontos; 2000 runs, HP persistente)

| Pacote | Jogador | Sorteado | 5/5 | Vantagem |
|---|---|---|---|---|
| Jogo real (C sem manias) | planejador | 37.4% | 76.2% | +38.9 |
| Jogo real (C sem manias) | simples | 17.4% | 61.0% | +43.5 |
| C com chefe -0 | planejador | 12.2% | 55.8% | +43.5 |
| C com chefe -0 | simples | 4.0% | 40.5% | +36.5 |
| C medido antes (com manias) | planejador | 31.6% | 74.2% | +42.6 |
| C medido antes (com manias) | simples | 16.3% | 60.0% | +43.7 |

### Bom draft menos draft ao acaso (meta >= 15; notas com 1000 duelos por inimigo)

| Pacote | Jogador | bom | acaso | pular | ruim | bom - acaso |
|---|---|---|---|---|---|---|
| Jogo real (C sem manias) | planejador | 60.6% | 37.4% | 30.7% | 16.6% | +23.3 |
| Jogo real (C sem manias) | simples | 37.1% | 17.4% | 12.6% | 6.0% | +19.8 |
| C com chefe -0 | planejador | 31.9% | 12.2% | 8.8% | 3.5% | +19.8 |
| C com chefe -0 | simples | 15.0% | 4.0% | 1.8% | 0.5% | +11.0 |
| C medido antes (com manias) | planejador | 56.0% | 31.6% | 24.8% | 11.7% | +24.4 |
| C medido antes (com manias) | simples | 35.8% | 16.3% | 11.4% | 4.9% | +19.5 |

Notas das cartas em Jogo real (C sem manias) (pontos): pelo-de-aco +10.6, mestre-das-garras +9.9, gata-das-brasas +8.5, guardiao-bigodudo +5.3, velha-dos-novelos +2.9, trovao-amarelo +2.8, sombra-miuda +0.1, arranhao-certeiro +0.0, farejar-a-despensa -1.0, soneca-ancestral -1.3, petisco-surpresa -1.4, rugido-de-guerra -2.0, bote-no-lider -3.6, cochilo-revigorante -3.8, lambida-curativa -3.9, soneca-no-sol -4.9.

### Quem comeca (alvo 48 a 55%; 10000 duelos espelhados, IA simples)

O espelho nao usa inimigos, descanso nem HP extra do jogador: so os ajustes de manias e o tamanho do deck mudam o numero, entao vale para todos os pacotes.

| Manias | Deck | seed 1 | seed 2 |
|---|---|---|---|
| antes | 8+4 | 47.2% (46.2 a 48.2) | 47.0% (46.0 a 47.9) |
| antes | 12+0 | 49.9% (49.0 a 50.9) | 48.5% (47.6 a 49.5) |
| tres ajustes | 8+4 | 47.2% (46.2 a 48.2) | 47.1% (46.1 a 48.0) |
| tres ajustes | 12+0 | 50.4% (49.5 a 51.4) | 48.6% (47.6 a 49.6) |

# E1.5b: dificuldade e manias (seed 1)

Gerado por `py -m sim.dificuldade completo`. So medicao: data/, core/ e ui/ nao mudam. Erro de uma vitoria de run perto de 30%: ~+-2.8 pontos com 1000 runs, ~+-2.0 com 2000.

Referencia sem nenhum ajuste (`base`, 1000 runs, planejador): 2.1% (1.4 a 3.2).

## Alavancas isoladas (1000 runs por linha, planejador, com os tres ajustes de manias)

| Variante | Vitoria da run (IC 95%) | Ganho sobre manias3 (pontos) | Chegou ao chefe | Venceu o chefe quando chegou |
|---|---|---|---|---|
| `manias3`: os tres ajustes de manias juntos | 1.2% (0.7 a 2.1) | +0.0 | 11.4% | 10.5% |
| `manias3+chefe_hp20`: Lider do chefe 25 -> 20 | 1.2% (0.7 a 2.1) | +0.0 | 11.4% | 10.5% |
| `manias3+chefe_hp15`: Lider do chefe 25 -> 15 | 1.6% (1.0 a 2.6) | +0.4 | 11.4% | 14.0% |
| `manias3+chefe_iv1`: IVs do chefe -1 | 3.6% (2.6 a 4.9) | +2.4 | 11.4% | 31.6% |
| `manias3+chefe_iv2`: IVs do chefe -2 | 4.6% (3.5 a 6.1) | +3.4 | 11.4% | 40.4% |
| `manias3+chefe_mania2`: chefe com mania so no Siames e no Sphynx | 1.7% (1.1 a 2.7) | +0.5 | 11.4% | 14.9% |
| `manias3+chefe_mania0`: chefe sem manias | 1.9% (1.2 a 2.9) | +0.7 | 11.4% | 16.7% |
| `manias3+chefe_sem_banho`: chefe sem a regra Banho de Espuma | 1.2% (0.7 a 2.1) | +0.0 | 11.4% | 10.5% |
| `manias3+chefe_deck10`: chefe com 10 cartas (-1 Persa, -1 Maine Coon) | 3.3% (2.4 a 4.6) | +2.1 | 11.4% | 28.9% |
| `manias3+chefe_deck8`: chefe sem as 4 cartas de efeito (8 cartas) | 1.0% (0.5 a 1.8) | -0.2 | 11.4% | 8.8% |
| `manias3+elite_hp18`: Lider da elite 22 -> 18 | 1.3% (0.8 a 2.2) | +0.1 | 12.5% | 10.4% |
| `manias3+elite_iv1`: IVs da elite -1 | 1.2% (0.7 a 2.1) | +0.0 | 12.0% | 10.0% |
| `manias3+elite_mania0`: elite sem manias | 1.1% (0.6 a 2.0) | -0.1 | 12.0% | 9.2% |
| `manias3+elite_deck10`: elite com 10 cartas (-1 Vira-lata, -1 Maine Coon) | 1.1% (0.6 a 2.0) | -0.1 | 11.5% | 9.6% |
| `manias3+descanso12`: descanso cura 12 (era 8) | 1.8% (1.1 a 2.8) | +0.6 | 12.6% | 14.3% |
| `manias3+descanso16`: descanso cura 16 (era 8) | 1.9% (1.2 a 2.9) | +0.7 | 12.9% | 14.7% |
| `manias3+hp25`: Lider do jogador 25 (era 20) | 1.7% (1.1 a 2.7) | +0.5 | 15.9% | 10.7% |
| `manias3+hp30`: Lider do jogador 30 (era 20) | 2.6% (1.8 a 3.8) | +1.4 | 21.2% | 12.3% |
| `manias3+deck12`: deck do jogador 12 gatos + 0 truques | 5.4% (4.2 a 7.0) | +4.2 | 16.3% | 33.1% |
| `manias3+bat_iv1`: IVs das duas batalhas comuns -1 | 1.2% (0.7 a 2.1) | +0.0 | 13.0% | 9.2% |
| `manias3+bat_hp16`: Lider das batalhas comuns 20 -> 16 | 1.5% (0.9 a 2.5) | +0.3 | 14.7% | 10.2% |
| `manias3+bat_hp12`: Lider das batalhas comuns 20 -> 12 | 2.3% (1.5 a 3.4) | +1.1 | 18.4% | 12.5% |
| `manias3+irmaos_hp14`: Lider dos Irmaos Pimenta 20 -> 14 | 1.7% (1.1 a 2.7) | +0.5 | 14.8% | 11.5% |
| `manias3+irmaos_deck10`: Irmaos Pimenta com 10 cartas (-1 Siames, -1 Vira-lata) | 1.1% (0.6 a 2.0) | -0.1 | 11.2% | 9.8% |
| `manias3+irmaos_sem_magia`: Irmaos Pimenta sem as 3 cartas de efeito | 1.3% (0.8 a 2.2) | +0.1 | 12.8% | 10.2% |
| `manias3+mapa6`: mapa com 6 camadas (era 8) | 2.2% (1.5 a 3.3) | +1.0 | 20.4% | 10.8% |
| `manias3+cura_vitoria4`: REGRA NOVA: o Lider cura 4 depois de cada vitoria | 1.7% (1.1 a 2.7) | +0.5 | 18.4% | 9.2% |
| `manias3+cura_vitoria8`: REGRA NOVA: o Lider cura 8 depois de cada vitoria | 3.2% (2.3 a 4.5) | +2.0 | 25.7% | 12.5% |
| `manias3+hp35`: Lider do jogador 35 (era 20) | 3.2% (2.3 a 4.5) | +2.0 | 26.9% | 11.9% |
| `manias3+hp40`: Lider do jogador 40 (era 20) | 3.8% (2.8 a 5.2) | +2.6 | 32.2% | 11.8% |

## Combinacoes (1000 runs por linha, planejador, com os tres ajustes de manias)

| Variante | Vitoria da run (IC 95%) | Ganho sobre manias3 (pontos) | Chegou ao chefe | Venceu o chefe quando chegou |
|---|---|---|---|---|
| `manias3+deck12+hp30+descanso16+chefe_iv2+elite_hp18`: deck do jogador 12 gatos + 0 truques / Lider do jogador 30 (era 20) / descanso cura 16 (era 8) / IVs do chefe -2 / Lider da elite 22 -> 18 | 33.5% (30.6 a 36.5) | +32.3 | 40.5% | 82.7% |
| `manias3+hp30+descanso16+chefe_iv2+chefe_deck10+chefe_hp15+elite_hp18+elite_iv1+elite_mania0+elite_deck10`: Lider do jogador 30 (era 20) / descanso cura 16 (era 8) / IVs do chefe -2 / chefe com 10 cartas (-1 Persa, -1 Maine Coon) / Lider do chefe 25 -> 15 / Lider da elite 22 -> 18 / IVs da elite -1 / elite sem manias / elite com 10 cartas (-1 Vira-lata, -1 Maine Coon) | 24.4% (21.8 a 27.2) | +23.2 | 28.5% | 85.6% |
| `manias3+deck12+hp30+chefe_iv2`: deck do jogador 12 gatos + 0 truques / Lider do jogador 30 (era 20) / IVs do chefe -2 | 27.1% (24.4 a 29.9) | +25.9 | 34.5% | 78.6% |
| `manias3+deck12+hp35+chefe_iv1`: deck do jogador 12 gatos + 0 truques / Lider do jogador 35 (era 20) / IVs do chefe -1 | 29.3% (26.6 a 32.2) | +28.1 | 42.1% | 69.6% |
| `manias3+deck12+hp35+chefe_iv2`: deck do jogador 12 gatos + 0 truques / Lider do jogador 35 (era 20) / IVs do chefe -2 | 33.5% (30.6 a 36.5) | +32.3 | 42.1% | 79.6% |
| `manias3+deck12+hp35+chefe_deck10`: deck do jogador 12 gatos + 0 truques / Lider do jogador 35 (era 20) / chefe com 10 cartas (-1 Persa, -1 Maine Coon) | 28.4% (25.7 a 31.3) | +27.2 | 42.1% | 67.5% |
| `manias3+deck12+hp40+chefe_iv1`: deck do jogador 12 gatos + 0 truques / Lider do jogador 40 (era 20) / IVs do chefe -1 | 36.2% (33.3 a 39.2) | +35.0 | 51.1% | 70.8% |
| `manias3+deck12+hp40+chefe_deck10`: deck do jogador 12 gatos + 0 truques / Lider do jogador 40 (era 20) / chefe com 10 cartas (-1 Persa, -1 Maine Coon) | 35.4% (32.5 a 38.4) | +34.2 | 51.1% | 69.3% |
| `manias3+deck12+hp30+bat_hp12+chefe_iv1`: deck do jogador 12 gatos + 0 truques / Lider do jogador 30 (era 20) / Lider das batalhas comuns 20 -> 12 / IVs do chefe -1 | 33.7% (30.8 a 36.7) | +32.5 | 47.7% | 70.6% |
| `manias3+deck12+cura_vitoria8+chefe_iv1`: deck do jogador 12 gatos + 0 truques / REGRA NOVA: o Lider cura 8 depois de cada vitoria / IVs do chefe -1 | 27.7% (25.0 a 30.6) | +26.5 | 43.9% | 63.1% |
| `manias3+deck12+cura_vitoria8+chefe_deck10`: deck do jogador 12 gatos + 0 truques / REGRA NOVA: o Lider cura 8 depois de cada vitoria / chefe com 10 cartas (-1 Persa, -1 Maine Coon) | 26.0% (23.4 a 28.8) | +24.8 | 43.9% | 59.2% |
| `manias3+deck12+cura_vitoria8+hp25+chefe_iv1`: deck do jogador 12 gatos + 0 truques / REGRA NOVA: o Lider cura 8 depois de cada vitoria / Lider do jogador 25 (era 20) / IVs do chefe -1 | 41.1% (38.1 a 44.2) | +39.9 | 58.7% | 70.0% |
| `manias3+hp40+cura_vitoria8+chefe_iv1`: Lider do jogador 40 (era 20) / REGRA NOVA: o Lider cura 8 depois de cada vitoria / IVs do chefe -1 | 31.9% (29.1 a 34.9) | +30.7 | 58.6% | 54.4% |
| `manias3+hp40+cura_vitoria8+chefe_iv2`: Lider do jogador 40 (era 20) / REGRA NOVA: o Lider cura 8 depois de cada vitoria / IVs do chefe -2 | 36.8% (33.9 a 39.8) | +35.6 | 58.6% | 62.8% |
| `manias3+hp40+bat_hp12+chefe_iv2+descanso16`: Lider do jogador 40 (era 20) / Lider das batalhas comuns 20 -> 12 / IVs do chefe -2 / descanso cura 16 (era 8) | 27.5% (24.8 a 30.3) | +26.3 | 48.6% | 56.6% |
| `manias3+hp40+bat_hp12+chefe_iv2+descanso16+elite_hp18`: Lider do jogador 40 (era 20) / Lider das batalhas comuns 20 -> 12 / IVs do chefe -2 / descanso cura 16 (era 8) / Lider da elite 22 -> 18 | 28.7% (26.0 a 31.6) | +27.5 | 50.8% | 56.5% |

## Pacotes

- **Hoje (sem ajustes)** = `base`: dados atuais
- **So manias3** = `manias3`: os tres ajustes de manias juntos
- **A** = `manias3+deck12+hp35+chefe_deck10`: os tres ajustes de manias juntos; deck do jogador 12 gatos + 0 truques; Lider do jogador 35 (era 20); chefe com 10 cartas (-1 Persa, -1 Maine Coon)
- **B** = `manias3+hp40+cura_vitoria8+chefe_iv1`: os tres ajustes de manias juntos; Lider do jogador 40 (era 20); REGRA NOVA: o Lider cura 8 depois de cada vitoria; IVs do chefe -1
- **C** = `manias3+hp40+bat_hp12+chefe_iv2+descanso16+elite_hp18`: os tres ajustes de manias juntos; Lider do jogador 40 (era 20); Lider das batalhas comuns 20 -> 12; IVs do chefe -2; descanso cura 16 (era 8); Lider da elite 22 -> 18

### Vitoria da run (2000 runs, seed 1; confirmacao com seed 2)

| Pacote | Planejador | Planejador, seed 2 | IA simples |
|---|---|---|---|
| Hoje (sem ajustes) | 1.9% (1.3 a 2.5) | 1.9% | 0.2% |
| So manias3 | 1.0% (0.6 a 1.5) | 1.2% | 0.3% |
| A | 30.9% (28.9 a 33.0) | 31.6% | 11.3% |
| B | 31.0% (29.0 a 33.1) | 30.6% | 22.0% |
| C | 31.6% (29.6 a 33.7) | 33.4% | 16.3% |

### Onde a run morre (% de todas as runs, por camada; planejador)

| Pacote | c1 | c2 | c3 | c4 | c5 | c6 | c7 | c8 | venceu |
|---|---|---|---|---|---|---|---|---|---|
| Hoje (sem ajustes) | 22.2 | 24.6 | 16.6 | 10.9 | 7.6 | 4.8 | 0.0 | 11.2 | 1.9 |
| So manias3 | 24.4 | 25.6 | 15.8 | 11.3 | 7.0 | 4.5 | 0.0 | 10.3 | 1.0 |
| A | 1.6 | 8.5 | 15.4 | 10.9 | 10.4 | 9.0 | 0.0 | 13.2 | 30.9 |
| B | 5.0 | 5.8 | 9.2 | 8.0 | 7.3 | 6.3 | 0.0 | 27.4 | 31.0 |
| C | 2.7 | 6.5 | 11.4 | 9.8 | 9.8 | 7.5 | 0.0 | 20.8 | 31.6 |

### Onde a run morre (por inimigo): % das runs que morrem nele / vitoria no duelo quando chega / HP medio ao chegar

| Pacote | Tonho Sem-Sorte | Irmãos Pimenta | Berenice da Matilha | Madame Fifi Pelúcia |
|---|---|---|---|---|
| Hoje (sem ajustes) | 23.4% / 79% / 15.7 | 55.9% / 55% / 16.0 | 7.7% / 45% / 12.9 | 11.2% / 14% / 17.8 |
| So manias3 | 23.8% / 79% / 15.7 | 57.4% / 52% / 16.0 | 7.5% / 40% / 13.0 | 10.3% / 9% / 17.7 |
| A | 16.9% / 90% / 25.2 | 32.0% / 82% / 26.2 | 7.0% / 74% / 21.5 | 13.2% / 70% / 26.4 |
| B | 7.2% / 96% / 34.4 | 24.2% / 87% / 35.7 | 10.1% / 68% / 33.0 | 27.4% / 53% / 36.8 |
| C | 12.7% / 93% / 30.8 | 25.4% / 86% / 31.9 | 9.6% / 68% / 27.5 | 20.8% / 60% / 36.1 |

### Dificuldade intrinseca: duelo isolado, HP cheio, sem draft (1000 duelos, planejador). Menor = mais dificil

| Pacote | Tonho Sem-Sorte | Irmãos Pimenta | Berenice da Matilha | Madame Fifi Pelúcia |
|---|---|---|---|---|
| Hoje (sem ajustes) | 88% | 64% | 58% | 9% |
| So manias3 | 86% | 62% | 54% | 5% |
| A | 100% | 97% | 94% | 83% |
| B | 98% | 93% | 67% | 35% |
| C | 98% | 96% | 76% | 48% |

### Vantagem do time 5/5 (meta 15 a 20 pontos; 2000 runs, HP persistente)

| Pacote | Jogador | Sorteado | 5/5 | Vantagem |
|---|---|---|---|---|
| Hoje (sem ajustes) | planejador | 1.9% | 15.6% | +13.7 |
| Hoje (sem ajustes) | simples | 0.2% | 7.4% | +7.2 |
| So manias3 | planejador | 1.0% | 12.9% | +11.9 |
| So manias3 | simples | 0.3% | 7.1% | +6.8 |
| A | planejador | 30.9% | 58.6% | +27.7 |
| A | simples | 11.3% | 41.3% | +30.0 |
| B | planejador | 31.0% | 77.5% | +46.5 |
| B | simples | 22.0% | 77.5% | +55.5 |
| C | planejador | 31.6% | 74.2% | +42.6 |
| C | simples | 16.3% | 60.0% | +43.7 |

### Bom draft menos draft ao acaso (meta >= 15; notas com 1000 duelos por inimigo)

| Pacote | Jogador | bom | acaso | pular | ruim | bom - acaso |
|---|---|---|---|---|---|---|
| Hoje (sem ajustes) | planejador | 6.8% | 1.9% | 1.7% | 0.3% | +4.9 |
| Hoje (sem ajustes) | simples | 1.8% | 0.2% | 0.1% | 0.0% | +1.5 |
| So manias3 | planejador | 5.0% | 1.0% | 0.8% | 0.1% | +4.0 |
| So manias3 | simples | 1.4% | 0.3% | 0.1% | 0.0% | +1.1 |
| A | planejador | 42.0% | 30.9% | 26.8% | 17.9% | +11.1 |
| A | simples | 19.9% | 11.3% | 7.2% | 5.3% | +8.6 |
| B | planejador | 60.1% | 31.0% | 21.4% | 8.1% | +29.1 |
| B | simples | 49.2% | 22.0% | 13.8% | 5.0% | +27.2 |
| C | planejador | 56.0% | 31.6% | 24.8% | 11.7% | +24.4 |
| C | simples | 35.8% | 16.3% | 11.4% | 4.9% | +19.5 |

Notas das cartas em A (pontos): pelo-de-aco +6.8, mestre-das-garras +6.7, guardiao-bigodudo +4.3, trovao-amarelo +2.9, gata-das-brasas +2.3, sombra-miuda +2.2, velha-dos-novelos +2.2, arranhao-certeiro +1.4, cochilo-revigorante +0.0, petisco-surpresa -0.1, rugido-de-guerra -0.3, farejar-a-despensa -0.7, soneca-ancestral -1.0, lambida-curativa -2.0, soneca-no-sol -2.6, bote-no-lider -2.9.

### Quem comeca (alvo 48 a 55%; 10000 duelos espelhados, IA simples)

O espelho nao usa inimigos, descanso nem HP extra do jogador: so os ajustes de manias e o tamanho do deck mudam o numero, entao vale para todos os pacotes.

| Manias | Deck | seed 1 | seed 2 |
|---|---|---|---|
| antes | 8+4 | 47.2% (46.2 a 48.2) | 47.0% (46.0 a 47.9) |
| antes | 12+0 | 49.9% (49.0 a 50.9) | 48.5% (47.6 a 49.5) |
| tres ajustes | 8+4 | 47.2% (46.2 a 48.2) | 47.1% (46.1 a 48.0) |
| tres ajustes | 12+0 | 50.4% (49.5 a 51.4) | 48.6% (47.6 a 49.6) |

## Manias: antes e depois (4000 duelos por celula, 1000 por par; erro ~+-1.5 e ~+-3.1 pontos; 50% = equilibrio)

Deck de 12 gatos dos dois lados, IA simples, sem truques. "IA" nao escolhe o slot pela mania; "posiciona" escolhe.

| Mania | Cenario | Politica | Antes | So o ajuste dela | Os tres juntos |
|---|---|---|---|---|---|
| Sete vidas | solo (12 x sem mania) | ia | 90.9% | 89.0% | 89.0% |
| Sete vidas | solo (12 x sem mania) | posiciona | 90.9% | 89.0% | 89.0% |
| Sete vidas | 4 no deck | ia | 73.0% | 67.6% | 67.0% |
| Sete vidas | 4 no deck | posiciona | 71.4% | 66.3% | 66.5% |
| Antissocial | solo (12 x sem mania) | ia | 72.9% | 63.2% | 63.2% |
| Antissocial | solo (12 x sem mania) | posiciona | 96.5% | 87.3% | 87.3% |
| Antissocial | 4 no deck | ia | 50.1% | 47.2% | 48.1% |
| Antissocial | 4 no deck | posiciona | 66.2% | 55.8% | 57.3% |
| Dorminhoco | solo (12 x sem mania) | ia | 19.8% | 25.1% | 25.1% |
| Dorminhoco | solo (12 x sem mania) | posiciona | 19.8% | 25.1% | 25.1% |
| Dorminhoco | 4 no deck | ia | 32.5% | 34.4% | 34.0% |
| Dorminhoco | 4 no deck | posiciona | 33.4% | 33.4% | 34.3% |

### Pares que eram os mais fortes (e os das manias alteradas)

| Par (6 + 6 contra sem mania, posiciona) | Antes | Depois |
|---|---|---|
| Antissocial + Sete vidas | 95.5% | 89.8% |
| Sete vidas + Miado das três | 93.9% | 91.0% |
| Derruba-copos + Sete vidas | 92.2% | 89.1% |
| Antissocial + Miado das três | 90.9% | 80.7% |
| Antissocial + Territorial | 90.7% | 80.9% |
| Sete vidas + Territorial | 90.5% | 86.7% |
| Sete vidas + Zoomies | 90.2% | 86.3% |
| Derruba-copos + Antissocial | 89.8% | 84.4% |
| Antissocial + Dorminhoco | 72.2% | 61.8% |
| Dorminhoco + Sete vidas | 78.2% | 71.2% |

### 8 pares mais fortes DEPOIS dos tres ajustes

| Par (6 + 6 contra sem mania, posiciona) | Antes | Depois |
|---|---|---|
| Sete vidas + Miado das três | 93.9% | 91.0% |
| Antissocial + Sete vidas | 95.5% | 89.8% |
| Derruba-copos + Sete vidas | 92.2% | 89.1% |
| Carente + Sete vidas | 88.6% | 86.7% |
| Sete vidas + Territorial | 90.5% | 86.7% |
| Sete vidas + Zoomies | 90.2% | 86.3% |
| Ladrão de sachê + Sete vidas | 86.0% | 86.1% |
| Derruba-copos + Antissocial | 89.8% | 84.4% |

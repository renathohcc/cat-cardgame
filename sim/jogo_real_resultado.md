# E1.7b: o jogo real (seed 1, 2000 runs)

Gerado por `py -m sim.dificuldade jogo`. So medicao.

## Pacotes

- **Jogo real** = `base`: jogo atual
- **Antes do E1.7b (manias antigas)** = `manias_antigas`: jogo atual com as manias de antes do E1.7b

### Vitoria da run (2000 runs, seed 1; confirmacao com seed 2)

| Pacote | Planejador | Planejador, seed 2 | IA simples |
|---|---|---|---|
| Jogo real | 31.2% (29.2 a 33.3) | 33.0% | 15.9% |
| Antes do E1.7b (manias antigas) | 37.4% (35.3 a 39.5) | 38.2% | 17.4% |

### Onde a run morre (% de todas as runs, por camada; planejador)

| Pacote | c1 | c2 | c3 | c4 | c5 | c6 | c7 | c8 | venceu |
|---|---|---|---|---|---|---|---|---|---|
| Jogo real | 2.7 | 6.5 | 11.6 | 9.8 | 9.6 | 7.7 | 0.0 | 20.9 | 31.2 |
| Antes do E1.7b (manias antigas) | 2.1 | 5.4 | 11.1 | 9.2 | 8.9 | 7.3 | 0.0 | 18.7 | 37.4 |

### Onde a run morre (por inimigo): % das runs que morrem nele / vitoria no duelo quando chega / HP medio ao chegar

| Pacote | Tonho Sem-Sorte | Irmãos Pimenta | Berenice da Matilha | Madame Fifi Pelúcia |
|---|---|---|---|---|
| Jogo real | 12.5% / 93% / 30.9 | 25.6% / 86% / 31.9 | 9.8% / 67% / 27.4 | 20.9% / 60% / 36.2 |
| Antes do E1.7b (manias antigas) | 11.4% / 94% / 31.1 | 23.4% / 87% / 32.1 | 9.2% / 70% / 28.2 | 18.7% / 67% / 36.4 |

### Dificuldade intrinseca: duelo isolado, HP cheio, sem draft (1000 duelos, planejador). Menor = mais dificil

| Pacote | Tonho Sem-Sorte | Irmãos Pimenta | Berenice da Matilha | Madame Fifi Pelúcia |
|---|---|---|---|---|
| Jogo real | 98% | 96% | 75% | 46% |
| Antes do E1.7b (manias antigas) | 98% | 97% | 80% | 53% |

### Vantagem do time 5/5 (meta 15 a 20 pontos; 2000 runs, HP persistente)

| Pacote | Jogador | Sorteado | 5/5 | Vantagem |
|---|---|---|---|---|
| Jogo real | planejador | 31.2% | 73.9% | +42.7 |
| Jogo real | simples | 15.9% | 60.0% | +44.0 |
| Antes do E1.7b (manias antigas) | planejador | 37.4% | 76.2% | +38.9 |
| Antes do E1.7b (manias antigas) | simples | 17.4% | 61.0% | +43.5 |

### Bom draft menos draft ao acaso (meta >= 15; notas com 1000 duelos por inimigo)

| Pacote | Jogador | bom | acaso | pular | ruim | bom - acaso |
|---|---|---|---|---|---|---|
| Jogo real | planejador | 55.8% | 31.2% | 24.0% | 11.8% | +24.6 |
| Jogo real | simples | 35.3% | 15.9% | 11.1% | 4.6% | +19.4 |
| Antes do E1.7b (manias antigas) | planejador | 60.6% | 37.4% | 30.7% | 16.6% | +23.3 |
| Antes do E1.7b (manias antigas) | simples | 37.1% | 17.4% | 12.6% | 6.0% | +19.8 |

Notas das cartas em Jogo real (pontos): pelo-de-aco +11.5, mestre-das-garras +10.7, gata-das-brasas +9.2, guardiao-bigodudo +6.1, trovao-amarelo +3.3, velha-dos-novelos +3.2, sombra-miuda +0.4, arranhao-certeiro +0.1, farejar-a-despensa -0.9, soneca-ancestral -1.0, petisco-surpresa -1.5, rugido-de-guerra -2.2, bote-no-lider -3.4, cochilo-revigorante -3.5, lambida-curativa -3.7, soneca-no-sol -5.2.

### Quem comeca (alvo 48 a 55%; 10000 duelos espelhados, IA simples)

O espelho nao usa inimigos, descanso nem HP extra do jogador: so os ajustes de manias e o tamanho do deck mudam o numero, entao vale para todos os pacotes.

| Manias | Deck | seed 1 | seed 2 |
|---|---|---|---|
| jogo atual | 8+4 | 47.1% (46.1 a 48.1) | 47.1% (46.1 a 48.1) |
| jogo atual | 12+0 | 50.4% (49.4 a 51.4) | 48.8% (47.8 a 49.8) |
| antes do E1.7b | 8+4 | 47.2% (46.2 a 48.2) | 47.0% (46.0 a 47.9) |
| antes do E1.7b | 12+0 | 49.9% (49.0 a 50.9) | 48.5% (47.6 a 49.5) |

## Manias, seed 1: antes e agora (4000 duelos por celula, 1000 por par; erro ~+-1.5 e ~+-3.1 pontos; 50% = equilibrio)

Deck de 12 gatos dos dois lados, IA simples, sem truques. "IA" nao escolhe o slot pela mania; "posiciona" escolhe. "+ Dorminhoco" e o ajuste nao aprovado, so para referencia.

| Mania | Cenario | Politica | Antes (E1.7a) | Jogo atual | + Dorminhoco |
|---|---|---|---|---|---|
| Sete vidas | solo (12 x sem mania) | ia | 90.9% | 89.0% | 89.0% |
| Sete vidas | solo (12 x sem mania) | posiciona | 90.9% | 89.0% | 89.0% |
| Sete vidas | 4 no deck | ia | 73.0% | 67.2% | 67.0% |
| Sete vidas | 4 no deck | posiciona | 71.4% | 68.0% | 66.5% |
| Antissocial | solo (12 x sem mania) | ia | 72.9% | 63.2% | 63.2% |
| Antissocial | solo (12 x sem mania) | posiciona | 96.5% | 87.3% | 87.3% |
| Antissocial | 4 no deck | ia | 50.1% | 48.8% | 48.1% |
| Antissocial | 4 no deck | posiciona | 66.2% | 57.8% | 57.3% |
| Dorminhoco | solo (12 x sem mania) | ia | 19.8% | 19.8% | 25.1% |
| Dorminhoco | solo (12 x sem mania) | posiciona | 19.8% | 19.8% | 25.1% |
| Dorminhoco | 4 no deck | ia | 32.5% | 32.4% | 34.0% |
| Dorminhoco | 4 no deck | posiciona | 33.4% | 31.4% | 34.3% |

### Pares que eram os mais fortes (e os das manias alteradas)

| Par (6 + 6 contra sem mania, posiciona) | Antes | Agora |
|---|---|---|
| Antissocial + Sete vidas | 95.5% | 89.8% |
| Sete vidas + Miado das três | 93.9% | 91.0% |
| Derruba-copos + Sete vidas | 92.2% | 89.1% |
| Antissocial + Miado das três | 90.9% | 80.7% |
| Antissocial + Territorial | 90.7% | 80.9% |
| Sete vidas + Territorial | 90.5% | 86.7% |
| Sete vidas + Zoomies | 90.2% | 86.3% |
| Derruba-copos + Antissocial | 89.8% | 84.4% |
| Antissocial + Dorminhoco | 72.2% | 58.3% |
| Dorminhoco + Sete vidas | 78.2% | 71.6% |

### 8 pares mais fortes no jogo atual

| Par (6 + 6 contra sem mania, posiciona) | Antes | Agora |
|---|---|---|
| Sete vidas + Miado das três | 93.9% | 91.0% |
| Antissocial + Sete vidas | 95.5% | 89.8% |
| Derruba-copos + Sete vidas | 92.2% | 89.1% |
| Carente + Sete vidas | 88.6% | 86.7% |
| Sete vidas + Territorial | 90.5% | 86.7% |
| Sete vidas + Zoomies | 90.2% | 86.3% |
| Ladrão de sachê + Sete vidas | 86.0% | 86.1% |
| Derruba-copos + Antissocial | 89.8% | 84.4% |

## Manias, seed 2: antes e agora (4000 duelos por celula, 1000 por par; erro ~+-1.5 e ~+-3.1 pontos; 50% = equilibrio)

Deck de 12 gatos dos dois lados, IA simples, sem truques. "IA" nao escolhe o slot pela mania; "posiciona" escolhe. "+ Dorminhoco" e o ajuste nao aprovado, so para referencia.

| Mania | Cenario | Politica | Antes (E1.7a) | Jogo atual | + Dorminhoco |
|---|---|---|---|---|---|
| Sete vidas | solo (12 x sem mania) | ia | 90.8% | 88.8% | 88.8% |
| Sete vidas | solo (12 x sem mania) | posiciona | 90.8% | 88.8% | 88.8% |
| Sete vidas | 4 no deck | ia | 71.4% | 68.1% | 67.9% |
| Sete vidas | 4 no deck | posiciona | 71.1% | 65.3% | 67.0% |
| Antissocial | solo (12 x sem mania) | ia | 73.2% | 63.5% | 63.5% |
| Antissocial | solo (12 x sem mania) | posiciona | 96.3% | 87.9% | 87.9% |
| Antissocial | 4 no deck | ia | 50.5% | 48.8% | 48.8% |
| Antissocial | 4 no deck | posiciona | 66.2% | 56.2% | 56.8% |
| Dorminhoco | solo (12 x sem mania) | ia | 19.6% | 19.6% | 24.2% |
| Dorminhoco | solo (12 x sem mania) | posiciona | 19.6% | 19.6% | 24.2% |
| Dorminhoco | 4 no deck | ia | 32.6% | 32.7% | 33.6% |
| Dorminhoco | 4 no deck | posiciona | 32.3% | 32.0% | 32.6% |

### Pares que eram os mais fortes (e os das manias alteradas)

| Par (6 + 6 contra sem mania, posiciona) | Antes | Agora |
|---|---|---|
| Antissocial + Sete vidas | 94.5% | 91.9% |
| Sete vidas + Miado das três | 92.2% | 91.3% |
| Antissocial + Miado das três | 91.8% | 83.5% |
| Derruba-copos + Antissocial | 91.3% | 83.9% |
| Sete vidas + Territorial | 91.3% | 86.6% |
| Derruba-copos + Sete vidas | 89.9% | 88.1% |
| Antissocial + Territorial | 89.9% | 80.2% |
| Carente + Sete vidas | 89.6% | 87.1% |
| Antissocial + Dorminhoco | 74.7% | 55.6% |
| Dorminhoco + Sete vidas | 79.3% | 72.2% |

### 8 pares mais fortes no jogo atual

| Par (6 + 6 contra sem mania, posiciona) | Antes | Agora |
|---|---|---|
| Antissocial + Sete vidas | 94.5% | 91.9% |
| Sete vidas + Miado das três | 92.2% | 91.3% |
| Derruba-copos + Sete vidas | 89.9% | 88.1% |
| Carente + Sete vidas | 89.6% | 87.1% |
| Sete vidas + Territorial | 91.3% | 86.6% |
| Ladrão de sachê + Sete vidas | 89.3% | 86.0% |
| Ciumento + Sete vidas | 88.0% | 84.1% |
| Derruba-copos + Antissocial | 91.3% | 83.9% |


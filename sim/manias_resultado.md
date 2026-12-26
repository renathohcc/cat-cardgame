# Manias: medicao (seed 1, 4000 duelos por celula solo/realista, 1000 por par)

IA simples dos dois lados, sem cartas de efeito nem Espiritos, 12 gatos por deck, quem comeca alterna. Vitoria = do lado com a mania. Os numeros valem para esta IA, nao para um jogador humano.

## 1. Cada mania sozinha

| Mania | Solo, IA (IC 95%) | Solo, posiciona (IC 95%) | Realista, IA | Realista, posiciona | Turnos (solo pos.) | Gatilhos por duelo |
|---|---|---|---|---|---|---|
| Antissocial | 69.7% (68.3 a 71.1) | 92.5% (91.6 a 93.3) | 50.7% | 62.9% | 10.4 | 0.0 |
| Sete vidas | 85.1% (83.9 a 86.1) | 85.1% (83.9 a 86.1) | 67.9% | 65.8% | 9.7 | 2.8 |
| Miado das três | 75.5% (74.1 a 76.8) | 77.1% (75.8 a 78.4) | 54.0% | 53.4% | 11.9 | 6.7 |
| Derruba-copos | 71.5% (70.0 a 72.8) | 75.4% (74.1 a 76.8) | 52.7% | 51.6% | 13.5 | 5.3 |
| Territorial | 65.3% (63.9 a 66.8) | 64.5% (63.0 a 66.0) | 49.0% | 48.3% | 13.8 | 3.0 |
| Carente | 64.6% (63.1 a 66.1) | 64.2% (62.7 a 65.7) | 49.7% | 47.4% | 12.7 | 0.0 |
| Zoomies | 63.0% (61.5 a 64.5) | 63.0% (61.5 a 64.5) | 49.4% | 47.5% | 13.3 | 11.3 |
| Ciumento | 58.1% (56.5 a 59.6) | 58.1% (56.5 a 59.6) | 46.9% | 46.4% | 13.3 | 4.7 |
| Amassa-pãozinho | 55.9% (54.3 a 57.4) | 55.7% (54.1 a 57.2) | 45.6% | 45.5% | 13.0 | 5.1 |
| Ladrão de sachê | 53.9% (52.4 a 55.5) | 53.9% (52.4 a 55.5) | 46.9% | 45.5% | 13.6 | 4.8 |
| Fã de caixa | 49.6% (48.0 a 51.1) | 49.6% (48.0 a 51.1) | 47.6% | 44.6% | 10.7 | 7.7 |
| Dorminhoco | 16.9% (15.8 a 18.1) | 16.9% (15.8 a 18.1) | 32.3% | 31.6% | 13.3 | 7.7 |
| (controle: sem mania) | 49.9% | 49.9% | - | - | 13.5 | 0 |

## 2. Mania contra mania (12 x 12, posiciona)

| Mania | Media contra as outras 11 |
|---|---|
| Antissocial | 87.0% |
| Sete vidas | 77.0% |
| Miado das três | 62.2% |
| Derruba-copos | 59.5% |
| Carente | 48.4% |
| Zoomies | 47.3% |
| Territorial | 47.2% |
| Ciumento | 42.7% |
| Fã de caixa | 41.6% |
| Amassa-pãozinho | 40.7% |
| Ladrão de sachê | 38.4% |
| Dorminhoco | 7.9% |

10 confrontos mais desiguais:

| Vence | Perde | Taxa |
|---|---|---|
| Antissocial | Dorminhoco | 99.3% |
| Sete vidas | Dorminhoco | 98.0% |
| Miado das três | Dorminhoco | 96.9% |
| Derruba-copos | Dorminhoco | 95.0% |
| Antissocial | Ladrão de sachê | 94.3% |
| Antissocial | Territorial | 93.3% |
| Antissocial | Amassa-pãozinho | 92.9% |
| Carente | Dorminhoco | 92.8% |
| Antissocial | Ciumento | 91.4% |
| Antissocial | Zoomies | 90.9% |

## 3. Pares (6 + 6 contra deck sem mania, posiciona)

10 pares mais fortes:

| Par | Vitoria x sem mania | Acima da media das duas sozinhas (pontos) |
|---|---|---|
| Antissocial + Sete vidas | 89.0% | -0.3 |
| Antissocial + Territorial | 88.3% | +9.7 |
| Antissocial + Miado das três | 87.5% | +1.4 |
| Sete vidas + Miado das três | 87.3% | +5.0 |
| Derruba-copos + Antissocial | 85.8% | +1.6 |
| Carente + Antissocial | 85.6% | +6.4 |
| Antissocial + Zoomies | 85.1% | +5.3 |
| Sete vidas + Territorial | 84.7% | +9.9 |
| Carente + Sete vidas | 83.9% | +8.5 |
| Antissocial + Ladrão de sachê | 83.8% | +11.1 |

10 pares com mais sinergia:

| Par | Vitoria x sem mania | Acima da media das duas sozinhas (pontos) |
|---|---|---|
| Dorminhoco + Sete vidas | 68.6% | +18.3 |
| Antissocial + Dorminhoco | 65.8% | +11.7 |
| Antissocial + Ladrão de sachê | 83.8% | +11.1 |
| Ladrão de sachê + Sete vidas | 79.5% | +10.7 |
| Sete vidas + Territorial | 84.7% | +9.9 |
| Antissocial + Territorial | 88.3% | +9.7 |
| Sete vidas + Amassa-pãozinho | 80.1% | +9.2 |
| Ciumento + Sete vidas | 80.8% | +9.2 |
| Carente + Sete vidas | 83.9% | +8.5 |
| Antissocial + Ciumento | 82.5% | +7.1 |

5 pares mais fracos:

| Par | Vitoria x sem mania | Acima da media das duas sozinhas (pontos) |
|---|---|---|
| Dorminhoco + Fã de caixa | 30.8% | -2.2 |
| Dorminhoco + Ladrão de sachê | 31.8% | -1.9 |
| Dorminhoco + Amassa-pãozinho | 32.6% | -3.1 |
| Dorminhoco + Ciumento | 35.9% | -0.6 |
| Dorminhoco + Zoomies | 37.7% | -3.1 |

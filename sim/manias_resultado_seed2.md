# Manias: medicao (seed 2, 2000 duelos por celula solo/realista, 500 por par)

IA simples dos dois lados, sem cartas de efeito nem Espiritos, 12 gatos por deck, quem comeca alterna. Vitoria = do lado com a mania. Os numeros valem para esta IA, nao para um jogador humano.

## 1. Cada mania sozinha

| Mania | Solo, IA (IC 95%) | Solo, posiciona (IC 95%) | Realista, IA | Realista, posiciona | Turnos (solo pos.) | Gatilhos por duelo |
|---|---|---|---|---|---|---|
| Antissocial | 66.2% (64.1 a 68.2) | 93.7% (92.5 a 94.6) | 50.0% | 62.6% | 10.4 | 0.0 |
| Sete vidas | 85.4% (83.7 a 86.8) | 85.4% (83.7 a 86.8) | 68.3% | 66.9% | 9.7 | 2.8 |
| Miado das três | 76.1% (74.2 a 77.9) | 78.0% (76.1 a 79.7) | 54.1% | 52.4% | 11.7 | 6.7 |
| Derruba-copos | 71.6% (69.6 a 73.5) | 75.9% (74.0 a 77.7) | 52.6% | 50.3% | 13.5 | 5.4 |
| Territorial | 62.3% (60.2 a 64.4) | 66.9% (64.8 a 68.9) | 48.4% | 46.6% | 13.8 | 3.0 |
| Carente | 62.7% (60.6 a 64.8) | 64.5% (62.4 a 66.6) | 50.0% | 48.4% | 12.7 | 0.0 |
| Zoomies | 62.6% (60.5 a 64.7) | 62.6% (60.5 a 64.7) | 49.8% | 49.3% | 12.8 | 11.0 |
| Amassa-pãozinho | 52.8% (50.6 a 55.0) | 56.8% (54.6 a 58.9) | 43.9% | 47.2% | 13.3 | 5.4 |
| Ciumento | 56.3% (54.1 a 58.5) | 56.3% (54.1 a 58.5) | 47.9% | 45.1% | 13.2 | 4.7 |
| Ladrão de sachê | 54.9% (52.7 a 57.0) | 54.9% (52.7 a 57.0) | 46.8% | 46.2% | 13.6 | 4.9 |
| Fã de caixa | 49.1% (46.9 a 51.3) | 49.1% (46.9 a 51.3) | 47.8% | 45.5% | 10.6 | 7.7 |
| Dorminhoco | 17.4% (15.8 a 19.2) | 17.4% (15.8 a 19.2) | 33.2% | 31.8% | 13.4 | 7.8 |
| (controle: sem mania) | 50.4% | 50.4% | - | - | 13.4 | 0 |

## 2. Mania contra mania (12 x 12, posiciona)

| Mania | Media contra as outras 11 |
|---|---|
| Antissocial | 87.7% |
| Sete vidas | 77.7% |
| Miado das três | 62.9% |
| Derruba-copos | 59.4% |
| Carente | 48.1% |
| Zoomies | 48.0% |
| Territorial | 47.1% |
| Amassa-pãozinho | 41.3% |
| Fã de caixa | 41.1% |
| Ciumento | 40.6% |
| Ladrão de sachê | 37.3% |
| Dorminhoco | 8.8% |

10 confrontos mais desiguais:

| Vence | Perde | Taxa |
|---|---|---|
| Antissocial | Dorminhoco | 98.2% |
| Miado das três | Dorminhoco | 97.0% |
| Sete vidas | Dorminhoco | 96.6% |
| Antissocial | Territorial | 94.8% |
| Derruba-copos | Dorminhoco | 94.2% |
| Antissocial | Ladrão de sachê | 93.6% |
| Antissocial | Ciumento | 93.4% |
| Antissocial | Amassa-pãozinho | 92.2% |
| Carente | Dorminhoco | 91.6% |
| Antissocial | Zoomies | 91.2% |

## 3. Pares (6 + 6 contra deck sem mania, posiciona)

10 pares mais fortes:

| Par | Vitoria x sem mania | Acima da media das duas sozinhas (pontos) |
|---|---|---|
| Antissocial + Sete vidas | 91.2% | +1.2 |
| Antissocial + Territorial | 89.4% | +9.7 |
| Sete vidas + Miado das três | 88.4% | +7.1 |
| Derruba-copos + Antissocial | 87.6% | +3.9 |
| Antissocial + Amassa-pãozinho | 86.8% | +12.7 |
| Antissocial + Miado das três | 86.8% | +2.1 |
| Antissocial + Ladrão de sachê | 85.8% | +10.3 |
| Sete vidas + Zoomies | 85.4% | +10.4 |
| Carente + Sete vidas | 84.8% | +10.3 |
| Sete vidas + Territorial | 84.2% | +7.9 |

10 pares com mais sinergia:

| Par | Vitoria x sem mania | Acima da media das duas sozinhas (pontos) |
|---|---|---|
| Dorminhoco + Sete vidas | 70.6% | +18.8 |
| Antissocial + Dorminhoco | 68.6% | +13.4 |
| Antissocial + Amassa-pãozinho | 86.8% | +12.7 |
| Sete vidas + Zoomies | 85.4% | +10.4 |
| Carente + Sete vidas | 84.8% | +10.3 |
| Antissocial + Ladrão de sachê | 85.8% | +10.3 |
| Antissocial + Territorial | 89.4% | +9.7 |
| Ladrão de sachê + Sete vidas | 81.6% | +9.5 |
| Ciumento + Sete vidas | 82.0% | +9.1 |
| Sete vidas + Territorial | 84.2% | +7.9 |

5 pares mais fracos:

| Par | Vitoria x sem mania | Acima da media das duas sozinhas (pontos) |
|---|---|---|
| Dorminhoco + Ciumento | 30.4% | -7.7 |
| Dorminhoco + Fã de caixa | 31.0% | -3.8 |
| Dorminhoco + Ladrão de sachê | 31.6% | -5.7 |
| Dorminhoco + Amassa-pãozinho | 34.8% | -1.1 |
| Carente + Dorminhoco | 36.6% | -3.1 |

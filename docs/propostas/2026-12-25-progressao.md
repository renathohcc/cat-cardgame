# Proposta: progressão do criador iniciante (2026-12-25)

Status: aguarda o Renatho. Nada disto foi implementado.

## O que o Renatho sentiu ao jogar (2026-12-25)

- Manias deixaram o duelo bem mais divertido; o criatório agrada.
- A primeira run é longa demais e não há tutorial.
- Venceu tudo, chefe incluída, na primeira run, sem breed. Deveria ser quase impossível.
- Quer: começar como criador e lutador iniciante e, runs depois, ter gatos, habilidades e prática para chegar à chefe e vencê-la.

## Por que ficou assim

O ajuste de dificuldade (pacote C) buscou 30% de vitória para a IA do simulador, com uma coleção nova e sem nenhuma progressão. Uma pessoa joga melhor que a IA. O alvo estava errado: media "a run é vencível", não "a run é conquistada".

## Opções

**A. Circuito em degraus (recomendada).** A run cresce junto com o jogador.
**B. Mesma run, chefe muito mais forte.** Simples, mas o iniciante continua numa run longa que quase sempre perde no fim.
**C. Run única com melhorias permanentes fortes (estilo Hades).** Dá o sentimento de crescimento, mas não encurta o começo.

## Detalhe da opção A (números são pontos de partida, a medir)

### 1. Degraus

| Degrau | Run | Chefe | Libera |
|---|---|---|---|
| Estreia (torneio do beco) | 3 camadas, ~5 min | criador local, simples | a liga regional e o breed |
| Liga Regional | 8 camadas, a run de hoje | Madame Fifi | Prestígio 2 (já existe) |

A Estreia se vence em 1 ou 2 tentativas.

### 2. De onde vem a força

| Fonte | Começo | Depois |
|---|---|---|
| Gatos | 12 gatos com IV baixo, poucas com mania | adoção e breed trazem IV, natureza e manias que combinam |
| HP do Líder na run | 20 (o do GDD) | melhorias compradas com moedas, até ~40 |
| Truques e coleiras | poucos | novos liberados a cada run e por marcos |
| Jogador | tutorial | prática |

### 3. Chefe

Volta ao IV do GDD (Siamês e Sphynx 5/5). Alvos para medir no simulador:

| Situação | Vitória da run (IA) |
|---|---|
| Coleção inicial, sem melhorias | menos de 3% |
| Após ~5 runs (algum breed, algumas melhorias) | ~15% |
| Após ~10 runs | ~40% |

O pilar 4 do GDD ("dá para zerar com gatos medianos") continua valendo: com gatos medianos, **melhorias e boas manias** dá para vencer.

### 4. Tutorial

A primeira Estreia é guiada: 1º duelo ensina energia, jogar gato e atacar; 2º ensina vizinhança e manias; o mapa e o draft explicam a si mesmos com uma frase. Pode ser pulado.

## O que muda no GDD

Degraus antes da liga, melhorias permanentes de HP e desbloqueio de truques e coleiras não estão no GDD. Se aprovar, preciso do seu OK para registrar na especificação (o GDD só você edita).

## Ordem sugerida

1. Especificação com os números.
2. Degraus e melhorias no jogo, com medição no simulador.
3. Tutorial.
4. Só então o teste com 5 a 8 pessoas (hoje elas sentiriam o mesmo que você).

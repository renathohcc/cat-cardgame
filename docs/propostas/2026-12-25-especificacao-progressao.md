# Especificação: progressão do criador iniciante (etapa 1.9)

2026-12-25. Degraus aprovados pelo Renatho. **Os números abaixo aguardam aprovação.** São pontos de partida; o simulador mede e nada muda sem OK. O GDD não é editado; o que está aqui vale por cima dele até o Renatho atualizá-lo.

## 1. Degraus

| | Estreia (torneio do beco) | Liga Regional |
|---|---|---|
| Camadas | 3 (última é a final) | 8 |
| Nós | batalha; batalha ou descanso; final | como hoje |
| Inimigos | Tonho (Líder 10); final: Irmãos Pimenta (Líder 14) | comuns Líder 16; Berenice 22; Madame Fifi 25 |
| Elite e coleira | não | como hoje |
| Libera | Liga Regional, breed e melhorias | Prestígio 2 (já existe) |

A Estreia pode ser rejogada depois, sem novos desbloqueios. Ela não conta como liga para o Prestígio.

## 2. Começo do jogo

| Item | Hoje | Proposto |
|---|---|---|
| Gatos iniciais | 12, IV sorteado de 1 a 5, todos com mania | 12, IV 1 ou 2, **4 com mania** |
| HP do Líder na run | 40 | 20 |
| Descanso cura | 16 | 8 |
| Deck | 8 gatos + 4 truques | 8 gatos + 2 truques (Arranhão, Lambida) |
| Draft da run | 8 efeitos e 8 Espíritos | 4 e 4 |
| Coleiras | 8 | 3 (Tachinhas, Lacinho, Antipulgas) |
| Madame Fifi | IVs −2 | IVs do GDD (Siamês e Sphynx 5/5) |

Gato sem mania é novidade: hoje todo gato tem uma. Adoção e breed continuam dando mania sempre.

## 3. Crescimento

**Melhorias de HP** (compradas no criatório, permanentes):

| Nível | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| HP na run | 24 | 28 | 32 | 36 | 40 |
| Preço (moedas) | 6 | 10 | 15 | 20 | 25 |

**Marcos** (cada um vale uma vez, na ordem em que o jogador alcançar):

| Marco | Libera |
|---|---|
| Vencer a Estreia | Liga, breed, melhorias |
| Vencer a primeira elite | coleira Peitoral; 2 Espíritos |
| Chegar à camada 5 | truque Rugido de Guerra; 2 efeitos |
| Primeira ninhada | coleira Guizo |
| Chegar à chefe | truque Petisco Surpresa; coleira Plaquinha de prata; 2 efeitos |
| 6 runs concluídas | coleiras Cone e neon; 2 Espíritos |

Moedas, adoção, breed (2 runs + 2 para crescer), rações e áreas do criatório não mudam.

## 4. Tutorial (dentro da Estreia, pode pular)

1. Primeiro duelo: energia, jogar um gato, atacar o gato ou o Líder.
2. Segundo duelo: vizinhança e manias (um gato com mania garantido na mão inicial).
3. Uma frase na primeira vez no mapa, no draft, na adoção e no breed.

## 5. Metas do simulador (IA que planeja)

| Perfil | Definição | Meta |
|---|---|---|
| Inicial na Estreia | coleção inicial | vence a Estreia ≥70% |
| Inicial na Liga | idem | vence a Liga <3% |
| ~5 runs | HP 28; 3 gatos adotados com IV médio 3; 6 manias no deck; 3 truques | ~15% |
| ~10 runs | HP 36; 6 gatos com IV 3 a 5 e manias escolhidas; 4 truques | ~40% |

Pessoas devem ir melhor que a IA. Se as metas não fecharem, as alavancas são, nesta ordem: preços e HP das melhorias, Líder dos inimigos, IV dos gatos iniciais.

## 6. Saves existentes

Coleção, moedas e criatório ficam. Quem já concluiu alguma run começa com a Estreia vencida e nenhuma melhoria. Para testar o começo, use "Novo jogo".

## 7. Ordem de trabalho

Dados e core; simulador e testes; interface e tutorial; revisão; build. O teste com 5 a 8 pessoas vem depois.

## 8. Ajustes depois da medição (aprovados pelo Renatho em 2026-12-26)

Valem por cima das seções 1 a 7.

- **Madame Fifi:** IVs −2 (Persa e Maine 2/2, Siamês e Sphynx 3/3). Desfaz a volta aos IVs do GDD.
- **Irmãos Pimenta:** Líder 10 na final da Estreia (era 14). Na Liga não muda.
- **Melhorias de HP:** 28, 32, 36, 40 e 44, pelos mesmos preços. O HP base segue 20.
- **Tutorial:** não força mais batalha na camada 2. Repete até a Estreia ser vencida ou o jogador pular. A mania na mão do 2º duelo vale mesmo com deck editado sem gato com mania.
- **HP da Estreia (condicional):** se o tutorial medir menos de 70% sem a batalha forçada, a Estreia passa a ter HP do Líder 32 (vale o maior entre 32 e o HP das melhorias).
- **Save antigo:** a migração concede os marcos que o histórico comprova.
- **Marco das 6 runs:** runs da Estreia não contam.

## Fora deste passo

Ligas nacional e mundial, novos inimigos, Hora do Caos, arte.

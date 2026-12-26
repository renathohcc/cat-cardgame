# Especificação da etapa 1: protótipo da diversão

2026-12-24 · orquestrador. Base: `2026-12-24-visao-e-evolucao.md` e as respostas do Renatho do mesmo dia. **Nada daqui está implementado.** Todos os números são propostas para aprovar ou corrigir; depois ficam em `data/`.

## Já decidido (Renatho, 2026-12-24)

Manias herdadas como diferencial; vizinhança no combate; HP do Líder persiste na run; testar deck de 8 gatos + 4 truques; Hora do Caos só depois das manias; 10b pausada até o portão da etapa 1; nome mantido por enquanto; arte contratada só depois das demos.

## Para decidir antes de começar

| # | Questão | Opções | Recomendação |
| --- | --- | --- | --- |
| D1 | Primeiro turno vazio de quem começa | (a) quem começa com 2 de energia e o outro com +1 carta inicial; (b) criar raça de custo 1; (c) manter | **(a)**, medido no simulador antes de fixar. A energia 1 existe para equilibrar quem começa |
| D2 | Pular o draft (não há moeda da run) | (a) pular sem prêmio; (b) criar moeda da run agora | **(a)** |
| D3 | Ração Escolha | (a) passa a fixar a mania de um dos pais; (b) continua fixando um IV; (c) o jogador escolhe entre os dois | **(a)**, como na proposta |
| D4 | Coleiras | (a) passivas da run inteira; (b) presas a um gato | **(a)**, mais simples |

## 1. Vizinhança

- **Vizinho:** gato aliado no slot imediatamente à esquerda ou à direita. **Da frente:** gato inimigo no mesmo número de slot.
- Bônus que dependem de posição são recalculados sempre que o campo muda.
- Ao perder um bônus de HP máximo, o HP atual é limitado ao novo máximo e nunca cai abaixo de 1.
- Ataque continua livre: a posição não restringe alvos.

## 2. Manias (12)

Todo gato de raça tem exatamente **uma** mania, fixa. Espíritos não têm. Gatos com duas manias ficam para depois do portão.

| Mania | Regra proposta |
| --- | --- |
| Derruba-copos | Ao entrar, 1 de dano no gato da frente (sem gato, nada) |
| Carente | +2 ATK com vizinhos dos dois lados |
| Antissocial | +2 ATK e +2 HP sem nenhum vizinho |
| Dorminhoco | Perde a primeira vez que poderia atacar; o primeiro ataque depois disso tem +3 ATK |
| Ladrão de sachê | Ao derrotar um gato atacando, compra 1 carta |
| Ciumento | +1 ATK (permanente no duelo) cada vez que **outro** aliado é curado |
| Sete vidas | Uma vez por duelo, em vez de sair fica com 1 HP |
| Zoomies | Ao fim do seu turno, pula para um slot vazio sorteado e dá +1 ATK aos novos vizinhos até o fim do seu próximo turno |
| Amassa-pãozinho | Ao fim do seu turno, cura 1 HP em cada vizinho |
| Territorial | +2 ATK ao atacar o gato da frente |
| Fã de caixa | Não pode ser alvo de ataque nem de efeito até o seu próximo turno |
| Miado das três | Ao entrar, os vizinhos ganham +2 ATK neste turno |

- **Herança:** 45% mania da mãe, 45% do pai, 10% uma mania sorteada entre todas.
- **Sorteio** (gato novo, adoção, save antigo migrado): uniforme.
- **Inimigos:** batalha sem mania; elite com mania em cerca de metade dos gatos; chefe em todos, definidas em `enemies.json`.

## 3. HP do Líder persistente

- O HP do jogador passa de duelo para duelo (máximo 20). O do inimigo não muda.
- Sem cura automática entre nós.
- **Descanso:** escolher **um**: curar 8 HP, remover 1 carta do deck da run, ou o draft 1 entre 2 atual.
- O impasse continua valendo, agora com o HP que o jogador trouxe.

## 4. IV menor

`ATK = base + floor((IV_ATK − 1) / 3) + natureza` (ganho de 0 a +1) e `HP = base + floor((IV_HP − 1) / 2) + natureza` (ganho de 0 a +2).

Meta: time 5/5 com vantagem de 15 a 20 pontos de vitória na run (hoje, 54).

## 5. Deck de 8 gatos + 4 truques (teste)

- Truques fixos: Arranhão Certeiro, Lambida Curativa, Rugido de Guerra e Petisco Surpresa.
- `deck_size` e os truques iniciais ficam em `rules.json`, para comparar 12+0 e 8+4 sem mexer em código.
- Coleção inicial continua com 12 gatos. Os mínimos de breed e doação passam a acompanhar `deck_size` (8).

## 6. Draft e coleiras

- Draft ganha **Pular** (ver D2). Elite passa a dar 1 draft e 1 coleira (1 entre 3).
- Uma das três opções do draft combina com uma mania do deck: **adiado**, até haver cartas que citem manias.

| Coleira | Efeito proposto |
| --- | --- |
| Guizo | O primeiro gato de cada turno custa 1 a menos (mínimo 1) |
| Tachinhas | Seus gatos têm +1 ATK no turno em que entram |
| Plaquinha de prata | +5 de HP máximo no Líder e cura 5 na hora |
| Lacinho | Gatos com dois vizinhos têm +1 HP máximo |
| Cone da vergonha | Seus gatos com Provocar têm +2 HP |
| Antipulgas | Ao vencer um duelo, cura 3 HP |
| Peitoral | +1 carta na mão inicial |
| Coleira neon | O primeiro gato que você joga em cada duelo ganha Investida |

## 7. Mapa sorteado simples

- 8 camadas: a primeira é batalha, a penúltima é descanso, a última é o chefe. As demais têm 2 ou 3 nós.
- Cada nó liga a 1 ou 2 nós da camada seguinte (sem cruzar linhas); todo nó é alcançável.
- Tipos: batalha, elite (1 ou 2 por mapa, nunca antes da camada 3), descanso. Evento, loja e nó de gato ficam para a etapa 2.
- O nó mostra o tipo e a recompensa. Mesma seed gera o mesmo mapa.
- Inimigos atuais (4). Um mesmo inimigo de batalha não se repete em nós seguidos.

## 8. Fora da etapa 1

Arte nova (só ícones provisórios), telas novas, eventos, Hora do Caos, gatos de duas manias, pelagens, IA com estilos, economia.

## Portão

- 5 a 8 pessoas de fora jogam sem ajuda; pelo menos metade começa outra run sem ninguém pedir.
- Conseguem descrever um gato pelo que ele faz.
- No simulador, um bom draft vale pelo menos 15 pontos de vitória.
- Se falhar, muda o núcleo antes de produzir conteúdo.

## GDD

Se aprovada, esta especificação contradiz o GDD em: pilares 1 e 4, combate, fórmula de IV, deck de 12, breed, loop da run e coleiras. Só atualizo o GDD com sua permissão expressa. Minha recomendação é marcar essas regras como "em teste" agora e reescrever só depois do portão.

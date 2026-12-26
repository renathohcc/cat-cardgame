# Proposta: visão e evolução do Chaoscats até a Steam

2026-12-24 · consultoria de design, arte, experiência e produto, a pedido do Renatho. Tudo aqui é sugestão. Nada foi implementado e o GDD não foi alterado.

**Base da análise:** GDD, PLAN e propostas; dados e regras em `data/` e `core/`; 16 telas do jogo atual; cerca de 2.500 duelos avulsos e 2.300 runs simulados; pesquisa de mercado. **Limite:** vi telas paradas e simulações. Não joguei com mouse, som e ritmo reais, então as opiniões sobre "sensação" pesam menos que as suas.

## 1. Veredito

**O Chaoscats tem uma base técnica excelente e gatos com carisma de verdade, mas ainda não tem um motivo para existir ao lado dos concorrentes.** Hoje é um Hearthstone reduzido, com uma run curta e um criatório bonito em volta. Funciona, mas ninguém contaria para um amigo.

O maior problema não é falta de conteúdo nem de polimento: **o breed, que é o diferencial, produz números maiores, e não gatos diferentes.** Dois Siameses se distinguem por 1 ou 2 pontos. Acrescentar ligas, decoração e raças por cima disso daria um jogo maior, não um jogo melhor.

| Área | Nota | Por quê |
| --- | --- | --- |
| Base técnica | 9 | Regras isoladas da interface, conteúdo em dados, simulador, testes |
| Arte dos gatos | 8 | Persa coroado, Siamês ninja e Sphynx aviador são memoráveis |
| Clareza do duelo | 7 | Prévia de ataque com caveira e alvos bloqueados são de jogo pronto |
| Profundidade do duelo | 5 | Jogar bem faz diferença, mas faltam combinações |
| Run (rota e draft) | 3 | Quatro caminhos possíveis, sempre os mesmos inimigos |
| Breed e meta | 4 | Economia bem montada, com uma recompensa pouco interessante |
| Interface fora do duelo | 4 | Funcional, com cara de ferramenta |
| Identidade e apelo comercial | 3 | Falta o gancho de uma frase |

## 2. O mercado mudou

**Mewgenics saiu em 10 de fevereiro de 2026.** É um roguelike de criar gatos, com combate por turnos, e passou de [1 milhão de cópias em cerca de uma semana](https://www.gameinformer.com/2026/02/17/mewgenics-hits-1-million-copies-sold). Todo jogador, streamer e jornalista vai fazer a comparação. O GDD precisa tratar disso.

- **A favor:** o público para "criar gatos e lutar com eles" existe e é grande.
- **Contra:** "roguelike de breed de gatos" deixou de ser um gancho seu.

As críticas a ele mostram o espaço livre:

| Crítica ao Mewgenics | Resposta do Chaoscats |
| --- | --- |
| Uma run pode levar [até duas horas](https://punishedbacklog.com/mewgenics-review/) | Run de 20 a 30 minutos |
| Ensina a tratar os gatos como [descartáveis](https://punishedbacklog.com/mewgenics-review/) | Nenhum gato morre nem é perdido |
| Gestão da casa [desajeitada](https://www.gameinformer.com/review/mewgenics/a-tale-of-two-kitties) | Breed claro, com chances à vista (já existe) |
| Informação de breed [escondida no começo](https://www.eneba.com/hub/?p=66143) | Prévia e árvore genealógica legíveis |

**O nicho está lotado.** Um [levantamento de setembro de 2026](https://www.steampageanalyzer.com/niches/roguelike-deckbuilder) contou 316 roguelike deckbuilders lançados no ano até ali, contra 224 em todo 2025, e mais 905 páginas ainda não lançadas. Entre os lançados de 2024 a meados de 2025, 38% chegaram a 100 avaliações e 7,8% a 1.000. Competente não basta.

**Posicionamento sugerido:**

> *Crie uma família de gatos com manias herdadas, monte o time mais caótico do bairro e vença campeonatos em 25 minutos. Nenhum gato se machuca de verdade.*

## 3. O que as medições mostram

Runs com 12 gatos escolhidos entre 18 sorteados. "Planejador" é um jogador simulado que testa 20 sequências por turno. Ele não é um humano, então leia as diferenças, não os valores absolutos.

| Pergunta | Resultado | Leitura |
| --- | --- | --- |
| Jogar bem importa? | Contra a elite: ao acaso 4%, IA simples 37%, planejador 75% | **Sim.** O duelo merece ser mantido |
| O draft importa? | Vitória na run (planejador, ±6 pontos): sem nenhuma carta **30%**, pegando Espíritos **27%**, ao acaso **18%** | **Quase não ajuda, e pode atrapalhar.** É o coração do gênero |
| O IV importa? | Pegando Espíritos: gatos sorteados **27%**, gatos 5/5 **81%** | **Decide a run.** Contraria o pilar 4 |
| Há escolha no ataque? | Só em 38% dos turnos há mais de um alvo | Muitos turnos se jogam sozinhos |
| Os duelos variam? | Você vê 10,6 das 12 cartas por duelo | Quase o baralho todo, sempre |

Problemas que aparecem lendo as regras:

1. **O primeiro turno de quem começa é vazio.** Ele tem 1 de energia e nenhuma raça custa menos de 2. O jogo abre mostrando "SEM JOGADAS".
2. **Não existem combinações.** Nenhum gato se importa com outro gato, com a raça vizinha ou com a posição.
3. **O mapa tem duas escolhas:** na camada 2 e na camada 4. São 4 inimigos no total e os Irmãos Pimenta podem aparecer duas vezes na mesma run.
4. **Nada é carregado entre duelos.** Vencer com 1 ou 20 de HP dá no mesmo, e o descanso não descansa nada: é um draft pior.
5. **O draft não pode ser recusado**, embora carta fraca dilua um deck bom.
6. **A progressão termina em parede:** os níveis 4 e 5 de Prestígio estão desligados, e com eles as áreas 5 e 6.

## 4. As mudanças que transformam o jogo

Em ordem de importância. As três primeiras são o centro da proposta.

### 4.1 Manias: o gato passa a ser único pelo que faz

Cada gato nasce com uma **mania**, um comportamento de gato que altera uma regra. As manias são herdadas no breed.

| Mania | Efeito (exemplo, a testar) |
| --- | --- |
| Derruba-copos | Ao entrar, causa 1 de dano ao gato inimigo da frente |
| Carente | +2 ATK se tiver vizinhos dos dois lados |
| Antissocial | +2 ATK e +2 HP se não tiver vizinhos |
| Dorminhoco | Não ataca no primeiro turno possível; depois ataca com +3 |
| Ladrão de sachê | Ao derrotar um gato, você compra 1 carta |
| Ciumento | Ganha +1 ATK sempre que outro aliado é curado |
| Sete vidas | Uma vez por duelo, volta com 1 HP |
| Zoomies | Ao fim do turno, pula para outro slot e dá +1 ATK aos novos vizinhos |

- **Herança:** 45% da mãe, 45% do pai, 10% mania nova. A Ração Escolha passa a fixar a mania.
- **Meta de longo prazo:** gatos raros com duas manias. O jogador caça combinações, e não o 5/5.
- **Por que resolve:** o breed vira construção de deck, cada gato ganha uma história, e a mesma regra alimenta combate, coleção e marketing.
- **Custo:** muita regra e teste, pouca arte (um ícone por mania). Comece com 12.

### 4.2 Vizinhança: os 5 slots passam a importar

Hoje a posição é irrelevante. Com vizinhos e "o gato da frente", cada carta jogada vira duas decisões: o quê e onde. É fácil de explicar, fácil de ver, combina com gatos (uns se amam, outros se odeiam) e multiplica o valor das manias.

### 4.3 Vida do Líder carregada entre duelos

- O HP do Líder persiste na run. O **descanso** passa a curar ou melhorar uma carta.
- A elite vira um risco real, e cartas de cura ganham função.
- É a mudança mais barata com maior efeito sobre a run. Exige rebalancear os inimigos e deve subir junto a chance de cura.

### 4.4 IV menor, gatos medianos relevantes

Reduzir o bônus máximo, por exemplo de +2 ATK / +4 HP para **+1 ATK / +2 HP**, e deixar as manias ocuparem o espaço. Meta: um time 5/5 deve ter vantagem de 15 a 20 pontos na run, não 54.

### 4.5 Draft que constrói

- **Permitir pular** em troca de moeda da run.
- **Trocar ou melhorar**, em vez de só acrescentar: remover carta, melhorar um Espírito, dar uma **coleira** a um gato.
- **Coleiras:** itens passivos da run, equivalentes às relíquias do Slay the Spire. "Coleira com guizo: o primeiro gato de cada turno custa 1 a menos." São baratas de produzir e mudam a run inteira.
- **Ofertas que conversam com o deck:** uma das três opções combina com uma mania que você já tem.

### 4.6 Mapa sorteado, com promessa visível

- Gerar o mapa a cada run: 9 a 10 camadas, 2 a 4 nós por camada, com ligações de verdade. Hoje todo nó leva a todos.
- Mostrar a recompensa no nó: "coleira", "gato: Persa fêmea", "remover carta".
- **Eventos de gato** com escolha: a caixa de papelão misteriosa, o aspirador ligado, o vizinho que alimenta seus gatos.
- **Nó de gato:** mostrar o gato e a mania antes. Desviar da rota por *aquele* gato é a melhor ligação possível entre run e criatório.

### 4.7 Aposta opcional: a Hora do Caos

O nome promete caos e o jogo é comportado. Ideia: um medidor compartilhado sobe a cada ataque e derrota. Ao encher, acontece um evento **já anunciado desde o início do duelo**, como "três da manhã: todos os gatos trocam de lugar" ou "alguém abriu um sachê: todos ganham +2 ATK neste turno". Por ser previsível, os dois lados podem se preparar.

Pode ser a assinatura do jogo ou só ruído. **Prototipar depois das manias e descartar sem pena se não divertir.**

### 4.8 Ajustes menores de regra

- Resolver o primeiro turno vazio: começar com 2 de energia e compensar de outra forma, ou criar gatos de custo 1.
- Testar um deck de **8 gatos + 4 truques básicos**. É mais fácil se apegar a 8 gatos do que a 12, e o jogador teria efeitos desde o primeiro duelo.
- Custos de 1 a 5 entre as raças. Hoje todas custam 2 ou 3 e o fim do duelo perde peso.
- IA com intenções e estilos: um rival que protege, outro que corre para o Líder. Cada chefe precisa mudar **uma regra que afete suas decisões**. Curar 1 HP por turno apenas alonga o duelo.

## 5. Arte e identidade visual

**Mantenha:** os gatos de batalha, os sprites pacatos, o quintal, os Espíritos imponentes.

| Problema visto | Sugestão |
| --- | --- |
| O menu mostra duas pessoas e **nenhum gato** | Quintal vivo como fundo, com os gatos do próprio save e o logotipo |
| São dois jogos: quintal quente e claro, resto azul-escuro com estrelas | Levar o quintal para dentro: madeira, papel, tecido. Duelo sobre um tapete ou muro à noite |
| O quintal inicial parece um terreno interditado, com seis placas, e os gatos se amontoam num canto | Mostrar só a próxima área; o resto como mato natural. Dar mais espaço inicial |
| Texto quase todo em fonte larga e pesada, muitas vezes em maiúsculas | Fonte de título só para títulos e uma fonte pixel leve para leitura |
| A coleção parece uma planilha | Grade de cartas com o gato grande, mania em destaque, detalhes ao selecionar |
| Todos os gatos da raça são idênticos | **Pelagens variadas.** Prioridade alta: "meu gato é único" precisa ser visível |
| Retratos em estilo anime, diferentes dos gatos | Redesenhar na proporção e no contorno dos gatos |
| Textos cortados: "PROTEGIDO POR PR.", "Trovão Ama.", "cada uma com u." | Corrigir já |

**Arte por IA.** A Steam exige declarar [conteúdo gerado que o jogador vê](https://www.pcgamer.com/software/ai/steam-updates-ai-disclosure-form-to-specify-that-its-focused-on-ai-generated-content-that-is-consumed-by-players-not-efficiency-tools-used-behind-the-scenes/), e o projeto já registra isso. Não achei dado confiável sobre o efeito nas avaliações, mas há risco de rejeição num público que valoriza arte. Se houver orçamento para uma só contratação, use em **capa da Steam, logotipo e retratos dos rivais**: é o que decide o clique. Confirme também os termos comerciais do Pixellab, pendência antiga do PLAN.

**Nome.** "Chaoscats" fica perto de [Chaotic Cats](https://steambase.io/games/chaotic-cats/info) e [Chaos Cat Pool](https://steambase.io/games/chaos-cat-pool/info), ambos na Steam. Não achei outro jogo com o nome exato, mas a busca vai confundir. Decida antes de abrir a página, com um subtítulo forte ou outro nome.

## 6. Fluxo e experiência

**Primeira sessão ideal:**

1. O jogo abre no quintal, com **três gatos**, e pede para você dar nome a um deles.
2. O duelo começa em menos de 60 segundos, com mão montada para ensinar uma ideia por vez.
3. Vitória, primeiro draft, primeiro gato encontrado pelo caminho.
4. Ao voltar, o quintal mudou: o gato novo está lá e um filhote já está a caminho.

Hoje não há tutorial, e o jogador recebe 12 gatos sem história de uma vez.

**Outros ajustes:**

- **Menos telas:** clicar no casal abre o breed, na placa abre a compra, no gato abre a ficha. A lateral fica só com "Iniciar run" e "Coleção".
- **Duelo:** recolher o registro lateral num botão e usar o espaço para cartas maiores.
- **Remover do jogador:** número da seed, "camada 3/6", "sem efeito ao entrar", controles de som no menu.
- **Vocabulário:** trocar "breed" por "ninhada" ou "namoro" e "run" por "campeonato". Dá tom ao jogo.
- **Fim da run:** mostrar o gato destaque, a jogada que decidiu e como a derrota aproximou da próxima meta.
- **Cerimônia de nascimento:** é o seu momento de abrir pacote. Um filhote por vez, com a mania por último.
- **Rivais que lembram:** falas curtas que citam o gato que os derrotou, pelo nome. Texto barato e memorável.

## 7. O que eu não faria agora

- **Ligas 2 e 3, raças híbridas e mais decoração.** Multiplicam um núcleo que ainda vai mudar.
- **Pressão (dificuldade crescente).** Só faz sentido depois de reduzir o peso do IV.
- **Mais ajuste fino na economia.** Os números vão mudar com as manias.
- **Trocar de motor.** O pygame dá conta deste jogo. Reveja só se controle, Steam Deck ou integração com a Steam falharem no teste da etapa 2.
- **Versão web como produto.** Primeira abertura de cerca de 40 segundos. Use, no máximo, para testes.
- **PvP, celular e consoles.**

## 8. Plano por etapas

Cada etapa termina num portão com critério de continuar ou mudar de rumo.

### Etapa 0: limpeza rápida

Primeiro turno vazio, textos cortados, seed escondida, menu sem painel de som, draft com opção de pular.
**Portão:** você joga e nada parece "de teste".

### Etapa 1: protótipo da diversão (a mais importante)

12 manias, vizinhança, HP persistente, IV reduzido, 8 coleiras e mapa sorteado simples. **Sem arte nova**, só ícones provisórios.
**Portão:** 5 a 8 pessoas de fora jogam, sem ajuda.

- Pelo menos metade começa outra run sem ninguém pedir.
- Conseguem descrever um gato pelo que ele faz ("minha gata que derruba copos").
- Na simulação, um bom draft vale pelo menos 15 pontos de vitória.

**Se falhar, não siga para o conteúdo.** Mude o núcleo de novo; aqui ainda é barato.

### Etapa 2: fatia vertical, que também é a demo

Uma liga com qualidade final: 6 a 8 inimigos, 2 chefes possíveis, 20 manias, 15 coleiras, 8 eventos, pelagens variadas, tutorial, menu e telas novas, inglês e português, controle e Steam Deck.
**Portão:** uma gravação de 30 segundos convence alguém que nunca viu o jogo.

*Atenção:* há centenas de textos fixos no código de `ui/` e nenhum suporte a controle. Extrair os textos antes de refazer as telas evita trabalho dobrado.

### Etapa 3: página e público

Capa e trailer, página da Steam, demo pública, vídeos curtos dos gatos. O Next Fest só pode ser usado [uma vez por jogo](https://games.gg/news/steam-next-fest-2027-developer-preparation/), e um especialista do setor recomenda chegar com [2.000 ou mais listas de desejos](https://howtomarketagame.com/2026/04/13/making-sense-of-the-february-2026-steam-next-fest/) e a demo lançada há mais de um mês. **Fevereiro de 2027 é cedo demais.**
**Portão:** se a página não atrair interesse, troque capa, nome ou gancho antes de produzir mais conteúdo.

### Etapa 4: conteúdo da versão 1.0

| Conteúdo | Hoje | Meta 1.0 |
| --- | --- | --- |
| Ligas | 1 | 3 |
| Raças | 5 | 8 a 10 |
| Manias | 0 | 30 a 35 |
| Efeitos e Espíritos | 16 | 40 a 50 |
| Coleiras | 0 | 30 |
| Inimigos comuns e elites | 3 | 12 a 15 |
| Chefes | 1 | 6 |
| Eventos | 0 | 20 |
| Níveis de dificuldade | 0 | 8 a 10 |

### Etapa 5: lançamento

Conquistas, salvamento na nuvem, teste em máquinas variadas, correções e última rodada de balanceamento.

**Preço:** mire **US$ 9,99 a 14,99**, conforme o conteúdo final. No levantamento do nicho, a faixa de 10 a 14,99 teve mediana de 97 avaliações, contra 45 na faixa de 5 a 9,99. Isso reflete também o tamanho dos jogos: subir o preço não faz vender mais.

## 9. Riscos principais

| Risco | Como reduzir |
| --- | --- |
| Ser visto como "Mewgenics menor" | Vender o oposto: curto, carinhoso, transparente. Nunca imitar o humor dele |
| Manias virarem excesso de regra | Uma por gato, uma frase cada, sempre com ícone |
| Produzir muito sem validar com gente de fora | Portão da etapa 1 é obrigatório. Até aqui, os portões registrados foram só seus |
| Polir o que será refeito | Congelar arte e telas novas até a etapa 1 passar |
| Combinações quebradas | O simulador já existe: medir cada mania e cada par |

## 10. Decisões para o Renatho

1. **Direção:** o diferencial passa a ser manias herdadas, no lugar da caça ao IV perfeito?
2. **Posição:** vizinhança entra no combate? (recomendado)
3. **HP do Líder persistente** na run? Substitui a regra atual de recomeçar do zero. (recomendado)
4. **Deck** de 12 gatos ou teste com 8 gatos + 4 truques? (recomendo testar)
5. **Hora do Caos:** prototipar depois das manias?
6. **10b em pausa** até o portão da etapa 1? (recomendado)
7. **Nome:** manter, acrescentar subtítulo ou trocar?
8. **Arte:** há orçamento para um artista na capa, no logotipo e nos retratos?

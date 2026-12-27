# Chaoscats: plano da demo para o itch.io (2026-12-26)

Status: **decisões 1 a 6 aprovadas pelo Renatho em 2026-12-26** (voz por IA na primeira versão). Nada foi implementado e o GDD não mudou. Continua `2026-12-24-visao-e-evolucao.md`.

## 1. Decisão, como se fosse dinheiro meu

**Eu investiria na demo, com o escopo congelado.** O combate já é bom, e agora o que separa o jogo de um produto profissional é apresentação, primeira sessão e função para o quintal. Nenhuma raça, liga ou sistema de moeda novo entra antes disso.

A demo promete uma coisa só: **em cerca de 30 minutos, a pessoa vence um torneio, cria um gato só dela e quer voltar para usá-lo.** O que não ajuda essa promessa fica de fora.

Três apostas, em ordem:

1. **Duelo com cara de show:** rival com rosto e voz, golpe com peso, música que cresce.
2. **"A Primeira Noite":** uma abertura jogável que substitui as caixas de texto.
3. **Quintal que decide duelos:** gatos que convivem criam laços, e laços valem no combate.

## 2. O que encontrei

Renderizei 28 telas da versão atual, capturei um golpe quadro a quadro e simulei 200 primeiras sessões com um jogador simples. **Não joguei com mouse e som.** Tempos e sensação precisam da sua confirmação.

| Achado | Evidência | Consequência |
| --- | --- | --- |
| **A Estreia derrota o novato** | O jogador simples vence 27% das Estreias e perde o 1º duelo em 26% das vezes. A meta de 70% foi medida com a IA que planeja | Quem ainda está aprendendo provavelmente perde antes de ver breed e loja |
| **O tutorial pode abrir sem jogada** | Quando o jogador começa, 17% dos primeiros turnos não têm nada a jogar. A captura do tutorial caiu nesse caso | A primeira lição é "passe o turno" |
| **O filhote chega tarde** | Breed leva 2 runs e crescer leva mais 2. O filhote do primeiro casal só entra no deck por volta da 6ª run | Numa demo, quase ninguém verá o diferencial do jogo |
| **A Liga repete rivais** | São 6 duelos por Liga, em média, com só 2 rivais comuns. Em 64% dos caminhos sorteados, o mesmo rival aparece 3 vezes ou mais | Esta é a maior fonte de monotonia, e efeito visual não a resolve |
| **Metade do duelo é assistir** | Sem contar o tempo de pensar, cerca de 65% da animação é turno do rival, por volta de 5 s por turno | O turno dele precisa ser espetáculo ou ser curto |
| **O golpe não tem peso** | O impacto é um clarão branco. "-7", "-2 ATK", "Sete vidas" e "Territorial" se empilham sobre os gatos por mais de meio segundo | O melhor momento do jogo fica ilegível |
| **O rival quase não existe** | Retrato minúsculo, cortado no alto da tela. As falas só aparecem no fim do duelo | Falta alguém para vencer |
| **Texto demais** | Palavras na tela: Progresso 161, Coleção 125, Loja 118, draft e adoção com tutorial 113, Breed 98 | Parece planilha. Só o quintal parece jogo |

## 3. O que copiar das referências

**Minami Lane** ([Steam](https://store.steampowered.com/app/2678990/Minami_Lane/)), pelas telas da loja:

- O mundo nunca some. Os menus são cartões claros **sobre** a rua.
- Estado do jogo em ícone + número nos cantos. Um único botão grande: "Start day".
- Quem ensina é um personagem, com uma frase curta por vez.
- Clica-se na loja para mexer na loja. O lugar é o menu.

**Neuroflip** ([Steam](https://store.steampowered.com/app/5372430/Neuroflip/), [itch.io](https://sembask.itch.io/neuroflip)):

- O fundo se move e muda de cor conforme o chefe.
- O multiplicador de combo fica grande e visível. O jogador vê a própria sequência crescer.
- Cada chefe quebra uma regra: um embaralha as cartas, outro as esconde.
- O mapa da run é uma tira pequena no topo, sempre à vista.

**Atenção:** a adrenalina do Neuroflip vem também do relógio e do combo, não só dos efeitos. Um duelo de turnos não precisa de relógio, mas precisa de **escalada**: cada turno tem de parecer maior que o anterior.

## 4. Duelo: adrenalina sem perder clareza

### 4.1 Refazer o palco

- **Tirar o Registro da tela** (vira um botão) e dar a coluna esquerda ao rival, grande, da cintura para cima.
- **4 expressões por rival:** normal, provocando, atingido, desesperado (Líder com 30% de vida ou menos).
- **Um cenário por lugar:** beco com muro e lixeiras, telhado, clube da Berenice, salão da Fifi. Uma plateia de gatos no muro reage aos golpes.
- **Tirar os rótulos sobre os gatos.** "Já atacou" vira gato sentado e apagado; "Dormindo", olhos fechados e Zzz; "Na caixa", uma caixa de verdade.

### 4.2 Golpes com peso

| Nível | Quando | O que acontece |
| --- | --- | --- |
| Leve | até 2 de dano | patada rápida, som seco |
| Médio | 3 a 4 | recuo antes do bote, risco de garra, poeira |
| Forte | 5 ou mais | pausa maior, tela treme, o alvo é empurrado, a plateia reage |
| Final | derrota o Líder | câmera lenta, música corta, golpe, explosão, vitória |

- **Um número por vez.** Dano primeiro; mania 0,2 s depois e **fora** do gato.
- **Cada raça ataca do seu jeito:** Siamês some e aparece, Maine Coon usa a espada, Persa bate com o escudo, Sphynx mergulha, Vira-lata dá patada.
- **Mania é gag visual, não etiqueta:** Derruba-copos derruba um copo na cabeça do gato da frente. É isso que rende GIF.
- **Sequência no turno:** cada derrota seguida sobe o tom do som e mostra "DUPLO!", "TRIPLO!". É só visual, sem mudar regra.
- **Turno do rival:** alvo de 3 s. Golpes pequenos se encadeiam; só os grandes param o jogo.

### 4.3 Voz: sim, com uma regra

Sua ideia é a melhor da lista, porque dá personalidade gastando pouco. O risco é repetição: fala completa a cada carta irrita no terceiro duelo.

**Recomendo interjeições gravadas ("Rá!", "Ai, meu bigode!") com balão de até 6 palavras.** Fala inteira só na entrada e na derrota.

| Momento | Frequência |
| --- | --- |
| Entrada no duelo | sempre, frase inteira |
| Joga carta forte | cerca de 1 em 3 |
| Sofre golpe forte no Líder | sempre |
| Perde um gato | cerca de 1 em 3 |
| Líder em perigo | uma vez por duelo |
| Vai dar o golpe final | sempre |
| Vitória ou derrota | sempre, frase inteira |

- No máximo **uma voz por turno**, sem repetir a última. A música abaixa enquanto ele fala.
- Conta da demo: 6 rivais × 7 momentos × 2 variações = **84 gravações curtas**. Comece só pelo Tonho, com 14.
- **Prefira gente de verdade**, você e amigos, com texto em papel e celular num quarto silencioso. Voz amadora com graça combina com o jogo. Voz por IA funciona como teste.
- Seus gatos também falam: um miado próprio por raça ao entrar, atacar e cair.

### 4.4 Música que acompanha

Hoje há uma faixa por duelo, do começo ao fim. Troque por **3 camadas da mesma música tocando juntas**: base, percussão a partir do 3º turno e tensão quando um Líder está em perigo. Precisa ser testado cedo no navegador, onde o áudio é mais frágil.

### 4.5 Rivais que mudam o duelo

A regra da Fifi (curar 1 por turno) só alonga a luta. Regras que pedem reação:

- **Tonho:** azarado. Uma vez por duelo a própria carta dele falha, com cena cômica. Bom primeiro rival.
- **Irmãos Pimenta:** alternam, e um ícone avisa: num turno o ATK sobe, no outro o HP.
- **Berenice:** a matilha. Gatos dela com vizinho têm +1 ATK. Quebre a fila.
- **Fifi:** "Hora da Escova". Avisa um turno antes qual espaço seu vai cobrir de espuma; o gato ali não ataca. Você pode se reposicionar pelo que joga.

## 5. A Liga como campeonato

- **5 paradas, não 8**, e **nenhum rival repetido**. São os 4 atuais mais **2 rivais comuns novos**.
- **Antes do duelo, uma tela "VS"** de 1,5 s: dois rostos, dois nomes, uma provocação. Pode pular.
- **O mapa vira uma rua** vista de cima: beco, telhado, praça, clube, salão. O seu gato anda até a parada. O nó mostra só ícone do rival e do prêmio.
- **A plateia cresce** a cada parada. Na final, confete, faixa e locutor.
- **Troféu físico:** vencer a Fifi põe uma taça no quintal, e os gatos dormem em cima.
- **Derrota rápida e gentil:** retrato do rival zombando, o que você ganhou e **"Revanche"** em um clique.

## 6. Quintal: hoje ele é dispensável, e você tem razão

Tudo que ele faz (breed, loja, deck) funcionaria numa lista. Os gatos passeiam, mas **nada do que acontece ali muda um duelo, e nada do duelo volta para ali.** Decoração não resolve isso.

### 6.1 Proposta central: laços

> Gatos que descansam juntos viram uma dupla. Quando ficam **lado a lado no duelo**, a dupla se ajuda.

1. O quintal tem **3 cantinhos** na demo: cama, caixa de papelão e muro ao sol. Cada um comporta 2 gatos.
2. Entre torneios, você **arrasta** gatos para os cantinhos.
3. Na volta do torneio, uma cena curta mostra o que houve: dormiram abraçados, brigaram pela caixa, roubaram sachê.
4. Dois torneios no mesmo cantinho formam um **laço**, visto como um fio de coração entre eles.
5. No duelo, a dupla vizinha recebe um bônus do cantinho:

| Cantinho | Laço | Efeito (a testar) |
| --- | --- | --- |
| Cama | Dengo | no fim do turno, o mais ferido da dupla cura 1 |
| Caixa | Cúmplices | quem entra ao lado da dupla ganha +1 ATK no turno |
| Muro ao sol | Rivais | quando um derrota um gato, o outro ganha +1 ATK |

- Cada gato tem **um laço por vez**. Assim o quintal vira montagem de time.
- Casal com laço gera ninhada com **chance maior de herdar mania**. Laço, breed e vizinhança passam a ser um sistema só.
- **Por que funciona:** usa a vizinhança, que já existe, e cria apego. Perder a metade de uma dupla dói.

**Teste de corte:** se, depois do protótipo, os testadores não mencionarem os laços sem você perguntar, encolha o quintal para uma tela de coleção e gaste a energia no duelo. Eu cortaria sem pena.

### 6.2 O lugar é o menu

A barra lateral some. Cada função mora num objeto:

| Objeto | Função |
| --- | --- |
| Caixa de transporte com 8 lugares | deck: arraste gatos para dentro |
| Portão com cartaz | começar torneio |
| Cama de coração | breed |
| Barraquinha do seu Zé | loja |
| Casa do criador | melhorias de vida |
| Cesta tremendo | ninhada: clique e os filhotes saem um a um |
| Gato miando no portão | adoção |

### 6.3 Breed como momento

- **Tela com dois gatos grandes** e a silhueta do filhote no meio. No lugar da tabela de chances: duas raças e "pode puxar" com 3 ícones de mania.
- **Nascimento é evento:** a cesta treme, sai pelagem, depois mania, depois nome sugerido.
- **Tempo na demo: 1 torneio para nascer e 1 para crescer** (hoje 2 e 2). A primeira ninhada nasce na hora.
- **Variação de pelagem** por gato. É o maior ganho de apego por imagem produzida.
- O quintal inicial mostra **só a próxima área**. Hoje, seis placas cobrem quase tudo.

## 7. Tutorial: "A Primeira Noite"

Você está certo sobre guiar até a primeira vitória. Mudo um ponto: **mostrar o jogo inteiro, mas uma peça por vez, cada uma no momento em que resolve um problema.** Tudo no início ninguém guarda.

NOVO JOGO vai **direto para a ação**, sem quintal e sem menu. Tempos são metas.

| # | Cena | O jogador faz | Aprende |
| --- | --- | --- | --- |
| 1 | Beco à noite. Tonho provoca. Um vira-lata pula para o seu lado (20 s) | clica no gato e dá o nome | este gato é meu |
| 2 | **Duelo 1, roteirizado** (90 s): cartas fixas, impossível perder | arrasta o gato, passa, ataca, vence | energia, jogar, atacar |
| 3 | Tonho entrega um truque, contrariado | escolhe 1 de 2 | reforço |
| 4 | **Duelo 2** (2 min): dois gatos que combinam na mão | põe um ao lado do outro e vê o bônus | vizinho e mania |
| 5 | **Final: Irmãos Pimenta** (3 min), duelo real | vence. Se perder, revanche na hora, com +5 de vida | tudo junto |
| 6 | Festa, taça e manhã no quintal | põe a taça no gramado | o quintal é a casa |
| 7 | Uma gata espera no portão | adota | adoção |
| 8 | Ela e o seu vira-lata deitam na mesma cama | assiste à **primeira ninhada nascer** e nomeia um filhote | laço e breed |
| 9 | Seu Zé chega com a barraquinha. O prêmio paga a compra | compra a 1ª melhoria de vida | loja |
| 10 | O cartaz da Liga cai no portão, com o rosto da Fifi | escolhe: jogar já ou explorar | objetivo |

Regras de construção:

- **Sem botão ENTENDI.** A lição avança quando o jogador faz a ação.
- Até **8 palavras** por fala, ditas por um personagem. Uma mão mostra o arrasto; o resto escurece.
- Botões e números **só aparecem depois de ensinados**.
- Pular fica no menu de pausa e entrega os mesmos prêmios.
- Meta total: 10 a 12 minutos. O filhote cresce durante o primeiro torneio da Liga.

## 8. Menos texto, uma identidade

**Uma direção só: quintal de dia, beco à noite.** Madeira, papel e tecido em todos os menus. Sai o azul-marinho com bordas douradas.

**Limites:** 25 palavras em tela comum, 40 em tela de escolha. O resto aparece ao passar o mouse.

| Tela | Hoje | Vira |
| --- | --- | --- |
| Menu | 2 pessoas, 4 botões, nenhum gato | quintal vivo com gatos do save, logotipo desenhado, JOGAR grande |
| Coleção | tabela de 7 colunas | mural de fotos dos gatos; clicar abre a ficha |
| Progresso | 161 palavras | parede com 6 molduras; as vazias mostram silhueta |
| Loja | lista com preço, exigência e estado | itens na barraca, com etiqueta de preço |
| Draft | 3 cartas com parágrafo | carta grande, ícone + número e uma linha |
| Adoção | 3 fichas técnicas | gato no portão, mania e raça; números no mouse |
| Fim de run | relatório | moedas caindo no pote, cena dos gatos voltando |

- **IV some da vista principal** e vira uma medalha: bronze, prata ou ouro. Os números ficam na ficha.
- **Palavras do jogador:** breed → ninhada, run → torneio, draft → reforço, HP → vida, deck → time.
- Todo ícone precisa ser entendido sem legenda por 4 de 5 pessoas. Se não for, a palavra fica.

## 9. itch.io

- **O navegador é a porta principal**, com o .exe ao lado. Um desenvolvedor relatou [cerca de 10 vezes mais partidas no navegador](https://itch.io/t/4101149/understanding-the-difference-between-play-in-browser-and-download); é relato, não estudo.
- **Risco alto:** a primeira abertura web levou cerca de 40 s (relatório T11.0) e o áudio nunca foi ouvido no navegador. Meta: até 15 s, com gato animado na carga e "clique para começar", que também libera o som.
- **Você só estreia uma vez.** O itch põe a página no topo dos recentes [apenas na primeira publicação](https://itch.io/docs/creators/quality-guidelines). Teste antes em modo restrito.
- **Declare o uso de IA.** O [campo do itch](https://itch.io/t/4309690/generative-ai-disclosure-tagging) pergunta por gráficos, som, texto e código. A arte do Pixellab já entra. A exigência estrita é para pacotes de assets, mas eu declararia tudo: transparência custa menos que ser descoberto.
- **Português e inglês.** Só português limita muito o público do itch.
- **Página:** capa com um gato e o logotipo, 3 GIFs (golpe final, mania engraçada, filhote nascendo), 5 imagens, 4 linhas de texto.
- **Fim da demo:** tela com a taça, o seu gato favorito e um botão de opinião com 3 perguntas.
- **Expectativa:** o itch não traz público sozinho. O [anúncio da demo do Neuroflip](https://itch.io/t/7085650/hi-everyone-i-just-released-the-free-demo-of-neuroflip-a-memory-roguelike-played-with-crayon-drawn-cards) no fórum tinha 74 visualizações em 79 dias. Quem traz são os GIFs que você postar.

## 10. Plano por etapas

Cada etapa termina com você jogando. Pode ser entregue a uma sessão com modelo menor, **uma etapa por vez, com especificação própria**.

| Etapa | Entrega | Pronta quando |
| --- | --- | --- |
| **A. Um duelo perfeito** | só o Tonho: palco novo, 4 expressões, 14 vozes, 4 níveis de golpe, música em 3 camadas, teste de áudio no navegador | você e 3 pessoas jogam e alguém pede outro duelo sem convite |
| **B. A Primeira Noite** | cenas 1 a 6 roteirizadas | 5 de 5 novatos vencem a final sem ajuda sua |
| **C. Laços em rascunho** | 3 cantinhos e o bônus, sem arte nova; medir no simulador | passa no teste de corte da seção 6.1 |
| **D. Quintal como menu** | objetos clicáveis, nascimento, cenas 7 a 10, breed 1+1 | ninguém pergunta "onde clico?" |
| **E. Liga curta** | 5 paradas, 2 rivais novos, regras dos chefes, tela VS, vozes restantes | nenhum rival repetido; metas de dificuldade medidas de novo |
| **F. Varredura visual** | seção 8 em todas as telas, inglês | nenhuma tela passa do limite de palavras |
| **G. Lançamento** | carga web, página, GIFs, teste restrito com 5 a 8 pessoas | nenhum travamento; save sobrevive a recarregar |

**A vem primeiro porque define o padrão de qualidade.** Polir tudo um pouco ao mesmo tempo deixa tudo mediano. As outras telas copiam o que A provar.

**Mudança na medição:** a Estreia passa a ter meta com o jogador **simples** (90% de vitória na primeira noite, contando revanche). O planejador continua medindo a Liga.

### Fora da demo

Ligas 2 e 3, raças novas, Prestígio acima de 2, ração Escolha, decoração, Hora do Caos, conquistas, celular. Se já existe e não aparece na promessa da seção 1, **esconda**.

### Metas para decidir a Steam depois (chutes meus, para ajustar)

- 7 de 10 pessoas terminam A Primeira Noite.
- 5 de 10 começam a Liga na mesma sessão.
- 3 de 10 voltam outro dia.

Abaixo disso, conserte a demo antes de abrir a página da Steam.

## 11. Riscos

| Risco | Resposta |
| --- | --- |
| Efeito demais esconde a jogada | um número por vez; opção de reduzir tremor e clarões |
| Laços confundem o novato | só entram na cena 8, depois da primeira vitória |
| Expressões e cenários inconsistentes por IA | aprovar o Tonho inteiro antes de gerar os outros |
| Voz irrita | volume próprio e limite de uma por turno |
| Navegador não aguenta efeitos e camadas | testar na etapa A, não na G |

## 12. Decisões suas

1. **Laços** entre gatos, com bônus no duelo? *Recomendo sim, como rascunho com teste de corte.*
2. **Voz:** interjeição gravada por pessoas, com balão? *Recomendo sim.*
3. **Liga com 5 paradas** e 2 rivais novos? *Recomendo sim.*
4. **Breed 1+1 na demo**, primeira ninhada na hora? *Recomendo sim.*
5. **Regras novas dos rivais** (seção 4.5)? *Recomendo sim, medindo antes.*
6. **Inglês na demo?** *Recomendo sim.*

As decisões 1, 3, 4 e 5 mudam regras do GDD, que só você edita.

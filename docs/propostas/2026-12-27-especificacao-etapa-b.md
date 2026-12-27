# Etapa B: A Primeira Noite (cenas 1 a 6)

Status: **aguarda o OK do Renatho** (decisões D1 a D4). Nada implementado. O GDD não muda por aqui.
Base: `2026-12-26-demo-itch-polimento.md`, seções 7 e 10.

**Pronta quando:** 5 de 5 novatos vencem a final sem ajuda. Tempo total alvo: 7 a 9 minutos.

## 1. Decisões suas

| # | Decisão | Recomendo |
| --- | --- | --- |
| D1 | A Primeira Noite **substitui a Estreia** (NOVO JOGO vai direto para o beco, sem mapa e sem quintal) | sim: duas aberturas seguidas cansam |
| D2 | Na noite o time é **fixo**. O vira-lata que o jogador nomeia entra no lugar de um dos 12 gatos iniciais e fica para sempre | sim: o total não muda e o primeiro gato é dele |
| D3 | Perdeu a final: **revanche na hora, com +5 de vida** (somando a cada derrota). Só nesta noite | sim |
| D4 | Os **Irmãos Pimenta ganham já na B** rosto grande, cenário, falas e **trilha própria** | sim: são a final da noite |

## 2. As seis cenas

Regras de todas: sem botão ENTENDI (a lição avança quando o jogador faz a ação); no máximo 8 palavras por fala; botões e números só aparecem depois de ensinados; "Pular" fica na pausa e entrega os mesmos prêmios.

| # | Cena | O jogador faz | O que fica na tela pela primeira vez |
| --- | --- | --- | --- |
| 1 | Beco à noite. Tonho provoca. Um vira-lata pula para o seu lado | clica no gato e dá o nome (vem um nome sugerido) | o gato e o campo do nome |
| 2 | Duelo 1, roteirizado | arrasta o gato, passa o turno, ataca, vence | energia, mão, vida, passar |
| 3 | Tonho entrega um truque, contrariado | escolhe 1 de 2: Arranhão Certeiro ou Lambida Curativa | a carta grande |
| 4 | Duelo 2 | põe um gato ao lado do outro e vê o bônus | mania e vizinho; o truque |
| 5 | Final no telhado: Irmãos Pimenta, duelo de verdade | vence; se perder, revanche | botão de Registro |
| 6 | Festa, taça e manhã no quintal | arrasta a taça para o gramado | o quintal |

Depois da cena 6, o jogo segue como hoje depois de vencer a Estreia (mesmos prêmios, marco "Rei do Beco" e adoção). As cenas 7 a 10 são da etapa D.

## 3. Os três duelos (números iniciais, a medir)

Nos três o jogador começa, sem dado de abertura.

| | Duelo 1 | Duelo 2 | Final |
| --- | --- | --- | --- |
| Rival | Tonho | Tonho | Irmãos Pimenta |
| Vida do rival | 6 | 8 | 10 |
| Ordem das cartas | fixa | fixa | sorteada |
| Turnos do rival | roteiro fixo | IA simples | IA simples |
| Meta de vitória (jogador simples) | 100% | 98% ou mais | 75% de primeira, 98% com até 2 revanches |
| Duração alvo | 90 s | 2 min | 3 min |

- **Duelo 1:** o jogador tem o vira-lata nomeado e mais 2 gatos sem mania. O rival põe gatos fracos e não ataca o Líder. Enquanto a lição espera uma ação, só essa ação funciona.
- **Duelo 2:** entra um Siamês com **Miado das três** (+2 ATK aos vizinhos ao entrar) e o truque escolhido. A mão inicial garante que o par esteja ali.
- **Final:** time fixo de 8 gatos e 4 cartas, incluindo os do duelo 2 e o truque escolhido. A regra de alternar ATK e HP dos Pimenta é da etapa E.

## 4. Som e cara de cada rival

**Regra nova (sua):** cada rival tem a própria trilha, com a personalidade dele, em 3 camadas como a do Tonho.

| Rival | Ideia da trilha | Etapa |
| --- | --- | --- |
| Tonho | perseguição no beco com swing | pronta e aprovada |
| Irmãos Pimenta | rápida, dois instrumentos que se atropelam, um respondendo ao outro | B |
| Berenice, Fifi, 2 rivais novos | definir cada um na etapa E | E |

A trilha dos Pimenta segue o caminho da do Tonho: duas propostas geradas por script, você escolhe de ouvido, sem custo.

**Arte:** 4 expressões dos dois irmãos juntos, cenário de telhado, a cena 1, a taça e o gramado. Pixellab, dentro das gerações que sobraram (cerca de 1756).

**Falas (rascunho, para você ajustar antes de gerar no ElevenLabs):**

Tonho, novas, só desta noite:

| Arquivo | Fala |
| --- | --- |
| `noite_provoca` | Perdido, novato? O beco é meu! |
| `noite_gato` | Ei! Até gato você acha na rua?! |
| `noite_truque` | Toma. Não fui eu que dei. |
| `noite_revanche` | De novo? Gostei da sua teimosia. |

Irmãos Pimenta (1 e 2 são vozes diferentes):

| Momento | Fala 1 | Fala 2 |
| --- | --- | --- |
| entrada | 1: Chegou o lanche! 2: Meu lanche! | 1: Dois contra um. 2: Que justo! |
| carta_forte | 1: Olha essa! 2: Fui eu que pensei! | 2: Segura, novato! |
| golpe_no_lider | 1: Ai! Foi culpa sua! | 2: Ei, minha orelha! |
| perde_gato | 2: Volta aqui, bobão! | 1: Esse era meu favorito! |
| lider_em_perigo | 1: Plano B! 2: Que plano B?! | 2: Mãe! Quer dizer... nada. |
| golpe_final | 1 e 2: Um, dois, JÁ! | 2: Essa é minha! 1: Nossa! |
| vitoria | 1: Ganhei! 2: GANHAMOS! | |
| derrota | 1: Foi o vento. 2: Foi ele! | |

As falas novas seguem a condição do plano gratuito do ElevenLabs: jogo gratuito e não comercial.

As instruções de jogo ("arraste o gato") ficam só em balão, sem voz: assim dá para ajustar o texto depois dos testes sem gerar de novo.

## 5. Quem faz o quê

| Passo | Agente | Entrega |
| --- | --- | --- |
| B1 | core | duelo com ordem fixa e turnos do rival roteirizados; revanche com vida extra; prêmios da noite iguais aos da Estreia |
| B2 | dados | roteiro das cenas, decks e falas em JSON com schema |
| B3 | arte | Pimenta, telhado, cena 1, taça; trilha em 2 propostas (independe de B1 e B2) |
| B4 | interface | as seis cenas, mão que mostra o arrasto, escurecer o resto, revanche |
| B5 | testes | roteiro do começo ao fim e metas da seção 3 no simulador |
| B6 | revisor e build | revisão, PC e web, `py -m ui --primeira-noite` com save temporário para você testar |

Saves que já venceram a Estreia não veem a noite.

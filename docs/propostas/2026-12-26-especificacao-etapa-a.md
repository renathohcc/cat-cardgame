# Especificação: etapa A, "um duelo perfeito" (só o Tonho)

2026-12-26. Aguarda o OK do Renatho. Vem de `2026-12-26-demo-itch-polimento.md` (seção 4 e etapa A). Nenhuma regra de combate muda nesta etapa: a regra nova do Tonho fica na etapa E, medida antes.

## Decisões já tomadas (Renatho, 2026-12-26)

Laços sim, como rascunho com teste de corte. Voz gerada por IA nesta primeira versão, com balão. Liga com 5 paradas e 2 rivais novos. Breed 1+1 na demo, primeira ninhada na hora. Regras novas dos rivais, medindo antes. Inglês na demo. Pixellab para arte quando precisar. O GDD não é editado pelos agentes.

## Entrega

| # | Item | O que é |
| --- | --- | --- |
| A1 | Palco | Registro vira botão; Tonho grande na coluna esquerda, da cintura para cima; fundo do beco (muro, lixeiras) com plateia de gatos que reage a golpe forte |
| A2 | Expressões | normal, provocando, atingido, desesperado (Líder com 30% ou menos) |
| A3 | Estados sem rótulo | já atacou = sentado e apagado; dormindo = olhos fechados e Zzz; na caixa = caixa desenhada |
| A4 | Golpes | leve (até 2), médio (3 a 4), forte (5 ou mais: pausa, tremor, empurrão), final (câmera lenta, música corta, explosão) |
| A5 | Leitura | um número por vez; a mania aparece 0,2 s depois, fora do gato |
| A6 | Raças | Siamês some e aparece, Maine Coon usa a espada, Persa bate com o escudo, Sphynx mergulha, Vira-lata dá patada |
| A7 | Ritmo | turno do rival com alvo de 3 s; "DUPLO!", "TRIPLO!" em derrotas seguidas, com o som subindo de tom |
| A8 | Voz | 14 falas do Tonho (7 momentos, 2 cada), balão de até 6 palavras, no máximo 1 por turno, sem repetir a última, música abaixa, volume próprio nas opções |
| A9 | Música | 3 camadas: base, percussão a partir do 3º turno, tensão com um Líder em perigo |
| A10 | Navegador | A8 e A9 testados no build web |
| A11 | Acessibilidade | opção de reduzir tremor e clarões |

O palco novo vale para todos os duelos; os outros rivais ficam com o retrato atual, ampliado, até a etapa E. O gato próprio miando por raça usa os sons que já existem.

## Falas do Tonho (rascunho, troque o que quiser)

| Momento | Frequência | Fala 1 | Fala 2 |
| --- | --- | --- | --- |
| Entrada | sempre | "Hoje a sorte muda, escuta só!" | "Cuidado, esse gato é quase treinado." |
| Carta forte | 1 em 3 | "Agora vai!" | "Sai, meu campeão!" |
| Golpe forte no Líder | sempre | "Ai, meu bigode!" | "Isso doeu na alma!" |
| Perde um gato | 1 em 3 | "Ele só foi cochilar." | "Poxa, esse era bom..." |
| Líder em perigo | 1 vez | "Calma, calma, calma!" | "Era pra ser fácil!" |
| Golpe final dele | sempre | "Finalmente, sorte!" | "Toma essa!" |
| Vitória / derrota | sempre | "Eu ganhei?! Eu ganhei!" | "De novo, não..." |

Vitória e derrota têm uma fala cada.

## Limites do que temos

- **Pixellab:** conta de teste, **40 gerações** (mais até 20 de bônus diário), sem créditos. Uso comercial permitido. A etapa A cabe se economizarmos: 1 busto do Tonho, rosto redesenhado à mão para as 4 expressões (ferramenta gratuita), 1 fundo, plateia e caixa. A demo inteira (6 rivais, 4 cenários, menus) provavelmente pede plano pago.
- **Som e música:** o plano atual do Pixellab não gera. Efeitos seguem de bancos CC0. Para as 3 camadas, compor por script ou achar faixas CC0 já separadas, com pré-escuta sua.
- **Voz:** nenhuma ferramenta conectada gera fala. Ver a pergunta abaixo.

## Voz: qual IA

| Opção | Como é | Custo e risco |
| --- | --- | --- |
| **Piper (recomendo)** | IA de voz que roda no PC, voz pt-BR, com tom ajustado por script | grátis; precisa baixar o programa e uma voz (dezenas de MB); a licença da voz é conferida e registrada antes de usar |
| Vozes do Windows (Daniel, Maria) | já instaladas | grátis e imediato; soa robótico; direito de redistribuir as gravações é incerto |
| ElevenLabs | melhor atuação | você cria a conta e paga o plano com uso comercial; você gera os áudios pela lista acima |

As gravações são arquivos OGG em `assets/audio/voz/`; trocar por voz de gente depois não muda código.

## Pronto quando

`pytest` verde; duelo do Tonho funcionando no PC e no navegador; o revisor não achar bloqueio; você e 3 pessoas jogarem e alguém pedir outro duelo sem convite.

## Ordem

1. Arte do Tonho (busto e 4 expressões): **você aprova antes de qualquer outra geração**.
2. Falas e amostra de 2 vozes: você aprova.
3. Contratos, dados, arte restante e áudio.
4. Interface; depois testes, revisão e build.

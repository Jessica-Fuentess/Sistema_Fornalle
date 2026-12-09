# Identidade visual · Sistema Fornalle

O Sistema Fornalle é a ferramenta interna da mesma empresa do site, então usa a mesma família visual:
**pão saindo do forno**. Fundo claro cor de farinha, texto marrom de casca de pão, o **vermelho Brasa**
para ações e o **verde Oliva** como cor de estrutura. Quem viu o site e abre o sistema reconhece a marca na hora.

A diferença é o uso: o site vende, o sistema ajuda a decidir. Por isso o sistema mostra pessoas, não planilhas.
Cada pessoa é um círculo com as iniciais, na cor da sua área, e os alertas acendem em volta dele.
Tem que parecer um produto de verdade: claro, organizado, com movimento suave e nunca poluído.

## Tema escuro "forno à noite" (em uso desde 08/12/2026)
Pedido da Jéssica: "mais escuro, com mais cores, mais profissional". O sistema passou a usar um tema escuro
com as cores da Fornalle mais vivas. A família continua a mesma (Casca, Brasa, Oliva, Trigo); muda a luz.
O relatório do gestor impresso ou em PDF continua no tema claro abaixo (papel branco, economiza tinta).

| Nome | Hex | Uso |
| --- | --- | --- |
| Fundo | #120D0A | fundo das páginas (marrom quase preto, tom Casca) |
| Cartão | #1C1511 | cartões, barra do topo |
| Fundo 2 | #251C16 | itens dentro dos cartões (áreas do mapa, linhas de lista, campos) |
| Por cima | #2E231C | dica, botões secundários |
| Linha | #3A2D24 | bordas e divisórias |
| Texto | #F6EEE5 | títulos e texto principal |
| Texto suave | #B9A897 | textos de apoio (7:1 sobre o cartão) |
| Brasa viva | #FF7A3D | botões, item atual do menu, números de destaque; texto por cima em #1A0F08 |
| Oliva noite | #14211A | menu lateral e o quadro "O que fazer" |
| Trigo | #F4C152 | detalhes |
| Vencido | #FF4D6A | já venceu / já custa dinheiro (com brilho nas bolinhas) |
| Vencendo | #FFB627 (texto #FFC857) | vence em breve |
| Confirmado | #3DDC97 | gravou, promovido na simulação |

Áreas (saturadas, iniciais em escuro #120D0A por cima): Operações #2EC4B6, Logística #4DA3FF, Comercial #B983FF,
Financeiro #7C83FF, Marketing #FF7AC6, TI #A8E05F, RH #FFB38A, Qualidade #D6C3A3.
Motivos de saída (Análises): Proposta #FF7A3D, Meta #4DA3FF, Desempenho #F2C14E, Reestruturação #B983FF,
Mudança de cidade #3DDC97, ativos #5E5046.
Acabamento: faixa de números e barra do Simulador de promoções com a brasa acesa no canto (gradiente), cada ícone de número na cor
do que mede, filete na cor da área em cada grupo do mapa e em cada número do relatório, sombras escuras e profundas.

O tema claro abaixo é a referência da marca (site) e da impressão.

## Logo
O mesmo do site: quadrado Brasa de cantos arredondados com um "F" claro, e ao lado o nome **Fornalle**.
No sistema, a linha de apoio embaixo do nome é "Pessoas e gestão" em vez de "Pães, biscoitos e massas".

```html
<svg width="36" height="36" viewBox="0 0 36 36" aria-hidden="true"><rect width="36" height="36" rx="10" fill="#B93A16"/><path d="M13 9.5v17M13 9.5h10M13 17.5h7.5" fill="none" stroke="#F8F7F4" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"/></svg>
```

## Estrutura
- **Menu lateral em verde Oliva**, à esquerda, com o logo no topo e um ícone de traço em cada item.
  Texto em "Texto na Oliva"; o item atual fica com um traço Trigo à esquerda e o texto em Farinha.
  Só aparecem as telas que o sistema já tem. O menu pode ser recolhido para mostrar só os ícones.
- **Barra no topo**, branca, com borda fina embaixo: busca de pessoas à esquerda; data de referência da
  planilha e o nome de quem entrou à direita.
- **Conteúdo** sobre o fundo Farinha, em cartões brancos de cantos arredondados (16 a 20 px) e borda fina
  na cor Linha, sem sombras pesadas.
- **Faixa de números** na tela inicial em verde Oliva, como a faixa de números do site: número grande em
  Farinha, frase de apoio em "Texto na Oliva" e o ícone de cada número em Trigo.

## Cores da marca (as mesmas do site)
| Nome | Hex | Uso |
| --- | --- | --- |
| Farinha | #F8F7F4 | fundo das páginas |
| Cartão | #FFFFFF | cartões, barra do topo, ficha |
| Massa | #EFE9DF | fundos secundários: linhas alternadas de tabela, pílulas não escolhidas |
| Linha | #E7E1D8 | bordas e divisórias |
| Casca | #2B1B12 | títulos e texto principal |
| Texto suave | #6B5B4F | textos de apoio |
| Brasa | #B93A16 | botões principais, links, foco e filtro escolhido |
| Brasa escura | #962D10 | Brasa ao passar o mouse |
| Oliva | #21392D | menu lateral, faixa de números, gráficos de uma série só |
| Texto na Oliva | #C9D3CC | textos de apoio sobre o Oliva |
| Trigo | #E9B44C | detalhes sobre o Oliva: item atual do menu, ícones dos números (nunca como texto no fundo claro) |

## Cores de alerta
| Nome | Hex | Uso |
| --- | --- | --- |
| Vencido | #C81E3A | o que já venceu ou já custa dinheiro |
| Vencendo | #B7791F | o que vence em breve (próximos 60 dias) |
| Confirmado | #1F7A4D | gravou, deu certo, alerta resolvido |
| Parado | #6B5B4F | anel tracejado em quem está há 3 anos ou mais sem promoção |

Alerta nunca depende só da cor: vem sempre com ícone e uma palavra ("Vencida", "Vence em 12 dias").
O Brasa é da marca e das ações; o Vencido é mais frio e puxado para o carmim, para não se confundir com um botão.

## Cores por área
Tons médios, que combinam com a paleta terrosa e deixam as iniciais em branco legíveis (contraste de 4:1 ou mais):

| Área | Hex |
| --- | --- |
| Operações | #2E6B4F |
| Logística | #1F7FA8 |
| Comercial | #8A4FB8 |
| Financeiro | #3E4A8F |
| Marketing | #C04A86 |
| TI | #6E8A1E |
| RH | #4F6D7A |
| Qualidade | #6F5E52 |

O mapa sempre mostra a legenda das áreas, e a dica ao passar o mouse diz a área por escrito.
Nos gráficos por canal, use as mesmas cores do painel do site: Supermercados #C8471B, Atacadistas #2F7BD8,
Food service #00A07F e Exportação #E09A00.

## Contraste (WCAG AA)
- Casca sobre Farinha: 15,5:1 · Texto suave sobre branco: 6,5:1
- Farinha sobre Brasa: 5,3:1 · Farinha sobre Oliva: 11,6:1
- Trigo sobre Oliva: 6,6:1 · Texto na Oliva sobre Oliva: 8,1:1
- Vencido e Confirmado sobre Farinha: 5,3:1 e 5,0:1 · Vencendo sobre Farinha: 3,4:1 (só em anéis e ícones, não em texto)

## Tipografia
- **Plus Jakarta Sans** para textos e **Archivo** (larga e pesada) para títulos e números grandes, as mesmas do site.
- O sistema roda sem internet: os arquivos das duas fontes (licença aberta OFL) ficam dentro do próprio projeto,
  em `static/fontes/`, carregados com `@font-face`. Reserva: "Segoe UI", system-ui, sans-serif.
- Números grandes em Archivo bem pesada, com algarismos tabulares (`font-variant-numeric: tabular-nums`).
- Corpo em 16 px e textos de gráfico em 14 px no mínimo.
- Frases em caixa normal. Nada de rótulo em letras maiúsculas.

## Movimento
O movimento mostra o que importa, nunca enfeita. Tudo rápido, entre 0,2 e 0,6 segundo.
- **Números que contam:** ao abrir a tela, os números da faixa Oliva sobem de zero até o valor, como no site.
- **Mapa que acende:** os círculos entram em sequência, área por área. Quem tem alerta ganha um anel que pulsa devagar.
- **Passar o mouse:** o círculo cresce um pouco e mostra nome, cargo e área numa dica.
- **Ficha:** desliza por cima da tela, com o fundo escurecido.
- **Gravou:** a confirmação aparece em verde Confirmado, e o que mudou na tela pisca uma vez.
- **Trocar de aba ou filtro:** o conteúdo troca com um esmaecer rápido; os pontos do gráfico se movem até a nova posição.
- Quem pediu ao computador menos movimento (`prefers-reduced-motion`) vê tudo sem animação.

## Princípios
- O elemento marcante é o mapa de pessoas na tela inicial. Nenhum outro elemento compete com ele.
- Nas análises, o título do cartão já é a conclusão; o gráfico à esquerda e a leitura à direita, com o número grande e o que fazer.
- Números grandes só para o que pede ação, sempre com uma frase dizendo o que significam.
- Listas longas mostram as primeiras linhas e um botão "Mostrar todas".
- Filtros em pílulas (Massa); a escolhida fica Brasa com texto Farinha. Abas em controle segmentado.
- Sem dependência de internet: nada de fonte ou biblioteca de CDN. Ícones e gráficos em SVG no próprio código.
- Textos curtos, em português, do ponto de vista de quem usa ("Registrar promoção", não "Enviar").
- Relatórios para imprimir saem em fundo branco, com o logo e as cores de área.
- A identidade é só a aparência: mudar o visual nunca muda uma regra ou um número.

# Fornalle · Central de Pessoas

**De uma planilha de RH a um painel de decisão:** férias vencidas e quanto custam, por que as pessoas saem,
quem pode ser o próximo e quem promover primeiro com o orçamento disponível.

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-150458?logo=pandas&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-000000?logo=flask&logoColor=white)
![Testes](https://img.shields.io/badge/testes-47%20passando-2EA44F)
![Licença](https://img.shields.io/badge/licen%C3%A7a-MIT-blue)

![Tela inicial](documentacao/prints/01-inicio.png)

> Empresa e dados fictícios: a Fornalle é uma fábrica de alimentos inventada, com cerca de 80 pessoas em 8 áreas.

## O problema

As informações de pessoas ficavam em abas soltas de uma planilha (cadastro, promoções, férias, desligamentos).
Responder "quanto devemos de férias?" ou "por que estamos perdendo gente?" exigia cruzar tudo à mão.

## A solução

Um sistema local que **lê a própria planilha**, aplica as regras de negócio em Python e mostra o resultado em telas
claras. Ele também **grava de volta no Excel** (promoção, férias) com segurança: confere se o arquivo está fechado,
faz cópia de segurança e registra cada mudança numa aba de histórico.

## O que os dados revelaram

| | |
| --- | --- |
| 💸 Férias vencidas | **R$ 35.952,42** já devidos (7 períodos de 6 pessoas) e mais 9 períodos vencendo em 60 dias |
| 🚪 Por que saem | **9 de 17** saídas foram para propostas de outras empresas |
| ⚠️ Quem pode ser o próximo | **15 ativos** com o mesmo perfil de quem saiu (3 a 10 anos de casa, 4+ anos sem promoção) |
| 🎯 Achado no Comercial | Meta "inalcançável" explica **4 de 5 saídas**, todas no mesmo cargo e equipe |
| 📈 Custo de reter | Promover as 22 pessoas em risco custa **R$ 32.110,85/mês** com encargos; R$ 6.000/mês cobre as 6 primeiras |
| 🔍 Qualidade dos dados | 1 pessoa marcada como "Ativo", mas com desligamento registrado, foi detectada e excluída |

## As telas

| Análises: por que saem e quem está em risco | Simulador de promoções: quem promover com o orçamento |
| --- | --- |
| ![Análises](documentacao/prints/03-analises.png) | ![Simulador](documentacao/prints/04-simulador.png) |
| **Visão do gestor: relatório da equipe em PDF** | **Ficha da pessoa: linha do tempo e ações** |
| ![Visão do gestor](documentacao/prints/05-gestor.png) | ![Ficha](documentacao/prints/02-ficha.png) |

Também há a tela **Sobre os dados**, que explica de onde vem cada número, as regras de cálculo e 6 conferências de
qualidade da planilha.

## Como foi feito

```
Excel ──► pandas (regras) ──► Flask (API JSON) ──► HTML/CSS/JS
  ▲                                                     │
  └── openpyxl: Excel fechado? → cópia → grava → Histórico
```

- **Python, pandas e openpyxl** para ler, calcular e gravar; **Flask** para servir as telas; **HTML, CSS e
  JavaScript puros**, sem frameworks e sem internet.
- **Regras de negócio testadas:** 47 testes automáticos garantem que os indicadores validados não mudam sem ninguém
  perceber. Eles rodam sempre numa cópia da planilha.
- **Transparência:** cada número tem um ícone (i) que explica como foi calculado.

### Desenvolvido com Claude Code

Construí o sistema em parceria com o **Claude Code**, o assistente de programação da Anthropic. Eu defini o problema
e as regras de negócio (férias, risco de saída, custo de promoção), validei cada número contra a planilha e decidi o
que entrava em cada tela. O Claude Code me ajudou a escrever e revisar o código, os testes e o visual. Foi uma forma
de aprender Python e pandas na prática, num problema real de negócio.

## Como rodar

Requisito: Python 3.11 ou mais novo, no Windows.

1. Dê dois cliques em **`iniciar.bat`**. Na primeira vez ele instala as bibliotecas.
2. O navegador abre em http://127.0.0.1:5000. Entre com o usuário **`fornalle`** e a senha **`fornalle2026`**
   (login de demonstração).

Para rodar os testes, dê dois cliques em **`testar.bat`**.

## Sobre mim

Sou a Jéssica, com 18 anos de experiência em Comércio Exterior, Logística e Operações, formada em Análise e
Desenvolvimento de Sistemas e em transição para Análise de Dados e BI. Este projeto junta as duas coisas:
problemas reais de operação resolvidos com dados.

[github.com/Jessica-Fuentess](https://github.com/Jessica-Fuentess)

---

### English summary

**Fornalle People Hub** turns an HR spreadsheet into a decision dashboard for a fictional food company
(~80 employees): overdue vacation costs, why people leave, who is at risk of leaving next, and who to promote first
within a monthly budget. Built with **Python, pandas, openpyxl and Flask** plus plain HTML/CSS/JS. It runs locally
with no database, writes back to Excel safely (backup + change log), and has **47 automated tests**.
Key findings: R$ 35,952.42 in overdue vacation pay, 9 of 17 exits to competitor offers, and 15 active employees
matching the profile of those who left. Built in partnership with **Claude Code**. Run `iniciar.bat` and log in
with `fornalle` / `fornalle2026`.

MIT License · all people and figures are fictional.

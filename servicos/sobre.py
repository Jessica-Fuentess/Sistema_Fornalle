"""
sobre.py
--------
Tela "Sobre os dados": de onde vêm os números, como cada um é calculado e o que o sistema
confere na planilha antes de confiar nela.

Nada aqui muda uma regra. Os textos das regras usam as MESMAS constantes que as contas usam
(FATOR_FERIAS, DIAS_ALERTA, ANOS_PARADO, AUMENTO_PROMOCAO, FATOR_CUSTO...), então se uma regra
mudar no código, o texto desta tela muda junto. As conferências só contam e avisam: nenhuma
delas altera os dados nem os resultados das outras telas.

Conferir no terminal:  .venv\\Scripts\\python.exe -m servicos.sobre
"""

from pathlib import Path

import pandas as pd

from servicos.analises import ANOS_PARADO, MINIMO_PADRAO, NAO_ACIONAVEIS
from servicos.dados_rh import DIAS_ALERTA, FATOR_FERIAS, PLANILHA_RH, carregar_base, data_br
from servicos.simulacao import AUMENTO_PROMOCAO, FATOR_CUSTO, TAXA_ENCARGOS, TAXA_PROVISOES

# Abas que o sistema lê e para que serve cada uma (texto da tela).
USO_DAS_ABAS = {
    "Leia-me": "data de referência dos dados",
    "Colaboradores": "cadastro: área, cargo, salário, gestor, admissão e status",
    "Movimentações": "promoções (data, cargo anterior e novo)",
    "Férias": "períodos aquisitivos, prazo para tirar e status",
    "Desligamentos": "quem saiu, quando, tipo e motivo",
    "Histórico": "registro de tudo que o sistema grava na planilha",
}

# Colunas que as contas usam: se alguma vier vazia, a tela avisa.
COLUNAS_OBRIGATORIAS = {
    "Colaboradores": ["Matrícula", "Nome", "Área", "Cargo", "Salário", "Data de admissão", "Status"],
    "Férias": ["Matrícula", "Início do aquisitivo", "Fim do aquisitivo", "Limite para gozo", "Status"],
    "Desligamentos": ["Matrícula", "Data", "Tipo", "Motivo informado"],
    "Movimentações": ["Matrícula", "Data"],
}


def porcentagem(valor: float) -> str:
    """0.15 -> '15%'; 0.368 -> '36,8%'."""
    texto = f"{valor * 100:.1f}".rstrip("0").rstrip(".")
    return texto.replace(".", ",") + "%"


def regras() -> list[dict]:
    """Como cada número é calculado, em uma frase. Os valores vêm das constantes do código."""
    return [
        {"id": "ativos", "nome": "Pessoas ativas",
         "texto": "Status \"Ativo\" no cadastro e nenhum registro na aba Desligamentos. Quem saiu não entra na conta."},
        {"id": "referencia", "nome": "Data de referência",
         "texto": "Todas as contas usam a data da aba Leia-me, nunca a data de hoje."},
        {"id": "ferias-vencidas", "nome": "Custo das férias vencidas",
         "texto": "Períodos não tirados com prazo antes da data de referência. Custo: salário atual × 4/3 "
                  "(férias + 1/3) por período, arredondado em centavos antes de somar."},
        {"id": "ferias-vencendo", "nome": f"Férias que vencem em {DIAS_ALERTA} dias",
         "texto": f"Prazo entre a data de referência e {DIAS_ALERTA} dias depois. Se já estão programadas "
                  "para começar dentro do prazo, saem do alerta."},
        {"id": "saidas", "nome": "Saídas e motivos",
         "texto": "Cada linha da aba Desligamentos é uma saída; o motivo é o \"Motivo informado\" e o tipo diz "
                  "se a pessoa pediu demissão ou foi dispensada."},
        {"id": "equipe", "nome": "Equipe do gestor",
         "texto": "Pessoas ativas com o nome do gestor na coluna Gestor do cadastro (só quem responde direto a ele)."},
        {"id": "ferias-programar", "nome": "Férias para programar",
         "texto": "Períodos da equipe com Status \"Pendente\" (ainda sem data), do prazo mais próximo ao mais "
                  "distante. Custo: salário atual × 4/3 por período."},
        {"id": "faixa-risco", "nome": "Faixa de risco de saída",
         "texto": f"Motivo com {MINIMO_PADRAO} ou mais saídas vira padrão (menos "
                  f"{' e '.join(sorted(NAO_ACIONAVEIS))}). A faixa vai do menor ao maior tempo de casa de quem "
                  "saiu por ele, com tempo sem promoção a partir do quartil de 25% desse grupo. "
                  f"Sem padrão na área: {ANOS_PARADO} anos ou mais sem promoção."},
        {"id": "parado", "nome": f"{ANOS_PARADO} anos ou mais sem promoção",
         "texto": "Tempo da última promoção (ou da admissão, se nunca foi promovido) até a data de referência."},
        {"id": "simulador", "nome": "Custo de uma promoção no Simulador",
         "texto": f"Aumento de {porcentagem(AUMENTO_PROMOCAO)} do salário atual. Custo para a empresa = "
                  f"aumento × (1 + provisões {porcentagem(TAXA_PROVISOES)}) × (1 + encargos "
                  f"{porcentagem(TAXA_ENCARGOS)}) = aumento × {f'{FATOR_CUSTO:.3f}'.replace('.', ',')}."},
    ]


def conferencias(caminho: Path = PLANILHA_RH) -> list[dict]:
    """Conferências de qualidade dos dados. Cada uma diz quantos casos achou e mostra até 5 exemplos.
    situacao: "ok" (nada achado) ou "aviso" (achou casos; a tela explica o que o sistema fez)."""
    base = carregar_base(caminho)
    abas = {nome: pd.read_excel(caminho, sheet_name=nome)
            for nome in ["Colaboradores", "Movimentações", "Férias", "Desligamentos"]}
    cadastro = abas["Colaboradores"]
    matriculas = set(cadastro["Matrícula"])
    resultado = []

    def conferencia(nome, casos, ok, aviso):
        resultado.append({
            "nome": nome,
            "situacao": "aviso" if casos else "ok",
            "quantidade": len(casos),
            "texto": aviso if casos else ok,
            "exemplos": casos[:5],
        })

    # 1. Cadastro diz "Ativo", mas a pessoa tem desligamento (a regra de ativos já trata: não conta).
    inconsistentes = [f"{r['Nome']} ({r['Matrícula']})" for _, r in base["inconsistentes"].iterrows()]
    conferencia("Status \"Ativo\" com desligamento registrado", inconsistentes,
                "Nenhum caso.", "Não contei como ativo: vale corrigir o Status no cadastro.")

    # 2. Matrícula repetida no cadastro.
    repetidas = sorted(cadastro.loc[cadastro["Matrícula"].duplicated(), "Matrícula"].astype(str).unique())
    conferencia("Matrícula repetida no cadastro", repetidas,
                "Cada matrícula aparece uma vez só.", "A mesma matrícula aparece mais de uma vez.")

    # 3. Linhas de outras abas com matrícula que não existe no cadastro.
    orfas = []
    for aba in ["Movimentações", "Férias", "Desligamentos"]:
        fora = sorted(set(abas[aba]["Matrícula"]) - matriculas)
        orfas += [f"{m} ({aba})" for m in fora]
    conferencia("Matrícula fora do cadastro", orfas,
                "Toda matrícula de Movimentações, Férias e Desligamentos existe no cadastro.",
                "Essas linhas não aparecem em nenhuma tela.")

    # 4. Campos vazios nas colunas que as contas usam.
    vazios = []
    for aba, colunas in COLUNAS_OBRIGATORIAS.items():
        for coluna in colunas:
            n = int(abas[aba][coluna].isna().sum())
            if n:
                vazios.append(f"{aba} · {coluna}: {n}")
    conferencia("Campos vazios nas colunas usadas", vazios,
                "Nenhum campo vazio nas colunas que entram nas contas.", "Linhas com campo vazio podem ficar fora das contas.")

    # 5. Salário zerado ou negativo entre os ativos.
    sem_salario = [f"{r['Nome']} ({r['Matrícula']})" for _, r in base["ativos"].iterrows()
                   if not r["Salário"] or r["Salário"] <= 0]
    conferencia("Salário zerado ou negativo", sem_salario,
                "Todos os ativos têm salário maior que zero.", "O custo de férias dessas pessoas sai zerado.")

    # 6. Desligamento com data antes da admissão.
    deslig = abas["Desligamentos"].merge(cadastro[["Matrícula", "Nome", "Data de admissão"]], on="Matrícula")
    antes = [f"{r['Nome']} ({r['Matrícula']})" for _, r in deslig.iterrows()
             if pd.to_datetime(r["Data"]) < pd.to_datetime(r["Data de admissão"])]
    conferencia("Saída antes da admissão", antes,
                "Todas as saídas são depois da admissão.", "Data de saída anterior à admissão.")

    return resultado


def montar_sobre(caminho: Path = PLANILHA_RH) -> dict:
    """Tudo o que a tela "Sobre os dados" mostra."""
    base = carregar_base(caminho)
    abas = []
    # "with" fecha o arquivo no fim. Sem isso o servidor ficava com a planilha presa no Windows
    # e a próxima gravação podia falhar com o aviso (falso) de "feche o Excel".
    with pd.ExcelFile(caminho) as planilha:
        for nome in planilha.sheet_names:
            if nome not in USO_DAS_ABAS:
                continue
            # Leia-me é texto livre (não é tabela): não faz sentido contar linhas de dados.
            linhas = None if nome == "Leia-me" else int(len(pd.read_excel(planilha, sheet_name=nome)))
            abas.append({"aba": nome, "linhas": linhas, "uso": USO_DAS_ABAS[nome]})
    return {
        "arquivo": Path(caminho).name,
        "data_referencia": data_br(base["referencia"]),
        "abas": abas,
        "regras": regras(),
        "conferencias": conferencias(caminho),
    }


if __name__ == "__main__":
    # Conferência rápida no terminal.
    dados = montar_sobre()
    print(dados["arquivo"], "· referência", dados["data_referencia"])
    for a in dados["abas"]:
        print(f"  {a['aba']}: {a['linhas']} linhas")
    for c in dados["conferencias"]:
        print(f"  [{c['situacao']}] {c['nome']}: {c['quantidade']} {c['exemplos']}")

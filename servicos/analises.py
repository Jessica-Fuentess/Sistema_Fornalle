"""
analises.py
-----------
Tela de Análises: por que as pessoas saem da Fornalle e quem está no mesmo caminho.

A pergunta: quem saiu tinha algo em comum? A hipótese que a gente testa é a de carreira
parada, medida com duas réguas para cada pessoa:
  - tempo de casa: da admissão até a saída (quem saiu) ou até a data de referência (quem ficou);
  - tempo sem promoção: da última promoção (ou da admissão, se nunca foi promovida) até o mesmo fim.

Passo a passo:
1. Calcular as duas réguas para todo mundo (ativos e desligados).
2. Filtrar pela área escolhida.
3. Achar o motivo de saída principal entre os que a empresa pode agir
   (Reestruturação e Mudança de cidade ficam de fora: não dependem de carreira).
4. Desenhar a "faixa de risco" desse motivo: o intervalo de tempo de casa de quem saiu por ele
   e o tempo sem promoção a partir do qual 3 em cada 4 dessas pessoas estavam (quartil de 25%).
5. Contar os ATIVOS dentro dessa faixa: é o número principal, porque é onde dá para agir.
6. Escrever a leitura em texto, sempre com números calculados aqui (nada fixo).
"""

from pathlib import Path

import pandas as pd

from servicos.dados_rh import ORDEM_AREAS, PLANILHA_RH, carregar_base, data_br, iniciais, sem_acento

# Motivos que não dependem de carreira ou de gestão: aparecem no gráfico,
# mas não viram "padrão" nem recomendação.
NAO_ACIONAVEIS = {"Reestruturação", "Mudança de cidade"}

# Um padrão só é apontado com pelo menos 3 saídas pelo mesmo motivo (menos que isso pode ser acaso).
MINIMO_PADRAO = 3

# Sem saídas para comparar, usamos o limite "parado" da identidade visual: 3 anos sem promoção.
ANOS_PARADO = 3

DIAS_ANO = 365.25


def anos(valor: float) -> str:
    """Tempo em texto: 0.6 -> '7 meses' ; 1.5 -> '1,5 ano' ; 5.27 -> '5,3 anos'.
    Abaixo de 1 ano fica em meses, que é como a gente fala; em português, menos de 2 vai no singular."""
    if valor < 1:
        meses = max(1, round(valor * 12))
        return f"{meses} {'mês' if meses == 1 else 'meses'}"
    texto = f"{valor:.1f}".replace(".", ",").replace(",0", "")
    return f"{texto} {'ano' if valor < 2 else 'anos'}"


def mes_ano(data: pd.Timestamp) -> str:
    meses = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
    return f"{meses[data.month - 1]}/{data.year}"


def calcular_pessoas(base: dict) -> pd.DataFrame:
    """Uma linha por pessoa (ativos e quem saiu) com tempo de casa e tempo sem promoção."""
    referencia = base["referencia"]
    col = base["colaboradores"].copy()
    deslig = base["desligamentos"][["Matrícula", "Data", "Tipo", "Motivo informado"]]
    pessoas = col.merge(deslig, on="Matrícula", how="left")

    # Quem tem registro em Desligamentos saiu (mesma regra da tela inicial).
    pessoas["saiu"] = pessoas["Data"].notna()
    # Só entram no gráfico: ativos de verdade e desligados com registro.
    ativos = set(base["ativos"]["Matrícula"])
    pessoas = pessoas[pessoas["saiu"] | pessoas["Matrícula"].isin(ativos)].copy()
    pessoas["fim"] = pessoas["Data"].fillna(referencia)

    # Última promoção ANTES do fim (para quem saiu, conta só o que aconteceu até a saída).
    promo = base["movimentacoes"]
    promo = promo[promo["Tipo"] == "Promoção"][["Matrícula", "Data"]].rename(columns={"Data": "Data promo"})
    juntos = pessoas[["Matrícula", "fim"]].merge(promo, on="Matrícula", how="left")
    juntos = juntos[juntos["Data promo"] <= juntos["fim"]]
    ultima = juntos.groupby("Matrícula")["Data promo"].max()
    pessoas["ultima_promocao"] = pessoas["Matrícula"].map(ultima)
    pessoas["promovida"] = pessoas["ultima_promocao"].notna()
    pessoas["desde"] = pessoas["ultima_promocao"].fillna(pessoas["Data de admissão"])

    pessoas["casa"] = (pessoas["fim"] - pessoas["Data de admissão"]).dt.days / DIAS_ANO
    pessoas["sem_promocao"] = (pessoas["fim"] - pessoas["desde"]).dt.days / DIAS_ANO
    return pessoas


def mais_comum(serie: pd.Series):
    """(valor mais frequente, quantas vezes) ou (None, 0)."""
    contagem = serie.value_counts()
    return (contagem.index[0], int(contagem.iloc[0])) if not contagem.empty else (None, 0)


def descrever_grupo(grupo: pd.DataFrame) -> str:
    """Frase sobre o que o grupo tem em comum (só se for a maioria: 60% ou mais)."""
    n = len(grupo)
    partes = []
    cargo, q_cargo = mais_comum(grupo["Cargo"])
    gestor, q_gestor = mais_comum(grupo["Gestor"])
    area, q_area = mais_comum(grupo["Área"])
    if q_cargo / n >= 0.6:
        partes.append(f"{q_cargo} de {n} eram {cargo}")
    if q_gestor / n >= 0.6:
        partes.append(f"{q_gestor} de {n} eram da equipe de {gestor}")
    # A área só interessa quando o grupo mistura áreas (na visão "Todas as áreas").
    if q_area / n >= 0.6 and grupo["Área"].nunique() > 1:
        partes.append(f"{q_area} de {n} eram de {area}")
    return "; ".join(partes)


def recomendar(motivo: str, grupo: pd.DataFrame, risco: pd.DataFrame, limiar: float) -> str:
    """O que fazer. A frase depende do motivo; nomes e números vêm dos dados."""
    cargo, _ = mais_comum(grupo["Cargo"])
    gestor, q_gestor = mais_comum(grupo["Gestor"])
    if motivo == "Proposta de outra empresa":
        if len(risco):
            nomes = ", ".join(risco.sort_values("sem_promocao", ascending=False)["Nome"].head(3))
            return (f"Conversar sobre carreira e salário com essas {len(risco)} pessoas, começando por "
                    f"quem está há mais tempo sem promoção: {nomes}.")
        return f"Acompanhar quem se aproximar de {anos(limiar)} sem promoção."
    if motivo == "Meta considerada inalcançável":
        com_quem = f" com {gestor}" if q_gestor / len(grupo) >= 0.6 else ""
        return f"Rever as metas de {cargo}{com_quem} antes das próximas contratações."
    if motivo == "Desempenho abaixo do esperado":
        return f"Reforçar o acompanhamento nos primeiros meses de quem entra como {cargo}."
    return f"Entender com os gestores por que \"{motivo}\" se repete."


def montar_analise(area: str | None = None, caminho: Path = PLANILHA_RH, base: dict | None = None) -> dict:
    # "base" já lida pode ser reaproveitada (o Simulador de promoções analisa todas as áreas de uma vez
    # e não precisa abrir a planilha 9 vezes).
    base = base or carregar_base(caminho)
    todas = calcular_pessoas(base)

    # Lista do filtro: áreas com pessoas, na ordem da identidade visual.
    areas_existentes = set(todas["Área"])
    filtro_areas = [a for a in ORDEM_AREAS if a in areas_existentes] + \
                   sorted(areas_existentes - set(ORDEM_AREAS), key=sem_acento)

    pessoas = todas if not area else todas[todas["Área"] == area]
    nome_area = area or "toda a empresa"
    saiu = pessoas[pessoas["saiu"]]
    ativos = pessoas[~pessoas["saiu"]]

    leitura = {"paragrafos": []}
    zona = None
    risco = ativos.iloc[0:0]

    # --- 1. Quantas saídas, de que tipo, desde quando ----------------------------------
    n_saidas = len(saiu)
    if n_saidas:
        pedidos = int((saiu["Tipo"] == "Pedido de demissão").sum())
        dispensas = n_saidas - pedidos
        tipos = []
        if pedidos:
            tipos.append(f"{pedidos} {'pediu' if pedidos == 1 else 'pediram'} demissão")
        if dispensas:
            tipos.append(f"{dispensas} {'foi dispensada' if dispensas == 1 else 'foram dispensadas'}")
        if not dispensas:
            tipos[-1] = ("a pessoa pediu demissão" if pedidos == 1 else "todas pediram demissão")
        if not pedidos:
            tipos[-1] = ("a pessoa foi dispensada" if dispensas == 1 else "todas foram dispensadas")
        leitura["paragrafos"].append(
            f"Desde {mes_ano(saiu['Data'].min())}, {n_saidas} "
            f"{'pessoa saiu' if n_saidas == 1 else 'pessoas saíram'} de {nome_area}: "
            f"{' e '.join(tipos)}."
        )

    # --- 2. Motivo principal entre os que dependem de nós --------------------------------
    acionaveis = saiu[~saiu["Motivo informado"].isin(NAO_ACIONAVEIS)]
    contagem = acionaveis["Motivo informado"].value_counts()
    padroes = [m for m, q in contagem.items() if q >= MINIMO_PADRAO]

    if padroes:
        principal = padroes[0]
        grupo = saiu[saiu["Motivo informado"] == principal]
        k = len(grupo)

        # Faixa de risco: tempo de casa entre o menor e o maior do grupo;
        # tempo sem promoção a partir do quartil de 25% do grupo.
        casa_min, casa_max = float(grupo["casa"].min()), float(grupo["casa"].max())
        limiar = float(grupo["sem_promocao"].quantile(0.25))
        zona = {"casa_min": round(casa_min, 2), "casa_max": round(casa_max, 2),
                "sem_min": round(limiar, 2), "motivo": principal}
        risco = ativos[(ativos["casa"] >= casa_min) & (ativos["casa"] <= casa_max)
                       & (ativos["sem_promocao"] >= limiar)]

        nunca = int((~grupo["promovida"]).sum())
        perfil = (f"Quem saiu por \"{principal}\" tinha em média {anos(grupo['casa'].mean())} de casa "
                  f"e estava há {anos(grupo['sem_promocao'].mean())} sem promoção; "
                  f"{nunca} de {k} nunca {'foi promovido' if nunca == 1 else 'foram promovidos'}.")
        comum = descrever_grupo(grupo)
        if comum:
            perfil += f" Em comum: {comum}."
        leitura["paragrafos"].append(perfil)

        if len(risco):
            leitura["paragrafos"].append(
                f"Hoje, {len(risco)} {'pessoa ativa está' if len(risco) == 1 else 'pessoas ativas estão'} "
                f"na mesma faixa: entre {anos(casa_min)} e {anos(casa_max)} de casa e há "
                f"{anos(limiar)} ou mais sem promoção (a área sombreada no gráfico)."
            )
            leitura["numero"] = len(risco)
            leitura["numero_rotulo"] = (f"{'pessoa ativa' if len(risco) == 1 else 'pessoas ativas'} "
                                        f"no perfil de quem saiu por \"{principal}\"")
        else:
            leitura["paragrafos"].append(
                f"Nenhuma pessoa ativa está hoje na mesma faixa ({anos(casa_min)} a {anos(casa_max)} "
                f"de casa e {anos(limiar)} ou mais sem promoção)."
            )
            leitura["numero"] = k
            leitura["numero_rotulo"] = f"saídas por \"{principal}\""

        leitura["titulo"] = f"\"{principal}\" explica {k} de {n_saidas} saídas"
        leitura["acao"] = recomendar(principal, grupo, risco, limiar)

        # Segundo padrão, se houver: uma frase curta.
        if len(padroes) > 1:
            segundo = padroes[1]
            g2 = saiu[saiu["Motivo informado"] == segundo]
            frase = (f"Outro padrão: {len(g2)} saídas por \"{segundo}\", com {anos(g2['casa'].mean())} "
                     f"de casa em média.")
            comum2 = descrever_grupo(g2)
            if comum2:
                frase += f" {comum2[0].upper() + comum2[1:]}."
            frase += " " + recomendar(segundo, g2, ativos.iloc[0:0], 0)
            leitura["paragrafos"].append(frase)

    else:
        # Sem padrão: pouco dado ou só motivos que não dependem de carreira.
        parados = ativos[ativos["sem_promocao"] >= ANOS_PARADO]
        if n_saidas == 0:
            leitura["titulo"] = f"Nenhuma saída registrada em {nome_area}"
        else:
            motivos_txt = ", ".join(f"{q} por \"{m}\"" for m, q in saiu["Motivo informado"].value_counts().items())
            leitura["titulo"] = "Poucas saídas para apontar um padrão"
            leitura["paragrafos"].append(f"Motivos: {motivos_txt}. Com menos de {MINIMO_PADRAO} saídas "
                                         f"pelo mesmo motivo, ainda não dá para falar em padrão.")
        leitura["paragrafos"].append(
            f"{len(parados)} de {len(ativos)} pessoas ativas estão há {ANOS_PARADO} anos ou mais sem promoção."
        )
        leitura["numero"] = len(parados)
        leitura["numero_rotulo"] = f"pessoas ativas há {ANOS_PARADO} anos ou mais sem promoção"
        leitura["acao"] = ("Revisar o plano de carreira de quem está parado há mais tempo."
                           if len(parados) else "Nada pede ação agora nesta área.")
        risco = parados
        limiar = float(ANOS_PARADO)

    # --- 3. Pontos do gráfico --------------------------------------------------------------
    em_risco = set(risco["Matrícula"])
    pontos = []
    for _, p in pessoas.iterrows():
        pontos.append({
            "matricula": p["Matrícula"],
            "nome": p["Nome"],
            "iniciais": iniciais(p["Nome"]),
            "cargo": p["Cargo"],
            "area": p["Área"],
            "casa": round(float(p["casa"]), 2),
            "sem_promocao": round(float(p["sem_promocao"]), 2),
            "saiu": bool(p["saiu"]),
            "motivo": p["Motivo informado"] if p["saiu"] else None,
            "tipo_saida": p["Tipo"] if p["saiu"] else None,
            "data_saida": data_br(p["Data"]) if p["saiu"] else None,
            "em_risco": p["Matrícula"] in em_risco,
        })

    motivos = [{"motivo": m, "quantidade": int(q)}
               for m, q in saiu["Motivo informado"].value_counts().items()]

    leitura["pessoas_risco"] = [
        {"matricula": r["Matrícula"], "nome": r["Nome"], "cargo": r["Cargo"],
         "sem_promocao": anos(r["sem_promocao"])}
        for _, r in risco.sort_values("sem_promocao", ascending=False).iterrows()
    ]

    return {
        "area": area,
        "areas": filtro_areas,
        "data_referencia": data_br(base["referencia"]),
        "total_ativos": int(len(ativos)),
        "total_saidas": n_saidas,
        "motivos": motivos,
        "zona": zona,
        # Limite de tempo sem promoção usado para "em risco" nesta área (quartil do padrão ou 3 anos).
        "limiar_risco": round(limiar, 2),
        "leitura": leitura,
        "pontos": pontos,
    }


if __name__ == "__main__":
    import json
    for a in [None, "Operações", "Comercial", "Logística", "RH"]:
        r = montar_analise(a)
        print("=" * 20, a or "Todas", "| ativos", r["total_ativos"], "| saídas", r["total_saidas"])
        print(json.dumps({k: v for k, v in r["leitura"].items()}, ensure_ascii=False, indent=1))

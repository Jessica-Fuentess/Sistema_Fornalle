"""
gestor.py
---------
Tela "Visão do gestor": o relatório de uma equipe, para imprimir ou salvar em PDF.

Quem é a equipe? A coluna "Gestor" da aba Colaboradores diz a quem cada pessoa responde.
A equipe de um gestor = as pessoas ATIVAS que têm o nome dele nessa coluna (subordinados diretos).
"Diretoria" também aparece na coluna (é a quem os gerentes respondem) e entra na lista como uma equipe.

O relatório reaproveita as regras que já existem, sem criar regra nova:
1. Mapa: as pessoas da equipe, com o anel de férias (vencida / vence em 60 dias) da tela inicial.
2. Férias para programar: períodos com Status "Pendente" (ainda sem data) das pessoas da equipe,
   do prazo mais próximo para o mais distante. Cada um mostra a situação (vencida, vence em até
   60 dias ou no prazo) e o custo salário × 4/3 (a mesma conta das férias vencidas).
   As "Programadas" já têm data, então não entram na lista: aparecem só no total, para conferência.
3. 3 anos ou mais sem promoção: o mesmo limite "parado" das Análises, com o tempo calculado da
   última promoção (ou da admissão) até a data de referência.
4. Análises da equipe: quem saiu e tinha este gestor no cadastro (motivos e tipo de saída) e quem
   está na zona de risco de saída — a faixa calculada POR ÁREA (decisão da Jéssica, 08/12/2026),
   a mesma das telas Análises e Simulador de promoções.
Todos os textos são montados com números calculados aqui (nada fixo).
"""

from pathlib import Path

import pandas as pd

from servicos.analises import ANOS_PARADO, anos, calcular_pessoas, mes_ano, montar_analise
from servicos.dados_rh import (FATOR_FERIAS, ORDEM_AREAS, PLANILHA_RH, alertas_por_pessoa,
                               carregar_base, data_br, iniciais, sem_acento, tempo_de_casa)

DIRETORIA = "Diretoria"


def listar_gestores(base: dict) -> list[dict]:
    """Todos os nomes da coluna Gestor que têm pelo menos uma pessoa ativa na equipe."""
    ativos = base["ativos"]
    por_nome = ativos.set_index("Nome")
    gestores = []
    for nome, equipe in ativos.groupby("Gestor"):
        if nome in por_nome.index:            # o gestor também é um colaborador ativo
            g = por_nome.loc[nome]
            cargo, area = g["Cargo"], g["Área"]
        else:                                  # "Diretoria" não é uma pessoa da planilha
            cargo, area = "Diretoria", "Gerentes de área"
        gestores.append({"nome": nome, "cargo": cargo, "area": area, "equipe": int(len(equipe))})
    # Diretoria primeiro; depois por nome, sem tropeçar nos acentos.
    return sorted(gestores, key=lambda g: (g["nome"] != DIRETORIA, sem_acento(g["nome"])))


def montar_visao_gestor(gestor: str | None = None, caminho: Path = PLANILHA_RH) -> dict:
    base = carregar_base(caminho)
    referencia = base["referencia"]
    gestores = listar_gestores(base)
    nomes = [g["nome"] for g in gestores]
    if gestor not in nomes:
        # Sem escolha (ou nome que não existe): abre no primeiro gestor que é pessoa, não na Diretoria.
        gestor = next((n for n in nomes if n != DIRETORIA), nomes[0])
    info = next(g for g in gestores if g["nome"] == gestor)

    todas = calcular_pessoas(base)                       # tempo de casa e sem promoção de todo mundo
    equipe = todas[(todas["Gestor"] == gestor) & ~todas["saiu"]].copy()
    sairam = todas[(todas["Gestor"] == gestor) & todas["saiu"]].copy()
    ids = set(equipe["Matrícula"])

    # --- Zona de risco: a faixa da ÁREA de cada pessoa (mesma regra das Análises) -----------
    em_risco, limiar_area, motivo_area = set(), {}, {}
    for area in sorted(set(equipe["Área"])):
        analise = montar_analise(area, base=base)
        limiar_area[area] = analise["limiar_risco"]
        motivo_area[area] = analise["zona"]["motivo"] if analise["zona"] else None
        em_risco |= {p["matricula"] for p in analise["leitura"]["pessoas_risco"]} & ids

    # --- 1. Mapa da equipe ----------------------------------------------------------------
    alertas = alertas_por_pessoa(base)
    ordem_area = {a: i for i, a in enumerate(ORDEM_AREAS)}
    # Ordem do mapa: área (na ordem da identidade visual) e, dentro dela, nome sem acento.
    equipe["_ordem_area"] = equipe["Área"].map(lambda a: ordem_area.get(a, 99))
    equipe["_nome"] = equipe["Nome"].map(sem_acento)
    equipe = equipe.sort_values(["_ordem_area", "_nome"])
    pessoas = []
    for _, p in equipe.iterrows():
        alerta = alertas.get(p["Matrícula"])
        pessoas.append({
            "matricula": p["Matrícula"], "nome": p["Nome"], "iniciais": iniciais(p["Nome"]),
            "cargo": p["Cargo"], "area": p["Área"],
            "tempo_casa": tempo_de_casa(p["Data de admissão"], referencia),
            "alerta": alerta["tipo"] if alerta else None,
            "alerta_texto": alerta["texto"] if alerta else None,
            "parado": bool(p["sem_promocao"] >= ANOS_PARADO),
            "risco": p["Matrícula"] in em_risco,
        })

    # --- 2. Férias para programar (Pendentes da equipe) --------------------------------------
    ferias = base["ferias"].merge(equipe[["Matrícula", "Nome", "Salário"]], on="Matrícula")
    pendentes = ferias[ferias["Status"] == "Pendente"].sort_values("Limite para gozo")
    programadas = int((ferias["Status"] == "Programada").sum())
    lista_ferias = []
    for _, f in pendentes.iterrows():
        dias = int((f["Limite para gozo"] - referencia).days)
        if dias < 0:
            situacao, texto = "vencida", f"Venceu há {-dias} dias"
        elif dias <= 60:
            situacao, texto = "vencendo", "Vence hoje" if dias == 0 else f"Vence em {dias} dias"
        else:
            situacao, texto = "prazo", "No prazo"
        lista_ferias.append({
            "matricula": f["Matrícula"], "nome": f["Nome"],
            "periodo": f"{data_br(f['Início do aquisitivo'])} a {data_br(f['Fim do aquisitivo'])}",
            "limite": data_br(f["Limite para gozo"]),
            "situacao": situacao, "texto": texto,
            "custo": round(float(f["Salário"] * FATOR_FERIAS), 2),
        })
    custo_vencidas = round(sum(f["custo"] for f in lista_ferias if f["situacao"] == "vencida"), 2)

    # --- 3. 3 anos ou mais sem promoção ------------------------------------------------------
    parados = equipe[equipe["sem_promocao"] >= ANOS_PARADO].sort_values("sem_promocao", ascending=False)
    lista_parados = [{
        "matricula": p["Matrícula"], "nome": p["Nome"], "cargo": p["Cargo"],
        "sem_promocao": anos(p["sem_promocao"]),
        "desde": (f"última promoção em {data_br(p['ultima_promocao'])}" if p["promovida"]
                  else f"nunca promovido · admissão em {data_br(p['Data de admissão'])}"),
        "risco": p["Matrícula"] in em_risco,
    } for _, p in parados.iterrows()]

    # --- 4. Análises da equipe (texto gerado dos números) ------------------------------------
    paragrafos = []
    n_saidas = len(sairam)
    if n_saidas:
        motivos = sairam["Motivo informado"].value_counts()
        pedidos = int((sairam["Tipo"] == "Pedido de demissão").sum())
        principal, qtd = motivos.index[0], int(motivos.iloc[0])
        frase = (f"Desde {mes_ano(sairam['Data'].min())}, {n_saidas} "
                 f"{'pessoa saiu' if n_saidas == 1 else 'pessoas saíram'} da equipe "
                 f"({pedidos} por pedido de demissão). ")
        frase += (f"O motivo mais citado foi \"{principal}\" ({qtd} de {n_saidas})."
                  if qtd > 1 else f"Cada saída teve um motivo diferente.")
        paragrafos.append(frase)
    else:
        paragrafos.append("Ninguém saiu da equipe no período da planilha.")

    n_risco = len(em_risco)
    if n_risco:
        areas_txt = []
        for area in sorted({p["area"] for p in pessoas if p["risco"]}, key=lambda a: ordem_area.get(a, 99)):
            base_txt = (f"perfil de quem saiu por \"{motivo_area[area]}\"" if motivo_area[area]
                        else f"{ANOS_PARADO} anos ou mais sem promoção")
            areas_txt.append(f"em {area}, {anos(limiar_area[area])} ou mais sem promoção ({base_txt})")
        paragrafos.append(
            f"{n_risco} de {len(equipe)} {'pessoa está' if n_risco == 1 else 'pessoas estão'} na zona de "
            f"risco de saída da área: {'; '.join(areas_txt)}.")
    else:
        paragrafos.append("Ninguém da equipe está na zona de risco de saída da área.")

    return {
        "data_referencia": data_br(referencia),
        "gestores": gestores,
        "gestor": info,
        "numeros": {
            "equipe": int(len(equipe)),
            "ferias_programar": len(lista_ferias),
            "ferias_vencidas": sum(f["situacao"] == "vencida" for f in lista_ferias),
            "custo_vencidas": custo_vencidas,
            "ferias_programadas": programadas,
            "parados": len(lista_parados),
            "risco": n_risco,
            "saidas": n_saidas,
        },
        "pessoas": pessoas,
        "ferias": lista_ferias,
        "parados": lista_parados,
        "analise": {
            "paragrafos": paragrafos,
            "saidas": [{"nome": s["Nome"], "cargo": s["Cargo"], "data": data_br(s["Data"]),
                        "tipo": s["Tipo"], "motivo": s["Motivo informado"]}
                       for _, s in sairam.sort_values("Data", ascending=False).iterrows()],
        },
    }


if __name__ == "__main__":
    # Conferência rápida no terminal: um resumo por gestor.
    r = montar_visao_gestor()
    for g in r["gestores"]:
        v = montar_visao_gestor(g["nome"])
        n = v["numeros"]
        print(f"{g['nome']:<28} equipe {n['equipe']:>2} | férias p/ programar {n['ferias_programar']:>2} "
              f"(vencidas {n['ferias_vencidas']}, R$ {n['custo_vencidas']:>9.2f}) | programadas {n['ferias_programadas']} "
              f"| 3+ anos {n['parados']:>2} | risco {n['risco']:>2} | saídas {n['saidas']}")

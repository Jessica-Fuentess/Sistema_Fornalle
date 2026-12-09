"""
simulacao.py
------------
Tela "Simulador de promoções": quanto custa promover quem está em risco de sair? NADA aqui grava na planilha.

Passo a passo:
1. Quem está em risco: a mesma regra aprovada na tela de Análises, calculada ÁREA POR ÁREA
   (cada área tem o seu limite de tempo sem promoção, tirado do histórico de saídas dela).
2. Ordem de prioridade ("quem tem mais risco de sair primeiro"), em dois níveis:
   a) Risco ALTO: áreas com um padrão de saídas de verdade (3+ saídas pelo mesmo motivo), em que a
      pessoa está no mesmo perfil de quem já saiu. O histórico mostra que esse perfil sai.
   b) Risco MÉDIO: áreas sem padrão, em que usamos o limite simples de 3 anos sem promoção.
   Dentro de cada nível: quanto a pessoa já passou do limite da área. Ex.: limite 5,3 anos e a pessoa
   está há 9,4 anos sem promoção → passou 4,1 anos. Empate: mais tempo sem promoção vem antes.
3. Custo de cada promoção para a EMPRESA, por mês (decisão da Jéssica em 08/12/2026: incluir encargos):
     aumento no salário = salário atual × 15%
     custo mensal       = aumento × (1 + provisões) × (1 + encargos)
   - Provisões: o aumento também entra no 13º (1/12 por mês) e nas férias + 1/3 (1/12 × 4/3 = 1/9 por mês).
   - Encargos sobre tudo isso: INSS patronal, RAT, terceiros e FGTS (tabela ENCARGOS abaixo).
   Por que a empresa paga INSS patronal (e não Simples Nacional)? A receita de vendas da Fornalle
   no Financeiro.xlsx passa de R$ 36 milhões por ano, acima do limite do Simples (R$ 4,8 milhões).
   Ex.: salário R$ 2.055,87 → aumento R$ 308,38 → custo para a empresa R$ 503,89 por mês.
4. Custo acumulado na ordem da fila. Com um orçamento de R$ X por mês, entra todo mundo cuja soma
   acumulada cabe em X, seguindo a fila (sem pular ninguém: a prioridade é respeitada).
   Como a fila é fixa, a tela só compara o orçamento com o acumulado: a regra fica toda aqui no Python.
"""

from pathlib import Path

from servicos.analises import calcular_pessoas, montar_analise
from servicos.dados_rh import ORDEM_AREAS, PLANILHA_RH, carregar_base, data_br, iniciais, sem_acento

AUMENTO_PROMOCAO = 0.15  # 15% em cada promoção (pedido da diretoria)

# Encargos que a empresa paga sobre o salário (alíquotas de referência para indústria fora do Simples).
# RAT depende do grau de risco do CNAE (1%, 2% ou 3%); usamos 3% (fábrica de alimentos) até o Financeiro confirmar.
# Mudou alguma alíquota? Basta trocar aqui: a tela mostra o que estiver nesta tabela.
ENCARGOS = [
    ("INSS patronal", 0.20),
    ("RAT (risco de acidente)", 0.03),
    ("Terceiros (Sistema S, salário-educação, Incra)", 0.058),
    ("FGTS", 0.08),
]
# Provisões: cada R$ 1 a mais de salário por mês gera 1/12 de 13º e 1/9 de férias + 1/3.
PROVISOES = [
    ("13º salário", 1 / 12),
    ("Férias + 1/3", 1 / 9),
]
TAXA_ENCARGOS = sum(t for _, t in ENCARGOS)      # 36,8%
TAXA_PROVISOES = sum(t for _, t in PROVISOES)    # 19,4%
FATOR_CUSTO = (1 + TAXA_PROVISOES) * (1 + TAXA_ENCARGOS)  # 1,634 → cada R$ 1 de aumento custa R$ 1,63


def montar_simulacao(caminho: Path = PLANILHA_RH) -> dict:
    base = carregar_base(caminho)
    pessoas = calcular_pessoas(base)
    ativos = pessoas[~pessoas["saiu"]].copy()

    # --- 1. Risco por área (mesma regra da tela de Análises) ---------------------------
    limiar_area, em_risco, motivo_area = {}, set(), {}
    for area in sorted(set(ativos["Área"])):
        analise = montar_analise(area, base=base)
        limiar_area[area] = analise["limiar_risco"]
        motivo_area[area] = analise["zona"]["motivo"] if analise["zona"] else None
        em_risco |= {p["matricula"] for p in analise["leitura"]["pessoas_risco"]}

    # --- 2. Fila de prioridade --------------------------------------------------------
    fila = ativos[ativos["Matrícula"].isin(em_risco)].copy()
    fila["limiar"] = fila["Área"].map(limiar_area)
    fila["passou"] = fila["sem_promocao"] - fila["limiar"]
    fila["nivel"] = fila["Área"].map(lambda a: 1 if motivo_area[a] else 2)  # 1 = alto, 2 = médio
    fila = fila.sort_values(["nivel", "passou", "sem_promocao"], ascending=[True, False, False])

    # --- 3 e 4. Custo e acumulado -----------------------------------------------------
    fila["aumento"] = (fila["Salário"] * AUMENTO_PROMOCAO).round(2)       # o que a pessoa recebe a mais
    fila["custo"] = (fila["aumento"] * FATOR_CUSTO).round(2)                # o que a empresa paga a mais
    fila["acumulado"] = fila["custo"].cumsum().round(2)

    candidatos = []
    for posicao, (_, p) in enumerate(fila.iterrows(), start=1):
        motivo = motivo_area[p["Área"]]
        candidatos.append({
            "posicao": posicao,
            "matricula": p["Matrícula"],
            "nome": p["Nome"],
            "iniciais": iniciais(p["Nome"]),
            "cargo": p["Cargo"],
            "area": p["Área"],
            "salario": round(float(p["Salário"]), 2),
            "salario_novo": round(float(p["Salário"]) * (1 + AUMENTO_PROMOCAO), 2),
            "aumento": float(p["aumento"]),
            "custo": float(p["custo"]),
            "acumulado": float(p["acumulado"]),
            "sem_promocao": round(float(p["sem_promocao"]), 1),
            "limiar": round(float(p["limiar"]), 1),
            "nivel": "alto" if p["nivel"] == 1 else "medio",
            "por_que": (f"{p['sem_promocao']:.1f} anos sem promoção; o limite em {p['Área']} é "
                        f"{p['limiar']:.1f} anos".replace(".", ",")
                        + (f" (perfil de quem saiu por \"{motivo}\")" if motivo else " (3 anos parado)")),
        })

    # --- Mapa da empresa (todas as pessoas ativas, agrupadas por área) -------------------
    areas = []
    for area in ORDEM_AREAS + sorted(set(ativos["Área"]) - set(ORDEM_AREAS), key=sem_acento):
        grupo = ativos[ativos["Área"] == area].sort_values("Nome", key=lambda s: s.map(sem_acento))
        if grupo.empty:
            continue
        areas.append({
            "nome": area,
            "limiar": limiar_area.get(area),
            "pessoas": [{"matricula": p["Matrícula"], "nome": p["Nome"], "iniciais": iniciais(p["Nome"]),
                         "cargo": p["Cargo"], "risco": p["Matrícula"] in em_risco}
                        for _, p in grupo.iterrows()],
        })

    total = round(float(fila["custo"].sum()), 2)
    return {
        "data_referencia": data_br(base["referencia"]),
        "aumento": AUMENTO_PROMOCAO,
        "total_ativos": int(len(ativos)),
        "total_risco": int(len(fila)),
        "custo_total": total,
        "aumento_total": round(float(fila["aumento"].sum()), 2),
        "encargos": {
            "itens": [{"nome": n, "taxa": t} for n, t in ENCARGOS],
            "provisoes": [{"nome": n, "taxa": round(t, 4)} for n, t in PROVISOES],
            "taxa_encargos": round(TAXA_ENCARGOS, 4),
            "taxa_provisoes": round(TAXA_PROVISOES, 4),
            "fator": round(FATOR_CUSTO, 4),
        },
        "folha_atual": round(float(ativos["Salário"].sum()), 2),  # só salários (como no Financeiro)
        "candidatos": candidatos,
        "areas": areas,
    }


if __name__ == "__main__":
    s = montar_simulacao()
    print("ativos", s["total_ativos"], "em risco", s["total_risco"], "custo total/mês", s["custo_total"],
          "folha", s["folha_atual"])
    for c in s["candidatos"]:
        print(f"{c['posicao']:>2} {c['nome']:<28} {c['area']:<11} R$ {c['custo']:>8.2f}  acum {c['acumulado']:>9.2f}  {c['por_que']}")

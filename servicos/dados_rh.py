"""
dados_rh.py
-----------
Toda a parte de DADOS da Central de Pessoas fica aqui, separada da parte de tela.

Ideia geral (passo a passo):
1. Abrir a planilha Pessoas_RH.xlsx com o pandas (só leitura: nada é gravado).
2. Descobrir a data de referência na aba "Leia-me" (nunca usamos a data de hoje).
3. Montar a lista de pessoas ATIVAS: Status "Ativo" no cadastro E sem registro na aba
   Desligamentos (quem tem desligamento registrado já saiu, mesmo que o cadastro diga Ativo).
4. Classificar as férias em aberto: vencidas e vencendo nos próximos 60 dias.
5. Montar o que cada tela precisa:
   - montar_tela_inicial(): números, bloco "Precisa de você" e mapa de pessoas;
   - montar_ficha(matricula): dados da pessoa e a linha do tempo.

Por que pandas? Porque cada aba vira uma "tabela" (DataFrame) e as regras viram filtros
legíveis, quase como um filtro do Excel escrito em código.
"""

import os
import unicodedata
from pathlib import Path

import pandas as pd

# Caminho da planilha, a partir da pasta do projeto (funciona em qualquer computador).
PASTA_PROJETO = Path(__file__).resolve().parent.parent
# Nos testes, a variável de ambiente PLANILHA_RH aponta para uma CÓPIA da planilha,
# para nunca mexer na verdadeira sem querer.
PLANILHA_RH = Path(os.environ.get("PLANILHA_RH") or PASTA_PROJETO / "dados" / "Pessoas_RH.xlsx")

# Janela do alerta "vence em breve": 60 dias depois da data de referência.
DIAS_ALERTA = 60

# Férias valem 1 salário + 1/3 constitucional = salário × 4/3.
FATOR_FERIAS = 4 / 3

# Ordem fixa das áreas no mapa (a mesma da identidade visual, para as cores baterem).
ORDEM_AREAS = ["Operações", "Logística", "Comercial", "Financeiro",
               "Marketing", "TI", "RH", "Qualidade"]


# =====================================================================================
# Funções pequenas de apoio
# =====================================================================================

def ler_data_referencia(caminho: Path) -> pd.Timestamp:
    """Procura na aba Leia-me a linha 'Data de referência' e devolve a data ao lado."""
    leia_me = pd.read_excel(caminho, sheet_name="Leia-me", header=None)
    for _, linha in leia_me.iterrows():
        if str(linha[0]).strip().lower() == "data de referência":
            return pd.Timestamp(linha[1]).normalize()
    # Se a planilha mudar e a linha sumir, é melhor avisar do que inventar uma data.
    raise ValueError("Não achei a 'Data de referência' na aba Leia-me.")


def sem_acento(texto: str) -> str:
    """'Jéssica' -> 'jessica': usado só para ordenar nomes do jeito que a gente espera."""
    return unicodedata.normalize("NFD", str(texto)).encode("ascii", "ignore").decode().lower()


def iniciais(nome: str) -> str:
    """'Débora Fernandes Lopes' -> 'DL' (primeiro nome + último sobrenome)."""
    partes = str(nome).split()
    if len(partes) == 1:
        return partes[0][:2].upper()
    return (partes[0][0] + partes[-1][0]).upper()


def data_br(data) -> str:
    """Timestamp -> 'dd/mm/aaaa'."""
    return pd.Timestamp(data).strftime("%d/%m/%Y")


def tempo_de_casa(admissao: pd.Timestamp, referencia: pd.Timestamp) -> str:
    """Conta anos e meses completos entre a admissão e a data de referência.
    Ex.: 05/08/2013 a 15/10/2026 -> '13 anos e 2 meses'."""
    meses = (referencia.year - admissao.year) * 12 + (referencia.month - admissao.month)
    if referencia.day < admissao.day:  # o mês corrente ainda não fechou
        meses -= 1
    anos, meses = divmod(max(meses, 0), 12)
    partes = []
    if anos:
        partes.append(f"{anos} ano" + ("s" if anos > 1 else ""))
    if meses:
        partes.append(f"{meses} " + ("meses" if meses > 1 else "mês"))
    return " e ".join(partes) or "menos de 1 mês"


def periodo_texto(linha) -> str:
    """Período aquisitivo em texto curto: '2024/2025'."""
    return f"{linha['Início do aquisitivo'].year}/{linha['Fim do aquisitivo'].year}"


# =====================================================================================
# Leitura e regras (usadas pelas duas telas)
# =====================================================================================

def carregar_base(caminho: Path = PLANILHA_RH) -> dict:
    """Lê as abas, aplica as regras de ativo e de férias, e devolve tudo num dicionário."""

    # --- 1. Leitura das abas -------------------------------------------------------------
    referencia = ler_data_referencia(caminho)
    colaboradores = pd.read_excel(caminho, sheet_name="Colaboradores")
    movimentacoes = pd.read_excel(caminho, sheet_name="Movimentações")
    ferias = pd.read_excel(caminho, sheet_name="Férias")
    desligamentos = pd.read_excel(caminho, sheet_name="Desligamentos")

    # Garante que as colunas de data sejam datas de verdade (e não texto).
    for coluna in ["Início do aquisitivo", "Fim do aquisitivo", "Limite para gozo", "Início do gozo"]:
        ferias[coluna] = pd.to_datetime(ferias[coluna])
    colaboradores["Data de admissão"] = pd.to_datetime(colaboradores["Data de admissão"])
    desligamentos["Data"] = pd.to_datetime(desligamentos["Data"])
    movimentacoes["Data"] = pd.to_datetime(movimentacoes["Data"])

    # --- 2. Quem está ativo --------------------------------------------------------------
    # Regra: Status "Ativo" E matrícula fora da aba Desligamentos.
    saiu = colaboradores["Matrícula"].isin(desligamentos["Matrícula"])
    ativos = colaboradores[(colaboradores["Status"] == "Ativo") & ~saiu].copy()

    # Casos em que o cadastro diz "Ativo", mas existe desligamento (vale mostrar o aviso).
    inconsistentes = colaboradores[(colaboradores["Status"] == "Ativo") & saiu]

    # --- 3. Férias em aberto de quem está ativo -------------------------------------------
    # "Em aberto" = qualquer período que ainda não foi Realizado (Pendente ou Programada).
    em_aberto = ferias[ferias["Status"] != "Realizada"].merge(
        ativos[["Matrícula", "Salário"]], on="Matrícula", how="inner"
    )
    # Custo de cada período: salário atual × 4/3, arredondado em centavos POR PERÍODO (cada período é um
    # pagamento). Os totais somam esses valores já arredondados. Decisão da Jéssica (08/12/2026), para a
    # tela Início e a Visão do gestor mostrarem o mesmo valor.
    em_aberto["Custo"] = (em_aberto["Salário"] * FATOR_FERIAS).round(2)

    # Vencida: o prazo para gozar (Limite para gozo) já passou na data de referência.
    vencidas = em_aberto[em_aberto["Limite para gozo"] < referencia].copy()

    # Vence em breve: prazo entre a data de referência e +60 dias (os dois dias contam)...
    limite_alerta = referencia + pd.Timedelta(days=DIAS_ALERTA)
    # ...a não ser que já estejam programadas para começar dentro do prazo: aí o risco está
    # resolvido e o alerta some. (Programada para depois do prazo continua em alerta.)
    resolvida = (em_aberto["Status"] == "Programada") & (
        em_aberto["Início do gozo"] <= em_aberto["Limite para gozo"]
    )
    vencendo = em_aberto[
        (em_aberto["Limite para gozo"] >= referencia)
        & (em_aberto["Limite para gozo"] <= limite_alerta)
        & ~resolvida
    ].copy()

    return {
        "referencia": referencia,
        "limite_alerta": limite_alerta,
        "colaboradores": colaboradores,
        "movimentacoes": movimentacoes,
        "ferias": ferias,
        "desligamentos": desligamentos,
        "ativos": ativos,
        "inconsistentes": inconsistentes,
        "vencidas": vencidas,
        "vencendo": vencendo,
    }


def alertas_por_pessoa(base: dict) -> dict:
    """Um alerta por pessoa (o mais grave), com tipo, texto e custo.

    - vencida: soma o custo de todos os períodos já vencidos (dinheiro que já é devido).
    - vencendo: soma o custo dos períodos que vencem em até 60 dias (quanto vai custar
      se ninguém agir). Se a pessoa tem as duas coisas, vale a vencida, que é mais grave.
    """
    referencia = base["referencia"]
    alertas = {}

    for mat, grupo in base["vencidas"].groupby("Matrícula"):
        qtd = len(grupo)
        alertas[mat] = {
            "tipo": "vencida",
            "texto": f"{qtd} férias vencidas" if qtd > 1 else "Férias vencidas",
            "custo": round(float(grupo["Custo"].sum()), 2),
            "periodos": qtd,
        }

    for mat, grupo in base["vencendo"].groupby("Matrícula"):
        if mat in alertas:  # vencida pesa mais que "vence em breve"
            continue
        dias = int((grupo["Limite para gozo"].min() - referencia).days)
        alertas[mat] = {
            "tipo": "vencendo",
            "texto": "Férias vencem hoje" if dias == 0 else f"Férias vencem em {dias} dias",
            "custo": round(float(grupo["Custo"].sum()), 2),
            "periodos": len(grupo),
            "dias": dias,
        }
    return alertas


# =====================================================================================
# Tela inicial
# =====================================================================================

def montar_tela_inicial(caminho: Path = PLANILHA_RH) -> dict:
    """Números, bloco 'Precisa de você' e mapa de pessoas da tela inicial."""
    base = carregar_base(caminho)
    ativos, vencidas, vencendo = base["ativos"], base["vencidas"], base["vencendo"]
    alertas = alertas_por_pessoa(base)

    # --- Mapa: pessoas ativas agrupadas por área -----------------------------------------
    areas = []
    nomes_areas = ORDEM_AREAS + sorted(set(ativos["Área"]) - set(ORDEM_AREAS))
    for area in nomes_areas:
        # Ordem alfabética ignorando acentos ("Jéssica" vem antes de "João").
        pessoas_area = ativos[ativos["Área"] == area].sort_values(
            "Nome", key=lambda s: s.map(sem_acento)
        )
        if pessoas_area.empty:
            continue
        areas.append({
            "nome": area,
            "pessoas": [
                {
                    "matricula": p["Matrícula"],
                    "nome": p["Nome"],
                    "iniciais": iniciais(p["Nome"]),
                    "cargo": p["Cargo"],
                    "alerta": alertas.get(p["Matrícula"]),
                }
                for _, p in pessoas_area.iterrows()
            ],
        })

    # --- Precisa de você: quem tem alerta, do maior custo para o menor --------------------
    dados_pessoa = ativos.set_index("Matrícula")
    precisa = []
    for mat, alerta in alertas.items():
        p = dados_pessoa.loc[mat]
        precisa.append({
            "matricula": mat,
            "nome": p["Nome"],
            "iniciais": iniciais(p["Nome"]),
            "cargo": p["Cargo"],
            "area": p["Área"],
            **alerta,
        })
    precisa.sort(key=lambda item: item["custo"], reverse=True)

    return {
        "data_referencia": data_br(base["referencia"]),
        "ativos": int(len(ativos)),
        "ferias_vencidas": {
            "custo": round(float(vencidas["Custo"].sum()), 2),
            "periodos": int(len(vencidas)),
            "pessoas": int(vencidas["Matrícula"].nunique()),
        },
        "ferias_vencendo": {
            "quantidade": int(len(vencendo)),
            "pessoas": int(vencendo["Matrícula"].nunique()),
            "custo": round(float(vencendo["Custo"].sum()), 2),
            "ate": data_br(base["limite_alerta"]),
        },
        "precisa_de_voce": precisa,
        "avisos": [
            f"{r['Nome']} ({r['Matrícula']}) está como Ativo no cadastro, mas tem "
            f"desligamento registrado. Não contei como ativo."
            for _, r in base["inconsistentes"].iterrows()
        ],
        "areas": areas,
    }


# =====================================================================================
# Ficha da pessoa
# =====================================================================================

def montar_ficha(matricula: str, caminho: Path = PLANILHA_RH) -> dict | None:
    """Dados da ficha e a linha do tempo de uma pessoa. None se não achar.
    Também abre a ficha de quem já saiu (para a tela de Análises), só para leitura:
    o tempo de casa vai até o desligamento e as ações de gravar não aparecem."""
    base = carregar_base(caminho)
    referencia = base["referencia"]
    colaboradores = base["colaboradores"]

    encontrada = colaboradores[colaboradores["Matrícula"] == matricula]
    if encontrada.empty:
        return None
    p = encontrada.iloc[0]
    admissao = p["Data de admissão"]

    # Saiu? Vale a aba Desligamentos (mesma regra de "ativo" da tela inicial).
    deslig = base["desligamentos"][base["desligamentos"]["Matrícula"] == matricula]
    saiu = None
    if not deslig.empty:
        d = deslig.iloc[0]
        saiu = {"data": data_br(d["Data"]), "tipo": d["Tipo"], "motivo": d["Motivo informado"]}
    elif p["Status"] != "Ativo":
        saiu = {"data": None, "tipo": "Desligado", "motivo": "sem registro na aba Desligamentos"}
    fim = pd.Timestamp(deslig.iloc[0]["Data"]) if not deslig.empty else referencia

    mov = base["movimentacoes"]
    mov = mov[mov["Matrícula"] == matricula].sort_values("Data")
    promocoes = mov[mov["Tipo"] == "Promoção"]
    ferias = base["ferias"][base["ferias"]["Matrícula"] == matricula]

    # Conjuntos para saber, período a período, se está vencido ou vencendo.
    chave = lambda df: set(zip(df["Matrícula"], df["Início do aquisitivo"]))
    vencidas = chave(base["vencidas"])
    vencendo = chave(base["vencendo"])

    eventos = []

    # 1) Admissão: o cargo de entrada é o "Cargo anterior" da primeira movimentação
    #    (se a pessoa nunca teve movimentação, ainda está no mesmo cargo).
    cargo_entrada = mov.iloc[0]["Cargo anterior"] if not mov.empty else p["Cargo"]
    eventos.append({
        "data": admissao, "tipo": "admissao", "titulo": "Admissão",
        "detalhe": f"Entrou como {cargo_entrada}",
    })

    # 2) Promoções: cargo antes e depois, e quanto o salário subiu.
    for _, m in promocoes.iterrows():
        aumento = (m["Salário novo"] / m["Salário anterior"] - 1) * 100
        eventos.append({
            "data": m["Data"], "tipo": "promocao", "titulo": f"Promoção para {m['Cargo novo']}",
            "detalhe": f"Antes: {m['Cargo anterior']} · salário +{aumento:.1f}%".replace(".", ","),
        })

    # 3) Férias: cada período aquisitivo vira um marco.
    #    (De quem já saiu, só mostramos as férias tiradas: as em aberto foram acertadas na rescisão.)
    if saiu:
        ferias = ferias[ferias["Status"] == "Realizada"]
    for _, f in ferias.iterrows():
        periodo = periodo_texto(f)
        k = (f["Matrícula"], f["Início do aquisitivo"])
        if f["Status"] == "Realizada":
            eventos.append({
                "data": f["Início do gozo"], "tipo": "ferias", "titulo": "Férias",
                "detalhe": f"{int(f['Dias gozados'])} dias · período {periodo}",
            })
        elif k in vencidas:
            eventos.append({
                "data": f["Limite para gozo"], "tipo": "vencida", "titulo": "Férias venceram",
                "detalhe": f"Período {periodo} não foi tirado no prazo"
                           + (f" · programado para {data_br(f['Início do gozo'])}"
                              if f["Status"] == "Programada" and pd.notna(f["Início do gozo"]) else ""),
            })
        elif f["Status"] == "Programada" and pd.notna(f["Início do gozo"]):
            # Programada: o marco fica na data marcada para começar.
            extra = (f" · prazo {data_br(f['Limite para gozo'])}" if k in vencendo else "")
            eventos.append({
                "data": f["Início do gozo"],
                "tipo": "vencendo" if k in vencendo else "programada",
                "titulo": "Férias programadas",
                "detalhe": f"Período {periodo}{extra}",
            })
        else:
            # Pendente e ainda no prazo: o marco fica no limite para tirar.
            dias = (f["Limite para gozo"] - referencia).days
            eventos.append({
                "data": f["Limite para gozo"],
                "tipo": "vencendo" if k in vencendo else "pendente",
                "titulo": f"Prazo das férias (em {dias} dias)" if dias else "Prazo das férias (hoje)",
                "detalhe": f"Período {periodo} ainda não marcado",
            })

    # 4) Desligamento, para quem saiu.
    if not deslig.empty:
        eventos.append({
            "data": fim, "tipo": "saida", "titulo": f"Saída: {saiu['tipo']}",
            "detalhe": f"Motivo informado: {saiu['motivo']}",
        })

    # Mais recente primeiro; marca o que fica depois da data de referência.
    eventos.sort(key=lambda e: e["data"], reverse=True)
    for e in eventos:
        e["futuro"] = bool(e["data"] > referencia)
        e["data"] = data_br(e["data"])

    alerta = None if saiu else alertas_por_pessoa(base).get(matricula)

    # Para o formulário "Programar férias": os períodos que ainda não foram tirados.
    periodos_em_aberto = []
    abertas = ferias[ferias["Status"] != "Realizada"] if not saiu else ferias.iloc[0:0]
    for _, f in abertas.sort_values("Início do aquisitivo").iterrows():
        k = (f["Matrícula"], f["Início do aquisitivo"])
        situacao = "vencida" if k in vencidas else ("vencendo" if k in vencendo else f["Status"].lower())
        periodos_em_aberto.append({
            "inicio_aquisitivo": f["Início do aquisitivo"].strftime("%Y-%m-%d"),
            "periodo": periodo_texto(f),
            "pode_comecar": (f["Fim do aquisitivo"] + pd.Timedelta(days=1)).strftime("%Y-%m-%d"),
            "limite": data_br(f["Limite para gozo"]),
            "limite_iso": f["Limite para gozo"].strftime("%Y-%m-%d"),
            "dias": int(f["Dias de direito"]),
            "status": f["Status"],
            "situacao": situacao,
            "programada_para": data_br(f["Início do gozo"]) if pd.notna(f["Início do gozo"]) else None,
        })

    # Para o formulário "Registrar promoção": cargos que já existem na empresa (sugestões).
    cargos = sorted(set(base["colaboradores"]["Cargo"]) | set(base["movimentacoes"]["Cargo novo"]),
                    key=sem_acento)

    return {
        "matricula": matricula,
        "nome": p["Nome"],
        "iniciais": iniciais(p["Nome"]),
        "area": p["Área"],
        "cargo": p["Cargo"],
        "gestor": p["Gestor"],
        "salario": round(float(p["Salário"]), 2),
        "admissao": data_br(admissao),
        "tempo_de_casa": tempo_de_casa(admissao, fim),
        "saiu": saiu,
        "promocoes": int(len(promocoes)),
        "ultima_promocao": data_br(promocoes.iloc[-1]["Data"]) if not promocoes.empty else None,
        "alerta": alerta,
        "data_referencia": data_br(referencia),
        "data_referencia_iso": referencia.strftime("%Y-%m-%d"),
        "admissao_iso": admissao.strftime("%Y-%m-%d"),
        "eventos": eventos,
        "periodos_em_aberto": periodos_em_aberto,
        "cargos": cargos,
    }


# Permite testar só a parte de dados no terminal:  python -m servicos.dados_rh
if __name__ == "__main__":
    import json
    resumo = montar_tela_inicial()
    print(json.dumps({k: v for k, v in resumo.items() if k not in ("areas", "precisa_de_voce")},
                     ensure_ascii=False, indent=2))
    print("\nPrecisa de você:")
    for item in resumo["precisa_de_voce"]:
        print(f"  {item['tipo']:9} R$ {item['custo']:>10,.2f}  {item['nome']} ({item['texto']})")
    print("\nFicha VA0069:")
    print(json.dumps(montar_ficha("VA0069"), ensure_ascii=False, indent=2))

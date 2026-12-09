"""
gravacao.py
-----------
Tudo que GRAVA na planilha Pessoas_RH.xlsx fica aqui. As telas só leem (dados_rh.py);
este arquivo é o único que escreve.

Antes de gravar, sempre nesta ordem (passo a passo):
1. Conferir se o Excel está com a planilha aberta. Se estiver, parar e avisar
   (gravar por cima de um arquivo aberto perderia o que a pessoa está digitando).
2. Fazer uma cópia de segurança em dados/copias_de_seguranca/ com data e hora no nome.
3. Fazer a mudança com o openpyxl (ele mexe nas células sem apagar a formatação).
4. Registrar na aba Histórico: quando, quem, o quê, de quem e o detalhe.
5. Salvar num arquivo temporário e só então trocar pelo original. Se algo der errado
   no meio, a planilha original continua intacta.

Por que openpyxl e não pandas para gravar? O pandas reescreveria a planilha inteira e
perderia formatos (R$, datas) e as tabelas do Excel. O openpyxl altera só as células.
"""

import getpass
import os
import shutil
from copy import copy
from datetime import date, datetime
from pathlib import Path

import pandas as pd
from openpyxl import load_workbook

from servicos.dados_rh import PLANILHA_RH, carregar_base, data_br


class PlanilhaAberta(Exception):
    """A planilha está aberta no Excel: não dá para gravar agora."""


class DadoInvalido(Exception):
    """O que foi digitado não passou na conferência (mensagem pronta para a tela)."""


def reais(valor: float) -> str:
    """1234.5 -> 'R$ 1.234,50' (formato brasileiro)."""
    texto = f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {texto}"


# =====================================================================================
# 1. Conferir se o Excel está com o arquivo aberto
# =====================================================================================

def conferir_excel_fechado(caminho: Path) -> None:
    """Duas checagens, porque cada uma pega um caso:
    a) o Excel cria um arquivo oculto '~$Nome.xlsx' na mesma pasta enquanto a planilha está aberta;
    b) no Windows, o Excel tranca o arquivo: abrir para escrita dá PermissionError.
    """
    trava = caminho.with_name("~$" + caminho.name)
    if trava.exists():
        raise PlanilhaAberta()
    try:
        with open(caminho, "r+b"):
            pass
    except PermissionError:
        raise PlanilhaAberta()


# =====================================================================================
# 2. Cópia de segurança
# =====================================================================================

def fazer_copia_de_seguranca(caminho: Path) -> Path:
    pasta = caminho.parent / "copias_de_seguranca"
    pasta.mkdir(exist_ok=True)
    destino = pasta / f"{caminho.stem}_{datetime.now():%Y-%m-%d_%H%M%S}{caminho.suffix}"
    shutil.copy2(caminho, destino)
    return destino


# =====================================================================================
# Ajudantes do openpyxl
# =====================================================================================

def mapa_colunas(ws) -> dict:
    """{'Matrícula': 1, 'Nome': 2, ...}: acha a coluna pelo nome do cabeçalho, não pela letra.
    Assim, se alguém mudar a ordem das colunas no Excel, o sistema continua certo."""
    return {str(c.value).strip(): c.column for c in ws[1] if c.value is not None}


def achar_linha(ws, colunas: dict, **filtros) -> int | None:
    """Número da linha em que todas as colunas batem com os filtros (ou None)."""
    for linha in range(2, ws.max_row + 1):
        if all(_igual(ws.cell(linha, colunas[nome]).value, valor) for nome, valor in filtros.items()):
            return linha
    return None


def _igual(celula, valor) -> bool:
    # Datas do Excel chegam como datetime; comparamos só o dia.
    if isinstance(celula, datetime) and isinstance(valor, (date, pd.Timestamp)):
        return celula.date() == pd.Timestamp(valor).date()
    return celula == valor


def acrescentar_linha(ws, valores: dict, nome_tabela: str | None = None) -> int:
    """Escreve uma linha nova no fim da aba, copiando o estilo (R$, data) da linha de cima,
    e aumenta a 'Tabela' do Excel para incluir a linha nova (senão ela fica de fora dos filtros)."""
    colunas = mapa_colunas(ws)
    nova = ws.max_row + 1
    for nome, valor in valores.items():
        celula = ws.cell(nova, colunas[nome], valor)
        modelo = ws.cell(nova - 1, colunas[nome]) if nova > 2 else None
        if modelo is not None and modelo.has_style:
            celula._style = copy(modelo._style)
        if isinstance(valor, (date, datetime)) and celula.number_format == "General":
            celula.number_format = "dd/mm/yyyy"
    if nome_tabela and nome_tabela in ws.tables:
        tabela = ws.tables[nome_tabela]
        inicio = tabela.ref.split(":")[0]
        fim_coluna = "".join(ch for ch in tabela.ref.split(":")[1] if ch.isalpha())
        tabela.ref = f"{inicio}:{fim_coluna}{nova}"
    return nova


def registrar_historico(wb, acao: str, matricula: str, detalhe: str) -> None:
    """Aba Histórico: uma linha por mudança. 'Data e hora' é o momento real da gravação."""
    ws = wb["Histórico"]
    acrescentar_linha(ws, {
        "Data e hora": datetime.now().replace(microsecond=0),
        "Usuário": os.environ.get("USUARIO_SISTEMA") or getpass.getuser(),
        "Ação": acao,
        "Matrícula": matricula,
        "Detalhe": detalhe,
    })
    colunas = mapa_colunas(ws)
    ws.cell(ws.max_row, colunas["Data e hora"]).number_format = "dd/mm/yyyy hh:mm"


def salvar_com_seguranca(wb, caminho: Path) -> None:
    """Salva num temporário e troca pelo original de uma vez (os.replace)."""
    temporario = caminho.with_name(caminho.stem + "_gravando.tmp.xlsx")
    wb.save(temporario)
    try:
        os.replace(temporario, caminho)
    except PermissionError:
        temporario.unlink(missing_ok=True)
        raise PlanilhaAberta()


def _gravar(caminho: Path, mudanca) -> str:
    """Roteiro comum: conferir → copiar → mudar → histórico → salvar. Devolve a cópia feita."""
    conferir_excel_fechado(caminho)
    copia = fazer_copia_de_seguranca(caminho)
    wb = load_workbook(caminho)
    mudanca(wb)
    salvar_com_seguranca(wb, caminho)
    return copia.name


def _pessoa_ativa(base: dict, matricula: str):
    encontrada = base["ativos"][base["ativos"]["Matrícula"] == matricula]
    if encontrada.empty:
        raise DadoInvalido("Essa pessoa não está entre os ativos.")
    return encontrada.iloc[0]


# =====================================================================================
# 3a. Registrar promoção
# =====================================================================================

def registrar_promocao(matricula: str, cargo_novo: str, salario_novo, data_texto: str,
                       caminho: Path = PLANILHA_RH) -> dict:
    """Grava uma promoção:
    - nova linha na aba Movimentações (Tipo 'Promoção', cargo e salário antes e depois);
    - cargo e salário atualizados na aba Colaboradores;
    - linha na aba Histórico.
    """
    base = carregar_base(caminho)
    p = _pessoa_ativa(base, matricula)

    # --- Conferências do que foi digitado ---
    cargo_novo = (cargo_novo or "").strip()
    if not cargo_novo:
        raise DadoInvalido("Informe o novo cargo.")
    try:
        salario_novo = round(float(str(salario_novo).replace(",", ".")), 2)
    except ValueError:
        raise DadoInvalido("O novo salário precisa ser um número.")
    salario_atual = float(p["Salário"])
    if salario_novo <= salario_atual:
        raise DadoInvalido(f"Numa promoção o salário sobe: o atual é {reais(salario_atual)}.")
    try:
        data_promo = pd.Timestamp(data_texto).normalize()
    except (ValueError, TypeError):
        raise DadoInvalido("Informe a data da promoção.")
    if data_promo < p["Data de admissão"]:
        raise DadoInvalido("A data não pode ser antes da admissão.")
    if cargo_novo == p["Cargo"]:
        raise DadoInvalido("O novo cargo é igual ao atual. Para reajuste sem troca de cargo, ainda não há ação.")

    aumento = f"{(salario_novo / salario_atual - 1) * 100:.1f}".replace(".", ",")
    detalhe = (f"{p['Cargo']} → {cargo_novo}; salário {reais(salario_atual)} → {reais(salario_novo)} "
               f"(+{aumento}%); vigência {data_br(data_promo)}")

    def mudanca(wb):
        # Movimentações: uma linha nova.
        acrescentar_linha(wb["Movimentações"], {
            "Matrícula": matricula,
            "Data": data_promo.to_pydatetime(),
            "Tipo": "Promoção",
            "Cargo anterior": p["Cargo"],
            "Cargo novo": cargo_novo,
            "Salário anterior": salario_atual,
            "Salário novo": salario_novo,
            "Observação": "Registrada pela Central de Pessoas",
        }, nome_tabela="Movimentacoes")
        # Colaboradores: cargo e salário atuais.
        ws = wb["Colaboradores"]
        col = mapa_colunas(ws)
        linha = achar_linha(ws, col, **{"Matrícula": matricula})
        ws.cell(linha, col["Cargo"], cargo_novo)
        ws.cell(linha, col["Salário"], salario_novo)
        registrar_historico(wb, "Promoção", matricula, detalhe)

    copia = _gravar(caminho, mudanca)
    return {"mensagem": f"Promoção de {p['Nome']} registrada.", "detalhe": detalhe, "copia": copia}


# =====================================================================================
# 3b. Programar férias
# =====================================================================================

def programar_ferias(matricula: str, inicio_aquisitivo: str, inicio_gozo: str,
                     caminho: Path = PLANILHA_RH) -> dict:
    """Marca a data de início das férias de um período em aberto:
    na aba Férias, Status vira 'Programada' e 'Início do gozo' recebe a data.
    (Os 30 dias de direito começam nessa data; 'Dias gozados' só muda quando forem tiradas.)
    """
    base = carregar_base(caminho)
    p = _pessoa_ativa(base, matricula)
    referencia = base["referencia"]

    ferias = base["ferias"]
    try:
        inicio_aq = pd.Timestamp(inicio_aquisitivo).normalize()
        inicio = pd.Timestamp(inicio_gozo).normalize()
    except (ValueError, TypeError):
        raise DadoInvalido("Escolha o período e a data de início.")
    periodo = ferias[(ferias["Matrícula"] == matricula) & (ferias["Início do aquisitivo"] == inicio_aq)]
    if periodo.empty:
        raise DadoInvalido("Não achei esse período de férias.")
    f = periodo.iloc[0]
    if f["Status"] == "Realizada":
        raise DadoInvalido("Essas férias já foram tiradas.")
    if inicio < referencia:
        raise DadoInvalido(f"As férias precisam começar a partir de {data_br(referencia)} (data de referência).")
    if inicio <= f["Fim do aquisitivo"]:
        raise DadoInvalido(f"Só dá para tirar depois de completar o período, em {data_br(f['Fim do aquisitivo'])}.")

    dias = int(f["Dias de direito"])
    fim = inicio + pd.Timedelta(days=dias - 1)
    periodo_txt = f"{f['Início do aquisitivo'].year}/{f['Fim do aquisitivo'].year}"
    no_prazo = inicio <= f["Limite para gozo"]
    anterior = (f"antes {f['Status'].lower()}"
                + (f" para {data_br(f['Início do gozo'])}" if pd.notna(f["Início do gozo"]) else ""))
    detalhe = (f"Período {periodo_txt}: {dias} dias de {data_br(inicio)} a {data_br(fim)} "
               f"(prazo {data_br(f['Limite para gozo'])}; {anterior})")

    def mudanca(wb):
        ws = wb["Férias"]
        col = mapa_colunas(ws)
        linha = achar_linha(ws, col, **{"Matrícula": matricula,
                                         "Início do aquisitivo": inicio_aq.to_pydatetime()})
        celula = ws.cell(linha, col["Início do gozo"], inicio.to_pydatetime())
        modelo = ws.cell(linha, col["Limite para gozo"])  # mesma formatação de data da linha
        celula.number_format = modelo.number_format
        ws.cell(linha, col["Status"], "Programada")
        registrar_historico(wb, "Férias programadas", matricula, detalhe)

    copia = _gravar(caminho, mudanca)
    aviso = None
    if f["Limite para gozo"] < referencia:
        aviso = "O prazo deste período já tinha passado: ele continua no custo de férias vencidas até ser tirado."
    elif not no_prazo:
        aviso = (f"Atenção: começa depois do prazo ({data_br(f['Limite para gozo'])}), "
                 f"então o alerta continua.")
    return {"mensagem": f"Férias de {p['Nome']} programadas para {data_br(inicio)}.",
            "detalhe": detalhe, "aviso": aviso, "copia": copia}

"""
test_gravacao.py · Ações que gravam na planilha (promoção e férias)
-------------------------------------------------------------------
Cada teste grava numa cópia própria (base.nova_copia), nunca na planilha real.
Confere as 3 regras de segurança (Excel fechado, cópia de segurança, linha no Histórico),
as validações do formulário e o efeito nos números (custo de férias, alerta de 60 dias).
"""

import unittest

import openpyxl
import pandas as pd

from testes import base
from servicos.dados_rh import carregar_base, montar_tela_inicial
from servicos.gravacao import DadoInvalido, PlanilhaAberta, programar_ferias, registrar_promocao

MATRICULA = "VA0058"  # Analista de Marketing Sr, R$ 6.234,48, admissão 23/06/2022, 1 período vencido


def linhas_da_aba(caminho, aba):
    """Quantas linhas com dados a aba tem (lendo o Excel direto com openpyxl, sem passar pelo sistema)."""
    wb = openpyxl.load_workbook(caminho, read_only=True)
    try:
        linhas = wb[aba].iter_rows(min_row=2, values_only=True)
        return sum(1 for linha in linhas if any(v is not None for v in linha))
    finally:
        wb.close()  # modo read_only deixa o arquivo aberto até fechar


class Promocao(unittest.TestCase):

    def setUp(self):
        self.caminho = base.nova_copia(self.id().split(".")[-1])

    def promover(self, cargo="Coordenador de Marketing", salario="7200", data="2026-10-01"):
        return registrar_promocao(MATRICULA, cargo, salario, data, self.caminho)

    def test_validacoes(self):
        casos = {
            "cargo vazio": dict(cargo=""),
            "salário não numérico": dict(salario="abc"),
            "salário menor ou igual": dict(salario="6234.48"),
            "data antes da admissão": dict(data="2022-01-01"),
            "mesmo cargo": dict(cargo="Analista de Marketing Sr"),
        }
        for nome, args in casos.items():
            with self.subTest(nome):
                with self.assertRaises(DadoInvalido):
                    self.promover(**args)
        # Nada pode ter sido gravado nem copiado.
        self.assertEqual(linhas_da_aba(self.caminho, "Histórico"), 0)
        self.assertFalse((self.caminho.parent / "copias_de_seguranca").exists())

    def test_quem_saiu_nao_pode_ser_promovido(self):
        with self.assertRaises(DadoInvalido):
            registrar_promocao("VA0027", "Outro cargo", "99999", "2026-10-01", self.caminho)

    def test_promocao_grava_tudo(self):
        movs_antes = linhas_da_aba(self.caminho, "Movimentações")
        self.promover()

        self.assertEqual(linhas_da_aba(self.caminho, "Movimentações"), movs_antes + 1)
        self.assertEqual(linhas_da_aba(self.caminho, "Histórico"), 1)
        copias = list((self.caminho.parent / "copias_de_seguranca").glob("*.xlsx"))
        self.assertEqual(len(copias), 1)

        b = carregar_base(self.caminho)
        pessoa = b["ativos"].set_index("Matrícula").loc[MATRICULA]
        self.assertEqual(pessoa["Cargo"], "Coordenador de Marketing")
        self.assertEqual(pessoa["Salário"], 7200)
        ultima = b["movimentacoes"].iloc[-1]
        self.assertEqual((ultima["Tipo"], ultima["Observação"]), ("Promoção", "Registrada pela Central de Pessoas"))

        hist = pd.read_excel(self.caminho, sheet_name="Histórico")
        self.assertEqual(hist.iloc[0]["Ação"], "Promoção")
        self.assertEqual(hist.iloc[0]["Usuário"], "teste-automatico")

    def test_promover_aumenta_custo_de_ferias_vencidas(self):
        # O custo usa o salário ATUAL: (7200 - 6234,48) × 4/3 = R$ 1.287,36 a mais.
        self.promover()
        self.assertEqual(montar_tela_inicial(self.caminho)["ferias_vencidas"]["custo"], round(35952.42 + 1287.36, 2))

    def test_grava_depois_de_abrir_sobre_os_dados(self):
        # A tela "Sobre os dados" lê todas as abas; ela precisa soltar o arquivo para a gravação funcionar.
        from servicos.sobre import montar_sobre
        montar_sobre(self.caminho)
        self.promover()
        self.assertEqual(linhas_da_aba(self.caminho, "Histórico"), 1)

    def test_excel_aberto_nao_grava(self):
        trava = self.caminho.parent / "~$Pessoas_RH.xlsx"
        trava.write_text("aberto")
        with self.assertRaises(PlanilhaAberta):
            self.promover()
        self.assertEqual(linhas_da_aba(self.caminho, "Histórico"), 0)


class ProgramarFerias(unittest.TestCase):

    def setUp(self):
        self.caminho = base.nova_copia(self.id().split(".")[-1])

    def test_validacoes(self):
        casos = {
            "período que não existe": ("2010-01-01", "2026-11-01"),
            "antes da data de referência": ("2024-06-23", "2026-10-01"),
            "data inválida": ("2024-06-23", "xx"),
        }
        for nome, (aquisitivo, inicio) in casos.items():
            with self.subTest(nome):
                with self.assertRaises(DadoInvalido):
                    programar_ferias(MATRICULA, aquisitivo, inicio, self.caminho)
        realizada = carregar_base(self.caminho)["ferias"]
        realizada = realizada[(realizada["Matrícula"] == MATRICULA) & (realizada["Status"] == "Realizada")].iloc[0]
        with self.assertRaises(DadoInvalido):
            programar_ferias(MATRICULA, str(realizada["Início do aquisitivo"].date()), "2026-11-01", self.caminho)
        self.assertEqual(linhas_da_aba(self.caminho, "Histórico"), 0)

    def test_vencida_programada_continua_no_custo(self):
        r = programar_ferias(MATRICULA, "2024-06-23", "2026-11-03", self.caminho)
        self.assertIsNotNone(r["aviso"])  # avisa que o prazo já tinha passado
        b = carregar_base(self.caminho)
        f = b["ferias"]
        linha = f[(f["Matrícula"] == MATRICULA) & (f["Início do aquisitivo"] == "2024-06-23")].iloc[0]
        self.assertEqual(linha["Status"], "Programada")
        self.assertEqual(linha["Início do gozo"], pd.Timestamp("2026-11-03"))
        self.assertEqual(montar_tela_inicial(self.caminho)["ferias_vencidas"]["custo"], 35952.42)
        self.assertEqual(linhas_da_aba(self.caminho, "Histórico"), 1)

    def test_programar_dentro_do_prazo_tira_do_alerta(self):
        vencendo = carregar_base(self.caminho)["vencendo"]
        alvo = vencendo[vencendo["Status"] == "Pendente"].sort_values("Limite para gozo").iloc[-1]
        inicio = max(alvo["Fim do aquisitivo"] + pd.Timedelta(days=1), pd.Timestamp("2026-10-15"))
        self.assertLessEqual(inicio, alvo["Limite para gozo"])
        programar_ferias(alvo["Matrícula"], str(alvo["Início do aquisitivo"].date()), str(inicio.date()), self.caminho)
        self.assertEqual(montar_tela_inicial(self.caminho)["ferias_vencendo"]["quantidade"], 8)


if __name__ == "__main__":
    unittest.main()

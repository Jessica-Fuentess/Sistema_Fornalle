"""
test_regras.py · Regras de cálculo (só leitura)
-----------------------------------------------
Cada teste confere um número que já foi validado com a Jéssica contra a planilha (ver CLAUDE.md,
"Regras de negócio"). Se alguém mudar uma regra sem querer, o teste falha e diz qual número mudou.
Data de referência fixa: 15/10/2026 (testes/base.py).
"""

import unittest

import pandas as pd

from testes import base  # noqa: F401  (prepara a cópia da planilha e a data fixa ANTES de importar o sistema)
from servicos.analises import montar_analise
from servicos.dados_rh import FATOR_FERIAS, carregar_base, montar_ficha, montar_tela_inicial
from servicos.gestor import montar_visao_gestor
from servicos.simulacao import FATOR_CUSTO, montar_simulacao
from servicos.sobre import montar_sobre


class Ativos(unittest.TestCase):
    """Ativo = Status "Ativo" no cadastro E sem registro na aba Desligamentos."""

    def setUp(self):
        self.base = carregar_base()

    def test_data_de_referencia_vem_da_planilha(self):
        self.assertEqual(self.base["referencia"], pd.Timestamp("2026-10-15"))

    def test_80_ativos(self):
        self.assertEqual(len(self.base["ativos"]), 80)

    def test_quem_tem_desligamento_nao_conta_mesmo_com_status_ativo(self):
        # VA0027 (Tatiane Barbosa Almeida) está "Ativo" no cadastro, mas tem desligamento.
        self.assertNotIn("VA0027", set(self.base["ativos"]["Matrícula"]))
        self.assertEqual(list(self.base["inconsistentes"]["Matrícula"]), ["VA0027"])


class Ferias(unittest.TestCase):
    """Férias vencidas, vencendo em 60 dias e custo (salário × 4/3, arredondado por período)."""

    @classmethod
    def setUpClass(cls):
        cls.base = carregar_base()
        cls.inicio = montar_tela_inicial()

    def test_custo_das_ferias_vencidas(self):
        v = self.inicio["ferias_vencidas"]
        self.assertEqual(v["custo"], 35952.42)
        self.assertEqual(v["periodos"], 7)
        self.assertEqual(v["pessoas"], 6)

    def test_custo_arredondado_por_periodo_antes_de_somar(self):
        vencidas = self.base["vencidas"]
        por_periodo = (vencidas["Salário"] * FATOR_FERIAS).round(2)
        self.assertEqual(round(float(por_periodo.sum()), 2), 35952.42)
        # Somar sem arredondar daria 1 centavo a menos: é assim que sabemos que a regra está valendo.
        self.assertEqual(round(float((vencidas["Salário"] * FATOR_FERIAS).sum()), 2), 35952.41)

    def test_vencidas_sao_so_as_com_prazo_antes_da_referencia_e_nao_realizadas(self):
        vencidas = self.base["vencidas"]
        self.assertTrue((vencidas["Limite para gozo"] < self.base["referencia"]).all())
        self.assertNotIn("Realizada", set(vencidas["Status"]))

    def test_vencem_em_60_dias(self):
        v = self.inicio["ferias_vencendo"]
        self.assertEqual(v["quantidade"], 9)
        self.assertEqual(v["ate"], "14/12/2026")
        self.assertEqual(v["custo"], 50701.00)

    def test_programada_dentro_do_prazo_sai_do_alerta(self):
        vencendo = self.base["vencendo"]
        resolvidas = vencendo[(vencendo["Status"] == "Programada")
                              & (vencendo["Início do gozo"] <= vencendo["Limite para gozo"])]
        self.assertTrue(resolvidas.empty)

    def test_precisa_de_voce_do_maior_custo_para_o_menor(self):
        custos = [item["custo"] for item in self.inicio["precisa_de_voce"]]
        self.assertEqual(custos, sorted(custos, reverse=True))
        self.assertEqual(len(custos), 15)  # 6 com vencidas + 9 com vencendo

    def test_ficha_mostra_o_mesmo_custo_que_o_gestor(self):
        # Rafael Andrade Oliveira: 2 períodos vencidos = R$ 6.862,86 nas duas telas.
        rafael = next(i for i in self.inicio["precisa_de_voce"] if i["nome"] == "Rafael Andrade Oliveira")
        self.assertEqual(rafael["custo"], 6862.86)


class Ficha(unittest.TestCase):

    def test_tempo_de_casa_e_periodo_em_aberto(self):
        f = montar_ficha("VA0058")  # Fernanda Cardoso Costa
        self.assertEqual(f["tempo_de_casa"], "4 anos e 3 meses")
        self.assertEqual([p["situacao"] for p in f["periodos_em_aberto"]], ["vencida"])

    def test_matricula_inexistente(self):
        self.assertIsNone(montar_ficha("XX9999"))


class RiscoDeSaida(unittest.TestCase):
    """Análises: padrão de saída e faixa de risco calculada por área."""

    @classmethod
    def setUpClass(cls):
        cls.empresa = montar_analise(None)

    def test_saidas_e_motivo_principal(self):
        self.assertEqual(self.empresa["total_saidas"], 17)
        motivos = {m["motivo"]: m["quantidade"] for m in self.empresa["motivos"]}
        self.assertEqual(motivos, {"Proposta de outra empresa": 9, "Meta considerada inalcançável": 4,
                                   "Reestruturação": 2, "Mudança de cidade": 1,
                                   "Desempenho abaixo do esperado": 1})

    def test_faixa_de_risco_da_empresa(self):
        z = self.empresa["zona"]
        self.assertEqual(z["motivo"], "Proposta de outra empresa")
        self.assertAlmostEqual(z["casa_min"], 3.16, places=2)
        self.assertAlmostEqual(z["casa_max"], 10.58, places=2)
        self.assertAlmostEqual(z["sem_min"], 4.03, places=2)
        self.assertEqual(len(self.empresa["leitura"]["pessoas_risco"]), 15)

    def test_risco_por_area(self):
        esperado = {"Operações": 4, "Logística": 5, "Comercial": 0, "Financeiro": 2,
                    "Marketing": 1, "TI": 4, "RH": 2, "Qualidade": 4}
        for area, qtd in esperado.items():
            with self.subTest(area=area):
                self.assertEqual(len(montar_analise(area)["leitura"]["pessoas_risco"]), qtd)

    def test_motivos_nao_acionaveis_nao_viram_padrao(self):
        # Marketing só tem 1 saída, por Reestruturação: não pode virar padrão.
        self.assertIsNone(montar_analise("Marketing")["zona"])

    def test_comercial_meta_inalcancavel(self):
        c = montar_analise("Comercial")
        self.assertEqual(c["leitura"]["titulo"], "\"Meta considerada inalcançável\" explica 4 de 5 saídas")


class SimuladorDePromocoes(unittest.TestCase):
    """Promoção simulada: 15% de aumento, custo com encargos (× 1,634), fila rígida."""

    @classmethod
    def setUpClass(cls):
        cls.s = montar_simulacao()

    def test_totais(self):
        self.assertEqual(self.s["total_risco"], 22)
        self.assertEqual(self.s["aumento_total"], 19651.69)
        self.assertEqual(self.s["custo_total"], 32110.85)
        self.assertEqual(self.s["folha_atual"], 394196.96)

    def test_custo_de_cada_promocao(self):
        for c in self.s["candidatos"]:
            with self.subTest(nome=c["nome"]):
                self.assertAlmostEqual(c["aumento"], round(c["salario"] * 0.15, 2), places=2)
                self.assertAlmostEqual(c["custo"], round(c["aumento"] * FATOR_CUSTO, 2), delta=0.011)

    def test_fila_rigida_com_6000_por_mes(self):
        # Promove na ordem enquanto o acumulado couber; não pula ninguém para aproveitar a sobra.
        dentro = [c for c in self.s["candidatos"] if c["acumulado"] <= 6000]
        self.assertEqual(len(dentro), 6)
        self.assertEqual(dentro[-1]["acumulado"], 4661.15)
        self.assertEqual([c["posicao"] for c in dentro], list(range(1, 7)))

    def test_areas_com_padrao_vem_primeiro(self):
        niveis = [c["nivel"] for c in self.s["candidatos"]]
        self.assertEqual(niveis, sorted(niveis, key=lambda n: n != "alto"))


class VisaoDoGestor(unittest.TestCase):

    def test_leonardo(self):
        n = montar_visao_gestor("Leonardo Machado Oliveira")["numeros"]
        self.assertEqual((n["equipe"], n["ferias_programar"], n["ferias_vencidas"], n["custo_vencidas"],
                          n["parados"], n["risco"], n["saidas"]), (13, 9, 2, 6862.86, 4, 4, 3))

    def test_diretoria(self):
        n = montar_visao_gestor("Diretoria")["numeros"]
        self.assertEqual(n["equipe"], 7)


class SobreOsDados(unittest.TestCase):

    def test_conferencias(self):
        conf = {c["nome"]: c for c in montar_sobre()["conferencias"]}
        self.assertEqual(sum(c["situacao"] == "aviso" for c in conf.values()), 1)
        self.assertEqual(conf["Status \"Ativo\" com desligamento registrado"]["quantidade"], 1)


if __name__ == "__main__":
    unittest.main()

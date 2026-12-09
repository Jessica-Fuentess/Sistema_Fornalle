"""
test_telas.py · Servidor, login e todas as telas
------------------------------------------------
Usa o "cliente de teste" do Flask: faz os pedidos como o navegador faria, sem abrir porta nenhuma.
Confere que sem login nada abre, que o login funciona e que toda tela e todo endereço /api respondem.
"""

import unittest

from testes import base
from app import app

TELAS = ["/", "/analises", "/simulador", "/gestor", "/sobre"]
APIS = ["/api/sessao", "/api/inicio", "/api/analises", "/api/analises?area=Operações", "/api/simulacao",
        "/api/gestor?nome=Leonardo Machado Oliveira", "/api/regras", "/api/sobre", "/api/pessoa/VA0058"]


class SemLogin(unittest.TestCase):

    def setUp(self):
        self.c = app.test_client()

    def test_telas_vao_para_o_login(self):
        for tela in TELAS:
            with self.subTest(tela):
                r = self.c.get(tela)
                self.assertEqual(r.status_code, 302)
                self.assertIn("/login", r.headers["Location"])

    def test_dados_respondem_401(self):
        for api in APIS:
            with self.subTest(api):
                self.assertEqual(self.c.get(api).status_code, 401)

    def test_senha_errada(self):
        r = self.c.post("/login", data={"usuario": "fornalle", "senha": "errada", "proximo": "/"})
        self.assertNotEqual(r.headers.get("Location"), "/")
        self.assertEqual(self.c.get("/api/inicio").status_code, 401)

    def test_login_aberto_e_css_livre(self):
        for endereco in ("/login", "/static/css/estilo.css"):
            with self.c.get(endereco) as r:
                self.assertEqual(r.status_code, 200)

    def test_nao_redireciona_para_outro_site(self):
        r = self.c.post("/login", data={"usuario": "fornalle", "senha": "fornalle2026",
                                          "proximo": "https://exemplo.com"})
        self.assertFalse(r.headers["Location"].startswith("https://exemplo.com"))


class ComLogin(unittest.TestCase):

    def setUp(self):
        self.c = app.test_client()
        r = self.c.post("/login", data={"usuario": "FORNALLE", "senha": "fornalle2026", "proximo": "/analises"})
        self.assertEqual(r.headers["Location"], "/analises")  # usuário sem diferença de maiúsculas

    def test_todas_as_telas_abrem(self):
        for tela in TELAS + ["/login"]:
            with self.subTest(tela):
                with self.c.get(tela, follow_redirects=True) as r:  # "with" fecha o arquivo da tela
                    self.assertEqual(r.status_code, 200)
                    self.assertIn(b"Fornalle", r.data)

    def test_endereco_antigo_do_simulador(self):
        r = self.c.get("/e-se")
        self.assertEqual((r.status_code, r.headers["Location"]), (301, "/simulador")) if r.status_code == 301 \
            else self.assertIn("/simulador", r.headers["Location"])

    def test_todos_os_dados_respondem(self):
        for api in APIS:
            with self.subTest(api):
                r = self.c.get(api)
                self.assertEqual(r.status_code, 200)
                self.assertIsNotNone(r.get_json())

    def test_numeros_da_tela_inicial_pela_api(self):
        d = self.c.get("/api/inicio").get_json()
        self.assertEqual(d["ferias_vencidas"]["custo"], 35952.42)
        self.assertEqual(d["ferias_vencendo"]["quantidade"], 9)

    def test_matricula_inexistente(self):
        self.assertEqual(self.c.get("/api/pessoa/XX9999").status_code, 404)

    def test_gravacao_invalida_responde_400_sem_gravar(self):
        r = self.c.post("/api/pessoa/VA0058/promocao", json={"cargo_novo": "", "salario_novo": "1", "data": ""})
        self.assertEqual(r.status_code, 400)
        self.assertIn("erro", r.get_json())

    def test_sair_encerra_a_sessao(self):
        self.c.get("/sair")
        self.assertEqual(self.c.get("/api/inicio").status_code, 401)


class Textos(unittest.TestCase):
    """Regras do projeto que valem para todas as telas."""

    def test_nome_da_empresa_e_sem_aula(self):
        for arquivo in (base.PASTA_PROJETO / "static").rglob("*"):
            if arquivo.suffix in (".html", ".js", ".css"):
                texto = arquivo.read_text(encoding="utf-8")
                with self.subTest(arquivo.name):
                    self.assertNotIn("Kora", texto)
                    self.assertNotIn("Fornalle Foods", texto)
                    self.assertNotRegex(texto.lower(), r"\baula\b|\bcurso\b")

    def test_sem_cdn(self):
        for arquivo in (base.PASTA_PROJETO / "static").rglob("*.html"):
            with self.subTest(arquivo.name):
                self.assertNotRegex(arquivo.read_text(encoding="utf-8"), r"(src|href)=\"https?://")


if __name__ == "__main__":
    unittest.main()

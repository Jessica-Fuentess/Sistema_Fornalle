"""
app.py
------
Servidor local da Central de Pessoas da Fornalle.

Por que Flask? É um servidor web pequeno em Python: em poucas linhas ele entrega a tela
(HTML, CSS e JavaScript da pasta static/) e alguns endereços de dados que a tela consulta.
Tudo roda no próprio computador, em http://127.0.0.1:5000, sem internet.

Endereços (todos pedem login, menos /login):
  GET  /login  e  POST /login           tela de login (um único usuário, ver servicos/acesso.py)
  GET  /sair                            encerra a sessão
  GET  /api/sessao                      nome de quem entrou (barra do topo)
  GET  /api/inicio                      números, "Precisa de você" e mapa
  GET  /api/analises?area=...           gráfico tempo de casa × tempo sem promoção e leitura
  GET  /api/simulacao                   tela "Simulador de promoções": fila de quem promover e custo (não grava nada)
  GET  /api/gestor?nome=...             tela "Visão do gestor": relatório da equipe (não grava nada)
  GET  /api/regras                      regras de cálculo em uma frase (ícone "Como calculamos")
  GET  /api/sobre                       tela "Sobre os dados": abas lidas, regras de cálculo e conferências
  GET  /api/pessoa/<matrícula>          ficha e linha do tempo
  POST /api/pessoa/<matrícula>/promocao grava uma promoção na planilha
  POST /api/pessoa/<matrícula>/ferias   programa férias na planilha

Para rodar:  .venv\\Scripts\\python.exe app.py   (ou dar dois cliques em iniciar.bat)
"""

from urllib.parse import quote

from flask import Flask, jsonify, redirect, request, send_from_directory, session

from servicos.acesso import CHAVE_SESSAO, LIVRES, confere, destino_seguro

from servicos.analises import montar_analise
from servicos.dados_rh import montar_ficha, montar_tela_inicial
from servicos.gestor import montar_visao_gestor
from servicos.simulacao import montar_simulacao
from servicos.sobre import montar_sobre, regras
from servicos.gravacao import DadoInvalido, PlanilhaAberta, programar_ferias, registrar_promocao

app = Flask(__name__, static_folder="static", static_url_path="/static")
app.secret_key = CHAVE_SESSAO                     # assina o cookie da sessão (login)
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"     # o cookie não vai junto em pedidos vindos de outros sites

MSG_EXCEL_ABERTO = ("A planilha Pessoas_RH.xlsx está aberta no Excel. "
                    "Feche o arquivo e clique em gravar de novo: nada foi alterado.")


# ---------- Login ----------------------------------------------------------------------------

@app.before_request
def exige_login():
    """Roda antes de TODO pedido. Sem login: telas vão para /login; dados (/api) respondem 401."""
    if session.get("logado") or request.path.startswith(LIVRES):
        return None
    if request.path.startswith("/api/"):
        return jsonify(erro="Sua sessão terminou. Entre de novo."), 401
    return redirect(f"/login?proximo={quote(request.full_path.rstrip('?'))}")


@app.get("/login")
def login():
    """Entrega a tela de login (se já entrou, vai direto para o início)."""
    if session.get("logado"):
        return redirect("/")
    return send_from_directory("static", "login.html")


@app.post("/login")
def entrar():
    """Confere usuário e senha do formulário. Errou: volta para /login com aviso (sem dizer qual dos dois)."""
    proximo = destino_seguro(request.form.get("proximo"))
    if confere(request.form.get("usuario"), request.form.get("senha")):
        session.clear()
        session["logado"] = True
        session["usuario"] = request.form.get("usuario").strip().lower()
        return redirect(proximo)
    return redirect(f"/login?erro=1&proximo={quote(proximo)}")


@app.get("/api/sessao")
def api_sessao():
    """Nome de quem entrou, para mostrar na barra do topo."""
    return jsonify(usuario=session.get("usuario"))


@app.get("/sair")
def sair():
    session.clear()
    return redirect("/login")


# ---------- Telas -----------------------------------------------------------------------------

@app.get("/")
def inicio():
    """Entrega a tela inicial."""
    return send_from_directory("static", "index.html")


@app.get("/analises")
def analises():
    """Entrega a tela de Análises."""
    return send_from_directory("static", "analises.html")


@app.get("/api/analises")
def api_analises():
    """Gráfico e leitura em texto. ?area=Operações filtra; sem área = empresa toda."""
    area = request.args.get("area") or None
    try:
        return jsonify(montar_analise(area))
    except PermissionError:
        return jsonify(erro="Não consegui abrir a planilha. Feche o Excel e tente de novo."), 503


@app.get("/gestor")
def gestor():
    """Entrega a tela "Visão do gestor" (relatório da equipe para imprimir ou salvar em PDF)."""
    return send_from_directory("static", "gestor.html")


@app.get("/api/gestor")
def api_gestor():
    """Relatório de uma equipe. ?nome=Priscila Pereira Santos escolhe o gestor."""
    try:
        return jsonify(montar_visao_gestor(request.args.get("nome") or None))
    except PermissionError:
        return jsonify(erro="Não consegui abrir a planilha. Feche o Excel e tente de novo."), 503


@app.get("/simulador")
def simulador():
    """Entrega a tela "Simulador de promoções" (antes chamada "E se?")."""
    return send_from_directory("static", "simulador.html")


@app.get("/e-se")
def e_se_antigo():
    """Endereço antigo da tela: quem tiver o link salvo cai no Simulador de promoções."""
    return redirect("/simulador")


@app.get("/api/simulacao")
def api_simulacao():
    """Só leitura: a simulação acontece na tela, sobre esta fila já ordenada e com custos."""
    try:
        return jsonify(montar_simulacao())
    except PermissionError:
        return jsonify(erro="Não consegui abrir a planilha. Feche o Excel e tente de novo."), 503


@app.get("/sobre")
def sobre():
    """Entrega a tela "Sobre os dados" (de onde vêm os números e como são calculados)."""
    return send_from_directory("static", "sobre.html")


@app.get("/api/regras")
def api_regras():
    """Só os textos das regras (não lê a planilha): usados no ícone "Como calculamos" de cada número."""
    return jsonify(regras())


@app.get("/api/sobre")
def api_sobre():
    """Abas lidas, regras de cálculo (geradas das constantes do código) e conferências da planilha."""
    try:
        return jsonify(montar_sobre())
    except PermissionError:
        return jsonify(erro="Não consegui abrir a planilha. Feche o Excel e tente de novo."), 503


@app.get("/api/inicio")
def api_inicio():
    """Lê a planilha de novo a cada pedido: assim, se alguém atualizar o Excel,
    basta recarregar a página (F5) para ver os números novos."""
    try:
        return jsonify(montar_tela_inicial())
    except PermissionError:
        return jsonify(erro="Não consegui abrir a planilha. Feche o Excel e tente de novo."), 503
    except FileNotFoundError:
        return jsonify(erro="Não achei a planilha em dados/Pessoas_RH.xlsx."), 500


@app.get("/api/pessoa/<matricula>")
def api_pessoa(matricula):
    """Dados da ficha de uma pessoa ativa (cargo, salário, tempo de casa, linha do tempo)."""
    try:
        ficha = montar_ficha(matricula)
    except PermissionError:
        return jsonify(erro="Não consegui abrir a planilha. Feche o Excel e tente de novo."), 503
    if ficha is None:
        return jsonify(erro="Não achei essa pessoa entre os ativos."), 404
    return jsonify(ficha)


def _executar_gravacao(funcao, *args):
    """Mesmo tratamento para todas as ações que gravam:
    200 = gravou | 409 = Excel aberto (avisa, não é erro) | 400 = dado digitado inválido."""
    try:
        return jsonify(funcao(*args))
    except PlanilhaAberta:
        return jsonify(erro=MSG_EXCEL_ABERTO, excel_aberto=True), 409
    except DadoInvalido as e:
        return jsonify(erro=str(e)), 400


@app.post("/api/pessoa/<matricula>/promocao")
def api_promocao(matricula):
    d = request.get_json(force=True)
    return _executar_gravacao(registrar_promocao, matricula,
                              d.get("cargo_novo"), d.get("salario_novo"), d.get("data"))


@app.post("/api/pessoa/<matricula>/ferias")
def api_ferias(matricula):
    d = request.get_json(force=True)
    return _executar_gravacao(programar_ferias, matricula,
                              d.get("inicio_aquisitivo"), d.get("inicio_gozo"))


if __name__ == "__main__":
    # host 127.0.0.1 = só este computador acessa (ninguém da rede).
    # PORTA permite subir uma segunda cópia para testes (ex.: 5001 apontando para uma cópia da planilha).
    import os
    app.run(host="127.0.0.1", port=int(os.environ.get("PORTA", 5000)), debug=False)

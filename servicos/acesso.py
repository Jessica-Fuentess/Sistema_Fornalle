"""
acesso.py
---------
Login simples da Central de Pessoas: um único usuário, para o sistema não ficar aberto para qualquer um
que use o computador.

Decisão da Jéssica (08/12/2026): é um sistema de demonstração (portfólio, dados fictícios), então usuário e senha podem ficar no código.
Eles são de DEMONSTRAÇÃO (não são senha real de ninguém). Para trocar sem mexer no código, defina as
variáveis de ambiente USUARIO_LOGIN e SENHA_LOGIN antes de iniciar o servidor.

Como funciona:
1. A tela /login manda usuário e senha (formulário, método POST).
2. Se baterem, o Flask grava "logado" na sessão (um cookie assinado com a chave secreta: o navegador
   guarda, mas não consegue falsificar).
3. Antes de cada pedido, exige_login() confere a sessão. Telas sem login vão para /login;
   endereços /api respondem 401 (a tela não recebe nenhum dado).
4. "Sair" apaga a sessão.
"""

import hmac
import os
import secrets

# Usuário e senha de demonstração (portfólio, dados fictícios). Troque pelas variáveis de ambiente, se quiser.
USUARIO = os.environ.get("USUARIO_LOGIN", "fornalle")
SENHA = os.environ.get("SENHA_LOGIN", "fornalle2026")

# Chave que assina o cookie da sessão. Gerada a cada vez que o servidor sobe: ao reiniciar o servidor,
# todo mundo precisa entrar de novo (bom para um sistema local).
CHAVE_SESSAO = os.environ.get("CHAVE_SESSAO") or secrets.token_hex(32)

# Endereços que funcionam sem login: a tela de login, o "Sair" e o visual do login (CSS, fontes).
LIVRES = ("/login", "/sair", "/static/css/", "/static/fontes/")


def confere(usuario: str, senha: str) -> bool:
    """compare_digest compara em tempo constante (não dá pista de quantas letras acertou)."""
    return (hmac.compare_digest((usuario or "").strip().lower(), USUARIO.lower())
            and hmac.compare_digest(senha or "", SENHA))


def destino_seguro(proximo: str | None) -> str:
    """Depois do login, volta para a tela que a pessoa tentou abrir, mas só se for deste site
    (começa com "/" e não com "//", que levaria para outro endereço)."""
    if proximo and proximo.startswith("/") and not proximo.startswith("//") and not proximo.startswith("/login"):
        return proximo
    return "/"

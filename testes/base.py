"""
base.py · Preparação comum dos testes
-------------------------------------
Os testes NUNCA usam a planilha real. Antes de importar qualquer parte do sistema:
1. copiamos dados/Pessoas_RH.xlsx para uma pasta temporária;
2. apontamos a variável PLANILHA_RH para essa cópia (o sistema lê o caminho dela ao ser importado);
3. a data de referência é a da aba Leia-me da cópia (15/10/2026), então os resultados esperados
   não mudam de um dia para o outro.

Cada teste que GRAVA faz a sua própria cópia (nova_copia), para um teste não interferir no outro.
Rodar todos (na pasta do projeto):  .venv\Scripts\python.exe -m unittest -v
"""

import atexit
import os
import shutil
import tempfile
from pathlib import Path

PASTA_PROJETO = Path(__file__).resolve().parent.parent
PLANILHA_ORIGINAL = PASTA_PROJETO / "dados" / "Pessoas_RH.xlsx"

PASTA_TEMP = Path(tempfile.mkdtemp(prefix="fornalle_testes_"))
atexit.register(shutil.rmtree, PASTA_TEMP, ignore_errors=True)  # apaga as cópias no fim
COPIA_LEITURA = PASTA_TEMP / "Pessoas_RH.xlsx"
shutil.copy2(PLANILHA_ORIGINAL, COPIA_LEITURA)

os.environ["PLANILHA_RH"] = str(COPIA_LEITURA)
os.environ["USUARIO_SISTEMA"] = "teste-automatico"


def nova_copia(nome: str) -> Path:
    """Uma cópia só para um teste que grava (numa subpasta própria, com sua pasta de cópias de segurança)."""
    pasta = PASTA_TEMP / nome
    pasta.mkdir(exist_ok=True)
    destino = pasta / "Pessoas_RH.xlsx"
    shutil.copy2(PLANILHA_ORIGINAL, destino)
    return destino

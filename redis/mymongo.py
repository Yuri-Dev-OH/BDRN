"""Conexão com o MongoDB Atlas (URI lida de MONGO_URI ou do arquivo .env)."""
import os
from pathlib import Path

from pymongo import MongoClient, ReturnDocument
from pymongo.errors import OperationFailure, PyMongoError


def carregar_env():
    """Carrega o arquivo .env (ao lado deste módulo) sem sobrescrever o ambiente."""
    caminho = Path(__file__).with_name(".env")
    if not caminho.is_file():
        return
    for linha in caminho.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if linha and not linha.startswith("#") and "=" in linha:
            chave, valor = linha.split("=", 1)
            os.environ.setdefault(chave.strip(), valor.strip().strip("\"'"))


def criar_indices(db):
    """Cria os índices únicos (idempotente): o banco impede duplicados."""
    db.usuarios.create_index("cpf", unique=True)
    db.usuarios.create_index("email", unique=True)
    db.vendedores.create_index("documento", unique=True)
    # Um usuário pode ter várias lojas: remove o índice único de versões anteriores.
    if db.vendedores.index_information().get("usuario_id_1", {}).get("unique"):
        db.vendedores.drop_index("usuario_id_1")


def proximo_id(db, colecao):
    """Devolve o próximo ID sequencial (1, 2, 3...) da coleção, de forma atômica."""
    contador = db.contadores.find_one_and_update(
        {"_id": colecao}, {"$inc": {"seq": 1}}, upsert=True, return_document=ReturnDocument.AFTER
    )
    return contador["seq"]


def conectar(indices=True, banco="db_mercado_livre"):
    """Conecta ao Atlas.

    Args:
        banco: nome do banco (os testes usam um banco temporário).
        indices: se True, garante os índices únicos (plantar.py passa False
            porque recria as coleções antes).

    Returns:
        Tupla (client, db) com o banco `db_mercado_livre`.
    """
    carregar_env()
    uri = os.environ.get("MONGO_URI")
    if not uri:
        raise SystemExit("Defina MONGO_URI no ambiente ou no arquivo .env (veja .env.example).")
    client = MongoClient(uri, serverSelectionTimeoutMS=5000)
    db = client[banco]
    try:
        if indices:
            criar_indices(db)
        else:
            db.command("ping")
    except OperationFailure as erro:
        if erro.code == 8000:
            raise SystemExit("Login recusado pelo Atlas: confira usuário e senha em MONGO_URI (.env).")
        raise
    except PyMongoError:
        raise SystemExit("Sem conexão com o Atlas: confira a rede, o IP liberado e o MONGO_URI.")
    return client, db

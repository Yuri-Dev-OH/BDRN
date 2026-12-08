"""Conexão com o Astra DB (Cassandra) e criação das tabelas.

Credenciais em variáveis de ambiente ou no .env: ASTRA_SCB_PATH e ASTRA_DB_TOKEN.
No Cassandra cada tabela nasce de uma consulta; por isso `compras` (busca por id)
e `compras_por_usuario` (busca por CPF) guardam a mesma compra.
"""
import logging
import os
from pathlib import Path

from cassandra import ConsistencyLevel
from cassandra.auth import PlainTextAuthProvider
from cassandra.cluster import EXEC_PROFILE_DEFAULT, Cluster, ExecutionProfile
from cassandra.query import dict_factory

KEYSPACE = "mercadolivre"
TABELAS = {
    "usuarios": """cpf text PRIMARY KEY, id int, nome text, email text, telefone text, senha text,
                   enderecos list<frozen<map<text, text>>>""",
    "vendedores": """documento text PRIMARY KEY, id int, usuario_id int, nome_loja text,
                     tipo_documento text, reputacao double, total_vendas int, ativo boolean""",
    "produtos": """id int PRIMARY KEY, vendedor_id int, nome text, descricao text, categoria text,
                   marca text, condicao text, preco decimal, estoque int, ativo boolean""",
    "compras": """id int PRIMARY KEY, cpf text, usuario_id int, produto_id int, vendedor_id int,
                  quantidade int, preco_unitario decimal, frete decimal, valor_total decimal,
                  endereco_entrega frozen<map<text, text>>, forma_pagamento text,
                  status_pagamento text, status_compra text, data_compra timestamp""",
    # Partition key = cpf; clustering key = data (mais novas primeiro) e id.
    "compras_por_usuario": """cpf text, data_compra timestamp, id int, produto_id int, produto_nome text,
                              quantidade int, valor_total decimal, status_compra text,
                              PRIMARY KEY ((cpf), data_compra, id)""",
}
ORDEM = {"compras_por_usuario": " WITH CLUSTERING ORDER BY (data_compra DESC, id ASC)"}
_preparados = {}


def carregar_env():
    """Carrega o arquivo .env (ao lado deste módulo) sem sobrescrever o ambiente."""
    caminho = Path(__file__).with_name(".env")
    if not caminho.is_file():
        return
    for linha in caminho.read_text(encoding="utf-8-sig").splitlines():
        linha = linha.strip()
        if linha and not linha.startswith("#") and "=" in linha:
            chave, valor = linha.split("=", 1)
            os.environ.setdefault(chave.strip(), valor.strip().strip("\"'"))


def executar(session, cql, parametros=()):
    """Executa um CQL com prepared statement (evita injeção) e devolve as linhas."""
    if (session, cql) not in _preparados:
        _preparados[(session, cql)] = session.prepare(cql)
    return session.execute(_preparados[(session, cql)], parametros)


def um(session, cql, parametros=()):
    """Devolve a primeira linha (dict) ou None."""
    return executar(session, cql, parametros).one()


def proximo_id(session, tabela):
    """Próximo ID (maior + 1). Lê a tabela inteira: serve só para o volume didático."""
    linhas = executar(session, f"SELECT id FROM {tabela}")
    return max((linha["id"] for linha in linhas), default=0) + 1


def criar_tabelas(session):
    for nome, colunas in TABELAS.items():
        session.execute(f"CREATE TABLE IF NOT EXISTS {nome} ({colunas}){ORDEM.get(nome, '')}")


def conectar():
    """Conecta ao Astra e garante as tabelas.

    Returns:
        Tupla (cluster, session); as linhas vêm como dict.
    """
    carregar_env()
    zip_path, token = os.environ.get("ASTRA_SCB_PATH"), os.environ.get("ASTRA_DB_TOKEN")
    if not zip_path or not token:
        raise SystemExit("Defina ASTRA_SCB_PATH e ASTRA_DB_TOKEN no .env (veja .env.example).")
    logging.getLogger("cassandra").setLevel(logging.ERROR)
    # O Astra exige LOCAL_QUORUM nas escritas.
    perfil = ExecutionProfile(consistency_level=ConsistencyLevel.LOCAL_QUORUM,
                              row_factory=dict_factory, request_timeout=30)
    try:
        cluster = Cluster(cloud={"secure_connect_bundle": zip_path},
                          auth_provider=PlainTextAuthProvider("token", token),
                          execution_profiles={EXEC_PROFILE_DEFAULT: perfil}, protocol_version=4)
        session = cluster.connect(KEYSPACE)
        criar_tabelas(session)
    except Exception as erro:
        raise SystemExit(f"Sem conexão com o Astra (token, .zip ou database pausado?): {erro}")
    return cluster, session

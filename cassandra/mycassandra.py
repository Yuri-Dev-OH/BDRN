"""Conexão com o Astra DB (Cassandra) e criação das tabelas.

Regra do Cassandra: primeiro se define a consulta, depois a tabela. Não há JOIN,
então os dados necessários em cada consulta são copiados para a própria tabela.

    Consulta                              Tabela
    usuário pelo CPF                      usuarios_por_cpf
    vendedor pelo CNPJ                    vendedores_por_cnpj
    produto pelo código                   produtos_por_codigo
    produtos de uma categoria, por preço  produtos_por_categoria
    compras de um CPF ou CNPJ             historico_compras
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
    "usuarios_por_cpf": """
        cpf text PRIMARY KEY, nome text, email text, telefone text,
        enderecos map<text, text>, favoritos map<text, frozen<favorito>>""",
    "vendedores_por_cnpj": """
        cnpj text PRIMARY KEY, nome_loja text, endereco text""",
    "produtos_por_codigo": """
        codigo text PRIMARY KEY, nome text, categoria text, preco decimal,
        estoque int, cnpj text, nome_loja text""",
    # (categoria) = partition key; preco e codigo = clustering keys (já gravados em ordem).
    "produtos_por_categoria": """
        categoria text, preco decimal, codigo text, nome text, estoque int, nome_loja text,
        PRIMARY KEY ((categoria), preco, codigo)""",
    # timeuuid: identificador único que já contém a data e a hora da compra.
    "historico_compras": """
        documento text, id_compra timeuuid, codigo_produto text, nome_produto text, nome_loja text,
        quantidade int, preco_unitario decimal, valor_total decimal, forma_pagamento text,
        endereco_entrega text,
        PRIMARY KEY ((documento), id_compra)""",
}
OPCOES_TABELA = {"historico_compras": " WITH CLUSTERING ORDER BY (id_compra DESC)"}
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


def executar(session, cql, parametros=(), mostrar_cql=True):
    """Executa um CQL com prepared statement (evita injeção).

    Args:
        session: sessão conectada ao keyspace.
        cql: comando com "?" no lugar dos valores.
        parametros: valores, na ordem dos "?".
        mostrar_cql: imprime o comando na tela antes de executar.

    Returns:
        O ResultSet; cada linha é um dict.
    """
    if mostrar_cql:
        print("CQL>", cql)
    if (session, cql) not in _preparados:
        _preparados[(session, cql)] = session.prepare(cql)
    return session.execute(_preparados[(session, cql)], parametros)


def criar_tabelas(session):
    """Cria o tipo `favorito` e as tabelas que ainda não existem."""
    session.execute("CREATE TYPE IF NOT EXISTS favorito (nome text, preco decimal, data timestamp)")
    for nome, colunas in TABELAS.items():
        session.execute(f"CREATE TABLE IF NOT EXISTS {nome} ({colunas}){OPCOES_TABELA.get(nome, '')}")


def conectar():
    """Conecta ao Astra e garante as tabelas.

    Returns:
        Tupla (cluster, session).
    """
    carregar_env()
    zip_path, token = os.environ.get("ASTRA_SCB_PATH"), os.environ.get("ASTRA_DB_TOKEN")
    if not zip_path or not token:
        raise SystemExit("Defina ASTRA_SCB_PATH e ASTRA_DB_TOKEN no .env (veja .env.example).")
    zip_path = str(Path(__file__).parent / zip_path)  # aceita caminho relativo a esta pasta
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

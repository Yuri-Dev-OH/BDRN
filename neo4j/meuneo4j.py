"""Conexão com o Neo4j AuraDB e regras de unicidade.

Credenciais em variáveis de ambiente ou no .env: NEO4J_URI, NEO4J_USERNAME e NEO4J_PASSWORD.

Modelo do grafo:
    (Usuario)-[:MORA_EM]->(Endereco)
    (Vendedor)-[:MORA_EM]->(Endereco)
    (Vendedor)-[:VENDE]->(Produto)
    (Usuario)-[:FEZ]->(Compra)-[:DE]->(Produto)
    (Vendedor)-[:FEZ]->(Compra)
    (Compra)-[:VENDIDA_POR]->(Vendedor)
    (Usuario)-[:FAVORITOU]->(Produto)
"""
import logging
import os
import ssl
from pathlib import Path

import certifi
from neo4j import GraphDatabase

UNICOS = [("Usuario", "cpf"), ("Usuario", "id"), ("Vendedor", "documento"), ("Vendedor", "id"),
          ("Produto", "id"), ("Compra", "id")]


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


def executar(driver, cypher, **parametros):
    """Executa um Cypher com parâmetros (evita injeção).

    Args:
        driver: driver conectado.
        cypher: consulta com parâmetros no formato $nome.
        **parametros: valores dos parâmetros.

    Returns:
        Lista de linhas, cada uma como dict.
    """
    return [linha.data() for linha in driver.execute_query(cypher, parametros).records]


def um(driver, cypher, **parametros):
    """Devolve a primeira linha (dict) ou None."""
    linhas = executar(driver, cypher, **parametros)
    return linhas[0] if linhas else None


def proximo_id(driver, rotulo):
    """Próximo ID (maior + 1) dos nós com o rótulo; o rótulo vem sempre do código."""
    return um(driver, f"MATCH (n:{rotulo}) RETURN coalesce(max(n.id), 0) + 1 AS id")["id"]


def criar_regras(driver):
    """Cria as restrições de unicidade (só na primeira vez)."""
    for rotulo, campo in UNICOS:
        executar(driver, f"CREATE CONSTRAINT {rotulo.lower()}_{campo} IF NOT EXISTS "
                         f"FOR (n:{rotulo}) REQUIRE n.{campo} IS UNIQUE")


def conectar():
    """Conecta ao AuraDB e garante as restrições.

    Returns:
        O driver do Neo4j (feche com close()).
    """
    carregar_env()
    uri, usuario, senha = (os.environ.get(c) for c in ("NEO4J_URI", "NEO4J_USERNAME", "NEO4J_PASSWORD"))
    if not uri or not usuario or not senha:
        raise SystemExit("Defina NEO4J_URI, NEO4J_USERNAME e NEO4J_PASSWORD no .env (veja .env.example).")
    # Esconde avisos do servidor (ex.: rótulo que ainda não existe com o banco vazio).
    logging.getLogger("neo4j").setLevel(logging.ERROR)
    try:
        # O Windows pode não ter a raiz do certificado do Aura: usa a lista do certifi.
        # O certificado e o nome do servidor continuam sendo conferidos.
        contexto = ssl.create_default_context(cafile=certifi.where())
        driver = GraphDatabase.driver(uri.replace("neo4j+s://", "neo4j://"), auth=(usuario, senha),
                                      ssl_context=contexto)
        driver.verify_connectivity()
        criar_regras(driver)
    except Exception as erro:
        raise SystemExit(f"Sem conexão com o Neo4j (senha errada ou instância pausada?): {erro}")
    return driver

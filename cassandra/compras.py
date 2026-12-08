"""Compra: Insert, listagem e Delete (partition key = cpf, clustering key = id_compra)."""
import time
from datetime import timezone

from cassandra.util import datetime_from_uuid1, uuid_from_time

from comum import ler, mostrar, numero
from mycassandra import executar
import produtos
import usuarios

COLUNAS = ("cpf", "id_compra", "codigo_produto", "nome_produto", "nome_loja", "quantidade", "preco_unitario",
           "valor_total", "forma_pagamento", "endereco_entrega")


def gravar(session, compra, mostrar_cql=True):
    """Grava a compra no histórico do usuário."""
    cql = f"INSERT INTO historico_compras ({', '.join(COLUNAS)}) VALUES ({', '.join('?' * len(COLUNAS))})"
    executar(session, cql, [compra[c] for c in COLUNAS], mostrar_cql)


def cadastrar(session):
    """Insere uma compra, copiando os dados do produto (não existe JOIN)."""
    usuario = usuarios.buscar(session)
    if usuario is None:
        return
    produto = produtos.por_codigo(session, ler("codigo", "Código do produto"))
    if produto is None:
        print("Produto não encontrado.")
        return
    quantidade = numero("Quantidade", inteiro=True)
    if quantidade > produto["estoque"]:
        print(f"Estoque insuficiente (disponível: {produto['estoque']}).")
        return
    compra = {
        "cpf": usuario["cpf"], "id_compra": uuid_from_time(time.time()),
        "codigo_produto": produto["codigo"], "nome_produto": produto["nome"], "nome_loja": produto["nome_loja"],
        "quantidade": quantidade, "preco_unitario": produto["preco"], "valor_total": quantidade * produto["preco"],
        "forma_pagamento": ler("forma", "Forma de pagamento"),
        "endereco_entrega": next(iter((usuario["enderecos"] or {}).values()), "não informado"),
    }
    gravar(session, compra)
    print(f"Compra cadastrada. Total: {compra['valor_total']}")


def _listar(session):
    """Pede o CPF, mostra as compras numeradas e devolve a lista."""
    cpf = ler("cpf", "CPF do usuário")
    linhas = list(executar(session, "SELECT * FROM historico_compras WHERE cpf = ? LIMIT 20", (cpf,)))
    for posicao, linha in enumerate(linhas, 1):
        data = datetime_from_uuid1(linha["id_compra"]).replace(tzinfo=timezone.utc).astimezone()
        mostrar({"nº": posicao, "data": f"{data:%d/%m/%Y %H:%M}", **linha})
    print("-" * 40 if linhas else "Nenhuma compra para esse CPF.")
    return linhas


def listar(session):
    """Compras de um CPF, mais novas primeiro (ordem vem da clustering key)."""
    _listar(session)


def apagar(session):
    """Exclui uma compra informando a chave completa (cpf + id_compra)."""
    linhas = _listar(session)
    if not linhas:
        return
    escolha = numero("Nº da compra a excluir (Enter cancela)", inteiro=True, opcional=True)
    if escolha is None or escolha > len(linhas):
        print("Exclusão cancelada.")
        return
    compra = linhas[escolha - 1]
    if input("Confirmar exclusão? (S/N): ").strip().upper() != "S":
        print("Exclusão cancelada.")
        return
    executar(session, "DELETE FROM historico_compras WHERE cpf = ? AND id_compra = ?",
             (compra["cpf"], compra["id_compra"]))
    print("Compra excluída.")

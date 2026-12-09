"""Compra: Insert, listagem e Delete (partition key = documento do comprador: CPF ou CNPJ)."""
import re
import time
from datetime import timezone

from cassandra.util import datetime_from_uuid1, uuid_from_time

from comum import ler, mostrar, numero, validar
from mycassandra import executar
import produtos
import vendedores

COLUNAS = ("documento", "id_compra", "codigo_produto", "nome_produto", "nome_loja", "quantidade", "preco_unitario",
           "valor_total", "forma_pagamento", "endereco_entrega")


def gravar(session, compra, mostrar_cql=True):
    """Grava a compra no histórico do comprador."""
    cql = f"INSERT INTO historico_compras ({', '.join(COLUNAS)}) VALUES ({', '.join('?' * len(COLUNAS))})"
    executar(session, cql, [compra[c] for c in COLUNAS], mostrar_cql)


def ler_documento():
    """Lê um CPF (11 dígitos) ou CNPJ (14 dígitos) e padroniza."""
    while True:
        texto = input("CPF ou CNPJ do comprador: ").strip()
        valor = validar("cnpj" if len(re.sub("[^0-9]", "", texto)) == 14 else "cpf", texto)
        if valor is not None:
            return valor


def buscar_comprador(session):
    """Devolve (documento, endereço de entrega) do usuário ou vendedor, ou None."""
    documento = ler_documento()
    if documento.isdigit():  # CNPJ só tem dígitos; o CPF vem pontuado
        vendedor = vendedores.por_cnpj(session, documento)
        if vendedor:
            return documento, vendedor["endereco"]
    else:
        usuario = executar(session, "SELECT * FROM usuarios_por_cpf WHERE cpf = ?", (documento,)).one()
        if usuario:
            return documento, next(iter((usuario["enderecos"] or {}).values()), "não informado")
    print("Comprador não encontrado.")
    return None


def cadastrar(session):
    """Insere uma compra, copiando os dados do produto (não existe JOIN)."""
    comprador = buscar_comprador(session)
    if comprador is None:
        return
    documento, endereco = comprador
    produto = produtos.por_codigo(session, ler("codigo", "Código do produto"))
    if produto is None:
        print("Produto não encontrado.")
        return
    if produto["cnpj"] == documento:
        print("O vendedor não pode comprar o próprio produto.")
        return
    quantidade = numero("Quantidade", inteiro=True)
    if quantidade > produto["estoque"]:
        print(f"Estoque insuficiente (disponível: {produto['estoque']}).")
        return
    compra = {
        "documento": documento, "id_compra": uuid_from_time(time.time()),
        "codigo_produto": produto["codigo"], "nome_produto": produto["nome"], "nome_loja": produto["nome_loja"],
        "quantidade": quantidade, "preco_unitario": produto["preco"], "valor_total": quantidade * produto["preco"],
        "forma_pagamento": ler("forma", "Forma de pagamento"),
        "endereco_entrega": endereco,
    }
    gravar(session, compra)
    print(f"Compra cadastrada. Total: {compra['valor_total']}")


def _listar(session):
    """Pede o CPF ou CNPJ, mostra as compras numeradas e devolve a lista."""
    documento = ler_documento()
    linhas = list(executar(session, "SELECT * FROM historico_compras WHERE documento = ? LIMIT 20", (documento,)))
    for posicao, linha in enumerate(linhas, 1):
        data = datetime_from_uuid1(linha["id_compra"]).replace(tzinfo=timezone.utc).astimezone()
        mostrar({"nº": posicao, "data": f"{data:%d/%m/%Y %H:%M}", **linha})
    print("-" * 40 if linhas else "Nenhuma compra para esse documento.")
    return linhas


def listar(session):
    """Compras de um CPF ou CNPJ, mais novas primeiro (ordem vem da clustering key)."""
    _listar(session)


def apagar(session):
    """Exclui uma compra informando a chave completa (documento + id_compra)."""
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
    executar(session, "DELETE FROM historico_compras WHERE documento = ? AND id_compra = ?",
             (compra["documento"], compra["id_compra"]))
    print("Compra excluída.")

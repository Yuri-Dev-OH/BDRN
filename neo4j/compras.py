"""Compra: inserir e consultar (pelo ID). Compra usuário (CPF) ou vendedor (CNPJ)."""
import re
from datetime import datetime, timezone

from comum import converter_id, ler_obrigatorio, mostrar, numero, validar
from meuneo4j import executar, proximo_id, um


def _no_comprador(documento):
    """Trecho Cypher do comprador: CNPJ (só dígitos) é Vendedor; CPF (pontuado) é Usuario."""
    return "(b:Vendedor {documento: $documento})" if documento.isdigit() else "(b:Usuario {cpf: $documento})"


def gravar(driver, documento, produto_id, compra):
    """Cria a compra ligada ao comprador, ao produto e ao vendedor."""
    executar(driver, f"MATCH {_no_comprador(documento)}, (p:Produto {{id: $produto_id}})<-[:VENDE]-(v:Vendedor) "
                     "CREATE (b)-[:FEZ]->(c:Compra)-[:DE]->(p) CREATE (c)-[:VENDIDA_POR]->(v) SET c = $compra",
             documento=documento, produto_id=produto_id, compra=compra)


def cadastrar(driver):
    """Insere uma compra de um produto (quantidade limitada ao estoque)."""
    texto = input("CPF ou CNPJ do comprador: ").strip()
    documento = validar("cnpj" if len(re.sub("[^0-9]", "", texto)) == 14 else "cpf", texto)
    if documento is None:
        return
    endereco = um(driver, f"MATCH {_no_comprador(documento)} OPTIONAL MATCH (b)-[:MORA_EM]->(e) "
                          "RETURN properties(e) AS e LIMIT 1", documento=documento)
    if endereco is None:
        print("Comprador não encontrado.")
        return
    if endereco["e"] is None:
        print("Comprador sem endereço cadastrado.")
        return
    codigo_produto = converter_id(input("ID do produto: ").strip())
    if codigo_produto is None:
        return
    linha = um(driver, "MATCH (v:Vendedor)-[:VENDE]->(p:Produto {id: $id}) "
                       "RETURN properties(p) AS p, v.documento AS dono", id=codigo_produto)
    if linha is None:
        print("Produto não encontrado.")
        return
    produto = linha["p"]
    if linha["dono"] == documento:
        print("O vendedor não pode comprar o próprio produto.")
        return
    quantidade = numero("Quantidade", inteiro=True)
    if quantidade == 0:
        print("A quantidade deve ser maior que zero.")
        return
    if quantidade > produto["estoque"]:
        print(f"Estoque insuficiente (disponível: {produto['estoque']}).")
        return
    frete = numero("Frete")
    e = endereco["e"]
    compra = {
        "id": proximo_id(driver, "Compra"), "quantidade": quantidade,
        "preco_unitario": produto["preco"], "frete": frete,
        "valor_total": round(quantidade * produto["preco"] + frete, 2),
        "forma_pagamento": ler_obrigatorio("Forma de pagamento"), "status_pagamento": "Pendente",
        "status_compra": "Em preparação", "data_compra": datetime.now(timezone.utc),
        # Texto congelado: o endereço da entrega não muda se o cadastro mudar.
        "endereco_entrega": f"{e['rua']}, {e['num']} - {e['bairro']}, {e['cidade']}/{e['estado']}, {e['cep']}",
    }
    gravar(driver, documento, codigo_produto, compra)
    print(f"Compra cadastrada. ID: {compra['id']}  Total: {compra['valor_total']:.2f}")


def consultar(driver):
    """Mostra a compra com comprador, produto e loja (segue as relações)."""
    codigo = converter_id(input("ID da compra: ").strip())
    if codigo is None:
        return
    linha = um(driver, "MATCH (b)-[:FEZ]->(c:Compra {id: $id})-[:DE]->(p:Produto)<-[:VENDE]-(v:Vendedor) "
                       "RETURN properties(c) AS c, coalesce(b.nome, b.nome_loja) AS comprador, p.nome AS produto, v.nome_loja AS loja", id=codigo)
    if linha is None:
        print("Compra não encontrada.")
        return
    compra = linha.pop("c")
    compra["data_compra"] = compra["data_compra"].to_native()
    mostrar({**compra, **linha})
    print("-" * 40)

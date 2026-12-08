"""Compra: inserir e consultar (pelo ID)."""
from datetime import datetime, timezone

from comum import converter_id, ler_obrigatorio, mostrar, numero
from meuneo4j import executar, proximo_id, um
import usuarios


def gravar(driver, cpf, produto_id, compra):
    """Cria a compra ligada ao comprador, ao produto e ao vendedor."""
    executar(driver, "MATCH (u:Usuario {cpf: $cpf}), (p:Produto {id: $produto_id})<-[:VENDE]-(v:Vendedor) "
                     "CREATE (u)-[:FEZ]->(c:Compra)-[:DE]->(p) CREATE (c)-[:VENDIDA_POR]->(v) SET c = $compra",
             cpf=cpf, produto_id=produto_id, compra=compra)


def cadastrar(driver):
    """Insere uma compra de um produto (quantidade limitada ao estoque)."""
    usuario = usuarios.buscar(driver)
    if usuario is None:
        return
    endereco = um(driver, "MATCH (:Usuario {cpf: $cpf})-[:MORA_EM]->(e) RETURN properties(e) AS e LIMIT 1",
                  cpf=usuario["cpf"])
    if endereco is None:
        print("Usuário sem endereço cadastrado.")
        return
    codigo_produto = converter_id(input("ID do produto: ").strip())
    if codigo_produto is None:
        return
    linha = um(driver, "MATCH (p:Produto {id: $id}) RETURN properties(p) AS p", id=codigo_produto)
    if linha is None:
        print("Produto não encontrado.")
        return
    produto = linha["p"]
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
    gravar(driver, usuario["cpf"], codigo_produto, compra)
    print(f"Compra cadastrada. ID: {compra['id']}  Total: {compra['valor_total']:.2f}")


def consultar(driver):
    """Mostra a compra com comprador, produto e loja (segue as relações)."""
    codigo = converter_id(input("ID da compra: ").strip())
    if codigo is None:
        return
    linha = um(driver, "MATCH (u:Usuario)-[:FEZ]->(c:Compra {id: $id})-[:DE]->(p:Produto)<-[:VENDE]-(v:Vendedor) "
                       "RETURN properties(c) AS c, u.nome AS comprador, p.nome AS produto, v.nome_loja AS loja", id=codigo)
    if linha is None:
        print("Compra não encontrada.")
        return
    compra = linha.pop("c")
    compra["data_compra"] = compra["data_compra"].to_native()
    mostrar({**compra, **linha})
    print("-" * 40)

"""CRUD da coleção `compras` (1 produto por compra; compra usuário ou vendedor)."""
from datetime import datetime, timezone

from mymongo import proximo_id
from comum import excluir, ler_obrigatorio, ler_opcional, listar, numero, selecionar


def buscar_comprador(db):
    """Pede o tipo de comprador e o ID dele.

    Returns:
        Tupla (tipo, documento do banco), ou (None, None) se não achar.
    """
    opcao = input("Comprador: 1-Usuário 2-Vendedor: ").strip()
    if opcao == "1":
        tipo, colecao = "usuario", db.usuarios
    elif opcao == "2":
        tipo, colecao = "vendedor", db.vendedores
    else:
        print("Opção inválida.")
        return None, None
    comprador = selecionar(colecao, tipo)
    return (tipo, comprador) if comprador else (None, None)


def cadastrar(db):
    tipo, comprador = buscar_comprador(db)
    produto = selecionar(db.produtos, "produto") if comprador else None
    if produto is None:
        return
    if tipo == "vendedor" and produto["vendedor_id"] == comprador["_id"]:
        print("O vendedor não pode comprar o próprio produto.")
        return
    if not comprador.get("enderecos"):
        print("Comprador sem endereço cadastrado.")
        return
    quantidade = numero("Quantidade", inteiro=True)
    if quantidade == 0:
        print("A quantidade deve ser maior que zero.")
        return
    if quantidade > produto.get("estoque", 0):
        print(f"Estoque insuficiente (disponível: {produto.get('estoque', 0)}).")
        return
    frete = numero("Frete")
    forma = ler_obrigatorio("Forma de pagamento")
    compra = {
        "_id": proximo_id(db, "compras"),
        "comprador_tipo": tipo,
        "comprador_id": comprador["_id"],
        "produto_id": produto["_id"],
        "vendedor_id": produto["vendedor_id"],
        "quantidade": quantidade,
        "preco_unitario": produto["preco"],  # congelado: mudar o produto não altera a compra
        "frete": frete,
        "valor_total": round(quantidade * produto["preco"] + frete, 2),
        "endereco_entrega": comprador["enderecos"][0],
        "pagamento": {"forma": forma, "status": "Pendente"},
        "status_compra": "Em preparação",
        "data_compra": datetime.now(timezone.utc),
    }
    resultado = db.compras.insert_one(compra)
    print("Compra cadastrada. ID:", resultado.inserted_id, "Total:", compra["valor_total"])


def consultar(db):
    listar(db.compras)


def atualizar(db):
    compra = selecionar(db.compras, "compra")
    if compra is None:
        return
    print("Enter mantém o valor atual.")
    dados = {}
    status = ler_opcional("Status da compra", compra["status_compra"])
    if status:
        dados["status_compra"] = status
    pagamento = ler_opcional("Status do pagamento", compra["pagamento"]["status"])
    if pagamento:
        dados["pagamento.status"] = pagamento
    frete = numero("Frete", atual=compra["frete"])
    dados["frete"] = frete
    dados["valor_total"] = round(compra["quantidade"] * compra["preco_unitario"] + frete, 2)
    db.compras.update_one({"_id": compra["_id"]}, {"$set": dados})
    print("Compra atualizada.")


def apagar(db):
    compra = selecionar(db.compras, "compra")
    if compra is not None:
        excluir(db.compras, compra)

"""CRUD da coleção `compras` (1 produto por compra)."""
from datetime import datetime, timezone

from mymongo import proximo_id
from comum import excluir, ler_obrigatorio, ler_opcional, listar, numero, selecionar


def cadastrar(db):
    usuario = selecionar(db.usuarios, "usuário")
    produto = selecionar(db.produtos, "produto") if usuario else None
    if produto is None:
        return
    if not usuario.get("enderecos"):
        print("Usuário sem endereço cadastrado.")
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
        "usuario_id": usuario["_id"],
        "produto_id": produto["_id"],
        "vendedor_id": produto["vendedor_id"],
        "quantidade": quantidade,
        "preco_unitario": produto["preco"],  # congelado: mudar o produto não altera a compra
        "frete": frete,
        "valor_total": round(quantidade * produto["preco"] + frete, 2),
        "endereco_entrega": usuario["enderecos"][0],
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

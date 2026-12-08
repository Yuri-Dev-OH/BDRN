"""CRUD da coleção `produtos`."""
from mymongo import proximo_id
from comum import excluir, ler_obrigatorio, ler_opcional, listar, numero, selecionar

CAMPOS = ["nome", "descricao", "categoria", "marca", "condicao"]


def cadastrar(db):
    vendedor = selecionar(db.vendedores, "vendedor")
    if vendedor is None:
        return
    produto = {"_id": proximo_id(db, "produtos"), "vendedor_id": vendedor["_id"], "ativo": True}
    for campo in CAMPOS:
        produto[campo] = ler_obrigatorio(campo)
    produto["preco"] = numero("Preço", positivo=True)
    produto["estoque"] = numero("Estoque", inteiro=True)
    resultado = db.produtos.insert_one(produto)
    print("Produto cadastrado. ID:", resultado.inserted_id)


def consultar(db):
    listar(db.produtos)


def atualizar(db):
    produto = selecionar(db.produtos, "produto")
    if produto is None:
        return
    print("Enter mantém o valor atual.")
    dados = {}
    for campo in CAMPOS:
        valor = ler_opcional(campo, produto.get(campo, ''))
        if valor:
            dados[campo] = valor
    dados["preco"] = numero("Preço", atual=produto.get("preco", 0), positivo=True)
    dados["estoque"] = numero("Estoque", inteiro=True, atual=produto.get("estoque", 0))
    ativo = input("Ativo? S/N (Enter mantém): ").strip().upper()
    if ativo in ("S", "N"):
        dados["ativo"] = ativo == "S"
    db.produtos.update_one({"_id": produto["_id"]}, {"$set": dados})
    copia = {"favoritos.$[f].preco": dados["preco"]}  # mantém as cópias nos favoritos
    if "nome" in dados:
        copia["favoritos.$[f].nome"] = dados["nome"]
    db.usuarios.update_many(
        {"favoritos.produto_id": produto["_id"]},
        {"$set": copia},
        array_filters=[{"f.produto_id": produto["_id"]}],
    )
    print("Produto atualizado.")


def apagar(db):
    produto = selecionar(db.produtos, "produto")
    if produto is None:
        return
    if db.usuarios.find_one({"favoritos.produto_id": produto["_id"]}) or db.compras.find_one({"produto_id": produto["_id"]}):
        print("Produto ligado a favoritos ou compras. Remova esses vínculos primeiro.")
        return
    excluir(db.produtos, produto)

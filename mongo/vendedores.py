"""CRUD da coleção `vendedores` (extensão de um usuário via `usuario_id`)."""
from pymongo.errors import DuplicateKeyError

from mymongo import proximo_id
from comum import confirmar, excluir, ler_obrigatorio, listar, selecionar

CAMPOS = ["nome_loja", "documento", "tipo_documento"]


def cadastrar(db):
    usuario = selecionar(db.usuarios, "usuário que será vendedor")
    if usuario is None:
        return
    vendedor = {"_id": proximo_id(db, "vendedores"), "usuario_id": usuario["_id"], "reputacao": 0, "total_vendas": 0, "ativo": True}
    for campo in CAMPOS:
        vendedor[campo] = ler_obrigatorio(campo)
    try:
        resultado = db.vendedores.insert_one(vendedor)
    except DuplicateKeyError:
        print("Esse usuário já é vendedor ou o documento já está cadastrado.")
        return
    print("Vendedor cadastrado. ID:", resultado.inserted_id)


def consultar(db):
    listar(db.vendedores, "documento", "CNPJ")


def atualizar(db):
    vendedor = selecionar(db.vendedores, "vendedor")
    if vendedor is None:
        return
    print("Enter mantém o valor atual.")
    dados = {}
    for campo in CAMPOS:
        valor = input(f"{campo} [{vendedor.get(campo, '')}]: ").strip()
        if valor:
            dados[campo] = valor
    ativo = input("Ativo? S/N (Enter mantém): ").strip().upper()
    if ativo in ("S", "N"):
        dados["ativo"] = ativo == "S"
    if not dados:
        print("Nenhuma alteração feita.")
        return
    try:
        db.vendedores.update_one({"_id": vendedor["_id"]}, {"$set": dados})
    except DuplicateKeyError:
        print("Documento já cadastrado.")
        return
    print("Vendedor atualizado.")


def apagar(db):
    vendedor = selecionar(db.vendedores, "vendedor")
    if vendedor is None:
        return
    if db.produtos.find_one({"vendedor_id": vendedor["_id"]}) or db.compras.find_one({"vendedor_id": vendedor["_id"]}):
        print("Vendedor ligado a produtos ou compras. Remova esses vínculos primeiro.")
        return
    excluir(db.vendedores, vendedor)

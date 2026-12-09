"""CRUD da coleção `vendedores` (cadastro próprio, sem ligação com usuário)."""
from pymongo.errors import DuplicateKeyError

from mymongo import proximo_id
from comum import confirmar, ler_obrigatorio, ler_opcional, listar, selecionar
from usuarios import ler_enderecos

CAMPOS = ["nome_loja", "documento"]


def cadastrar(db):
    vendedor = {"_id": proximo_id(db, "vendedores"), "reputacao": 0, "total_vendas": 0, "ativo": True,
                "tipo_documento": "CNPJ"}
    for campo in CAMPOS:
        vendedor[campo] = ler_obrigatorio(campo)
    vendedor["enderecos"] = ler_enderecos()
    try:
        resultado = db.vendedores.insert_one(vendedor)
    except DuplicateKeyError:
        print("CNPJ já cadastrado.")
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
        valor = ler_opcional(campo, vendedor.get(campo, ''))
        if valor:
            dados[campo] = valor
    ativo = input("Ativo? S/N (Enter mantém): ").strip().upper()
    if ativo in ("S", "N"):
        dados["ativo"] = ativo == "S"
    if confirmar("Substituir os endereços?"):
        dados["enderecos"] = ler_enderecos()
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
    total = db.produtos.count_documents({"vendedor_id": vendedor["_id"]})
    if not confirmar(f"Excluir o vendedor e os {total} produtos dele?"):
        print("Exclusão cancelada.")
        return
    # Compras e favoritos não são apagados.
    db.produtos.delete_many({"vendedor_id": vendedor["_id"]})
    db.vendedores.delete_one({"_id": vendedor["_id"]})
    print("Vendedor e produtos excluídos.")

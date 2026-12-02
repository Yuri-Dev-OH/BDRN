"""Favoritos embutidos no usuário: `favoritos = [{"produto_id", "nome", "data_favoritado"}]`.

O `nome` é uma cópia do produto; produtos.atualizar a mantém sincronizada."""
from datetime import datetime, timezone

from comum import confirmar, converter_id, selecionar


def cadastrar(db):
    usuario = selecionar(db.usuarios, "usuário")
    produto = selecionar(db.produtos, "produto") if usuario else None
    if produto is None:
        return
    # O filtro com $ne torna a operação atômica: não duplica o favorito.
    resultado = db.usuarios.update_one(
        {"_id": usuario["_id"], "favoritos.produto_id": {"$ne": produto["_id"]}},
        {"$push": {"favoritos": {"produto_id": produto["_id"], "nome": produto["nome"],
                                 "data_favoritado": datetime.now(timezone.utc)}}},
    )
    print("Favorito cadastrado." if resultado.modified_count else "Produto já está nos favoritos.")


def consultar(db):
    usuario = selecionar(db.usuarios, "usuário")
    if usuario is None:
        return
    favoritos = usuario.get("favoritos", [])
    if not favoritos:
        print("O usuário não tem favoritos.")
    for favorito in favoritos:
        print(favorito["data_favoritado"].date(), "-", favorito["nome"], "-", favorito["produto_id"])


def atualizar(db):
    """Troca o produto de um favorito existente por outro."""
    usuario = selecionar(db.usuarios, "usuário")
    if usuario is None:
        return
    antigo = converter_id(input("ID do produto favoritado: ").strip())
    novo = selecionar(db.produtos, "novo produto")
    if antigo is None or novo is None:
        return
    resultado = db.usuarios.update_one(
        {"_id": usuario["_id"], "favoritos.produto_id": antigo},
        {"$set": {"favoritos.$.produto_id": novo["_id"], "favoritos.$.nome": novo["nome"],
                  "favoritos.$.data_favoritado": datetime.now(timezone.utc)}},
    )
    print("Favorito atualizado." if resultado.modified_count else "Favorito não encontrado.")


def apagar(db):
    usuario = selecionar(db.usuarios, "usuário")
    if usuario is None:
        return
    produto_id = converter_id(input("ID do produto favoritado: ").strip())
    if produto_id is None or not confirmar("Confirmar exclusão?"):
        print("Exclusão cancelada.")
        return
    resultado = db.usuarios.update_one({"_id": usuario["_id"]}, {"$pull": {"favoritos": {"produto_id": produto_id}}})
    print("Favorito excluído." if resultado.modified_count else "Favorito não encontrado.")

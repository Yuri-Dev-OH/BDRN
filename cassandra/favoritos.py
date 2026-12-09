"""Favoritos: map dentro da linha do usuário, `favoritos[codigo] = (nome, preco, data)`."""
from datetime import datetime, timezone

from comum import ler
from mycassandra import executar
import produtos
import usuarios


def cadastrar(session):
    """Adiciona um produto aos favoritos de um usuário."""
    usuario = usuarios.buscar(session)
    if usuario is None:
        return
    produto = produtos.por_codigo(session, ler("codigo", "Código do produto"))
    if produto is None:
        print("Produto não encontrado.")
        return
    if produto["codigo"] in (usuario["favoritos"] or {}):
        print("Produto já está nos favoritos.")
        return
    favorito = (produto["nome"], produto["preco"], datetime.now(timezone.utc))
    # Grava só este item do map; os outros favoritos não são reescritos.
    executar(session, "UPDATE usuarios_por_cpf SET favoritos[?] = ? WHERE cpf = ? IF EXISTS",
             (produto["codigo"], favorito, usuario["cpf"]))
    print("Favorito cadastrado.")


def consultar(session):
    """Mostra os favoritos de um usuário (vêm junto com a linha dele)."""
    usuario = usuarios.buscar(session)
    if usuario is None:
        return
    favoritos = usuario["favoritos"] or {}
    if not favoritos:
        print("O usuário não tem favoritos.")
    for codigo, favorito in favoritos.items():
        print(f"{codigo} - {favorito.nome} - R$ {favorito.preco} - {favorito.data:%d/%m/%Y}")


def apagar(session):
    """Remove um item do map de favoritos."""
    usuario = usuarios.buscar(session)
    if usuario is None:
        return
    codigo = ler("codigo", "Código do produto favoritado")
    if codigo not in (usuario["favoritos"] or {}):
        print("Favorito não encontrado.")
        return
    if input("Confirmar exclusão? (S/N): ").strip().upper() != "S":
        print("Exclusão cancelada.")
        return
    executar(session, "DELETE favoritos[?] FROM usuarios_por_cpf WHERE cpf = ? IF EXISTS",
             (codigo, usuario["cpf"]))
    print("Favorito excluído.")

"""Favoritos: o favorito é a própria seta `(Usuario)-[:FAVORITOU {data}]->(Produto)`."""
from datetime import datetime, timezone

from comum import converter_id
from meuneo4j import executar, um
import usuarios


def gravar(driver, cpf, produto_id, data):
    """Liga o usuário ao produto; MERGE não cria a seta duas vezes."""
    executar(driver, "MATCH (u:Usuario {cpf: $cpf}), (p:Produto {id: $produto_id}) "
                     "MERGE (u)-[f:FAVORITOU]->(p) ON CREATE SET f.data = $data",
             cpf=cpf, produto_id=produto_id, data=data)


def _ja_favoritou(driver, cpf, produto_id):
    return um(driver, "MATCH (:Usuario {cpf: $cpf})-[f:FAVORITOU]->(:Produto {id: $produto_id}) "
                      "RETURN f.data AS data", cpf=cpf, produto_id=produto_id) is not None


def cadastrar(driver):
    """Adiciona um produto aos favoritos de um usuário."""
    usuario = usuarios.buscar(driver)
    if usuario is None:
        return
    codigo = converter_id(input("ID do produto: ").strip())
    if codigo is None:
        return
    if um(driver, "MATCH (p:Produto {id: $id}) RETURN p.id AS id", id=codigo) is None:
        print("Produto não encontrado.")
    elif _ja_favoritou(driver, usuario["cpf"], codigo):
        print("Produto já está nos favoritos.")
    else:
        gravar(driver, usuario["cpf"], codigo, datetime.now(timezone.utc))
        print("Favorito cadastrado.")


def consultar(driver):
    """Segue as setas FAVORITOU do usuário."""
    usuario = usuarios.buscar(driver)
    if usuario is None:
        return
    linhas = executar(driver, "MATCH (:Usuario {cpf: $cpf})-[f:FAVORITOU]->(p:Produto) "
                              "RETURN p.id AS id, p.nome AS nome, p.preco AS preco, f.data AS data ORDER BY p.id",
                      cpf=usuario["cpf"])
    if not linhas:
        print("O usuário não tem favoritos.")
    for linha in linhas:
        print(f"{linha['id']} - {linha['nome']} - R$ {linha['preco']:.2f} - {linha['data'].to_native():%d/%m/%Y}")


def apagar(driver):
    """Apaga só a seta; usuário e produto continuam."""
    usuario = usuarios.buscar(driver)
    if usuario is None:
        return
    codigo = converter_id(input("ID do produto favoritado: ").strip())
    if codigo is None:
        return
    if not _ja_favoritou(driver, usuario["cpf"], codigo):
        print("Favorito não encontrado.")
    elif input("Confirmar exclusão? (S/N): ").strip().upper() != "S":
        print("Exclusão cancelada.")
    else:
        executar(driver, "MATCH (:Usuario {cpf: $cpf})-[f:FAVORITOU]->(:Produto {id: $produto_id}) DELETE f",
                 cpf=usuario["cpf"], produto_id=codigo)
        print("Favorito excluído.")

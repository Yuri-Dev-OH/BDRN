"""Menu de terminal do CRUD Mercado Livre (MongoDB)."""
from pymongo.errors import PyMongoError

import compras
import favoritos
import produtos
import usuarios
import vendedores
from mymongo import conectar

MODULOS = {"1": usuarios, "2": vendedores, "3": produtos, "4": favoritos, "5": compras}


def submenu(db, modulo):
    """Mostra Cadastrar/Consultar/Atualizar/Excluir de um módulo."""
    acoes = {"1": modulo.cadastrar, "2": modulo.consultar, "3": modulo.atualizar, "4": modulo.apagar}
    while True:
        print(f"\n{modulo.__name__}: 1-Cadastrar  2-Consultar  3-Atualizar  4-Excluir  V-Voltar")
        opcao = input("Opção: ").strip().upper()
        if opcao == "V":
            return
        if opcao in acoes:
            try:
                acoes[opcao](db)
            except PyMongoError:
                print("Erro no MongoDB. Confira a conexão e o IP liberado no Atlas.")
        else:
            print("Opção inválida.")


def main():
    client, db = conectar()
    try:
        while True:
            print("\n1 - Usuários\n2 - Vendedores\n3 - Produtos\n4 - Favoritos\n5 - Compras\nS - Sair")
            opcao = input("Opção: ").strip().upper()
            if opcao == "S":
                break
            if opcao in MODULOS:
                submenu(db, MODULOS[opcao])
            else:
                print("Opção inválida.")
    finally:
        client.close()


if __name__ == "__main__":
    try:
        main()
    except PyMongoError:
        print("Não foi possível conectar ao MongoDB.")
    except (KeyboardInterrupt, EOFError):
        print("\nPrograma encerrado.")

"""Menu de terminal do CRUD Mercado Livre (MongoDB + Redis) com login e sessão."""
import redis
from pymongo.errors import PyMongoError

import armazem
import compras
import crud_redis
import favoritos
import produtos
import sessao
import transferencia
import usuarios
import vendedores
from meuredis import conectar_redis
from mymongo import conectar

MODULOS = {"1": usuarios, "2": vendedores, "3": produtos, "4": favoritos, "5": compras}
ENTIDADES = {"1": "usuario", "2": "vendedor"}
ERRO_BANCO = "Erro no banco de dados. Confira a conexão (Atlas/IP liberado ou Redis)."


def submenu(db, modulo, ativa):
    """Cadastrar/Consultar/Atualizar/Excluir de um módulo Mongo; para se a sessão expirar."""
    acoes = {"1": modulo.cadastrar, "2": modulo.consultar, "3": modulo.atualizar, "4": modulo.apagar}
    while True:
        print(f"\n{modulo.__name__}: 1-Cadastrar  2-Consultar  3-Atualizar  4-Excluir  V-Voltar")
        opcao = input("Opção: ").strip().upper()
        if opcao == "V":
            return
        if opcao not in acoes:
            print("Opção inválida.")
        elif not ativa():
            return
        else:
            try:
                acoes[opcao](db)
            except (PyMongoError, redis.RedisError):
                print(ERRO_BANCO)


def status(db, r):
    print("\n            Mongo   Redis")
    for ent in ("usuario", "vendedor"):
        nome = armazem.ENTIDADES[ent]["colecao"]
        print(f"{nome:<12}{db[nome].count_documents({}):>5}{armazem.contar(r, ent):>8}")


def mover(db, r, ent, para_redis):
    """Pede confirmação e transfere os registros de `ent` entre Mongo e Redis."""
    nome = armazem.ENTIDADES[ent]["colecao"]
    if para_redis:
        total = db[nome].count_documents({})
        if total == 0:
            print(f"Não há {nome} no Mongo.")
        elif input(f"Mover {total} {nome} do Mongo para o Redis (saem do Mongo)? (S/N): ").strip().upper() == "S":
            print(transferencia.para_redis(db, r, ent), f"{nome} agora estão no Redis.")
    else:
        total = armazem.contar(r, ent)
        if total == 0:
            print(f"Não há {nome} no Redis.")
        elif input(f"Devolver {total} {nome} do Redis para o Mongo? (S/N): ").strip().upper() == "S":
            devolvidos, conflitos = transferencia.para_mongo(db, r, ent)
            print(f"{devolvidos} {nome} devolvidos ao Mongo.")
            if conflitos:
                print("Ficaram no Redis por conflito de ID, CPF/e-mail ou documento:", conflitos)


def menu_redis(db, r, ativa):
    """Transferência Mongo<->Redis e CRUD dos registros que estão no Redis."""
    while True:
        status(db, r)
        print("\nRedis: 1-Mongo->Redis  2-Devolver ao Mongo  3-CRUD usuários  4-CRUD vendedores  V-Voltar")
        opcao = input("Opção: ").strip().upper()
        if opcao == "V":
            return
        if opcao not in ("1", "2", "3", "4"):
            print("Opção inválida.")
            continue
        if not ativa():
            return
        try:
            if opcao in ("1", "2"):
                for ent in ("usuario", "vendedor"):
                    mover(db, r, ent, para_redis=opcao == "1")
            else:
                submenu_crud_redis(db, r, "usuario" if opcao == "3" else "vendedor", ativa)
        except (PyMongoError, redis.RedisError, RuntimeError) as erro:
            print(ERRO_BANCO, erro if isinstance(erro, RuntimeError) else "")


def submenu_crud_redis(db, r, ent, ativa):
    acoes = {"1": crud_redis.cadastrar, "2": crud_redis.consultar, "3": crud_redis.atualizar, "4": crud_redis.apagar}
    while True:
        print(f"\n{ent}s no Redis: 1-Cadastrar  2-Consultar  3-Atualizar  4-Excluir  V-Voltar")
        opcao = input("Opção: ").strip().upper()
        if opcao == "V":
            return
        if opcao not in acoes:
            print("Opção inválida.")
        elif not ativa():
            return
        else:
            acoes[opcao](db, r, ent)


def main():
    client, db = conectar()
    r = conectar_redis()
    try:
        token = sessao.entrar(db, r)
        while token:
            if not sessao.ativa(r, token):
                print("\nSessão expirada. Faça login novamente.")
                token = sessao.entrar(db, r)
                continue

            def ativa():
                if sessao.ativa(r, token):
                    return True
                print("\nSessão expirada.")
                return False

            usuario = sessao.dados(r, token)
            print(f"\n[{usuario['nome']} | sessão expira em {sessao.restante(r, token)}s]")
            print("1 - Usuários\n2 - Vendedores\n3 - Produtos\n4 - Favoritos\n5 - Compras\n"
                  "6 - Redis (transferir e CRUD)\nR - Renovar sessão\nL - Logout\nS - Sair")
            opcao = input("Opção: ").strip().upper()
            if not sessao.ativa(r, token):
                continue  # expirou enquanto o menu esperava: volta ao login
            if opcao in MODULOS:
                submenu(db, MODULOS[opcao], ativa)
            elif opcao == "6":
                menu_redis(db, r, ativa)
            elif opcao == "R":
                sessao.renovar(r, token)
                print("Sessão renovada.")
            elif opcao == "L":
                sessao.sair(r, token)
                token = sessao.entrar(db, r)
            elif opcao == "S":
                sessao.sair(r, token)
                break
            else:
                print("Opção inválida.")
    finally:
        client.close()
        r.close()


if __name__ == "__main__":
    try:
        main()
    except (PyMongoError, redis.RedisError):
        print("Não foi possível conectar a um dos bancos.")
    except (KeyboardInterrupt, EOFError):
        print("\nPrograma encerrado.")

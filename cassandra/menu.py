"""Menu do EX4 (Cassandra): só as operações pedidas no exercício."""
import compras
import favoritos
import produtos
import usuarios
import vendedores
from mycassandra import conectar

OPCOES = {
    "1": ("Usuário: inserir", usuarios.cadastrar),
    "2": ("Vendedor: inserir", vendedores.cadastrar),
    "3": ("Produto: inserir", produtos.cadastrar),
    "4": ("Compra: inserir", compras.cadastrar),
    "5": ("Usuário: atualizar", usuarios.atualizar),
    "6": ("Produto: buscar", produtos.consultar),
    "7": ("Compra: excluir", compras.apagar),
    "8": ("Compra: listar por CPF/CNPJ", compras.listar),
    "9": ("Favorito: inserir", favoritos.cadastrar),
    "10": ("Favorito: listar", favoritos.consultar),
    "11": ("Favorito: excluir", favoritos.apagar),
}


def main():
    cluster, session = conectar()
    try:
        while True:
            print()
            for tecla, (rotulo, _) in OPCOES.items():
                print(f"{tecla} - {rotulo}")
            print("S - Sair")
            opcao = input("Opção: ").strip().upper()
            if opcao == "S":
                break
            if opcao not in OPCOES:
                print("Opção inválida.")
                continue
            try:
                OPCOES[opcao][1](session)
            except (KeyboardInterrupt, EOFError):
                raise
            except Exception as erro:  # o driver não tem uma classe base comum de erro
                print("Erro no Cassandra:", erro)
    finally:
        cluster.shutdown()


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nPrograma encerrado.")

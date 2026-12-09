"""Menu do EX5 (Neo4j): inserir e consultar, mais favoritos."""
import compras
import favoritos
import produtos
import usuarios
import vendedores
from meuneo4j import conectar

OPCOES = {
    "1": ("Usuário: inserir", usuarios.cadastrar),
    "2": ("Vendedor: inserir", vendedores.cadastrar),
    "3": ("Produto: inserir", produtos.cadastrar),
    "4": ("Compra: inserir", compras.cadastrar),
    "5": ("Usuário: consultar", usuarios.consultar),
    "6": ("Vendedor: consultar", vendedores.consultar),
    "7": ("Produto: consultar", produtos.consultar),
    "8": ("Compra: consultar", compras.consultar),
    "9": ("Favorito: inserir", favoritos.cadastrar),
    "10": ("Favorito: listar", favoritos.consultar),
    "11": ("Favorito: excluir", favoritos.apagar),
}


def main():
    """Mostra o menu até o usuário sair."""
    driver = conectar()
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
                OPCOES[opcao][1](driver)
            except (KeyboardInterrupt, EOFError):
                raise
            except Exception as erro:  # mantém o menu aberto se o banco falhar
                print("Erro no Neo4j:", erro)
    finally:
        driver.close()


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nPrograma encerrado.")

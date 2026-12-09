"""Vendedor: Insert (partition key = cnpj). Cadastro próprio, sem ligação com usuário."""
from comum import ler
from mycassandra import executar


def por_cnpj(session, cnpj):
    """Devolve o vendedor com o CNPJ, ou None."""
    return executar(session, "SELECT * FROM vendedores_por_cnpj WHERE cnpj = ?", (cnpj,)).one()


def cadastrar(session):
    """Insere um vendedor; IF NOT EXISTS impede sobrescrever um CNPJ."""
    cnpj, nome_loja = ler("cnpj", "CNPJ"), ler("nome_loja", "Nome da loja")
    endereco = ler("endereco", "Endereço da loja (rua, número, cidade)")
    resultado = executar(session, "INSERT INTO vendedores_por_cnpj (cnpj, nome_loja, endereco) "
                                  "VALUES (?, ?, ?) IF NOT EXISTS", (cnpj, nome_loja, endereco)).one()
    print("Vendedor cadastrado." if resultado["[applied]"] else "CNPJ já cadastrado.")

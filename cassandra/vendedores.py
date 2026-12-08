"""Vendedor: Insert (partition key = cnpj)."""
from comum import ler
from mycassandra import executar
import usuarios


def cadastrar(session):
    """Insere a loja de um usuário existente."""
    usuario = usuarios.buscar(session)
    if usuario is None:
        return
    cnpj, nome_loja = ler("cnpj", "CNPJ"), ler("nome_loja", "Nome da loja")
    resultado = executar(session, "INSERT INTO vendedores_por_cnpj (cnpj, nome_loja, cpf_dono) "
                                  "VALUES (?, ?, ?) IF NOT EXISTS", (cnpj, nome_loja, usuario["cpf"])).one()
    print("Vendedor cadastrado." if resultado["[applied]"] else "CNPJ já cadastrado.")

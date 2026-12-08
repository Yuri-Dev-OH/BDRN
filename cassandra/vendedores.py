"""Vendedor: Insert (partition key = CNPJ)."""
from comum import ler_obrigatorio
from mycassandra import proximo_id, um
import usuarios


def cadastrar(session):
    usuario = usuarios.buscar(session)
    if usuario is None:
        return
    documento = ler_obrigatorio("CNPJ")
    nome_loja = ler_obrigatorio("nome_loja")
    codigo = proximo_id(session, "vendedores")
    resultado = um(session, "INSERT INTO vendedores (documento, id, usuario_id, nome_loja, tipo_documento, "
                            "reputacao, total_vendas, ativo) VALUES (?, ?, ?, ?, ?, ?, ?, ?) IF NOT EXISTS",
                   (documento, codigo, usuario["id"], nome_loja, "CNPJ", 0.0, 0, True))
    print(f"Vendedor cadastrado. ID: {codigo}" if resultado["[applied]"] else "CNPJ já cadastrado.")

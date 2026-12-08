"""Compra: Insert e Delete, gravada em duas tabelas (por id e por CPF do usuário)."""
from datetime import datetime, timezone

from cassandra.query import BatchStatement

from comum import confirmar, converter_id, ler_obrigatorio, mostrar, numero
from mycassandra import executar, proximo_id, um
import usuarios

COLUNAS = ("id", "cpf", "usuario_id", "produto_id", "vendedor_id", "quantidade", "preco_unitario", "frete",
           "valor_total", "endereco_entrega", "forma_pagamento", "status_pagamento", "status_compra", "data_compra")
COLUNAS_USUARIO = ("cpf", "data_compra", "id", "produto_id", "produto_nome", "quantidade", "valor_total",
                   "status_compra")


def _insert(session, tabela, colunas):
    return session.prepare(f"INSERT INTO {tabela} ({', '.join(colunas)}) VALUES ({', '.join('?' * len(colunas))})")


def gravar(session, compra):
    """Grava a compra nas duas tabelas em um BATCH (ou entram as duas, ou nenhuma)."""
    lote = BatchStatement()
    lote.add(_insert(session, "compras", COLUNAS), [compra[c] for c in COLUNAS])
    lote.add(_insert(session, "compras_por_usuario", COLUNAS_USUARIO), [compra[c] for c in COLUNAS_USUARIO])
    session.execute(lote)


def cadastrar(session):
    usuario = usuarios.buscar(session)
    if usuario is None:
        return
    if not usuario["enderecos"]:
        print("Usuário sem endereço cadastrado.")
        return
    codigo_produto = converter_id(input("ID do produto: ").strip())
    if codigo_produto is None:
        return
    produto = um(session, "SELECT * FROM produtos WHERE id = ?", (codigo_produto,))
    if produto is None:
        print("Produto não encontrado.")
        return
    quantidade = numero("Quantidade", inteiro=True)
    if quantidade == 0:
        print("A quantidade deve ser maior que zero.")
        return
    if quantidade > produto["estoque"]:
        print(f"Estoque insuficiente (disponível: {produto['estoque']}).")
        return
    frete = numero("Frete")
    forma = ler_obrigatorio("Forma de pagamento")
    compra = {
        "id": proximo_id(session, "compras"), "cpf": usuario["cpf"], "usuario_id": usuario["id"],
        "produto_id": produto["id"], "produto_nome": produto["nome"], "vendedor_id": produto["vendedor_id"],
        "quantidade": quantidade, "preco_unitario": produto["preco"], "frete": frete,
        "valor_total": quantidade * produto["preco"] + frete, "endereco_entrega": dict(usuario["enderecos"][0]),
        "forma_pagamento": forma, "status_pagamento": "Pendente", "status_compra": "Em preparação",
        "data_compra": datetime.now(timezone.utc),
    }
    gravar(session, compra)
    print(f"Compra cadastrada. ID: {compra['id']}  Total: {compra['valor_total']:.2f}")


def apagar(session):
    codigo = converter_id(input("ID da compra: ").strip())
    if codigo is None:
        return
    compra = um(session, "SELECT * FROM compras WHERE id = ?", (codigo,))
    if compra is None:
        print("Compra não encontrada.")
        return
    mostrar(compra)
    if not confirmar("Confirmar exclusão?"):
        print("Exclusão cancelada.")
        return
    lote = BatchStatement()
    lote.add(session.prepare("DELETE FROM compras WHERE id = ?"), (codigo,))
    lote.add(session.prepare("DELETE FROM compras_por_usuario WHERE cpf = ? AND data_compra = ? AND id = ?"),
             (compra["cpf"], compra["data_compra"], codigo))
    session.execute(lote)
    print("Compra excluída das duas tabelas.")


def por_usuario(session):
    """Consulta que justifica a segunda tabela: compras de um CPF, mais novas primeiro."""
    cpf = ler_obrigatorio("CPF do usuário")
    linhas = list(executar(session, "SELECT * FROM compras_por_usuario WHERE cpf = ? LIMIT 20", (cpf,)))
    for linha in linhas:
        mostrar(linha)
    print("-" * 40 if linhas else "Nenhuma compra para esse CPF.")

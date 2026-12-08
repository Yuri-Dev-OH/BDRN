"""Produto: Insert e Search (partition key = id)."""
from comum import converter_id, ler_obrigatorio, mostrar, numero
from mycassandra import executar, proximo_id, um

LIMITE = 20


def cadastrar(session):
    vendedor = um(session, "SELECT id FROM vendedores WHERE documento = ?",
                  (ler_obrigatorio("CNPJ do vendedor"),))
    if vendedor is None:
        print("Vendedor não encontrado.")
        return
    textos = [ler_obrigatorio(c) for c in ("nome", "descricao", "categoria", "marca", "condicao")]
    preco, estoque = numero("Preço", positivo=True), numero("Estoque", inteiro=True)
    codigo = proximo_id(session, "produtos")
    resultado = um(session, "INSERT INTO produtos (id, vendedor_id, nome, descricao, categoria, marca, condicao, "
                            "preco, estoque, ativo) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?) IF NOT EXISTS",
                   (codigo, vendedor["id"], *textos, preco, estoque, True))
    print(f"Produto cadastrado. ID: {codigo}" if resultado["[applied]"] else "ID já usado, tente de novo.")


def consultar(session):
    texto = input("ID do produto (Enter lista os primeiros): ").strip()
    if texto:
        codigo = converter_id(texto)
        if codigo is None:
            return
        linhas = list(executar(session, "SELECT * FROM produtos WHERE id = ?", (codigo,)))
    else:
        linhas = sorted(executar(session, "SELECT * FROM produtos"), key=lambda p: p["id"])
    for produto in linhas[:LIMITE]:
        mostrar(produto)
    print("-" * 40)
    if not linhas:
        print("Nenhum produto encontrado.")
    elif len(linhas) > LIMITE:
        print(f"... mostrando {LIMITE} de {len(linhas)}.")

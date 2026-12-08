"""Produto: Insert e Search, gravado em duas tabelas (uma por consulta)."""
from comum import ler, mostrar, numero
from mycassandra import executar


def por_codigo(session, codigo):
    """Devolve o produto com o código, ou None."""
    return executar(session, "SELECT * FROM produtos_por_codigo WHERE codigo = ?", (codigo,)).one()


def gravar(session, produto, mostrar_cql=True):
    """Grava o produto nas duas tabelas.

    Args:
        session: sessão conectada.
        produto: dict com codigo, nome, categoria, preco, estoque, cnpj e nome_loja.
        mostrar_cql: imprime os comandos.

    Returns:
        False se o código já existe (nada é gravado), True se gravou.
    """
    resultado = executar(session, "INSERT INTO produtos_por_codigo (codigo, nome, categoria, preco, estoque, cnpj, "
                                  "nome_loja) VALUES (?, ?, ?, ?, ?, ?, ?) IF NOT EXISTS",
                         [produto[c] for c in ("codigo", "nome", "categoria", "preco", "estoque", "cnpj",
                                               "nome_loja")], mostrar_cql).one()
    if not resultado["[applied]"]:
        return False
    executar(session, "INSERT INTO produtos_por_categoria (categoria, preco, codigo, nome, estoque, nome_loja) "
                      "VALUES (?, ?, ?, ?, ?, ?)",
             [produto[c] for c in ("categoria", "preco", "codigo", "nome", "estoque", "nome_loja")], mostrar_cql)
    return True


def cadastrar(session):
    """Insere um produto de um vendedor existente."""
    cnpj = ler("cnpj", "CNPJ do vendedor")
    vendedor = executar(session, "SELECT * FROM vendedores_por_cnpj WHERE cnpj = ?", (cnpj,)).one()
    if vendedor is None:
        print("Vendedor não encontrado.")
        return
    produto = {
        "codigo": ler("codigo", "Código do produto (ex.: P100)"), "nome": ler("nome"),
        "categoria": ler("categoria"), "preco": numero("Preço"), "estoque": numero("Estoque", inteiro=True),
        "cnpj": cnpj, "nome_loja": vendedor["nome_loja"],
    }
    print("Produto cadastrado." if gravar(session, produto) else "Código já usado.")


def consultar(session):
    """Busca por código ou por categoria (com preço máximo opcional)."""
    codigo = ler("codigo", "Código do produto (Enter busca por categoria)", opcional=True)
    if codigo:
        linhas = [linha for linha in [por_codigo(session, codigo)] if linha]
    else:
        categoria = ler("categoria", "Categoria (ex.: casa, livros)")
        maximo = numero("Preço máximo (Enter = todos)", opcional=True)
        cql, parametros = "SELECT * FROM produtos_por_categoria WHERE categoria = ?", [categoria]
        if maximo:
            cql += " AND preco <= ?"  # intervalo na clustering key
            parametros.append(maximo)
        linhas = list(executar(session, cql + " LIMIT 20", parametros))
    for linha in linhas:
        mostrar(linha)
    print("-" * 40 if linhas else "Nenhum produto encontrado.")

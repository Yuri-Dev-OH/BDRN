"""Produto: inserir e consultar (pelo ID)."""
from comum import converter_id, ler_obrigatorio, mostrar, numero
from meuneo4j import executar, proximo_id, um

LIMITE = 20


def gravar(driver, documento, produto):
    """Cria o produto ligado ao vendedor."""
    executar(driver, "MATCH (v:Vendedor {documento: $documento}) CREATE (v)-[:VENDE]->(p:Produto) SET p = $produto",
             documento=documento, produto=produto)


def cadastrar(driver):
    """Insere um produto de um vendedor existente."""
    documento = ler_obrigatorio("CNPJ do vendedor")
    if um(driver, "MATCH (v:Vendedor {documento: $documento}) RETURN v.id AS id", documento=documento) is None:
        print("Vendedor não encontrado.")
        return
    produto = {c: ler_obrigatorio(c) for c in ("nome", "descricao", "categoria", "marca", "condicao")}
    produto.update(preco=numero("Preço", positivo=True), estoque=numero("Estoque", inteiro=True), ativo=True)
    produto["id"] = proximo_id(driver, "Produto")
    gravar(driver, documento, produto)
    print(f"Produto cadastrado. ID: {produto['id']}")


def consultar(driver):
    """Mostra um produto pelo ID, ou os primeiros se der Enter."""
    texto = input("ID do produto (Enter lista os primeiros): ").strip()
    codigo = None
    if texto:
        codigo = converter_id(texto)
        if codigo is None:
            return
    linhas = executar(driver, "MATCH (v:Vendedor)-[:VENDE]->(p:Produto) WHERE $codigo IS NULL OR p.id = $codigo "
                              "RETURN properties(p) AS p, v.nome_loja AS loja ORDER BY p.id LIMIT $limite",
                      codigo=codigo, limite=LIMITE)
    for linha in linhas:
        mostrar({**linha["p"], "loja": linha["loja"]})
    print("-" * 40 if linhas else "Nenhum produto encontrado.")

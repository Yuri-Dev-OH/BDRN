"""Vendedor: inserir e consultar (pelo CNPJ). Cadastro próprio, sem ligação com usuário."""
from comum import ler_obrigatorio, mostrar
from meuneo4j import executar, proximo_id, um
from usuarios import ler_enderecos


def gravar(driver, vendedor, enderecos):
    """Cria o nó do vendedor e um nó para cada endereço."""
    executar(driver, "CREATE (v:Vendedor) SET v = $vendedor WITH v UNWIND $enderecos AS e "
                     "CREATE (v)-[:MORA_EM]->(n:Endereco) SET n = e",
             vendedor=vendedor, enderecos=enderecos)


def cadastrar(driver):
    """Insere um vendedor novo."""
    documento = ler_obrigatorio("CNPJ")
    if um(driver, "MATCH (v:Vendedor {documento: $documento}) RETURN v.id AS id", documento=documento):
        print("CNPJ já cadastrado.")
        return
    nome_loja = ler_obrigatorio("nome_loja")
    enderecos = ler_enderecos()
    codigo = proximo_id(driver, "Vendedor")
    gravar(driver, {"id": codigo, "documento": documento, "nome_loja": nome_loja, "tipo_documento": "CNPJ",
                    "reputacao": 0.0, "total_vendas": 0, "ativo": True}, enderecos)
    print(f"Vendedor cadastrado. ID: {codigo}")


def consultar(driver):
    """Mostra o vendedor, os endereços e os produtos que vende."""
    documento = ler_obrigatorio("CNPJ")
    linha = um(driver, "MATCH (v:Vendedor {documento: $documento}) "
                       "OPTIONAL MATCH (v)-[:VENDE]->(p) WITH v, p ORDER BY p.id "
                       "RETURN properties(v) AS v, collect(p.nome) AS produtos", documento=documento)
    if linha is None:
        print("Vendedor não encontrado.")
        return
    enderecos = [item["e"] for item in executar(
        driver, "MATCH (:Vendedor {documento: $documento})-[:MORA_EM]->(e) RETURN properties(e) AS e",
        documento=documento)]
    mostrar({**linha["v"], "enderecos": enderecos, "produtos": linha["produtos"]})
    print("-" * 40)

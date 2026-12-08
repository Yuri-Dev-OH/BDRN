"""Vendedor: inserir e consultar (pelo CNPJ)."""
from comum import ler_obrigatorio, mostrar
from meuneo4j import executar, proximo_id, um
import usuarios


def gravar(driver, cpf, vendedor):
    """Cria o vendedor ligado ao usuário dono."""
    executar(driver, "MATCH (u:Usuario {cpf: $cpf}) CREATE (u)-[:TEM_LOJA]->(v:Vendedor) SET v = $vendedor",
             cpf=cpf, vendedor=vendedor)


def cadastrar(driver):
    """Insere um vendedor para um usuário existente (que pode ter várias lojas)."""
    usuario = usuarios.buscar(driver)
    if usuario is None:
        return
    documento = ler_obrigatorio("CNPJ")
    if um(driver, "MATCH (v:Vendedor {documento: $documento}) RETURN v.id AS id", documento=documento):
        print("CNPJ já cadastrado.")
        return
    nome_loja = ler_obrigatorio("nome_loja")
    codigo = proximo_id(driver, "Vendedor")
    gravar(driver, usuario["cpf"], {"id": codigo, "documento": documento, "nome_loja": nome_loja,
                                    "tipo_documento": "CNPJ", "reputacao": 0.0, "total_vendas": 0,
                                    "ativo": True})
    print(f"Vendedor cadastrado. ID: {codigo}")


def consultar(driver):
    """Mostra o vendedor, o dono e os produtos que vende."""
    linha = um(driver, "MATCH (u:Usuario)-[:TEM_LOJA]->(v:Vendedor {documento: $documento}) "
                       "OPTIONAL MATCH (v)-[:VENDE]->(p) WITH u, v, p ORDER BY p.id "
                       "RETURN properties(v) AS v, u.nome AS dono, collect(p.nome) AS produtos",
               documento=ler_obrigatorio("CNPJ"))
    if linha is None:
        print("Vendedor não encontrado.")
        return
    mostrar({**linha["v"], "dono": linha["dono"], "produtos": linha["produtos"]})
    print("-" * 40)

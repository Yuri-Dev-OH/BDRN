"""Usuário: inserir e consultar (pelo CPF)."""
import hashlib
import os

from comum import confirmar, ler_obrigatorio, mostrar
from meuneo4j import executar, proximo_id, um

CAMPOS_ENDERECO = ["rua", "num", "bairro", "cidade", "estado", "cep"]


def proteger_senha(senha):
    """Gera o hash PBKDF2-SHA256 com salt aleatório (a senha nunca é guardada)."""
    salt = os.urandom(16)
    resumo = hashlib.pbkdf2_hmac("sha256", senha.encode(), salt, 600000)
    return f"pbkdf2_sha256$600000${salt.hex()}${resumo.hex()}"


def ler_enderecos():
    """Lê um ou mais endereços."""
    enderecos = []
    while True:
        print("\nCadastro de endereço")
        enderecos.append({campo: ler_obrigatorio(campo) for campo in CAMPOS_ENDERECO})
        if not confirmar("Adicionar outro endereço?"):
            return enderecos


def buscar(driver):
    """Pede o CPF e devolve o usuário (sem a senha), ou None."""
    linha = um(driver, "MATCH (u:Usuario {cpf: $cpf}) RETURN u {.id, .cpf, .nome, .email, .telefone} AS u",
               cpf=ler_obrigatorio("CPF do usuário"))
    if linha is None:
        print("Usuário não encontrado.")
        return None
    return linha["u"]


def gravar(driver, usuario, enderecos):
    """Cria o nó do usuário e um nó para cada endereço."""
    executar(driver, "CREATE (u:Usuario) SET u = $usuario WITH u UNWIND $enderecos AS e "
                     "CREATE (u)-[:MORA_EM]->(n:Endereco) SET n = e",
             usuario=usuario, enderecos=enderecos)


def cadastrar(driver):
    """Insere um usuário novo."""
    cpf, nome, email, telefone = (ler_obrigatorio(c) for c in ("cpf", "nome", "email", "telefone"))
    if um(driver, "MATCH (u:Usuario {cpf: $cpf}) RETURN u.id AS id", cpf=cpf):
        print("CPF já cadastrado.")
        return
    senha = proteger_senha(ler_obrigatorio("senha"))
    enderecos = ler_enderecos()
    codigo = proximo_id(driver, "Usuario")
    gravar(driver, {"id": codigo, "cpf": cpf, "nome": nome, "email": email, "telefone": telefone,
                    "senha": senha}, enderecos)
    print(f"Usuário cadastrado. ID: {codigo}")


def consultar(driver):
    """Mostra o usuário com endereços e lojas (segue as relações)."""
    usuario = buscar(driver)
    if usuario is None:
        return
    usuario["enderecos"] = [linha["e"] for linha in executar(
        driver, "MATCH (:Usuario {cpf: $cpf})-[:MORA_EM]->(e) RETURN properties(e) AS e", cpf=usuario["cpf"])]
    usuario["lojas"] = [linha["loja"] for linha in executar(
        driver, "MATCH (:Usuario {cpf: $cpf})-[:TEM_LOJA]->(v) RETURN v.nome_loja AS loja ORDER BY v.id",
        cpf=usuario["cpf"])]
    mostrar(usuario)
    print("-" * 40)

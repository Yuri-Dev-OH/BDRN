"""CRUD da coleção `usuarios` (os favoritos ficam em favoritos.py)."""
import hashlib
import hmac
import os

from pymongo.errors import DuplicateKeyError

from mymongo import proximo_id
from comum import confirmar, ler_obrigatorio, ler_opcional, listar, selecionar

CAMPOS = ["nome", "email", "telefone", "cpf"]
CAMPOS_ENDERECO = ["rua", "num", "bairro", "cidade", "estado", "cep"]


def proteger_senha(senha):
    """Gera o hash PBKDF2-SHA256 com salt aleatório (a senha nunca é guardada)."""
    salt = os.urandom(16)
    resumo = hashlib.pbkdf2_hmac("sha256", senha.encode(), salt, 600000)
    return f"pbkdf2_sha256$600000${salt.hex()}${resumo.hex()}"


def verificar_senha(senha, guardado):
    """Confere a senha digitada contra o hash guardado (comparação em tempo constante)."""
    try:
        _, iteracoes, salt, resumo = guardado.split("$")
        calculado = hashlib.pbkdf2_hmac("sha256", senha.encode(), bytes.fromhex(salt), int(iteracoes))
    except ValueError:
        return False
    return hmac.compare_digest(calculado.hex(), resumo)


def ler_enderecos():
    """Lê um ou mais endereços."""
    enderecos = []
    while True:
        print("\nCadastro de endereço")
        enderecos.append({campo: ler_obrigatorio(campo) for campo in CAMPOS_ENDERECO})
        if not confirmar("Adicionar outro endereço?"):
            return enderecos


def cadastrar(db):
    usuario = {"_id": proximo_id(db, "usuarios")}
    usuario.update({campo: ler_obrigatorio(campo) for campo in CAMPOS})
    usuario["senha"] = proteger_senha(ler_obrigatorio("senha"))
    usuario["enderecos"] = ler_enderecos()
    usuario["favoritos"] = []
    try:
        resultado = db.usuarios.insert_one(usuario)
    except DuplicateKeyError:
        print("CPF ou e-mail já cadastrado.")
        return
    print("Usuário cadastrado. ID:", resultado.inserted_id)


def consultar(db):
    listar(db.usuarios, "cpf", "CPF")


def atualizar(db):
    usuario = selecionar(db.usuarios, "usuário")
    if usuario is None:
        return
    print("Enter mantém o valor atual.")
    dados = {}
    for campo in CAMPOS:
        valor = ler_opcional(campo, usuario.get(campo, ''))
        if valor:
            dados[campo] = valor
    senha = input("Nova senha (Enter mantém): ").strip()
    if senha:
        dados["senha"] = proteger_senha(senha)
    if confirmar("Substituir os endereços?"):
        dados["enderecos"] = ler_enderecos()
    if not dados:
        print("Nenhuma alteração feita.")
        return
    try:
        db.usuarios.update_one({"_id": usuario["_id"]}, {"$set": dados})
    except DuplicateKeyError:
        print("CPF ou e-mail já cadastrado.")
        return
    print("Usuário atualizado.")


def apagar(db):
    usuario = selecionar(db.usuarios, "usuário")
    if usuario is None:
        return
    if db.vendedores.find_one({"usuario_id": usuario["_id"]}) or db.compras.find_one({"usuario_id": usuario["_id"]}):
        print("Usuário é vendedor ou tem compras. Remova esses vínculos primeiro.")
        return
    if confirmar(f"Excluir {usuario['nome']}?"):
        db.usuarios.delete_one({"_id": usuario["_id"]})
        print("Usuário excluído (favoritos saem junto).")
    else:
        print("Exclusão cancelada.")

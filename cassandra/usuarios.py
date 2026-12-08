"""Usuário: Insert e Update (partition key = CPF)."""
import hashlib
import os

from comum import confirmar, ler_obrigatorio, ler_opcional, mostrar
from mycassandra import executar, proximo_id, um

CAMPOS_ENDERECO = ["rua", "num", "bairro", "cidade", "estado", "cep"]


def proteger_senha(senha):
    """Gera o hash PBKDF2-SHA256 com salt aleatório (a senha nunca é guardada)."""
    salt = os.urandom(16)
    resumo = hashlib.pbkdf2_hmac("sha256", senha.encode(), salt, 600000)
    return f"pbkdf2_sha256$600000${salt.hex()}${resumo.hex()}"


def ler_enderecos():
    enderecos = []
    while True:
        print("\nCadastro de endereço")
        enderecos.append({campo: ler_obrigatorio(campo) for campo in CAMPOS_ENDERECO})
        if not confirmar("Adicionar outro endereço?"):
            return enderecos


def buscar(session):
    """Pede o CPF e devolve o usuário, ou None."""
    usuario = um(session, "SELECT * FROM usuarios WHERE cpf = ?", (ler_obrigatorio("CPF do usuário"),))
    if usuario is None:
        print("Usuário não encontrado.")
    return usuario


def cadastrar(session):
    cpf, nome, email, telefone = (ler_obrigatorio(c) for c in ("cpf", "nome", "email", "telefone"))
    senha = proteger_senha(ler_obrigatorio("senha"))
    codigo = proximo_id(session, "usuarios")
    # IF NOT EXISTS: sem isso o INSERT sobrescreveria um CPF já cadastrado.
    resultado = um(session, "INSERT INTO usuarios (cpf, id, nome, email, telefone, senha, enderecos) "
                            "VALUES (?, ?, ?, ?, ?, ?, ?) IF NOT EXISTS",
                   (cpf, codigo, nome, email, telefone, senha, ler_enderecos()))
    print(f"Usuário cadastrado. ID: {codigo}" if resultado["[applied]"] else "CPF já cadastrado.")


def atualizar(session):
    usuario = buscar(session)
    if usuario is None:
        return
    usuario.pop("senha")
    mostrar(usuario)
    print("Enter mantém o valor atual. (O CPF é a chave e não muda.)")
    dados = {}
    for campo in ("nome", "email", "telefone"):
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
    colunas = ", ".join(f"{coluna} = ?" for coluna in dados)  # nomes fixos do código, nunca digitados
    executar(session, f"UPDATE usuarios SET {colunas} WHERE cpf = ? IF EXISTS",
             (*dados.values(), usuario["cpf"]))
    print("Usuário atualizado.")

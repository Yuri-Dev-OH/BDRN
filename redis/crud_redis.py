"""CRUD (menu) de usuários e vendedores enquanto estão no Redis (EX3 item 1b)."""
import armazem
from comum import confirmar, converter_id, ler_obrigatorio, ler_opcional, mostrar, validar
from usuarios import CAMPOS as CAMPOS_USUARIO, ler_enderecos, proteger_senha
from vendedores import CAMPOS as CAMPOS_VENDEDOR

LIMITE = 20
ROTULOS = {"usuario": ("usuário", "CPF", "cpf"), "vendedor": ("vendedor", "CNPJ", "documento")}


def _selecionar(r, ent):
    codigo = converter_id(input(f"ID do {ROTULOS[ent][0]}: ").strip())
    if codigo is None:
        return None
    registro = armazem.obter(r, ent, codigo)
    if registro is None:
        print("Registro não encontrado no Redis.")
    return registro


def consultar(db, r, ent):
    _, rotulo, campo = ROTULOS[ent]
    texto = input(f"{rotulo} do registro (Enter lista os primeiros): ").strip()
    if texto:
        texto = validar(rotulo, texto)
        if texto is None:
            return
        codigo = armazem.buscar_por(r, ent, campo, texto)
        registros = [armazem.obter(r, ent, codigo)] if codigo else []
    else:
        registros = armazem.listar(r, ent, LIMITE)
    for registro in registros:
        registro.pop("senha", None)
        mostrar(registro)
    print("-" * 40)
    total = armazem.contar(r, ent)
    if not registros:
        print("Nenhum registro encontrado no Redis.")
    elif not texto and total > LIMITE:
        print(f"... mostrando {LIMITE} de {total}.")


def cadastrar(db, r, ent):
    if ent == "usuario":
        doc = {"_id": armazem.proximo_id(r, ent)}
        doc.update({campo: ler_obrigatorio(campo) for campo in CAMPOS_USUARIO})
        doc["senha"] = proteger_senha(ler_obrigatorio("senha"))
        doc["enderecos"] = ler_enderecos()
        doc["favoritos"] = []
    else:
        codigo_usuario = converter_id(input("ID do usuário que será vendedor: ").strip())
        usuario = _achar_usuario(db, r, codigo_usuario) if codigo_usuario else None
        if usuario is None:
            print("Usuário não encontrado (nem no Mongo, nem no Redis).")
            return
        doc = {"_id": armazem.proximo_id(r, ent), "usuario_id": usuario["_id"],
               "reputacao": 0, "total_vendas": 0, "ativo": True,
               "tipo_documento": "CNPJ"}
        doc.update({campo: ler_obrigatorio(campo) for campo in CAMPOS_VENDEDOR})
    try:
        armazem.criar(r, ent, doc)
    except armazem.Duplicado as erro:
        print(f"Já existe registro com esse valor de '{erro}'.")
        return
    print("Cadastrado no Redis. ID:", doc["_id"])


def _achar_usuario(db, r, codigo):
    return armazem.obter(r, "usuario", codigo) or db.usuarios.find_one({"_id": codigo})


def atualizar(db, r, ent):
    registro = _selecionar(r, ent)
    if registro is None:
        return
    print("Enter mantém o valor atual.")
    dados = {}
    for campo in (CAMPOS_USUARIO if ent == "usuario" else CAMPOS_VENDEDOR):
        valor = ler_opcional(campo, registro.get(campo, ''))
        if valor:
            dados[campo] = valor
    if ent == "usuario":
        senha = input("Nova senha (Enter mantém): ").strip()
        if senha:
            dados["senha"] = proteger_senha(senha)
        if confirmar("Substituir os endereços?"):
            dados["enderecos"] = ler_enderecos()
    else:
        ativo = input("Ativo? S/N (Enter mantém): ").strip().upper()
        if ativo in ("S", "N"):
            dados["ativo"] = ativo == "S"
    if not dados:
        print("Nenhuma alteração feita.")
        return
    try:
        armazem.atualizar(r, ent, registro["_id"], dados)
    except armazem.Duplicado as erro:
        print(f"Já existe registro com esse valor de '{erro}'.")
        return
    print("Atualizado no Redis.")


def apagar(db, r, ent):
    registro = _selecionar(r, ent)
    if registro is None:
        return
    if confirmar(f"Excluir {ROTULOS[ent][0]} {registro['_id']} do Redis?"):
        armazem.apagar(r, ent, registro["_id"])
        print("Excluído do Redis.")
    else:
        print("Exclusão cancelada.")

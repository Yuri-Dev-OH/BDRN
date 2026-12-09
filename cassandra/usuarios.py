"""Usuário: Insert e Update (partition key = cpf)."""
from datetime import datetime, timezone

from comum import ler, mostrar
from mycassandra import executar
import produtos


def buscar(session):
    """Pede o CPF e devolve a linha do usuário, ou None."""
    cpf = ler("cpf", "CPF do usuário")
    usuario = executar(session, "SELECT * FROM usuarios_por_cpf WHERE cpf = ?", (cpf,)).one()
    if usuario is None:
        print("Usuário não encontrado.")
    return usuario


def ler_favoritos(session):
    """Pergunta quantos favoritos e depois o código de cada produto.

    Returns:
        Dict codigo -> (nome, preco, data), pronto para a coluna `favoritos`.
    """
    # COUNT percorre a tabela toda: aceitável só com poucos produtos.
    total = executar(session, "SELECT count(*) AS total FROM produtos_por_codigo").one()["total"]
    while True:
        texto = input("Quantos produtos nos favoritos? (0 = nenhum): ").strip()
        if not (texto.isascii() and texto.isdigit()):
            print("Erro: informe um número inteiro (0, 1, 2...).")
        elif int(texto) > total:
            print(f"Erro: só existem {total} produtos cadastrados.")
        else:
            break
    favoritos = {}
    while len(favoritos) < int(texto):
        codigo = ler("codigo", f"Código do {len(favoritos) + 1}º produto (ex.: P001)")
        if codigo in favoritos:
            print("Erro: esse produto já foi escolhido.")
            continue
        produto = produtos.por_codigo(session, codigo)
        if produto is None:
            print("Erro: não existe produto com esse código.")
            continue
        favoritos[codigo] = (produto["nome"], produto["preco"], datetime.now(timezone.utc))
    return favoritos


def cadastrar(session):
    """Insere um usuário; IF NOT EXISTS impede sobrescrever um CPF."""
    cpf = ler("cpf")
    if executar(session, "SELECT cpf FROM usuarios_por_cpf WHERE cpf = ?", (cpf,)).one():
        print("CPF já cadastrado.")
        return
    nome, email, telefone = (ler(c) for c in ("nome", "email", "telefone"))
    endereco = ler("endereco", "Endereço de casa (rua, número, cidade)")
    favoritos = ler_favoritos(session)
    # Sem IF NOT EXISTS o INSERT do Cassandra sobrescreve a linha (upsert).
    resultado = executar(session, "INSERT INTO usuarios_por_cpf (cpf, nome, email, telefone, enderecos, favoritos) "
                                  "VALUES (?, ?, ?, ?, ?, ?) IF NOT EXISTS",
                         (cpf, nome, email, telefone, {"casa": endereco}, favoritos)).one()
    print("Usuário cadastrado." if resultado["[applied]"] else "CPF já cadastrado.")


def atualizar(session):
    """Atualiza só os campos preenchidos e, se quiser, um endereço do map."""
    usuario = buscar(session)
    if usuario is None:
        return
    mostrar(usuario)
    print("Enter mantém o valor atual. (O CPF é a chave e não muda.)")
    mudancas = {}
    for campo in ("nome", "email", "telefone"):
        valor = ler(campo, "Novo " + campo, opcional=True)
        if valor:
            mudancas[campo] = valor
    if mudancas:
        colunas = ", ".join(f"{c} = ?" for c in mudancas)  # nomes fixos do código
        executar(session, f"UPDATE usuarios_por_cpf SET {colunas} WHERE cpf = ? IF EXISTS",
                 (*mudancas.values(), usuario["cpf"]))
    apelido = ler("apelido", "Endereço a gravar (ex.: casa, trabalho; Enter pula)", opcional=True)
    if apelido:
        endereco = ler("endereco", "Endereço")
        # Altera um item do map sem reescrever os outros.
        executar(session, "UPDATE usuarios_por_cpf SET enderecos[?] = ? WHERE cpf = ? IF EXISTS",
                 (apelido.lower(), endereco, usuario["cpf"]))
    print("Usuário atualizado." if mudancas or apelido else "Nenhuma alteração feita.")

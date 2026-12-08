"""Usuário: Insert e Update (partition key = cpf)."""
from comum import ler, mostrar
from mycassandra import executar


def buscar(session):
    """Pede o CPF e devolve a linha do usuário, ou None."""
    cpf = ler("cpf", "CPF do usuário")
    usuario = executar(session, "SELECT * FROM usuarios_por_cpf WHERE cpf = ?", (cpf,)).one()
    if usuario is None:
        print("Usuário não encontrado.")
    return usuario


def cadastrar(session):
    """Insere um usuário; IF NOT EXISTS impede sobrescrever um CPF."""
    cpf, nome, email, telefone = (ler(c) for c in ("cpf", "nome", "email", "telefone"))
    endereco = ler("endereco", "Endereço de casa (rua, número, cidade)")
    # Sem IF NOT EXISTS o INSERT do Cassandra sobrescreve a linha (upsert).
    resultado = executar(session, "INSERT INTO usuarios_por_cpf (cpf, nome, email, telefone, enderecos) "
                                  "VALUES (?, ?, ?, ?, ?) IF NOT EXISTS",
                         (cpf, nome, email, telefone, {"casa": endereco})).one()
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

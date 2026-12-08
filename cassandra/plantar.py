"""Apaga as tabelas e planta dados fictícios: 20 usuários, 10 vendedores, 30 produtos, 50 compras.

CPF do usuário N: NNN.NNN.NNN-NN (ex.: 001.001.001-01). CNPJ do vendedor N: 14 dígitos (ex.: 00000000000001).
Senha de todos: 123456.
"""
import random
from datetime import datetime, timedelta, timezone

import compras
from comum import confirmar, dinheiro
from mycassandra import TABELAS, conectar, executar
from usuarios import proteger_senha

NOMES = ["Ana", "Bruno", "Carla", "Diego", "Elisa", "Fábio", "Gabriela", "Hugo", "Isabela", "João"]
SOBRENOMES = ["Silva", "Santos", "Oliveira", "Souza", "Lima", "Pereira", "Costa", "Almeida"]
ITENS = [("Smartphone", "Eletrônicos"), ("Fone Bluetooth", "Eletrônicos"), ("Cafeteira", "Casa"),
         ("Ventilador", "Casa"), ("Bicicleta", "Esportes"), ("Mochila", "Esportes"), ("Python Básico", "Livros")]
MARCAS = ["Alfa", "Beta", "Gama", "Delta"]


def cpf_de(n):
    return f"{n:03d}.{n:03d}.{n:03d}-{n % 100:02d}"


def plantar(session, qtd_usuarios=20, qtd_vendedores=10, qtd_produtos=30, qtd_compras=50):
    random.seed(42)
    for tabela in TABELAS:
        session.execute(f"TRUNCATE {tabela}")
    senha = proteger_senha("123456")
    enderecos = {}
    for n in range(1, qtd_usuarios + 1):
        enderecos[n] = {"rua": f"Rua {random.choice(SOBRENOMES)}", "num": str(random.randint(1, 999)),
                        "bairro": "Centro", "cidade": "São José dos Campos", "estado": "SP", "cep": "12200-000"}
        executar(session, "INSERT INTO usuarios (cpf, id, nome, email, telefone, senha, enderecos) "
                          "VALUES (?, ?, ?, ?, ?, ?, ?)",
                 (cpf_de(n), n, f"{random.choice(NOMES)} {random.choice(SOBRENOMES)}", f"usuario{n}@exemplo.com",
                  f"(12) 9{random.randint(1000, 9999)}-{random.randint(1000, 9999)}", senha, [enderecos[n]]))
    for n in range(1, qtd_vendedores + 1):
        executar(session, "INSERT INTO vendedores (documento, id, usuario_id, nome_loja, tipo_documento, reputacao, "
                          "total_vendas, ativo) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                 (f"{n:014d}", n, n, f"Loja {random.choice(SOBRENOMES)} {n}", "CNPJ",
                  round(random.uniform(3, 5), 1), 0, True))
    produtos = {}
    for n in range(1, qtd_produtos + 1):
        item, categoria = random.choice(ITENS)
        produtos[n] = {"vendedor_id": (n - 1) % qtd_vendedores + 1, "nome": f"{item} {random.choice(MARCAS)} {n}",
                       "preco": dinheiro(random.uniform(15, 3500))}
        executar(session, "INSERT INTO produtos (id, vendedor_id, nome, descricao, categoria, marca, condicao, preco, "
                          "estoque, ativo) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                 (n, produtos[n]["vendedor_id"], produtos[n]["nome"], f"{item} com garantia", categoria,
                  random.choice(MARCAS), "Novo", produtos[n]["preco"], random.randint(0, 200), True))
    for n in range(1, qtd_compras + 1):
        usuario, codigo = random.randint(1, qtd_usuarios), random.randint(1, qtd_produtos)
        quantidade, frete = random.randint(1, 4), dinheiro(random.uniform(0, 60))
        produto = produtos[codigo]
        compras.gravar(session, {
            "id": n, "cpf": cpf_de(usuario), "usuario_id": usuario, "produto_id": codigo,
            "produto_nome": produto["nome"], "vendedor_id": produto["vendedor_id"], "quantidade": quantidade,
            "preco_unitario": produto["preco"], "frete": frete, "valor_total": quantidade * produto["preco"] + frete,
            "endereco_entrega": enderecos[usuario], "forma_pagamento": random.choice(["Pix", "Cartão", "Boleto"]),
            "status_pagamento": "Aprovado", "status_compra": random.choice(["Enviada", "Entregue"]),
            "data_compra": datetime.now(timezone.utc) - timedelta(days=random.randint(0, 180)),
        })


def main():
    cluster, session = conectar()
    try:
        if not confirmar("APAGAR os dados das tabelas e plantar novos?"):
            print("Cancelado.")
            return
        plantar(session)
        print("Plantado. Exemplos: CPF 001.001.001-01 | CNPJ 00000000000001 | produto 1 | compra 1")
    finally:
        cluster.shutdown()


if __name__ == "__main__":
    main()

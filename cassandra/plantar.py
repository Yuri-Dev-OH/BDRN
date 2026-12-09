"""Apaga as tabelas do menu e grava dados fictícios: 20 usuários, 10 vendedores, 30 produtos, 50 compras e favoritos.

CPF do usuário N: NNN.NNN.NNN-NN (ex.: 001.001.001-01). CNPJ do vendedor N: 14 dígitos (ex.: 00000000000001).
Códigos de produto: P001 a P030.
"""
import random
import time
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from cassandra.util import uuid_from_time

import compras
import produtos
from mycassandra import TABELAS, conectar, executar

NOMES = ["Ana", "Bruno", "Carla", "Diego", "Elisa", "Fábio", "Gabriela", "Hugo", "Isabela", "João"]
SOBRENOMES = ["Silva", "Santos", "Oliveira", "Souza", "Lima", "Pereira", "Costa", "Almeida"]
ITENS = [("Smartphone", "eletrônicos"), ("Fone Bluetooth", "eletrônicos"), ("Cafeteira", "casa"),
         ("Ventilador", "casa"), ("Bicicleta", "esportes"), ("Mochila", "esportes"), ("Python Básico", "livros")]
MARCAS = ["Alfa", "Beta", "Gama", "Delta"]


def cpf_de(n):
    """CPF fictício do usuário N."""
    return f"{n:03d}.{n:03d}.{n:03d}-{n % 100:02d}"


def plantar(session):
    """Esvazia as tabelas e grava os dados fictícios."""
    random.seed(42)
    for tabela in TABELAS:
        session.execute(f"TRUNCATE {tabela}")
    enderecos, enderecos_loja, lojas, catalogo = {}, {}, {}, []
    for n in range(1, 21):
        enderecos[n] = f"Rua {random.choice(SOBRENOMES)}, {random.randint(1, 999)}, São José dos Campos/SP"
        executar(session, "INSERT INTO usuarios_por_cpf (cpf, nome, email, telefone, enderecos) VALUES (?, ?, ?, ?, ?)",
                 (cpf_de(n), f"{random.choice(NOMES)} {random.choice(SOBRENOMES)}", f"usuario{n}@exemplo.com",
                  f"(12) 9{random.randint(1000, 9999)}-{random.randint(1000, 9999)}", {"casa": enderecos[n]}), False)
    for n in range(1, 11):
        lojas[n] = f"Loja {random.choice(SOBRENOMES)} {n}"
        enderecos_loja[n] = f"Av. {random.choice(SOBRENOMES)}, {random.randint(1, 999)}, São José dos Campos/SP"
        executar(session, "INSERT INTO vendedores_por_cnpj (cnpj, nome_loja, endereco) VALUES (?, ?, ?)",
                 (f"{n:014d}", lojas[n], enderecos_loja[n]), False)
    for n in range(1, 31):
        item, categoria = random.choice(ITENS)
        loja = (n - 1) % 10 + 1
        produto = {"codigo": f"P{n:03d}", "nome": f"{item} {random.choice(MARCAS)}", "categoria": categoria,
                   "preco": Decimal(random.randint(1500, 350000)) / 100, "estoque": random.randint(1, 200),
                   "cnpj": f"{loja:014d}", "nome_loja": lojas[loja]}
        produtos.gravar(session, produto, False)
        catalogo.append(produto)
    for n in range(1, 21):
        favoritos = {p["codigo"]: (p["nome"], p["preco"],
                                   datetime.now(timezone.utc) - timedelta(days=random.randint(0, 90)))
                     for p in random.sample(catalogo, random.randint(1, 4))}
        executar(session, "UPDATE usuarios_por_cpf SET favoritos = ? WHERE cpf = ?", (favoritos, cpf_de(n)), False)
    compradores = [(cpf_de(n), enderecos[n]) for n in enderecos]
    compradores += [(f"{n:014d}", enderecos_loja[n]) for n in lojas]
    for i in range(50):
        # Cada 5ª compra é de um vendedor.
        documento, endereco = random.choice(compradores[20:] if i % 5 == 0 else compradores[:20])
        produto = random.choice([p for p in catalogo if p["cnpj"] != documento])  # nunca o próprio
        quantidade = random.randint(1, 4)
        compras.gravar(session, {
            "documento": documento, "id_compra": uuid_from_time(time.time() - random.randint(0, 180) * 86400),
            "codigo_produto": produto["codigo"], "nome_produto": produto["nome"], "nome_loja": produto["nome_loja"],
            "quantidade": quantidade, "preco_unitario": produto["preco"],
            "valor_total": quantidade * produto["preco"], "forma_pagamento": random.choice(["Pix", "Cartão", "Boleto"]),
            "endereco_entrega": endereco,
        }, False)


def main():
    """Pede confirmação e planta os dados."""
    cluster, session = conectar()
    try:
        if input("APAGAR os dados das tabelas e plantar novos? (S/N): ").strip().upper() != "S":
            print("Cancelado.")
            return
        plantar(session)
        print("Plantado. Exemplos: CPF 001.001.001-01 | CNPJ 00000000000001 | produto P001 | categoria casa")
    finally:
        cluster.shutdown()


if __name__ == "__main__":
    main()

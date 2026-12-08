"""Apaga o grafo e planta dados fictícios: 20 usuários, 10 vendedores, 30 produtos, 50 compras.

CPF do usuário N: NNN.NNN.NNN-NN (ex.: 001.001.001-01). CNPJ do vendedor N: 14 dígitos (ex.: 00000000000001).
Senha de todos: 123456.
"""
import random
from datetime import datetime, timedelta, timezone

import compras
import produtos
import usuarios
import vendedores
from comum import confirmar
from meuneo4j import conectar, executar

NOMES = ["Ana", "Bruno", "Carla", "Diego", "Elisa", "Fábio", "Gabriela", "Hugo", "Isabela", "João"]
SOBRENOMES = ["Silva", "Santos", "Oliveira", "Souza", "Lima", "Pereira", "Costa", "Almeida"]
ITENS = [("Smartphone", "Eletrônicos"), ("Fone Bluetooth", "Eletrônicos"), ("Cafeteira", "Casa"),
         ("Ventilador", "Casa"), ("Bicicleta", "Esportes"), ("Mochila", "Esportes"), ("Python Básico", "Livros")]
MARCAS = ["Alfa", "Beta", "Gama", "Delta"]


def cpf_de(n):
    """CPF fictício do usuário N."""
    return f"{n:03d}.{n:03d}.{n:03d}-{n % 100:02d}"


def plantar(driver, qtd_usuarios=20, qtd_vendedores=10, qtd_produtos=30, qtd_compras=50):
    """Apaga todos os nós do banco e grava os dados fictícios."""
    random.seed(42)
    executar(driver, "MATCH (n) DETACH DELETE n")
    senha = usuarios.proteger_senha("123456")
    enderecos = {}
    for n in range(1, qtd_usuarios + 1):
        enderecos[n] = {"rua": f"Rua {random.choice(SOBRENOMES)}", "num": str(random.randint(1, 999)),
                        "bairro": "Centro", "cidade": "São José dos Campos", "estado": "SP", "cep": "12200-000"}
        usuarios.gravar(driver, {
            "id": n, "cpf": cpf_de(n), "nome": f"{random.choice(NOMES)} {random.choice(SOBRENOMES)}",
            "email": f"usuario{n}@exemplo.com",
            "telefone": f"(12) 9{random.randint(1000, 9999)}-{random.randint(1000, 9999)}", "senha": senha,
        }, [enderecos[n]])
    for n in range(1, qtd_vendedores + 1):
        vendedores.gravar(driver, cpf_de(n), {
            "id": n, "documento": f"{n:014d}", "nome_loja": f"Loja {random.choice(SOBRENOMES)} {n}",
            "tipo_documento": "CNPJ", "reputacao": round(random.uniform(3, 5), 1), "total_vendas": 0,
            "ativo": True,
        })
    precos = {}
    for n in range(1, qtd_produtos + 1):
        item, categoria = random.choice(ITENS)
        precos[n] = round(random.uniform(15, 3500), 2)
        produtos.gravar(driver, f"{(n - 1) % qtd_vendedores + 1:014d}", {
            "id": n, "nome": f"{item} {random.choice(MARCAS)} {n}", "descricao": f"{item} com garantia",
            "categoria": categoria, "marca": random.choice(MARCAS), "condicao": "Novo", "preco": precos[n],
            "estoque": random.randint(0, 200), "ativo": True,
        })
    for n in range(1, qtd_compras + 1):
        usuario, codigo = random.randint(1, qtd_usuarios), random.randint(1, qtd_produtos)
        quantidade, frete = random.randint(1, 4), round(random.uniform(0, 60), 2)
        e = enderecos[usuario]
        compras.gravar(driver, cpf_de(usuario), codigo, {
            "id": n, "quantidade": quantidade, "preco_unitario": precos[codigo], "frete": frete,
            "valor_total": round(quantidade * precos[codigo] + frete, 2),
            "forma_pagamento": random.choice(["Pix", "Cartão", "Boleto"]), "status_pagamento": "Aprovado",
            "status_compra": random.choice(["Enviada", "Entregue"]),
            "data_compra": datetime.now(timezone.utc) - timedelta(days=random.randint(0, 180)),
            "endereco_entrega": f"{e['rua']}, {e['num']} - {e['bairro']}, {e['cidade']}/{e['estado']}, {e['cep']}",
        })


def main():
    """Pede confirmação e planta os dados."""
    driver = conectar()
    try:
        if not confirmar("APAGAR todos os dados do banco e plantar novos?"):
            print("Cancelado.")
            return
        plantar(driver)
        print("Plantado. Exemplos: CPF 001.001.001-01 | CNPJ 00000000000001 | produto 1 | compra 1")
    finally:
        driver.close()


if __name__ == "__main__":
    main()

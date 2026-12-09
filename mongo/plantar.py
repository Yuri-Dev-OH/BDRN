"""Apaga os dados e planta dados fictícios para a demonstração.

Uso: python plantar.py [usuarios vendedores produtos compras]
Padrão: 20 usuários, 10 vendedores, 30 produtos, 50 compras (IDs 1, 2, 3...).
Todos os usuários plantados têm a senha `123456`.
"""
import random
import sys
from datetime import datetime, timedelta, timezone

from pymongo.errors import PyMongoError

from comum import confirmar
from mymongo import conectar, criar_indices
from usuarios import proteger_senha

NOMES = ["Ana", "Bruno", "Carla", "Diego", "Elisa", "Fábio", "Gabriela", "Hugo", "Isabela", "João",
         "Karina", "Lucas", "Mariana", "Nelson", "Olívia", "Paulo", "Rafaela", "Sérgio", "Tânia", "Vitor"]
SOBRENOMES = ["Silva", "Santos", "Oliveira", "Souza", "Lima", "Pereira", "Costa", "Almeida", "Ribeiro", "Martins"]
CIDADES = [("São José dos Campos", "SP"), ("São Paulo", "SP"), ("Campinas", "SP"), ("Rio de Janeiro", "RJ"),
           ("Belo Horizonte", "MG"), ("Curitiba", "PR"), ("Salvador", "BA"), ("Porto Alegre", "RS")]
CATALOGO = {
    "Eletrônicos": ["Smartphone", "Fone Bluetooth", "Carregador USB-C", "Smart TV", "Notebook", "Mouse sem fio"],
    "Casa": ["Cafeteira", "Liquidificador", "Ventilador", "Aspirador", "Jogo de panelas", "Luminária"],
    "Esportes": ["Bola de futebol", "Bicicleta", "Tênis de corrida", "Halteres", "Corda de pular", "Mochila"],
    "Livros": ["Banco de Dados", "Python Básico", "Algoritmos", "Redes", "Engenharia de Software", "Estatística"],
}
MARCAS = ["Alfa", "Beta", "Gama", "Delta", "Ômega"]
FORMAS = ["Pix", "Cartão de crédito", "Boleto", "Cartão de débito"]
STATUS = ["Em preparação", "Enviada", "Entregue", "Cancelada"]
STATUS_PAGAMENTO = ["Pendente", "Aprovado", "Aprovado", "Recusado"]


def agora_menos(dias):
    return datetime.now(timezone.utc) - timedelta(days=random.randint(0, dias))


def gerar_usuarios(qtd, senha):
    usuarios = []
    for i in range(qtd):
        nome = f"{random.choice(NOMES)} {random.choice(SOBRENOMES)}"
        cidade, estado = random.choice(CIDADES)
        usuarios.append({
            "nome": nome,
            "email": f"usuario{i + 1}@exemplo.com",
            "telefone": f"(12) 9{random.randint(1000, 9999)}-{random.randint(1000, 9999)}",
            "cpf": f"{i + 1:03d}.{random.randint(100, 999)}.{random.randint(100, 999)}-{random.randint(10, 99)}",
            "senha": senha,
            "enderecos": [{"rua": f"Rua {random.choice(SOBRENOMES)}", "num": str(random.randint(1, 999)),
                           "bairro": "Centro", "cidade": cidade, "estado": estado,
                           "cep": f"{random.randint(10000, 99999)}-{random.randint(100, 999)}"}],
            "favoritos": [],
        })
    return usuarios


def gerar_endereco():
    cidade, estado = random.choice(CIDADES)
    return {"rua": f"Rua {random.choice(SOBRENOMES)}", "num": str(random.randint(1, 999)), "bairro": "Centro",
            "cidade": cidade, "estado": estado, "cep": f"{random.randint(10000, 99999)}-{random.randint(100, 999)}"}


def gerar_vendedores(qtd):
    return [{"nome_loja": f"Loja {random.choice(SOBRENOMES)} {i + 1}",
             "documento": f"{random.randint(10**10, 10**11 - 1)}{i:03d}", "tipo_documento": "CNPJ",
             "enderecos": [gerar_endereco()],
             "reputacao": round(random.uniform(3, 5), 1), "total_vendas": 0, "ativo": True}
            for i in range(qtd)]


def gerar_produtos(ids_vendedores, qtd):
    produtos = []
    for i in range(qtd):
        categoria = random.choice(list(CATALOGO))
        item = random.choice(CATALOGO[categoria])
        produtos.append({
            "vendedor_id": ids_vendedores[i % len(ids_vendedores)],
            "nome": f"{item} {random.choice(MARCAS)} {i + 1}", "descricao": f"{item} novo com garantia",
            "categoria": categoria, "marca": random.choice(MARCAS),
            "condicao": random.choice(["Novo", "Novo", "Usado"]),
            "preco": round(random.uniform(15, 3500), 2), "estoque": random.randint(0, 200), "ativo": True,
        })
    return produtos


def gerar_compras(usuarios, vendedores, produtos, qtd):
    compradores = [("usuario", u) for u in usuarios] + [("vendedor", v) for v in vendedores]
    compras = []
    for _ in range(qtd):
        tipo, comprador = random.choice(compradores)
        # Vendedor não compra o próprio produto.
        produto = random.choice([p for p in produtos
                                 if tipo != "vendedor" or p["vendedor_id"] != comprador["_id"]])
        quantidade, frete = random.randint(1, 4), round(random.uniform(0, 60), 2)
        compras.append({
            "comprador_tipo": tipo, "comprador_id": comprador["_id"], "produto_id": produto["_id"], "vendedor_id": produto["vendedor_id"],
            "quantidade": quantidade, "preco_unitario": produto["preco"], "frete": frete,
            "valor_total": round(quantidade * produto["preco"] + frete, 2),
            "endereco_entrega": comprador["enderecos"][0],
            "pagamento": {"forma": random.choice(FORMAS), "status": random.choice(STATUS_PAGAMENTO)},
            "status_compra": random.choice(STATUS), "data_compra": agora_menos(180),
        })
    return compras


def numerar(registros):
    """Atribui `_id` sequencial (1, 2, 3...) a cada documento."""
    for numero, registro in enumerate(registros, start=1):
        registro["_id"] = numero
    return registros


def plantar(db, qtd_usuarios=20, qtd_vendedores=10, qtd_produtos=30, qtd_compras=50):
    random.seed(42)  # mesmos dados a cada execução
    # drop_collection remove dados, índices e validadores antigos.
    for nome in ["usuarios", "vendedores", "produtos", "compras", "favoritos", "contadores"]:
        db.drop_collection(nome)
    criar_indices(db)
    senha = proteger_senha("123456")  # um hash só: PBKDF2 é lento de propósito
    usuarios = numerar(gerar_usuarios(qtd_usuarios, senha))
    db.usuarios.insert_many(usuarios)
    vendedores = numerar(gerar_vendedores(qtd_vendedores))
    db.vendedores.insert_many(vendedores)
    produtos = numerar(gerar_produtos([v["_id"] for v in vendedores], qtd_produtos))
    db.produtos.insert_many(produtos)
    for usuario in usuarios:
        favoritos = random.sample(produtos, random.randint(0, 4))
        if favoritos:
            db.usuarios.update_one({"_id": usuario["_id"]}, {"$set": {"favoritos": [
                {"produto_id": p["_id"], "nome": p["nome"], "preco": p["preco"], "data_favoritado": agora_menos(90)} for p in favoritos]}})
    compras = numerar(gerar_compras(usuarios, vendedores, produtos, qtd_compras))
    db.compras.insert_many(compras)
    for nome, lista in [("usuarios", usuarios), ("vendedores", vendedores), ("produtos", produtos), ("compras", compras)]:
        db.contadores.insert_one({"_id": nome, "seq": len(lista)})  # próximo cadastro continua a sequência


def main():
    numeros = [int(a) for a in sys.argv[1:5]]
    if len(numeros) not in (0, 4):
        raise SystemExit("Uso: python plantar.py [usuarios vendedores produtos compras]")
    client, db = conectar(indices=False)
    try:
        if not confirmar(f"APAGAR todos os dados de '{db.name}' e plantar dados novos?"):
            print("Cancelado.")
            return
        plantar(db, *numeros)
        for nome in ["usuarios", "vendedores", "produtos", "compras"]:
            print(nome, db[nome].count_documents({}))
        print("Login de teste: usuario1@exemplo.com / 123456")
    except PyMongoError as erro:
        print("Erro no MongoDB:", erro)
    finally:
        client.close()


if __name__ == "__main__":
    main()

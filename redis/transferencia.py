"""Move registros entre MongoDB e Redis (EX3 itens 1a e 1c)."""
from pymongo.errors import DuplicateKeyError

import armazem


def para_redis(db, r, ent):
    """Retira todos os registros da coleção do Mongo e coloca no Redis.

    O Mongo só apaga depois de conferir que tudo está no Redis.

    Returns:
        Quantidade de registros movidos.
    """
    nome = armazem.ENTIDADES[ent]["colecao"]
    docs = list(db[nome].find())
    for doc in docs:
        armazem.salvar(r, ent, doc)
    contador = db.contadores.find_one({"_id": nome})
    armazem.definir_sequencia(r, ent, max([contador["seq"] if contador else 0] + [d["_id"] for d in docs]))
    faltando = [d["_id"] for d in docs if not armazem.existe(r, ent, d["_id"])]
    if faltando:
        raise RuntimeError(f"Registros não gravados no Redis: {faltando}. Mongo preservado.")
    db[nome].delete_many({"_id": {"$in": [d["_id"] for d in docs]}})
    return len(docs)


def para_mongo(db, r, ent):
    """Devolve os registros do Redis para a coleção do Mongo e os remove do Redis.

    Um registro cujo ID, CPF, e-mail ou documento já exista no Mongo não é
    sobrescrito: continua no Redis e entra na lista de conflitos.

    Returns:
        Tupla (quantidade devolvida, lista de IDs em conflito).
    """
    nome = armazem.ENTIDADES[ent]["colecao"]
    devolvidos, conflitos, maior = 0, [], 0
    for doc in armazem.listar(r, ent):
        try:
            db[nome].insert_one(doc)
        except DuplicateKeyError:
            conflitos.append(doc["_id"])
            continue
        armazem.apagar(r, ent, doc["_id"])
        devolvidos += 1
        maior = max(maior, doc["_id"])
    if devolvidos:
        db.contadores.update_one({"_id": nome}, {"$max": {"seq": maior}}, upsert=True)
    if armazem.contar(r, ent) == 0:
        r.delete(f"seq:{ent}")
    return devolvidos, conflitos

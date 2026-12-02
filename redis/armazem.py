"""Camada chave-valor: guarda usuários e vendedores no Redis.

Chaves usadas (`ent` = "usuario" ou "vendedor"):
    <ent>:<id>                 HASH com os campos do registro
    ids:<ent>                  SET com os IDs existentes (para listar)
    seq:<ent>                  contador do próximo ID (INCR)
    idx:<ent>:<campo>:<valor>  STRING com o ID (busca por CPF, e-mail, CNPJ...)

Campos aninhados (endereços, favoritos) ficam como JSON dentro do HASH.
"""
import json
from datetime import datetime

ENTIDADES = {
    "usuario": {
        "colecao": "usuarios",
        "indices": ["cpf", "email"],
        "tipos": {"_id": "int", "enderecos": "json", "favoritos": "json"},
    },
    "vendedor": {
        "colecao": "vendedores",
        "indices": ["documento", "usuario_id"],
        "tipos": {"_id": "int", "usuario_id": "int", "reputacao": "float", "total_vendas": "int", "ativo": "bool"},
    },
}


class Duplicado(Exception):
    """Um campo único (CPF, e-mail, documento...) já pertence a outro registro."""


def _chave(ent, codigo):
    return f"{ent}:{codigo}"


def _chave_indice(ent, campo, valor):
    return f"idx:{ent}:{campo}:{valor}"


def _json_padrao(valor):
    if isinstance(valor, datetime):
        return valor.isoformat()
    raise TypeError(f"Tipo não serializável: {type(valor)}")


def _restaurar_datas(valor):
    """Converte de volta para datetime os campos `data_*` dentro de listas/dicts."""
    if isinstance(valor, list):
        return [_restaurar_datas(item) for item in valor]
    if isinstance(valor, dict):
        return {k: datetime.fromisoformat(v) if k.startswith("data_") and isinstance(v, str)
                else _restaurar_datas(v) for k, v in valor.items()}
    return valor


def _serializar(valor, tipo):
    if tipo == "json":
        return json.dumps(valor, default=_json_padrao, ensure_ascii=False)
    if tipo == "bool":
        return "1" if valor else "0"
    return str(valor)


def _converter(texto, tipo):
    if tipo == "int":
        return int(texto)
    if tipo == "float":
        return float(texto)
    if tipo == "bool":
        return texto == "1"
    if tipo == "json":
        return _restaurar_datas(json.loads(texto))
    return texto


def para_hash(ent, doc):
    """Documento Mongo -> dict de strings para HSET."""
    tipos = ENTIDADES[ent]["tipos"]
    return {k: _serializar(v, tipos.get(k, "str")) for k, v in doc.items() if v is not None}


def de_hash(ent, dados):
    """Resultado de HGETALL -> documento com os tipos originais."""
    tipos = ENTIDADES[ent]["tipos"]
    return {k: _converter(v, tipos.get(k, "str")) for k, v in dados.items()}


def obter(r, ent, codigo):
    """Devolve o registro ou None."""
    dados = r.hgetall(_chave(ent, codigo))
    return de_hash(ent, dados) if dados else None


def buscar_por(r, ent, campo, valor):
    """Devolve o ID do registro com `campo` = `valor` (via índice), ou None."""
    codigo = r.get(_chave_indice(ent, campo, valor))
    return int(codigo) if codigo else None


def listar(r, ent, limite=None):
    """Devolve os registros em ordem de ID."""
    codigos = sorted(int(c) for c in r.smembers(f"ids:{ent}"))
    return [obter(r, ent, c) for c in (codigos[:limite] if limite else codigos)]


def contar(r, ent):
    return r.scard(f"ids:{ent}")


def existe(r, ent, codigo):
    return bool(r.sismember(f"ids:{ent}", codigo))


def proximo_id(r, ent):
    """Próximo ID sequencial (INCR é atômico)."""
    return r.incr(f"seq:{ent}")


def definir_sequencia(r, ent, valor):
    """Garante que o contador esteja pelo menos em `valor` (nunca diminui)."""
    if valor > int(r.get(f"seq:{ent}") or 0):
        r.set(f"seq:{ent}", valor)


def _reservar_indices(r, ent, codigo, campos_valores):
    """Reserva índices únicos com SET NX; se algum já existe, desfaz e levanta Duplicado."""
    reservados = []
    for campo, valor in campos_valores:
        chave = _chave_indice(ent, campo, valor)
        if not r.set(chave, codigo, nx=True):
            for feita in reservados:
                r.delete(feita)
            raise Duplicado(campo)
        reservados.append(chave)


def criar(r, ent, doc):
    """Cria um registro novo; levanta Duplicado se CPF/e-mail/documento já existir."""
    campos = [(c, doc[c]) for c in ENTIDADES[ent]["indices"] if c in doc]
    _reservar_indices(r, ent, doc["_id"], campos)
    r.hset(_chave(ent, doc["_id"]), mapping=para_hash(ent, doc))
    r.sadd(f"ids:{ent}", doc["_id"])


def salvar(r, ent, doc):
    """Grava (ou substitui) um registro inteiro; usado ao transferir do Mongo."""
    codigo = doc["_id"]
    antigo = obter(r, ent, codigo)
    if antigo:
        for campo in ENTIDADES[ent]["indices"]:
            if campo in antigo:
                r.delete(_chave_indice(ent, campo, antigo[campo]))
    r.delete(_chave(ent, codigo))
    r.hset(_chave(ent, codigo), mapping=para_hash(ent, doc))
    for campo in ENTIDADES[ent]["indices"]:
        if campo in doc:
            r.set(_chave_indice(ent, campo, doc[campo]), codigo)
    r.sadd(f"ids:{ent}", codigo)


def atualizar(r, ent, codigo, mudancas):
    """Altera campos de um registro, mantendo os índices; levanta Duplicado em conflito."""
    atual = obter(r, ent, codigo)
    trocados = [(c, mudancas[c]) for c in ENTIDADES[ent]["indices"]
                if c in mudancas and str(mudancas[c]) != str(atual.get(c))]
    _reservar_indices(r, ent, codigo, trocados)
    for campo, _ in trocados:
        r.delete(_chave_indice(ent, campo, atual[campo]))
    r.hset(_chave(ent, codigo), mapping=para_hash(ent, mudancas))


def apagar(r, ent, codigo):
    """Remove o registro e seus índices."""
    atual = obter(r, ent, codigo)
    if atual:
        for campo in ENTIDADES[ent]["indices"]:
            if campo in atual:
                r.delete(_chave_indice(ent, campo, atual[campo]))
    r.delete(_chave(ent, codigo))
    r.srem(f"ids:{ent}", codigo)

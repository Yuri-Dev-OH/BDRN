"""Funções de entrada e utilidades usadas por todos os módulos."""
import math

from datetime import datetime

LIMITE_LISTAGEM = 20


def ler_obrigatorio(campo):
    """Lê um texto não vazio."""
    valor = input(campo + ": ").strip()
    while not valor:
        valor = input("Preencha " + campo + ": ").strip()
    return valor


def confirmar(pergunta):
    """Pergunta S/N e devolve True para 'S'."""
    return input(pergunta + " (S/N): ").strip().upper() == "S"


def converter_id(texto):
    """Converte o texto em ID inteiro (1, 2, 3...); devolve None se for inválido."""
    if texto.isascii() and texto.isdigit() and len(texto) <= 18:
        return int(texto)
    print("ID inválido. Digite o número do ID (ex.: 1).")
    return None


def _escalar(valor):
    """Formata um valor simples para exibição."""
    if isinstance(valor, datetime):
        return valor.strftime("%d/%m/%Y %H:%M")
    if isinstance(valor, bool):
        return "Sim" if valor else "Não"
    if isinstance(valor, float):
        return f"{valor:.2f}"
    return str(valor)


def formatar(valor, nivel=0):
    """Transforma um documento (dict/list) em linhas indentadas legíveis."""
    recuo = "  " * nivel
    linhas = []
    if isinstance(valor, dict):
        for chave, item in sorted(valor.items(), key=lambda par: par[0] != "_id"):  # id primeiro
            nome = "id" if chave == "_id" else chave
            if isinstance(item, (dict, list)):
                linhas.append(f"{recuo}{nome}:" + ("" if item else " (vazio)"))
                linhas += formatar(item, nivel + 1)
            else:
                linhas.append(f"{recuo}{nome}: {_escalar(item)}")
    else:
        for item in valor:
            if isinstance(item, dict):
                linhas.append(f"{recuo}-")
                linhas += formatar(item, nivel + 1)
            else:
                linhas.append(f"{recuo}- {_escalar(item)}")
    return linhas


def mostrar(registro):
    """Imprime um documento formatado, com uma linha separadora."""
    print("-" * 40)
    print("\n".join(formatar(registro)))


def selecionar(colecao, rotulo):
    """Pede um ID e devolve o documento, ou None se não existir."""
    codigo = converter_id(input(f"ID de {rotulo}: ").strip())
    if codigo is None:
        return None
    registro = colecao.find_one({"_id": codigo})
    if registro is None:
        print("Registro não encontrado.")
    return registro


def numero(campo, inteiro=False, atual=None):
    """Lê um número não negativo; Enter mantém `atual`, se informado."""
    while True:
        texto = input(campo + (f" [{atual}]" if atual is not None else "") + ": ").strip()
        if not texto and atual is not None:
            return atual
        try:
            valor = int(texto) if inteiro else round(float(texto.replace(",", ".")), 2)
            if math.isfinite(valor) and 0 <= valor <= 1000000000:
                return valor
        except ValueError:
            pass
        print("Informe um número válido, não negativo" + (" e inteiro." if inteiro else "."))


def listar(colecao, campo="_id", rotulo="ID"):
    """Consulta por `campo` ou lista os primeiros registros (senha nunca é exibida).

    Args:
        colecao: coleção do pymongo.
        campo: campo usado na busca ("_id" por padrão; ex.: "cpf").
        rotulo: nome do campo mostrado ao usuário.
    """
    texto = input(f"{rotulo} do registro (Enter lista os primeiros): ").strip()
    filtro = {}
    if texto:
        valor = converter_id(texto) if campo == "_id" else texto
        if valor is None:
            return
        filtro = {campo: valor}
    total = colecao.count_documents(filtro)
    for registro in colecao.find(filtro, {"senha": 0}).limit(LIMITE_LISTAGEM):
        mostrar(registro)
    print("-" * 40)
    if total == 0:
        print("Nenhum registro encontrado.")
    elif total > LIMITE_LISTAGEM:
        print(f"... mostrando {LIMITE_LISTAGEM} de {total}. Use o ID para ver um registro.")


def excluir(colecao, registro):
    """Exclui o documento após confirmação."""
    if not confirmar("Confirmar exclusão?"):
        print("Exclusão cancelada.")
        return
    resultado = colecao.delete_one({"_id": registro["_id"]})
    print("Registro excluído." if resultado.deleted_count else "Registro não encontrado.")

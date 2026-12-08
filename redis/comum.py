"""Funções de entrada e utilidades usadas por todos os módulos."""
import math
import re

from datetime import datetime

LIMITE_LISTAGEM = 20


LIMITE_TEXTO = 100
LIMITE_DESCRICAO = 500


def validar(campo, texto):
    """Confere e padroniza o valor digitado.

    Args:
        campo: nome do campo; decide a regra (CPF, CNPJ/documento, e-mail).
        texto: valor digitado, sem espaços nas pontas e não vazio.

    Returns:
        O valor padronizado, ou None (depois de imprimir o motivo) se inválido.
    """
    nome = campo.lower()
    limite = LIMITE_DESCRICAO if nome == "descricao" else LIMITE_TEXTO
    if len(texto) > limite:
        print(f"{campo}: máximo de {limite} caracteres.")
        return None
    digitos = re.sub(r"[.\-/ ]", "", texto)
    if nome.startswith("cpf"):
        if re.fullmatch(r"[0-9]{11}", digitos):
            return f"{digitos[:3]}.{digitos[3:6]}.{digitos[6:9]}-{digitos[9:]}"
        print("CPF deve ter 11 dígitos.")
        return None
    if nome.startswith("cnpj") or nome == "documento":
        if re.fullmatch(r"[0-9]{14}", digitos):
            return digitos
        print("CNPJ deve ter 14 dígitos.")
        return None
    if nome == "email" and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", texto):
        print("E-mail inválido (ex.: nome@site.com).")
        return None
    return texto


def ler_obrigatorio(campo):
    """Lê um texto não vazio e válido."""
    while True:
        texto = input(campo + ": ").strip()
        if not texto:
            print("Preencha " + campo + ".")
            continue
        valor = validar(campo, texto)
        if valor is not None:
            return valor


def ler_opcional(campo, atual):
    """Lê um novo valor válido; devolve None se der Enter (mantém o atual)."""
    while True:
        texto = input(f"{campo} [{atual}]: ").strip()
        if not texto:
            return None
        valor = validar(campo, texto)
        if valor is not None:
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


def numero(campo, inteiro=False, atual=None, positivo=False):
    """Lê um número não negativo; Enter mantém `atual`, se informado."""
    while True:
        texto = input(campo + (f" [{atual}]" if atual is not None else "") + ": ").strip()
        if not texto and atual is not None:
            return atual
        try:
            valor = int(texto) if inteiro else round(float(texto.replace(",", ".")), 2)
            if math.isfinite(valor) and 0 <= valor <= 1000000000 and (valor > 0 or not positivo):
                return valor
        except ValueError:
            pass
        print("Informe um número válido, " + ("maior que zero" if positivo else "não negativo") + (" e inteiro." if inteiro else "."))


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
        valor = converter_id(texto) if campo == "_id" else validar(rotulo, texto)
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

"""Funções de entrada e exibição usadas por todos os módulos."""
import math
import re
from collections.abc import Mapping
from datetime import datetime
from decimal import Decimal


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
    if texto.isascii() and texto.isdigit() and len(texto) <= 9:
        return int(texto)
    print("ID inválido. Digite o número do ID (ex.: 1).")
    return None


def numero(campo, inteiro=False, positivo=False):
    """Lê um número não negativo (int, ou Decimal com 2 casas)."""
    while True:
        texto = input(campo + ": ").strip().replace(",", ".")
        try:
            valor = int(texto) if inteiro else float(texto)
            if math.isfinite(valor) and 0 <= valor <= 1000000000:
                resultado = valor if inteiro else dinheiro(valor)
                if resultado > 0 or not positivo:
                    return resultado
        except ValueError:
            pass
        print("Informe um número válido, " + ("maior que zero" if positivo else "não negativo") + (" e inteiro." if inteiro else "."))


def dinheiro(valor):
    """Converte para Decimal com 2 casas (tipo `decimal` do Cassandra)."""
    return Decimal(str(valor)).quantize(Decimal("0.01"))


def _escalar(valor):
    if isinstance(valor, datetime):
        return valor.strftime("%d/%m/%Y %H:%M")
    if isinstance(valor, bool):
        return "Sim" if valor else "Não"
    if isinstance(valor, (float, Decimal)):
        return f"{valor:.2f}"
    return str(valor)


def formatar(valor, nivel=0):
    """Transforma uma linha (dict/list) em linhas de texto indentadas."""
    recuo = "  " * nivel
    linhas = []
    if isinstance(valor, Mapping):
        for chave, item in sorted(valor.items(), key=lambda par: par[0] != "id"):  # id primeiro
            if isinstance(item, (Mapping, list)):
                linhas.append(f"{recuo}{chave}:" + ("" if item else " (vazio)"))
                linhas += formatar(item, nivel + 1)
            else:
                linhas.append(f"{recuo}{chave}: {_escalar(item)}")
    else:
        for item in valor:
            if isinstance(item, Mapping):
                linhas.append(f"{recuo}-")
                linhas += formatar(item, nivel + 1)
            else:
                linhas.append(f"{recuo}- {_escalar(item)}")
    return linhas


def mostrar(registro):
    """Imprime um registro formatado, com linha separadora."""
    print("-" * 40)
    print("\n".join(formatar(registro)))

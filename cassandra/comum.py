"""Leitura validada do teclado e exibição das linhas."""
import re
from decimal import Decimal, InvalidOperation


def validar(campo, texto):
    """Confere e padroniza o valor digitado.

    Args:
        campo: nome do campo; decide a regra (cpf, cnpj, email, categoria, codigo).
        texto: valor digitado, sem espaços nas pontas e não vazio.

    Returns:
        O valor padronizado, ou None (depois de imprimir o motivo) se inválido.
    """
    if len(texto) > 100:
        print("Máximo de 100 caracteres.")
        return None
    digitos = re.sub(r"[.\-/ ]", "", texto)
    if campo == "cpf":
        if re.fullmatch(r"[0-9]{11}", digitos):
            return f"{digitos[:3]}.{digitos[3:6]}.{digitos[6:9]}-{digitos[9:]}"
        print("CPF deve ter 11 dígitos.")
        return None
    if campo == "cnpj":
        if re.fullmatch(r"[0-9]{14}", digitos):
            return digitos
        print("CNPJ deve ter 14 dígitos.")
        return None
    if campo == "email" and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", texto):
        print("E-mail inválido (ex.: nome@site.com).")
        return None
    # Chaves são comparadas letra a letra: padroniza maiúsculas e minúsculas.
    if campo == "categoria":
        return texto.lower()
    if campo == "codigo":
        return texto.upper()
    return texto


def ler(campo, rotulo=None, opcional=False):
    """Lê um texto válido.

    Args:
        campo: regra de validação.
        rotulo: texto mostrado na tela (padrão: o nome do campo).
        opcional: se True, Enter devolve None.

    Returns:
        O valor padronizado, ou None.
    """
    while True:
        texto = input(f"{rotulo or campo}: ").strip()
        if not texto:
            if opcional:
                return None
            print("Campo obrigatório.")
            continue
        valor = validar(campo, texto)
        if valor is not None:
            return valor


def numero(rotulo, inteiro=False, opcional=False):
    """Lê um número maior que zero (int, ou Decimal com 2 casas)."""
    while True:
        texto = input(rotulo + ": ").strip().replace(",", ".")
        if not texto and opcional:
            return None
        try:
            valor = Decimal(int(texto)) if inteiro else Decimal(texto).quantize(Decimal("0.01"))
            if 0 < valor <= 1000000000:
                return int(valor) if inteiro else valor
        except (ValueError, InvalidOperation):
            pass
        print("Informe um número maior que zero" + (" e inteiro." if inteiro else "."))


def mostrar(linha):
    """Imprime uma linha do banco, um campo por vez."""
    print("-" * 40)
    for campo, valor in linha.items():
        if hasattr(valor, "items"):
            print(f"{campo}:")
            for chave, item in valor.items():
                if hasattr(item, "_asdict"):  # tipo do usuário (ex.: favorito)
                    item = f"{item.nome} - R$ {item.preco}"
                print(f"  {chave}: {item}")
        else:
            print(f"{campo}: {valor}")

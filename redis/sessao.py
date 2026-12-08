"""Autenticação com sessão temporária no Redis (EX3 item 2).

A sessão é uma chave `sessao:<token>` criada com expiração (SET ... EX).
Quando o tempo acaba, o Redis apaga a chave sozinho e o login é pedido de novo.
O token fica no arquivo `.sessao`: ao sair e voltar dentro do prazo, não pede
login. O prazo conta a partir do login e não é renovado. Logout apaga os dois.
Tentativas erradas de senha ficam em `tentativas:<email>`, também com EXPIRE.
"""
import getpass
import json
import os
import secrets
from pathlib import Path

import armazem
from mymongo import carregar_env
from usuarios import verificar_senha

MAX_TENTATIVAS = 5
BLOQUEIO_SEGUNDOS = 60
ARQUIVO_TOKEN = Path(__file__).with_name(".sessao")


def duracao():
    """Duração da sessão em segundos (SESSAO_SEGUNDOS no .env; padrão 900 = 15 min)."""
    carregar_env()
    return int(os.environ.get("SESSAO_SEGUNDOS", "900"))


def achar_usuario_por_email(db, r, email):
    """Procura o usuário no Mongo e, se não estiver lá, no Redis."""
    usuario = db.usuarios.find_one({"email": email})
    if usuario is None:
        codigo = armazem.buscar_por(r, "usuario", "email", email)
        usuario = armazem.obter(r, "usuario", codigo) if codigo else None
    return usuario


def autenticar(db, r, email, senha):
    """Valida e-mail e senha e cria a sessão.

    Returns:
        Tupla (token, mensagem); token é None quando o login falha.
    """
    chave = f"tentativas:{email}"
    if int(r.get(chave) or 0) >= MAX_TENTATIVAS:
        return None, f"Muitas tentativas. Aguarde {max(r.ttl(chave), 0)}s."
    usuario = achar_usuario_por_email(db, r, email)
    if usuario is None or not verificar_senha(senha, usuario["senha"]):
        if r.incr(chave) == 1:
            r.expire(chave, BLOQUEIO_SEGUNDOS)
        return None, "E-mail ou senha inválidos."
    r.delete(chave)
    token = secrets.token_urlsafe(16)
    dados = {"usuario_id": usuario["_id"], "nome": usuario["nome"], "email": email}
    r.set(f"sessao:{token}", json.dumps(dados), ex=duracao())
    return token, "Login realizado."


def ativa(r, token):
    """True enquanto a chave da sessão existir (ou seja, não expirou)."""
    return bool(token) and bool(r.exists(f"sessao:{token}"))


def restante(r, token):
    """Segundos que faltam para a sessão expirar."""
    return max(r.ttl(f"sessao:{token}"), 0)


def dados(r, token):
    """Dados guardados na sessão (usuario_id, nome, email) ou None."""
    texto = r.get(f"sessao:{token}")
    return json.loads(texto) if texto else None


def token_salvo(r):
    """Token do último login, se a sessão ainda existir no Redis; senão None."""
    if not ARQUIVO_TOKEN.is_file():
        return None
    token = ARQUIVO_TOKEN.read_text(encoding="utf-8").strip()
    if ativa(r, token):
        return token
    ARQUIVO_TOKEN.unlink(missing_ok=True)
    return None


def sair(r, token):
    """Logout: apaga a sessão no Redis e o token guardado."""
    r.delete(f"sessao:{token}")
    ARQUIVO_TOKEN.unlink(missing_ok=True)


def entrar(db, r):
    """Pede e-mail e senha até logar. Devolve o token, ou None se o usuário desistir."""
    print("\n=== Login ===  (deixe o e-mail em branco para sair)")
    while True:
        email = input("E-mail: ").strip()
        if not email:
            return None
        senha = getpass.getpass("Senha: ")
        token, mensagem = autenticar(db, r, email, senha)
        print(mensagem)
        if token:
            ARQUIVO_TOKEN.write_text(token, encoding="utf-8")
            return token

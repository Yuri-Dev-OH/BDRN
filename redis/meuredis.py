"""Conexão com o Redis (dados lidos de variáveis de ambiente ou do .env)."""
import os

import redis

from mymongo import carregar_env


def conectar_redis():
    """Conecta ao Redis e testa a conexão com PING.

    Variáveis: REDIS_HOST, REDIS_PORT, REDIS_PASSWORD e, opcionalmente,
    REDIS_USERNAME (padrão "default") e REDIS_SSL ("1" para TLS).

    Returns:
        Cliente redis.Redis com respostas já decodificadas para str.
    """
    carregar_env()
    host, porta = os.environ.get("REDIS_HOST"), os.environ.get("REDIS_PORT")
    if not host or not porta:
        raise SystemExit("Defina REDIS_HOST, REDIS_PORT e REDIS_PASSWORD no .env (veja .env.example).")
    cliente = redis.Redis(
        host=host,
        port=int(porta),
        username=os.environ.get("REDIS_USERNAME", "default"),
        password=os.environ.get("REDIS_PASSWORD"),
        ssl=os.environ.get("REDIS_SSL") == "1",
        decode_responses=True,
        socket_connect_timeout=5,
    )
    try:
        cliente.ping()
    except redis.AuthenticationError:
        raise SystemExit("Login recusado pelo Redis: confira REDIS_PASSWORD (e REDIS_USERNAME) no .env.")
    except redis.RedisError:
        raise SystemExit("Sem conexão com o Redis: confira REDIS_HOST, REDIS_PORT e REDIS_SSL no .env.")
    return cliente

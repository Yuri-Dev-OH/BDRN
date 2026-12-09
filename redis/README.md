# CRUD Mercado Livre (MongoDB + Redis)

Evolução do EX2: o mesmo CRUD em MongoDB, agora com Redis para (1) mover **usuários e vendedores**
entre os bancos e (2) login com **sessão temporária** (`EXPIRE`).

## Como rodar

```powershell
python -m pip install -r requirements.txt
copy .env.example .env     # preencha MONGO_URI, REDIS_HOST, REDIS_PORT e REDIS_PASSWORD
python plantar.py          # opcional: apaga o Mongo e planta 20 usuários, 10 vendedores, 30 produtos, 50 compras
python menu.py
```

Login de teste (após plantar): `usuario1@exemplo.com` / `123456`.
A sessão dura 900 s (15 min) (`SESSAO_SEGUNDOS` no `.env`); não há renovação.
`S` fecha o programa e mantém a sessão (ao voltar, entra direto); `L` encerra a sessão.

## Como conectar ao Redis Cloud

No painel do Redis Cloud, abra o database > **Connect**: copie o endpoint (`host:porta`) para
`REDIS_HOST` e `REDIS_PORT`, e a senha do usuário `default` para `REDIS_PASSWORD`.
Se o seu database exigir TLS, adicione `REDIS_SSL=1`.

## EX3 no menu (opção 6 - Redis)

| Item | Onde |
|---|---|
| 1a. Retirar do Mongo e colocar no Redis | 6 > 1 (usuários e vendedores saem do Mongo) |
| 1b. CRUD no Redis | 6 > 3 (usuários) e 6 > 4 (vendedores) |
| 1c. Devolver ao Mongo | 6 > 2 |
| 2. Autenticação com sessão e EXPIRE | `sessao.py`: `SET sessao:<token> ... EX 900`, `TTL` |

## Chaves no Redis

| Chave | Tipo | Conteúdo |
|---|---|---|
| `usuario:<id>` / `vendedor:<id>` | HASH | campos do registro (endereços e favoritos em JSON) |
| `ids:usuario` / `ids:vendedor` | SET | IDs existentes |
| `idx:usuario:cpf:<cpf>`, `idx:usuario:email:<email>`, `idx:vendedor:documento:<cnpj>` | STRING | ID (busca e unicidade via `SET NX`) |
| `seq:usuario` / `seq:vendedor` | STRING | contador (`INCR`) |
| `sessao:<token>` | STRING (TTL) | usuário logado |
| `tentativas:<email>` | STRING (TTL 60 s) | bloqueia após 5 senhas erradas |

## Observações

- Enquanto usuários/vendedores estão no Redis, o Mongo não os enxerga (devolva antes de registrar compra);
  o login procura nos dois bancos.
- Ao devolver, o registro que conflitar (ID, CPF, e-mail ou documento já no Mongo) fica no Redis.
- O restante (modelo, IDs numéricos, favoritos embutidos) é o mesmo do EX2.
- Usuário e vendedor são independentes. Os dois compram (tipo + ID); só vendedor vende.

## Regras de entrada

CPF com 11 dígitos e CNPJ com 14 (com ou sem pontuação), e-mail no formato `nome@site.com`,
texto até 100 caracteres (descrição até 500), preço maior que zero e quantidade até o estoque
(o estoque não é baixado na compra).

## Exclusões

- Excluir usuário apaga só ele (as compras ficam). Excluir vendedor apaga os produtos dele.
  Compras nunca são apagadas junto, e produto excluído continua nos favoritos.

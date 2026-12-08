# Mercado Livre no Cassandra (EX4)

Baseado no EX2, no Astra DB (keyspace `mercadolivre`).

```powershell
python -m pip install -r requirements.txt
copy .env.example .env     # ASTRA_SCB_PATH e ASTRA_DB_TOKEN
python plantar.py          # 20 usuários, 10 vendedores, 30 produtos, 50 compras
python menu.py
```

Exemplos após plantar: CPF `001.001.001-01`, CNPJ `00000000000001`, produto `1`, compra `1`.

## Pedido no EX4

| Item | Menu |
|---|---|
| a. Insert em Usuário, Vendedor, Produto, Compra | 1, 2, 3, 4 |
| b. Update em Usuário | 5 |
| c. Search em Produto | 6 |
| d. Delete em Compra | 7 |
| Extra: compras de um CPF | 8 |

## Modelagem (uma tabela por consulta)

| Tabela | Chave |
|---|---|
| `usuarios` | `cpf` |
| `vendedores` | `documento` |
| `produtos` | `id` |
| `compras` | `id` |
| `compras_por_usuario` | `(cpf), data_compra DESC, id` |

A compra é gravada e apagada nas duas tabelas com `BATCH`.

## Limitações

- ID numérico = maior + 1 (lê a tabela toda; só serve para pouco dado).
- Só o CPF e o CNPJ são únicos; e-mail repetido não é bloqueado.
- Sem favoritos e sem integridade referencial (o EX4 não pede).

## Regras de entrada

CPF com 11 dígitos e CNPJ com 14 (com ou sem pontuação), e-mail no formato `nome@site.com`,
texto até 100 caracteres (descrição até 500), preço maior que zero e quantidade até o estoque
(o estoque não é baixado na compra).

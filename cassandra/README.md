# EX4 - Mercado Livre no Cassandra (Astra DB)

No Cassandra a tabela nasce da consulta. Não há JOIN nem ID sequencial.

| Consulta | Tabela | Partition key | Clustering key |
|---|---|---|---|
| Usuário pelo CPF | `usuarios_por_cpf` | cpf | - |
| Vendedor pelo CNPJ | `vendedores_por_cnpj` | cnpj | - |
| Produto pelo código | `produtos_por_codigo` | codigo | - |
| Produtos da categoria, por preço | `produtos_por_categoria` | categoria | preco, codigo |
| Compras de um CPF ou CNPJ, mais novas antes | `historico_compras` | documento | id_compra (timeuuid) |

- O produto fica em duas tabelas (denormalização). Se a segunda gravação falhar, ele não aparece na busca por categoria.
- `IF NOT EXISTS` evita que o INSERT sobrescreva uma linha.
- A compra não baixa o estoque.
- Usuário e vendedor são independentes. Os dois compram; só vendedor vende, e não o próprio produto.

## Favoritos

Ficam dentro do usuário: `favoritos map<text, frozen<favorito>>` (chave = código do produto;
`favorito` é um tipo com nome, preço e data). Menu 9, 10 e 11.
O cadastro de usuário (menu 1) também pergunta quantos favoritos e os códigos.

## Como rodar (PowerShell, dentro desta pasta)

```powershell
py -m pip install -r requirements.txt
py plantar.py
py menu.py
```

O `.env` precisa de `ASTRA_SCB_PATH` e `ASTRA_DB_TOKEN` (veja `.env.example`).

## Exigências do exercício

Insert: menu 1 a 4. Update de usuário: 5. Search de produto: 6. Delete de compra: 7.

## CQL para o console do Astra

```sql
USE mercadolivre;
DESCRIBE TABLES;
SELECT * FROM usuarios_por_cpf WHERE cpf = '001.001.001-01';
SELECT * FROM produtos_por_categoria WHERE categoria = 'casa' AND preco <= 2000;
SELECT * FROM historico_compras WHERE documento = '001.001.001-01';
```

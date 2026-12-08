# EX5 - Mercado Livre com Neo4j

Insere e consulta Usuário, Vendedor, Produto e Compra no Neo4j AuraDB.

## Modelo do grafo

```
(Usuario)-[:MORA_EM]->(Endereco)
(Usuario)-[:TEM_LOJA]->(Vendedor)-[:VENDE]->(Produto)
(Usuario)-[:FEZ]->(Compra)-[:DE]->(Produto)
(Compra)-[:VENDIDA_POR]->(Vendedor)
```

## Como rodar (dentro desta pasta)

1. `py -m pip install -r requirements.txt`
2. Copie `.env.example` para `.env` e preencha com as credenciais do AuraDB.
3. `py plantar.py` (apaga o banco e cria dados de teste)
4. `py menu.py`

Exemplos: CPF `001.001.001-01`, CNPJ `00000000000001`, produto `1`, compra `1`.

Para ver o grafo no site do Neo4j (Query): `MATCH (a)-[r]->(b) RETURN a, r, b LIMIT 100`

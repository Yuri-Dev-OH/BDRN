# EX5 - Mercado Livre com Neo4j

Insere e consulta Usuário, Vendedor, Produto e Compra no Neo4j AuraDB.

## Modelo do grafo

```
(Usuario)-[:MORA_EM]->(Endereco)
(Vendedor)-[:MORA_EM]->(Endereco)
(Vendedor)-[:VENDE]->(Produto)
(Usuario)-[:FEZ]->(Compra)-[:DE]->(Produto)
(Vendedor)-[:FEZ]->(Compra)
(Compra)-[:VENDIDA_POR]->(Vendedor)
(Usuario)-[:FAVORITOU]->(Produto)
```

## Favoritos

O favorito é a seta `FAVORITOU` (guarda a data). Menu 9, 10 e 11.

Ver no Query: `MATCH (u:Usuario)-[f:FAVORITOU]->(p:Produto) RETURN u, f, p`

## Como rodar (dentro desta pasta)

1. `py -m pip install -r requirements.txt`
2. Copie `.env.example` para `.env` e preencha com as credenciais do AuraDB.
3. `py plantar.py` (apaga o banco e cria dados de teste)
4. `py menu.py`

Exemplos: CPF `001.001.001-01`, CNPJ `00000000000001`, produto `1`, compra `1`.

Para ver o grafo no site do Neo4j (Query): `MATCH (a)-[r]->(b) RETURN a, r, b LIMIT 100`

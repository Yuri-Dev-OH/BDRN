# CRUD Mercado Livre (MongoDB)

CRUD em Python (pymongo) com menu de terminal. Banco `db_mercado_livre`.

## Como rodar

```powershell
python -m pip install -r requirements.txt
copy .env.example .env     # preencha MONGO_URI (o .env não vai para o git)
python plantar.py          # opcional: apaga e planta 20 usuários, 10 vendedores, 30 produtos, 50 compras
python menu.py
```

O IP precisa estar liberado no MongoDB Atlas. Usuários plantados: `usuarioN@exemplo.com`, senha `123456`.

## Modelo

| Coleção | Campos principais |
|---|---|
| `usuarios` | nome, email, telefone, cpf, senha (hash), enderecos[], favoritos[] (`produto_id`, `nome`, `preco`, `data_favoritado`) |
| `vendedores` | usuario_id (extensão do usuário), nome_loja, documento, reputacao, total_vendas, ativo |
| `produtos` | vendedor_id, nome, descricao, categoria, marca, condicao, preco, estoque, ativo |
| `compras` | usuario_id, produto_id, vendedor_id, quantidade, preco_unitario, frete, valor_total, endereco_entrega, pagamento, status_compra, data_compra |

Favoritos ficam dentro do usuário (não há coleção `favoritos`).

## Uso

Escolha a coleção e depois cadastrar, consultar, atualizar ou excluir. Todos os registros têm ID numérico
sequencial (1, 2, 3...), gerado a partir da coleção `contadores`. Na atualização, Enter mantém o valor atual. Consultar usa o CPF (usuários), o CNPJ (vendedores) ou o ID numérico (produtos e compras); sem valor lista os 20 primeiros.

## Segurança e integridade

- Senhas com PBKDF2-SHA256 e salt; nunca aparecem nas consultas.
- Índices únicos no banco: `cpf`, `email`, `documento` (um usuário pode ter várias lojas).
- Não exclui usuário, vendedor ou produto com vínculos (compras, produtos, favoritos).
- Preço da compra é copiado do produto; alterar o produto depois não muda a compra.
- Não baixa estoque, não processa pagamento e não atualiza reputação (é um CRUD de registros).

## Regras de entrada

CPF com 11 dígitos e CNPJ com 14 (com ou sem pontuação), e-mail no formato `nome@site.com`,
texto até 100 caracteres (descrição até 500), preço maior que zero e quantidade até o estoque
(o estoque não é baixado na compra).

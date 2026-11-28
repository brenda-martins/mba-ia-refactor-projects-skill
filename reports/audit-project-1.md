================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python + Flask 3.x (declared: flask==3.1.1, flask-cors==5.0.1)
Files:   4 analyzed | ~780 lines of code

## Summary
CRITICAL: 5 | HIGH: 5 | MEDIUM: 4 | LOW: 3

## Findings

### [CRITICAL] AP-03 — SQL Injection via String Concatenation
File: models.py:28-299
Signal: `cursor.execute("SELECT * FROM produtos WHERE id = " + str(id))` / `cursor.execute(query)` com `query += " AND (nome LIKE '%" + termo + "%' ...)"`
Description: O identificador e os filtros recebidos da URL/body são concatenados diretamente em SQL. Ocorre em 28 (SELECT por id), 48-50 (INSERT), 57-61 (UPDATE), 109-111 (login), 126-129 (INSERT usuário), 148-166 (criação de pedido), 174/188/192 (listagem de pedidos), 206/220/224 (listagem geral), 279-281 (status) e 289-299 (busca).
Impact: Um cliente pode injetar SQL para ler tabelas, burlar o login ou apagar dados (ex.: `q=' OR 1=1 --`).
Recommendation: Substituir toda concatenação por placeholders `?` com tupla de parâmetros, inclusive nos filtros dinâmicos.
Refactor pattern: P-02

### [CRITICAL] AP-02 — Hardcoded Credentials
File: app.py:7
Signal: `app.config["SECRET_KEY"] = "minha-chave-super-secreta-123"`
Description: A chave de assinatura de sessão é um literal no código-fonte, sem leitura de variável de ambiente.
Impact: Qualquer pessoa com acesso ao repositório forja cookies de sessão; a rotação exige novo deploy.
Recommendation: Mover para `Settings.from_env()` (`APP_SECRET_KEY`), com falha de boot em produção quando ausente.
Refactor pattern: P-01

### [CRITICAL] AP-04 — Unauthenticated Destructive/Debug Endpoints
File: app.py:47-78
Signal: `@app.route("/admin/reset-db", methods=["POST"])` e `@app.route("/admin/query", methods=["POST"])`
Description: `/admin/reset-db` apaga quatro tabelas sem autenticação; `/admin/query` executa a SQL arbitrária enviada em `dados["sql"]` e devolve o resultado.
Impact: Qualquer anônimo pode apagar o banco ou executar `DROP TABLE`/exfiltração.
Recommendation: Proteger com token de admin por ambiente (reset) e desativar a execução de SQL arbitrária mantendo a rota registrada com resposta 403.
Refactor pattern: P-15

### [CRITICAL] AP-01 — God Module / Violação total de responsabilidades
File: models.py:1-314
Signal: `def get_todos_produtos()` ... `def login_usuario()` ... `def criar_pedido()` ... `def relatorio_vendas()` no mesmo arquivo
Description: Um único módulo concentra DDL/seed (via `database.py`), queries de quatro domínios, validação de estoque, cálculo de desconto, login e formatação de resposta.
Impact: Impossível testar pedidos sem carregar produtos/usuários; qualquer alteração afeta os quatro domínios.
Recommendation: Separar em repositórios por agregado (`produto_model.py`, `usuario_model.py`, `pedido_model.py`) e mover regras para services/controllers.
Refactor pattern: P-03, P-04, P-05

### [CRITICAL] AP-05 — Secret Exposed in HTTP Response
File: controllers.py:289
Signal: `"secret_key": "minha-chave-super-secreta-123"`
Description: `/health` devolve a chave de sessão, o modo debug e o caminho do banco.
Impact: Qualquer chamador do endpoint de saúde obtém o segredo da aplicação.
Recommendation: Limitar `/health` a `status`, `database`, `counts` e `versao`; nunca devolver config.
Refactor pattern: P-09

### [HIGH] AP-10 — Debug Enabled in Code
File: app.py:8-88
Signal: `app.config["DEBUG"] = True` e `app.run(host="0.0.0.0", port=5000, debug=True)`
Description: O debugger do Werkzeug é habilitado por código, inclusive ao escutar em todas as interfaces.
Impact: Console remoto e stack traces com dados internos em produção.
Recommendation: `APP_DEBUG` por ambiente, default `False`.
Refactor pattern: P-01

### [HIGH] AP-07 — Business Logic and Side Effects in Controller
File: controllers.py:24-220
Signal: `resultado = models.criar_pedido(...)` seguido de `print("ENVIANDO EMAIL...")`, `print("ENVIANDO SMS...")` e `print("ENVIANDO PUSH...")`
Description: As funções de controller validam domínio, chamam persistência e disparam notificações; `criar_pedido` (188-220) e `atualizar_status_pedido` (237-255) são exemplos.
Impact: Regra de checkout não é reutilizável nem testável sem servidor; acoplamento a efeitos colaterais.
Recommendation: Extrair `PedidoController` + `NotificationService` injetados; rotas apenas serializam.
Refactor pattern: P-04, P-05

### [HIGH] AP-06 — Plaintext Password Storage and Comparison
File: models.py:105-131
Signal: `"SELECT * FROM usuarios WHERE email = '" + email + "' AND senha = '" + senha + "'"`
Description: Login compara senha em texto puro e `criar_usuario` insere o valor recebido sem hash.
Impact: Vazamento do SQLite expõe credenciais reutilizáveis em outros serviços.
Recommendation: Armazenar `senha_hash` com `generate_password_hash` e validar com `check_password_hash`.
Refactor pattern: P-08

### [HIGH] AP-06 — Plaintext Password Seed
File: database.py:75-84
Signal: `("Admin", "admin@loja.com", "admin123", "admin")`
Description: O seed grava senhas literais na coluna `senha`.
Impact: Credenciais conhecidas são criadas automaticamente no primeiro boot.
Recommendation: Gerar hash no seed e renomear a coluna para `senha_hash`.
Refactor pattern: P-08

### [HIGH] AP-08 — Global Mutable State
File: database.py:4-10
Signal: `db_connection = None` / `global db_connection`
Description: A conexão SQLite é um global mutável compartilhado por todas as requisições e por todos os módulos via `get_db()`.
Impact: Acoplamento oculto, testes interferem entre si e não há ponto de descarte/fábrica configurável.
Recommendation: Encapsular em `Database(path)` e injetar nos repositórios pela composition root.
Refactor pattern: P-07, P-05

### [MEDIUM] AP-11 — N+1 Queries
File: models.py:171-233
Signal: `cursor2.execute("SELECT * FROM itens_pedido WHERE pedido_id = " + str(row["id"]))` dentro de `for row in rows`
Description: Para cada pedido há uma consulta de itens e, para cada item, outra consulta ao nome do produto (187-199 e 219-231).
Impact: N pedidos geram 2N+1 consultas; latência cresce linearmente.
Recommendation: Substituir por um `LEFT JOIN` único (`pedidos + itens_pedido + produtos`) e agrupar em memória.
Refactor pattern: P-06

### [MEDIUM] AP-13 — Multi-write Operation Without Rollback
File: models.py:133-169
Signal: `db.commit()` ao final de `criar_pedido`, sem `try/except rollback`
Description: A criação de pedido insere itens e debita estoque em várias escritas; uma falha no meio deixa dados parciais.
Impact: Pedido sem itens ou estoque debitado sem pedido correspondente.
Recommendation: Envolver as escritas em transação explícita com `rollback()` no erro.
Refactor pattern: P-13

### [MEDIUM] AP-12 — Duplicated Validation Rules
File: controllers.py:24-96
Signal: `if "nome" not in dados` / `if preco < 0` repetidos em `criar_produto` e `atualizar_produto`
Description: POST valida categoria e tamanho do nome; PUT valida apenas parte das mesmas regras, duplicando o restante.
Impact: Correções em uma rota não chegam à outra; comportamento inconsistente.
Recommendation: Centralizar em `validar_produto(payload, parcial=False)`.
Refactor pattern: P-12

### [MEDIUM] AP-16 — Duplicated Serialization
File: models.py:12-313
Signal: Mesmo dicionário `{id, nome, descricao, preco, estoque, categoria, ativo, criado_em}` em `get_todos_produtos` e `buscar_produtos`
Description: O mapeamento de linha para dict está copiado em pelo menos duas funções.
Impact: Mudança de schema do produto exige várias edições e gera contratos divergentes.
Recommendation: Função pura única `produto_para_dict(row)` em `models/base.py`.
Refactor pattern: P-14

### [LOW] AP-17 — Magic Numbers
File: models.py:256-262
Signal: `if faturamento > 10000: desconto = faturamento * 0.1`
Description: Limiares e taxas de desconto são literais espalhados; status e categorias também aparecem como strings repetidas (controllers.py:52,242).
Impact: Regra comercial escondida, difícil de localizar e alterar.
Recommendation: Constantes `LIMIARES_DESCONTO`, `STATUS_VALIDOS`, `CATEGORIAS_VALIDAS`.
Refactor pattern: P-14

### [LOW] AP-18 — Poor Naming / Builtin Shadowing
File: models.py:24-68
Signal: `def get_produto_por_id(id):` e `cursor.execute(... WHERE id = " + str(id))`
Description: O parâmetro `id` sombreia o builtin do Python e é usado em todas as funções de produto.
Impact: Legibilidade reduzida e risco de erro ao usar `id()` no mesmo escopo.
Recommendation: Renomear para `produto_id` (e `usuario_id`, `pedido_id`).
Refactor pattern: P-14

### [LOW] AP-19 — Print-based Logging
File: controllers.py:8-219
Signal: `print("Listando " + str(len(produtos)) + " produtos")` / `print("ERRO: " + str(e))`
Description: Logs usam `print` sem nível, timestamp ou destino; erros internos são impressos e devolvidos ao cliente.
Impact: Sem observabilidade estruturada e com risco de vazamento de detalhes internos.
Recommendation: `logging` com níveis e error handler centralizado que devolve mensagem genérica.
Refactor pattern: P-16, P-11

## Deprecated APIs
- Nenhuma API deprecated detectada: o projeto usa Flask 3.x e `sqlite3` da stdlib, sem APIs removidas. Atenção futura: `datetime.utcnow()` e `Model.query.get()` (não presentes aqui) — ver AP-14 no catálogo.

## Endpoint Inventory
- GET / — app.py:32
- GET /produtos — app.py:11
- GET /produtos/busca — app.py:12
- GET /produtos/<int:id> — app.py:13
- POST /produtos — app.py:14
- PUT /produtos/<int:id> — app.py:15
- DELETE /produtos/<int:id> — app.py:16
- GET /usuarios — app.py:18
- GET /usuarios/<int:id> — app.py:19
- POST /usuarios — app.py:20
- POST /login — app.py:21
- POST /pedidos — app.py:23
- GET /pedidos — app.py:24
- GET /pedidos/usuario/<int:usuario_id> — app.py:25
- PUT /pedidos/<int:pedido_id>/status — app.py:26
- GET /relatorios/vendas — app.py:28
- GET /health — app.py:30
- POST /admin/reset-db — app.py:47
- POST /admin/query — app.py:59

================================
Total: 17 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n] → y (autorizado no pedido inicial do desafio)

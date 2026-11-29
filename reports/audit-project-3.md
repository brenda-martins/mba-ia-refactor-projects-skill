================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python + Flask 3.x / Flask-SQLAlchemy 3.1.1 (declared: flask==3.0.0, flask-sqlalchemy==3.1.1)
Files:   12 analyzed | ~1.300 lines of code

## Summary
CRITICAL: 2 | HIGH: 4 | MEDIUM: 5 | LOW: 4

## Findings

### [CRITICAL] AP-06 — MD5 Password Hash
File: models/user.py:29-32
Signal: `def set_password(self, pwd): self.password = hashlib.md5(pwd.encode()).hexdigest()`
Description: Senhas são armazenadas como MD5 sem salt, e `check_password` compara dois hashes MD5. O arquivo ainda importa `hashlib` apenas para isso.
Impact: MD5 é rápido e quebrado; um vazamento do SQLite permite recuperar a maioria das senhas em minutos e reutilizá-las em outros sistemas.
Recommendation: Substituir por KDF lento com salt (Werkzeug `generate_password_hash`/`check_password_hash`) e renomear a coluna para `password_hash`.
Refactor pattern: P-08

### [CRITICAL] AP-05 — Password Hash Exposed in API Response
File: models/user.py:21 / routes/user_routes.py:209
Signal: `'password': self.password` em `to_dict()`, devolvido por `GET /users`, `GET /users/<id>`, `POST /users` e `POST /login`
Description: O campo de senha (hash MD5) faz parte da serialização pública do usuário, inclusive na resposta de login.
Impact: Qualquer cliente autenticado — ou um cliente que acabou de se cadastrar — recebe o hash e pode quebrá-lo offline.
Recommendation: `to_dict()` deve serializar apenas `id`, `name`, `email`, `role`, `active` e `created_at`.
Refactor pattern: P-09

### [HIGH] AP-02 — Hardcoded Secrets
File: app.py:13 / services/notification_service.py:9-10
Signal: `app.config['SECRET_KEY'] = 'super-secret-key-123'` / `smtp_user = 'contato@empresa.com'` e `smtp_password = 'senha123'`
Description: Chave de sessão e credenciais SMTP são literais no código-fonte, sem leitura de variáveis de ambiente.
Impact: Qualquer pessoa com o repositório forja tokens/cookies e envia e-mail como a aplicação; a rotação exige deploy.
Recommendation: `Settings.from_env()` com `APP_SECRET_KEY`, `SMTP_HOST`, `SMTP_USER`, `SMTP_PASSWORD`; falha de boot em produção sem segredo.
Refactor pattern: P-01

### [HIGH] AP-10 — Debug and CORS Unrestricted
File: app.py:15,34
Signal: `CORS(app)` e `app.run(debug=True, host='0.0.0.0', port=5000)`
Description: Qualquer origem pode chamar a API e o debugger do Werkzeug é ligado por código em todas as interfaces.
Impact: Console remoto, stack traces com dados internos e requisições cross-origin não controladas em produção.
Recommendation: `APP_DEBUG` default `False` e `CORS_ORIGINS` como lista explícita por ambiente.
Refactor pattern: P-01

### [HIGH] AP-07 — Domain Logic Inside Routes
File: routes/task_routes.py:12-299 / routes/user_routes.py:10-211 / routes/report_routes.py:12-223
Signal: `tasks = Task.query.all()` seguido de validação, `db.session.commit()`, `print(...)` e montagem do JSON dentro das funções de rota
Description: As pastas `models/`, `routes/` e `services/` existem, mas os services de domínio (`task_service.py`, `user_service.py`) estão vazios: rotas fazem validação, persistência, relações, serialização e efeitos colaterais.
Impact: Regras não são reutilizáveis nem testáveis isoladamente; uma alteração em "overdue" exige editar várias rotas.
Recommendation: Criar `services/` com casos de uso, `controllers/` para orquestração HTTP e deixar `routes/` apenas traduzindo request/response.
Refactor pattern: P-04, P-05

### [HIGH] AP-17 — Unsigned Fake Token
File: routes/user_routes.py:209
Signal: `'token': 'fake-jwt-token-' + str(user.id)`
Description: O login devolve um token previsível, sem assinatura, expiração ou payload; não há verificação em nenhuma rota.
Impact: Qualquer cliente forja o token de outro usuário alterando o id; a API aparenta ter autenticação, mas não tem.
Recommendation: Emitir token assinado com `itsdangerous.URLSafeTimedSerializer` usando a chave por ambiente e expor `verificar_token(token)`.
Refactor pattern: P-17

### [MEDIUM] AP-11 — N+1 Queries
File: routes/task_routes.py:16-59 / routes/report_routes.py:53-68,157-165 / routes/user_routes.py:22
Signal: `user = User.query.get(t.user_id)` dentro de `for t in tasks` / `user_tasks = Task.query.filter_by(user_id=u.id).all()` dentro de `for u in users`
Description: A listagem resolve usuário e categoria um a um; o resumo faz uma query por usuário e o inventário de categorias conta tarefas uma a uma.
Impact: 1.000 tarefas geram milhares de consultas; relatórios ficam lentos conforme a base cresce.
Recommendation: `joinedload(Task.user)`/`joinedload(Task.category)` na listagem e agregações `GROUP BY`/`COUNT` nos relatórios.
Refactor pattern: P-06

### [MEDIUM] AP-14 — Deprecated SQLAlchemy/Python APIs
File: routes/task_routes.py:62,137,204,236 / routes/user_routes.py:130,149 / routes/report_routes.py:105,192,213 / utils/helpers.py:46-50
Signal: `Task.query.get(task_id)`, `User.query.get(user_id)`, `Category.query.get(cat_id)` e `datetime.utcnow()`
Description: `Model.query.get()` foi preterido no SQLAlchemy 2.0/Flask-SQLAlchemy 3.x e `datetime.utcnow()` é deprecado no Python 3.12; o manifesto já declara SQLAlchemy 2.x.
Impact: A aplicação quebra ou passa a emitir avisos na próxima atualização de dependência; a skill precisa detectar esse tipo de sinal.
Recommendation: `db.session.get(Model, id)` e `datetime.now(timezone.utc)` centralizado em `utils/time.py`.
Refactor pattern: P-10

### [MEDIUM] AP-15 — Bare `except` in Every Route
File: routes/task_routes.py:62,137,204,236 / routes/user_routes.py:130,149 / routes/report_routes.py:186,221
Signal: `except:` seguido de `db.session.rollback()` e `jsonify({'error': 'Erro interno'})`
Description: Blocos amplos engolem inclusive `KeyboardInterrupt` e erros de programação, devolvendo mensagens genéricas sem log.
Impact: Bugs reais ficam invisíveis e o cliente recebe 500 sem informação acionável.
Recommendation: Registrar error handlers para `ApiError`, `HTTPException` e `Exception`, com `app.logger.exception(...)` centralizado.
Refactor pattern: P-11

### [MEDIUM] AP-12 — Weak Password Policy
File: routes/user_routes.py:64-65, routes/user_routes.py:210
Signal: `if len(password) < 4: return jsonify({'error': 'Senha muito curta'}), 400`
Description: Criação e atualização aceitam senhas de quatro caracteres, enquanto o login devolve uma senha visível no hash.
Impact: Mesmo trocando o MD5 por um KDF, senhas curtas continuam vulneráveis a força bruta.
Recommendation: `MIN_PASSWORD_LENGTH = 8` em `utils/constants.py`, validado no service de usuário.
Refactor pattern: P-12

### [MEDIUM] AP-13 — Referential Integrity on Category Delete
File: routes/report_routes.py:211-223
Signal: `db.session.delete(cat); db.session.commit()` sem tratar `Task.category_id`
Description: Excluir uma categoria deixa as tarefas com `category_id` apontando para um registro inexistente.
Impact: Relatórios por categoria e a serialização `category_name` ficam inconsistentes.
Recommendation: Antes de excluir, desassociar as tarefas (`task.category_id = None`) na mesma transação.
Refactor pattern: P-13

### [LOW] AP-17 — Duplicated Constants and Magic Values
File: utils/helpers.py:110-116 / routes/task_routes.py:96-100,113-114 / routes/user_routes.py:71
Signal: `['pending', 'in_progress', 'done', 'cancelled']` e `3` repetidos em validação e defaults
Description: Os valores já definidos em `utils/helpers.py` são copiados nas rotas; prioridade padrão e limites são literais.
Impact: Mudança de regra exige várias edições e cria divergência entre validação e documentação.
Recommendation: `VALID_STATUSES`, `DEFAULT_PRIORITY`, `MIN_PRIORITY`, `MAX_PRIORITY` em `utils/constants.py`.
Refactor pattern: P-14

### [LOW] AP-16 — Duplicated "overdue" Logic
File: routes/task_routes.py:30-39,71-80 / routes/user_routes.py:171-180 / models/task.py:50-60
Signal: `if t.due_date: if t.due_date < datetime.utcnow(): ...` copiado em quatro lugares
Description: A regra de atraso está repetida em listagem, busca por id, tarefas do usuário e no model.
Impact: Uma mudança no conceito de "atrasado" exige quatro edições; os relatórios podem divergir da listagem.
Recommendation: Método único `Task.is_overdue()` e reuso nos services/relatórios.
Refactor pattern: P-14

### [LOW] AP-19 — Print-based Logging and Dead Imports
File: app.py:7 / routes/task_routes.py:7 / utils/helpers.py:4-7
Signal: `import os, sys, json, datetime` e `print(f"Task criada: {task.id} - {task.title}")`
Description: Imports não usados e `print` como log, sem nível, timestamp ou destino configurável.
Impact: Ruído visual, sugestão de responsabilidades inexistentes e nenhuma observabilidade em produção.
Recommendation: Remover imports mortos e usar `logging`/`logger.info` com campos estruturados.
Refactor pattern: P-16

### [LOW] AP-18 — Inconsistent Serialization
File: routes/task_routes.py:16-59 / routes/user_routes.py:153-180 / models/task.py:35-48
Signal: Listagem monta o dict campo a campo, `get_task` chama `t.to_dict()` e `get_user_tasks` monta outro dict menor
Description: Três contratos diferentes para a mesma entidade Task, com presença divergente de `overdue`, `user_name` e `tags`.
Impact: Clientes não sabem quais campos esperar; inclusão de novo campo exige várias edições.
Recommendation: `to_dict()` como fonte única, enriquecida apenas onde o caso de uso pedir.
Refactor pattern: P-14

## Deprecated APIs
- `Model.query.get()` → `db.session.get(Model, id)` (SQLAlchemy 2.0 / Flask-SQLAlchemy 3.x) — 12 ocorrências.
- `datetime.utcnow()` → `datetime.now(timezone.utc)` (deprecado no Python 3.12) — presente em rotas, models e seed.
- `except:` sem tipo → handlers tipados — 8 ocorrências.
- APIs não presentes, mas monitoradas pelo catálogo: `flask.ext.*`, `werkzeug.contrib.*`, `before_first_request`, `express.bodyParser()` e `new Buffer()`.

## Endpoint Inventory
- GET / — app.py:26
- GET /health — app.py:22
- GET /tasks — routes/task_routes.py:11
- GET /tasks/<int:task_id> — routes/task_routes.py:65
- POST /tasks — routes/task_routes.py:85
- PUT /tasks/<int:task_id> — routes/task_routes.py:156
- DELETE /tasks/<int:task_id> — routes/task_routes.py:225
- GET /tasks/search — routes/task_routes.py:240
- GET /tasks/stats — routes/task_routes.py:273
- GET /users — routes/user_routes.py:10
- GET /users/<int:user_id> — routes/user_routes.py:27
- POST /users — routes/user_routes.py:42
- PUT /users/<int:user_id> — routes/user_routes.py:92
- DELETE /users/<int:user_id> — routes/user_routes.py:134
- GET /users/<int:user_id>/tasks — routes/user_routes.py:153
- POST /login — routes/user_routes.py:185
- GET /reports/summary — routes/report_routes.py:12
- GET /reports/user/<int:user_id> — routes/report_routes.py:103
- GET /categories — routes/report_routes.py:157
- POST /categories — routes/report_routes.py:167
- PUT /categories/<int:cat_id> — routes/report_routes.py:190
- DELETE /categories/<int:cat_id> — routes/report_routes.py:211

================================
Total: 15 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n] → y (autorizado no pedido inicial do desafio)

================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   Node.js 20 + Express 4.18.2 (declared: express ^4.18.2, sqlite3 ^5.1.6)
Files:   3 analyzed | ~180 lines of code

## Summary
CRITICAL: 3 | HIGH: 4 | MEDIUM: 3 | LOW: 2

## Findings

### [CRITICAL] AP-02 — Hardcoded Credentials
File: src/utils.js:2-6
Signal: `dbPass: "senha_super_secreta_prod_123"` / `paymentGatewayKey: "pk_live_1234567890abcdef"`
Description: O módulo `utils.js` exporta um objeto `config` com senha de banco, chave de gateway de pagamento e usuário SMTP escritos literalmente no código.
Impact: Chave de pagamento e credenciais vazam para qualquer pessoa com acesso ao repositório; rotação exige deploy.
Recommendation: `settings.fromEnv()` lendo `process.env`, com valor obrigatório em produção e `.env.example` sem segredos.
Refactor pattern: P-01

### [CRITICAL] AP-05 — Sensitive Payment Data in Log
File: src/AppManager.js:45
Signal: ``console.log(`Processando cartão ${cc} na chave ${config.paymentGatewayKey}`)``
Description: O fluxo de checkout imprime o PAN completo e a chave do gateway a cada pagamento.
Impact: Exposição de dados de cartão em logs (PCI) e da chave de api; qualquer leitor de log pode fraudar pagamentos.
Recommendation: Log estruturado com apenas `cardLast4`; nunca logar chave, PAN, CVV ou senha.
Refactor pattern: P-09, P-16

### [CRITICAL] AP-04 — Unauthenticated Admin/Destructive Endpoints
File: src/AppManager.js:80-137
Signal: `app.get('/api/admin/financial-report', ...)` e `app.delete('/api/users/:id', ...)`
Description: Relatório financeiro e exclusão de usuário não verificam token nem perfil.
Impact: Qualquer chamador lê receita/alunos e apaga usuários, deixando dados órfãos.
Recommendation: Middleware `requireAdmin` com `X-Admin-Token` e comparação em tempo constante.
Refactor pattern: P-15

### [HIGH] AP-01 — God Class
File: src/AppManager.js:4-141
Signal: `class AppManager { constructor() ... initDb() ... setupRoutes(app) ... }`
Description: A classe única cria o banco, faz seed, registra três rotas, processa pagamento, matrícula, auditoria e cache, com callbacks aninhados de quatro níveis.
Impact: Nenhuma responsabilidade é isolada; o checkout não pode ser testado sem subir o servidor e o banco.
Recommendation: Separar em `models/` (repositórios), `services/` (checkout/relatório/gateway), `controllers/`, `views/routes.js` e `app.js` como composition root.
Refactor pattern: P-03, P-05

### [HIGH] AP-06 — Custom/Weak Cryptography
File: src/utils.js:17-23
Signal: `hash += Buffer.from(pwd).toString('base64').substring(0, 2);` repetido 10.000 vezes
Description: `badCrypto` gera um "hash" base64 truncado, sem salt e reversível; é chamado em `AppManager.js:68` com senha padrão `123456`.
Impact: Senhas podem ser recuperadas por engenharia reversa trivial.
Recommendation: `crypto.scryptSync` com salt aleatório por usuário e `timingSafeEqual` na verificação.
Refactor pattern: P-08

### [HIGH] AP-08 — Global Mutable State
File: src/utils.js:9-10
Signal: `let globalCache = {};` / `let totalRevenue = 0;`
Description: Cache e total são variáveis de módulo mutáveis e exportadas; `logAndCache` escreve em `globalCache` (AppManager.js:59) e `totalRevenue` nunca é usado.
Impact: Estado compartilhado entre requisições e acoplamento oculto; testes interferem entre si.
Recommendation: Classe `Cache` instanciada na composition root e injetada no serviço de checkout.
Refactor pattern: P-07, P-05

### [HIGH] AP-09 — Direct Dependency Creation
File: src/AppManager.js:7-10
Signal: `this.db = new sqlite3.Database(':memory:')` dentro do construtor
Description: A classe cria seu próprio banco, em vez de receber a conexão; rotas e persistência ficam no mesmo objeto.
Impact: Impossível trocar o banco por um fake em teste sem editar a classe.
Recommendation: `createApp()` cria a conexão uma vez e injeta repositórios nos services e controllers.
Refactor pattern: P-05

### [MEDIUM] AP-11 — N+1 Queries
File: src/AppManager.js:89-126
Signal: `courses.forEach(c => { this.db.all("SELECT * FROM enrollments ...") ... enrollments.forEach(... this.db.get(...)) })`
Description: Para cada curso há uma query de matrículas e, para cada matrícula, duas queries (usuário e pagamento), com contadores manuais de pendência.
Impact: Relatório com C cursos e E matrículas executa 1 + C + 2E consultas.
Recommendation: Duas queries agregadas com `LEFT JOIN` e `GROUP BY`, montando o resultado em memória.
Refactor pattern: P-06

### [MEDIUM] AP-13 — Broken Referential Integrity
File: src/AppManager.js:131-136
Signal: `this.db.run("DELETE FROM users WHERE id = ?", ...)` seguido de `res.send("Usuário deletado, mas as matrículas e pagamentos ficaram sujos no banco.")`
Description: A exclusão deixa matrículas e pagamentos órfãos e o código admite isso explicitamente na resposta.
Impact: Relatório financeiro contamina-se com registros sem usuário; integridade referencial quebrada.
Recommendation: `ON DELETE CASCADE` nas FKs e exclusão em transação.
Refactor pattern: P-13

### [MEDIUM] AP-12 — Incomplete Input Validation
File: src/AppManager.js:29-35
Signal: `if (!u || !e || !cid || !cc) return res.status(400).send("Bad Request")`
Description: `pwd` e `card` não são validados, `c_id` aceita qualquer valor e o e-mail não é verificado.
Impact: Requests malformados chegam ao banco/gateway e produzem erros 500 ou compras inválidas.
Recommendation: `validateCheckoutInput` com tipo, formato de e-mail, inteiro positivo e formato do cartão.
Refactor pattern: P-12

### [LOW] AP-18 — Cryptic Variable Names
File: src/AppManager.js:29-33
Signal: `let u = req.body.usr; let e = req.body.eml; let p = req.body.pwd; let cid = ...; let cc = ...;`
Description: Variáveis de uma ou duas letras em um fluxo sensível (checkout).
Impact: Dificulta revisão de segurança e manutenção do código.
Recommendation: `name`, `email`, `password`, `courseId`, `cardNumber`.
Refactor pattern: P-14

### [LOW] AP-17 — Magic Status Literals
File: src/AppManager.js:46-109
Signal: `let status = cc.startsWith("4") ? "PAID" : "DENIED"` e `payment.status === 'PAID'`
Description: Status de pagamento e nomes de tabelas aparecem como strings repetidas.
Impact: Mudança de vocabulário de domínio exige várias edições.
Recommendation: Constantes `STATUS_PAID` / `STATUS_DENIED` em `paymentGateway.js`.
Refactor pattern: P-14

## Deprecated APIs
- Nenhuma API deprecated detectada: Express 4.18 usa `express.json()` e `res.status(...).json(...)` corretamente; a API callback do `sqlite3@5.1.6` é suportada na versão declarada. Atenção futura: `bodyParser`, `new Buffer()`, `crypto.createCipher()` e `res.send(status, body)` (ver AP-14 no catálogo).

## Endpoint Inventory
- POST /api/checkout — src/AppManager.js:28
- GET /api/admin/financial-report — src/AppManager.js:80
- DELETE /api/users/:id — src/AppManager.js:131
- (novo, adicionado na Fase 3 para health check) GET /health — src/views/routes.js:11

================================
Total: 12 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n] → y (autorizado no pedido inicial do desafio)

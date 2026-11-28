# Referência — Catálogo de Anti-patterns (Fase 2)

Cada entrada traz: **ID**, **severidade**, **sinais de detecção** (independentes de sintaxe), **como confirmar**, **impacto** e **padrão do playbook** que corrige. Use o ID no relatório.

A severidade é determinada pelo **pior cenário plausível**, não pela contagem de linhas. Quando um mesmo arquivo apresenta vários sinais, crie um finding por anti-pattern, não um por linha.

## Escala

| Severidade | Critério |
|------------|----------|
| **CRITICAL** | Impede funcionamento correto, expõe dados sensíveis, executa comandos arbitrários ou viola completamente a separação de responsabilidades (God Class com DB + regras + rotas). |
| **HIGH** | Violação forte de MVC/SOLID, credenciais fracas ou ausência de controle de acesso que dificulta muito manutenção/testes. |
| **MEDIUM** | Duplicação, validação ausente, N+1, erro engolido, API preterida, transação faltando. |
| **LOW** | Legibilidade, nomenclatura, magic numbers, log rudimentar, imports mortos. |

---

## CRITICAL

### AP-01 — God Class / God Module
**Sinais:** arquivo com mais de ~150 linhas que contém **duas ou mais** responsabilidades entre: definição de rotas, SQL/DDL, regras de negócio, validação de request, serialização, efeitos colaterais (email/SMS/cache) e inicialização de DB. Classe com dezenas de métodos e nome genérico (`AppManager`, `Manager`, `Service`, `utils`).
**Confirmar:** listar os `def`/métodos do arquivo e classificar cada um; se cobrirem camadas diferentes, é God Module.
**Impacto:** qualquer mudança afeta todos os domínios; testes isolados são impossíveis.
**Playbook:** P-03 (split por domínio), P-04 (rotas finas), P-05 (services injetados).

### AP-02 — Credenciais hardcoded / segredos em código
**Sinais:** atribuições de `SECRET_KEY`, `password`, `passwd`, `dbPass`, `apiKey`, `paymentGatewayKey`, `smtp_password`, tokens (`pk_live_`, `sk_live_`, `ghp_`) a literais entre aspas. Também aceita strings óbvias como `admin123`, `senha123`, `123456`.
**Confirmar:** leia a linha e verifique se o valor veio de `os.getenv`/`process.env`/config por ambiente. Se veio de literal, é finding.
**Impacto:** vazamento de segredo via repositório, logs ou endpoint de health; rotação exige deploy.
**Playbook:** P-01.

### AP-03 — Injeção de SQL/NoSQL por concatenação
**Sinais:** `execute("..." + variavel)`, f-string com valor de request em query, template literal `` `SELECT ... ${x}` ``, `.where({ id: req.params.id })`? (último é seguro; não marcar). Procurar `+ str(`, `+= " AND`, `%` em string de SQL, `${}` dentro de query.
**Confirmar:** rastrear a origem da variável: se vem de `request.args`, `request.get_json()`, `req.body`, `req.params` ou de outro input externo, é CRITICAL. Concatenação com constante interna é no máximo MEDIUM.
**Impacto:** leitura/exclusão arbitrária de dados, bypass de autenticação.
**Playbook:** P-02.

### AP-04 — Endpoint administrativo/debug sem proteção
**Sinais:** rotas com `admin`, `debug`, `reset`, `/query`, `/sql`, `/metrics` sem middleware de auth, ou checagem de header/token inexistente. `app.run(debug=True)` expõe o debugger.
**Confirmar:** procurar na definição da rota e nos middlewares globais por autenticação/autorização. `DEBUG=True` em código é CRITICAL em produção.
**Impacto:** qualquer anônimo executa SQL arbitrária, apaga dados ou ganha console remoto.
**Playbook:** P-15, P-01.

### AP-05 — Dado sensível em log ou resposta
**Sinais:** `print`/`console.log` com `card`, `senha`, `password`, `token`, `secret`, `key`; `SECRET_KEY` ou hash de senha devolvido em `jsonify`/`res.json`; `to_dict()` que inclui `password`.
**Confirmar:** leia o campo serializado/logado e identifique se é segredo ou PII financeiro.
**Impacto:** exposição em logs de texto plano, compliance (PCI/LGPD) e roubo de sessão.
**Playbook:** P-09.

---

## HIGH

### AP-06 — Hash fraco/artesanal ou senha em texto puro
**Sinais:** `hashlib.md5`, `sha1`, `crypto.createHash('md5')`, base64 repetido em loop, comparação direta `senha == user.password`, `INSERT` com senha sem hash.
**Confirmar:** verificar se existe KDF com salt (bcrypt/argon2/scrypt/PBKDF2/`generate_password_hash`).
**Impacto:** hashes reversíveis; vazamento expõe credenciais reutilizadas em outros sistemas.
**Playbook:** P-08.

### AP-07 — Controller gordo / regra de negócio na rota
**Sinais:** função de rota com >30 linhas, contendo `if` de validação de domínio, `db.session.add`, `cursor.execute`, cálculo de total/estatística ou envio de notificação. Em Flask: `request`/`jsonify` em `services/`. Em Express: `res.*` dentro de repositório/model.
**Confirmar:** marcar Responsabilidades da função; se HTTP + domínio + persistência coexistem, é HIGH.
**Impacto:** regra não reutilizável, teste exige subir servidor, duplicação entre rotas.
**Playbook:** P-04, P-05.

### AP-08 — Estado global mutável
**Sinais:** `global` + atribuição, `let cache = {}` no escopo de módulo, variável de conexão compartilhada sem pool/factory, arrays de notificações em singleton.
**Confirmar:** verificar se mais de uma requisição pode escrever no mesmo objeto.
**Impacto:** acoplamento oculto, testes interferem entre si, race conditions.
**Playbook:** P-07.

### AP-09 — Acoplamento direto / ausência de injeção de dependência
**Sinais:** `new AppManager()` dentro do módulo de rotas, imports de `database` direto em classes de domínio, `require('./utils')` buscando credenciais globais, `get_db()` chamado em cada função de regra.
**Confirmar:** checar se a dependência poderia ser trocada por um fake sem editar o arquivo.
**Impacto:** impossível testar unidade; troca de banco/gateway reorganiza o código.
**Playbook:** P-05.

### AP-10 — Debug/CORS irrestrito em produção
**Sinais:** `debug=True`, `app.config['DEBUG']=True`, `CORS(app)` sem origens, `Access-Control-Allow-Origin: *`, `NODE_ENV` não usado.
**Confirmar:** verificar se valores vêm de variável de ambiente com default seguro (`False`).
**Impacto:** debugger remoto e qualquer site chamando a API com credenciais do usuário.
**Playbook:** P-01, P-15.

---

## MEDIUM

### AP-11 — Query N+1
**Sinais:** `for` / `forEach` / `.map` contendo `cursor.execute`, `db.get`, `db.all`, `Model.query.get`, `filter_by(...).first()` ou requisição HTTP. Também `len(u.tasks)` em loop (lazy loading).
**Confirmar:** contar queries em função do tamanho da coleção; se cresce linearmente, é N+1.
**Impacto:** latência e carga no banco crescem com o volume.
**Playbook:** P-06.

### AP-12 — Validação ausente ou duplicada na borda
**Sinais:** `request.get_json()` usado sem checar campos obrigatórios/tipos; mesma regra (status/categoria/priority) repetida em dois arquivos; `int(priority)` sem try; `if len(x) < 3` em mais de um lugar.
**Confirmar:** compare as regras entre criação e atualização; divergência é duplicação.
**Impacto:** requests inválidos viram 500; correções parciais geram comportamento inconsistente.
**Playbook:** P-12, P-14.

### AP-13 — Transação/rollback ausente ou integridade referencial quebrada
**Sinais:** múltiplos `INSERT`/`UPDATE` seguidos de um único `commit()` no fim sem `try/except rollback`; `DELETE FROM users` sem remover/bloquear filhos; `db.run` em callback sem transação; `ON DELETE CASCADE` ausente.
**Confirmar:** simular falha no meio da sequência e verificar se dados parciais persistem.
**Impacto:** pedido com item sem estoque debitado, usuário apagado com pagamentos órfãos.
**Playbook:** P-13.

### AP-14 — APIs deprecated / removidas
**Sinais e equivalentes modernos (detecte em qualquer projeto):**

| Biblioteca | Sinal antigo | Substituto moderno |
|------------|--------------|--------------------|
| Flask-SQLAlchemy / SQLAlchemy 2 | `Model.query.get(id)`, `query.get()` | `db.session.get(Model, id)` / `Session.get()` |
| Python 3.12+ | `datetime.utcnow()` | `datetime.now(timezone.utc)` |
| Flask 2.3+ | `flask.ext.*`, `werkzeug.contrib.*`, `@app.before_first_request` | extensões standalone / `flask_<name>` / initializers no app factory |
| Flask 2.2+ | `flask.json.JSONEncoder` | `app.json` / `DefaultJSONProvider` |
| Express 4.16+ | `express.bodyParser()`, `require('body-parser')` | `express.json()` / `express.urlencoded()` |
| Express | `res.send(status, body)` | `res.status(status).send(body)` |
| Node | `new Buffer(x)`, `crypto.createCipher(...)` | `Buffer.from(x)`, `crypto.createCipheriv(...)` |
| Node | `url.parse(str)` | `new URL(str)` |
| Node | pacote `request` (deprecado) | `fetch` / `axios` / `undici` |
| Geral | `md5`, `sha1` para senha | `argon2`, `bcrypt`, `scrypt` |
| Java 8+ | `SimpleDateFormat`, `Vector`, `Hashtable` | `java.time`, `ArrayList`, `HashMap` |

**Confirmar:** checar a versão declarada no manifesto. Se a API ainda é suportada na versão instalada, classifique como LOW (modernização); se foi removida ou é incompatível com a versão atual, classifique como HIGH.
**Impacto:** quebra em upgrade, comportamento de timezone inconsistente.
**Playbook:** P-10.

### AP-15 — Tratamento de erro amplo/duplicado
**Sinais:** `except:` (sem classe), `catch (e) {}` vazio, `try/except` idêntico em toda rota retornando `str(e)` ao cliente, `console.log("Erro")`.
**Confirmar:** contar blocos repetidos; >3 blocos iguais no mesmo módulo justifica um único finding.
**Impacto:** erros internos vazam para o cliente e não há ponto único de logging/HTTP status.
**Playbook:** P-11.

### AP-16 — Serialização/mapeamento duplicado
**Sinais:** mesmo dicionário de campos montado em duas funções (`to_dict()` e uma cópia dentro da rota), loops que repetem conversão de data/tags.
**Confirmar:** comparar chaves dos dicionários; se divergem, há risco de contrato de API inconsistente.
**Impacto:** mudança de schema exige várias edições.
**Playbook:** P-14.

---

## LOW

### AP-17 — Magic numbers e literais repetidos
**Sinais:** números ou strings de domínio direto na lógica (`0.1`, `10000`, `200`, `'pendente'`, `'PAID'`, `'#000000'`) sem constante nomeada.
**Impacto:** regra de negócio escondida; difícil de localizar e alterar.
**Playbook:** P-14.

### AP-18 — Nomenclatura pobre
**Sinais:** variáveis de uma letra (`u`, `e`, `p`, `cc`, `t`, `d`), parâmetro `id` sombreando builtin do Python, nomes como `data`, `temp`, `x` em contexto de domínio.
**Impacto:** revisão de segurança mais difícil; aumento do custo de onboarding.
**Playbook:** P-14.

### AP-19 — Log rudimentar / imports mortos
**Sinais:** `print(` ou `console.log(` como único mecanismo de log, mensagens sem nível/timestamp; imports não usados (`os`, `sys`, `json`, `math`).
**Impacto:** sem observabilidade estruturada e com ruído estático.
**Playbook:** P-16.

---

## Regras de classificação

1. **Um finding por (anti-pattern, arquivo).** Agrupe linhas em intervalo `arquivo:12-40`.
2. **CRITICAL vence HIGH:** se o mesmo código tem concatenação de SQL e N+1, reporte AP-03 como CRITICAL e AP-11 como MEDIUM separadamente.
3. **API deprecated:** sempre cite a versão encontrada no manifesto no campo `Description`.
4. **Nunca classifique como LOW** segredo, SQL injection, dado sensível ou ausência de auth.
5. **Mínimo do relatório:** 5 findings e pelo menos 1 CRITICAL/HIGH. Se a codebase parecer limpa, procure AP-14, AP-12, AP-15, AP-17 e AP-19 antes de concluir.

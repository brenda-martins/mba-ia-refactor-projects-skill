# Referência — Playbook de Refatoração (Fase 3)

Padrões concretos de transformação. Cada padrão corrige um ou mais IDs do catálogo. Use o equivalente idiomático da stack quando o exemplo for de outra linguagem — o **objetivo** é o que importa, não a sintaxe.

| Padrão | Corrige | Quando aplicar |
|--------|---------|----------------|
| P-01 | AP-02, AP-04, AP-10 | Segredos, debug e CORS hardcoded. |
| P-02 | AP-03 | SQL montado por concatenação/interpolação. |
| P-03 | AP-01 | Arquivo/classe com múltiplos domínios. |
| P-04 | AP-07 | Rota com regras de negócio. |
| P-05 | AP-09 | Dependências criadas dentro da classe/função. |
| P-06 | AP-11 | Query dentro de loop. |
| P-07 | AP-08 | Cache/estado global mutável. |
| P-08 | AP-06 | MD5/SHA1/base64/plaintext para senha. |
| P-09 | AP-05 | Segredo ou PII em log/resposta. |
| P-10 | AP-14 | API deprecated/removida. |
| P-11 | AP-15 | `try/except` repetido em cada rota. |
| P-12 | AP-12 | Validação ausente/inconsistente. |
| P-13 | AP-13 | Escrita multi-step sem transação. |
| P-14 | AP-16, AP-17, AP-18 | Duplicação, magic numbers, nomes pobres. |
| P-15 | AP-04 | Endpoint admin/debug sem proteção. |
| P-16 | AP-19 | `print`/`console.log` como log. |
| P-17 | AP-06/AP-05 | Token fake ou sem assinatura. |

---

## P-01 — Configuração por ambiente

**Antes (Python):**
```python
app.config["SECRET_KEY"] = "minha-chave-super-secreta-123"
app.config["DEBUG"] = True
CORS(app)
```

**Depois:**
```python
# config/settings.py
import os

class Settings:
    def __init__(self, secret_key: str, database_url: str, debug: bool, cors_origins: list):
        self.secret_key = secret_key
        self.database_url = database_url
        self.debug = debug
        self.cors_origins = cors_origins

    @classmethod
    def from_env(cls):
        secret = os.getenv("APP_SECRET_KEY")
        if not secret and os.getenv("APP_ENV") == "production":
            raise RuntimeError("APP_SECRET_KEY é obrigatório em produção")
        return cls(
            secret_key=secret or secrets.token_hex(32),
            database_url=os.getenv("DATABASE_URL", "sqlite:///loja.db"),
            debug=os.getenv("APP_DEBUG", "0") == "1",
            cors_origins=[o for o in os.getenv("CORS_ORIGINS", "").split(",") if o],
        )
```
```python
# app.py
settings = Settings.from_env()
app.config["SECRET_KEY"] = settings.secret_key
app.config["DEBUG"] = settings.debug
CORS(app, origins=settings.cors_origins)  # lista (pode ser vazia)
```

**Antes (Node):** `const config = { dbPass: "senha_super_secreta_prod_123", port: 3000 };`

**Depois:**
```js
// src/config/settings.js
require('dotenv').config();
function fromEnv() {
  const port = Number(process.env.PORT || 3000);
  return Object.freeze({
    port,
    dbUser: process.env.DB_USER || null,
    dbPass: process.env.DB_PASS || null,
    paymentGatewayKey: process.env.PAYMENT_GATEWAY_KEY || null,
    smtpUser: process.env.SMTP_USER || null,
  });
}
module.exports = { fromEnv };
```
> `.env.example` com nomes de variáveis e valores vazios; nunca commite `.env`.

---

## P-02 — Queries parametrizadas

**Antes:**
```python
cursor.execute("SELECT * FROM produtos WHERE id = " + str(product_id))
cursor.execute("INSERT INTO produtos (nome) VALUES ('" + nome + "')")
query = "SELECT * FROM produtos WHERE nome LIKE '%" + termo + "%'"
```

**Depois:**
```python
cursor.execute("SELECT * FROM produtos WHERE id = ?", (product_id,))
cursor.execute("INSERT INTO produtos (nome) VALUES (?)", (nome,))
cursor.execute(
    "SELECT * FROM produtos WHERE nome LIKE ? OR descricao LIKE ?",
    (f"%{termo}%", f"%{termo}%"),
)
```

**Node — antes:** `` db.get(`SELECT * FROM courses WHERE id = ${cid}`, cb) ``

**Node — depois:**
```js
db.get('SELECT * FROM courses WHERE id = ? AND active = 1', [courseId], callback);
```
Use placeholders do driver (`?` para sqlite/mysql, `$1` para postgres). Nunca interpole valor externo — nem depois de "validar".

---

## P-03 — Quebrar God Module por domínio

**Antes:** `models.py` com 314 linhas contendo produtos, usuários, pedidos, relatório, seeds e `get_db()`.

**Depois:**
```
models/
├── produto_model.py   # ProdutoRepository: CRUD de produtos
├── usuario_model.py   # UsuarioRepository: CRUD + credenciais
├── pedido_model.py    # PedidoRepository: pedidos/itens + agregados
└── base.py            # mapeamento de row → dict, helpers comuns
```
```python
# models/pedido_model.py
class PedidoRepository:
    def __init__(self, db):
        self._db = db

    def listar_por_usuario(self, usuario_id):
        ...
```
Regra: um repositório por agregado; nada de `import models` genérico. Se um arquivo ainda passar de ~200 linhas, procure outra responsabilidade para extrair.

**Node:** o mesmo vale para `AppManager.js` → `models/user.js`, `models/course.js`, `services/checkoutService.js`, `views/routes.js`.

---

## P-04 — Rotas finas / controller como orquestrador

**Antes (rota com regra):**
```python
@bp.route('/pedidos', methods=['POST'])
def criar_pedido():
    dados = request.get_json()
    if not dados.get('itens'):
        return jsonify({'erro': 'Pedido deve ter itens'}), 400
    resultado = models.criar_pedido(dados['usuario_id'], dados['itens'])
    print("ENVIANDO EMAIL...")
    return jsonify(resultado), 201
```

**Depois:**
```python
# controllers/pedido_controller.py
class PedidoController:
    def __init__(self, pedido_service, notifier):
        self._service = pedido_service
        self._notifier = notifier

    def criar(self, usuario_id, itens):
        pedido = self._service.criar_pedido(usuario_id, itens)
        self._notifier.pedido_criado(pedido)
        return pedido

# views/routes.py
@bp.route('/pedidos', methods=['POST'])
def criar_pedido():
    payload = request.get_json(silent=True) or {}
    if not payload.get('itens'):
        raise ApiError('Pedido deve ter pelo menos 1 item', 400)
    pedido = pedido_controller.criar(payload['usuario_id'], payload['itens'])
    return jsonify({'dados': pedido, 'sucesso': True}), 201
```
A rota agora só converte HTTP ↔ domínio; decisões de negócio ficam no service/controller.

---

## P-05 — Injeção de dependência

**Antes (Node):**
```js
const db = new sqlite3.Database(':memory:');
const { config } = require('./utils');
class CheckoutService {
  constructor() { this.db = new sqlite3.Database(':memory:'); }
}
```

**Depois:**
```js
// services/checkoutService.js
class CheckoutService {
  constructor({ courseRepository, userRepository, paymentGateway, notifier }) {
    this.courses = courseRepository;
    this.users = userRepository;
    this.gateway = paymentGateway;
    this.notifier = notifier;
  }
  async executar(input) { /* ... */ }
}

// app.js — composition root
const db = createConnection(settings);
const checkoutService = new CheckoutService({
  courseRepository: new CourseRepository(db),
  userRepository: new UserRepository(db),
  paymentGateway: new PaymentGateway(settings.paymentGatewayKey),
  notifier: new Notifier(settings),
});
```
Agora um teste pode passar repositórios falsos sem abrir banco.

---

## P-06 — N+1 → JOIN / eager loading

**Antes (Python):**
```python
for pedido in pedidos:
    itens = cursor2.execute("SELECT * FROM itens_pedido WHERE pedido_id = ?", (pedido["id"],))
    for item in itens:
        prod = cursor3.execute("SELECT nome FROM produtos WHERE id = ?", (item["produto_id"],)).fetchone()
```

**Depois (SQL puro):**
```sql
SELECT p.id, p.status, p.total,
       i.produto_id, pr.nome AS produto_nome, i.quantidade, i.preco_unitario
FROM pedidos p
LEFT JOIN itens_pedido i ON i.pedido_id = p.id
LEFT JOIN produtos pr ON pr.id = i.produto_id
ORDER BY p.id
```
```python
def listar_com_itens(self):
    rows = self._db.execute(JOINT_QUERY).fetchall()
    pedidos = {}
    for row in rows:
        pedido = pedidos.setdefault(row["id"], {...,"itens": []})
        if row["produto_id"] is not None:
            pedido["itens"].append({...})
    return list(pedidos.values())
```

**SQLAlchemy — antes:** `User.query.get(t.user_id)` dentro de `for t in tasks`.

**Depois:**
```python
from sqlalchemy.orm import joinedload
tasks = db.session.query(Task).options(joinedload(Task.user), joinedload(Task.category)).all()
```
Para agregações, prefira `func.count()` + `GROUP BY` a buscar todas as linhas e contar em Python.

---

## P-07 — Estado global → instância injetada

**Antes (Node):**
```js
let globalCache = {};
let totalRevenue = 0;
function logAndCache(key, data) { globalCache[key] = data; }
```

**Depois:**
```js
// utils/cache.js
class Cache {
  constructor() { this._store = new Map(); }
  set(key, value) { this._store.set(key, value); }
  get(key) { return this._store.get(key); }
}
module.exports = { Cache };
```
```js
// app.js
const cache = new Cache();
const checkoutController = new CheckoutController({ checkoutService, cache });
```
Em Python, substitua `global db_connection` por `Database(settings)` com `get_connection()`; se usar SQLite com Flask, `g` + `teardown_appcontext` é adequado.

---

## P-08 — Hash de senha forte

**Antes (Python):** `hashlib.md5(pwd.encode()).hexdigest()` ou coluna `senha` em texto puro.

**Depois:**
```python
from werkzeug.security import generate_password_hash, check_password_hash

def set_password(self, password: str) -> None:
    self.password_hash = generate_password_hash(password)  # scrypt por padrão

def check_password(self, password: str) -> bool:
    return check_password_hash(self.password_hash, password)
```
Renomeie a coluna para `password_hash` quando possível; se precisar migrar dados legados, faça **rehash no primeiro login válido** e nunca exponha o valor antigo.

**Antes (Node):** loop de base64.

**Depois:**
```js
const crypto = require('crypto');
const KEYLEN = 64;
function hashPassword(password) {
  const salt = crypto.randomBytes(16).toString('hex');
  const hash = crypto.scryptSync(password, salt, KEYLEN).toString('hex');
  return `${salt}:${hash}`;
}
function verifyPassword(password, stored) {
  const [salt, key] = stored.split(':');
  const candidate = crypto.scryptSync(password, salt, KEYLEN);
  const expected = Buffer.from(key, 'hex');
  return candidate.length === expected.length && crypto.timingSafeEqual(candidate, expected);
}
```

---

## P-09 — Remover dado sensível de log e resposta

**Antes:** `console.log(\`Processando cartão ${cc} na chave ${config.paymentGatewayKey}\`)` e `jsonify(user.to_dict())` com `password`.

**Depois:**
```js
logger.info('checkout.iniciado', { courseId, cardLast4: card.slice(-4) });
```
```python
def to_dict(self):
    return {'id': self.id, 'name': self.name, 'email': self.email,
            'role': self.role, 'active': self.active}
```
Nunca logar PAN, CVV, token de gateway, `SECRET_KEY` ou hash de senha. Em `/health`, devolver apenas `status`, `database`, `counts`, `version`.

---

## P-10 — Substituir API deprecated

**Antes:** `Task.query.get(task_id)`, `datetime.utcnow()`, `express.bodyParser()`, `new Buffer(x)`.

**Depois:**
```python
task = db.session.get(Task, task_id)
now = datetime.now(timezone.utc)          # ou helper utcnow() para colunas naive
```
```js
app.use(express.json());
const buf = Buffer.from(value);
res.status(400).json({ error: '...' });
```
Ao trocar `datetime.utcnow()` em colunas `DateTime` sem timezone, normalize: `datetime.now(timezone.utc).replace(tzinfo=None)` para não comparar datas aware com naive.

---

## P-11 — Error handler centralizado

**Antes:** 20 blocos `except Exception as e: return jsonify({"erro": str(e)}), 500`.

**Depois:**
```python
# middlewares/error_handler.py
class ApiError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.message = message
        self.status = status

def register_error_handlers(app):
    @app.errorhandler(ApiError)
    def handle_api_error(error):
        return jsonify({'erro': error.message, 'sucesso': False}), error.status

    @app.errorhandler(Exception)
    def handle_unexpected(error):
        app.logger.exception('erro não tratado')
        return jsonify({'erro': 'Erro interno', 'sucesso': False}), 500
```
```js
// middlewares/errorHandler.js
function errorHandler(err, req, res, next) {
  const status = err.status || 500;
  if (status >= 500) console.error(err);
  res.status(status).json({ error: status >= 500 ? 'Erro interno' : err.message });
}
```
Lance `ApiError` nas camadas internas; `next(err)` no Express.

---

## P-12 — Validação única na borda

**Antes:** `if 'preco' not in dados`, `if preco < 0`, `len(nome) > 200` repetidos em criar/atualizar.

**Depois:**
```python
# schemas/produto_schema.py
def validar_produto(payload, parcial=False):
    errors = []
    if not parcial or 'nome' in payload:
        nome = payload.get('nome', '')
        if not 2 <= len(nome) <= 200:
            errors.append('Nome deve ter entre 2 e 200 caracteres')
    if not parcial or 'preco' in payload:
        try:
            if float(payload.get('preco', -1)) < 0:
                errors.append('Preço não pode ser negativo')
        except (TypeError, ValueError):
            errors.append('Preço inválido')
    if errors:
        raise ApiError('; '.join(errors), 400)
    return payload
```
Chame `validar_produto(payload, parcial=True)` no PUT e `parcial=False` no POST. Em Node use um schema (Joi/Zod) ou uma função `validateCheckoutInput` equivalente.

---

## P-13 — Transação e integridade referencial

**Antes:** vários `INSERT`, `commit()` só no fim, sem rollback; `DELETE FROM users` deixa filhos órfãos.

**Depois (sqlite3):**
```python
try:
    db.execute("BEGIN")
    pedido_id = db.execute("INSERT INTO pedidos ...", (...)).lastrowid
    for item in itens:
        db.execute("INSERT INTO itens_pedido ...", (pedido_id, ...))
        db.execute("UPDATE produtos SET estoque = estoque - ? WHERE id = ?", (...))
    db.commit()
except Exception:
    db.rollback()
    raise
```
**Depois (DDL):** `FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE` e `PRAGMA foreign_keys = ON`. Em SQLAlchemy, `db.session.rollback()` no handler e `cascade='all, delete-orphan'` no relacionamento.

---

## P-14 — Constantes, nomes e serialização única

**Antes:** `[(...)]` com `"status": "aprovado"`, `if faturamento > 10000: desconto = faturamento * 0.1`, `u`, `e`, `cc`.

**Depois:**
```python
STATUS_PENDENTE = 'pendente'
STATUS_APROVADO = 'aprovado'
LIMIARES_DESCONTO = ((10000, 0.10), (5000, 0.05), (1000, 0.02))

def calcular_desconto(faturamento):
    return next((faturamento * taxa for limite, taxa in LIMIARES_DESCONTO
                 if faturamento > limite), 0.0)
```
Renomeie `u → user`, `e → email`, `cc → card_number`, `id → product_id` (evite sombrear `id` do Python). Unifique `to_dict()` como única fonte de serialização; rotas devem chamá-lo em vez de reconstruir dicionários.

---

## P-15 — Proteger ou desativar endpoint administrativo

**Antes:** rota `/admin/reset-db` e `/admin/query` pública.

**Depois (mantém a rota, remove o risco):**
```python
@admin_bp.post('/admin/reset-db')
def reset_database():
    token = request.headers.get('X-Admin-Token')
    if not settings.admin_token or not secrets.compare_digest(token, settings.admin_token):
        raise ApiError('Endpoint desativado', 403)
    ...
```
```python
@admin_bp.post('/admin/query')
def executar_query():
    raise ApiError('Execução de SQL arbitrária foi desativada', 403)
```
Em Node, use middleware `requireAdmin` antes do handler. O endpoint continua "respondendo" (403), mas deixa de ser vetor de ataque. Documente a mudança de status no resumo da Fase 3.

---

## P-16 — Log estruturado

**Antes:** `print("ERRO: " + str(e))`, `console.log('[LOG] ...')`.

**Depois:**
```python
logger = logging.getLogger(__name__)
logger.info('produto.listado', extra={'total': len(produtos)})
logger.exception('pedido.criacao.falhou')
```
```js
const logger = {
  info: (event, meta = {}) => console.log(JSON.stringify({ level: 'info', event, ...meta })),
  error: (event, meta = {}) => console.error(JSON.stringify({ level: 'error', event, ...meta })),
};
```
Nunca inclua segredos no `meta`.

---

## P-17 — Token fake → token assinado

**Antes:** `'fake-jwt-token-' + str(user.id)`.

**Depois (sem dependência nova, Flask já traz itsdangerous):**
```python
from itsdangerous import URLSafeTimedSerializer

serializer = URLSafeTimedSerializer(settings.secret_key)
token = serializer.dumps({'sub': user.id, 'role': user.role})

# validação
data = serializer.loads(token, max_age=3600)
```
Em Node, use `jsonwebtoken.sign(payload, process.env.JWT_SECRET, { expiresIn: '1h' })`. Nunca aceite token construído pelo próprio cliente.

---

## Ordem recomendada de aplicação

1. P-01 (config) → 2. P-02/P-08/P-09/P-15 (segurança) → 3. P-03 (models) → 4. P-06 (performance) → 5. P-05/P-04 (controllers/services) → 6. P-10/P-11/P-12 (modernização e erro) → 7. P-13/P-14/P-16/P-17 (qualidade) → validação completa.

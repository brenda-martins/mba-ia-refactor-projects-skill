# Referência — Guidelines de Arquitetura MVC Alvo (Fase 3)

Estas regras são a definição de " pronto" da refatoração. Aplique com os idiomas da stack detectada; os nomes de diretório abaixo são uma convenção, não uma imposição — o importante é a responsabilidade de cada camada.

## 1. Camadas

| Camada | Nome sugerido | Responsabilidade | **Não** deve fazer |
|--------|---------------|------------------|--------------------|
| **Config** | `config/settings.py`, `src/config/` | Ler ambiente, validar variáveis obrigatórias, expor valores imutáveis. | Conter segredo literal ou lógica de domínio. |
| **Models** | `models/`, `entities/`, `repositories/` | Entidades, mapeamento de tabela/coleção, queries parametrizadas, serialização de domínio. | Importar `request`/`res`, formatar HTTP, chamar gateway de pagamento. |
| **Services (opcional, recomendado)** | `services/`, `usecases/` | Regras de negócio que atravessam entidades (total de pedido, relatório, notificação). | Conhecer status HTTP ou JSON de resposta. |
| **Controllers** | `controllers/` | Orquestrar caso de uso: receber dados já validados, chamar service/model, tratar erro de domínio, devolver dado de domínio. | Montar `jsonify`/`res.json`, ler `request` diretamente, escrever SQL. |
| **Views / Routes** | `views/`, `routes/`, `routers/` | Interpretar HTTP (params, body, headers), chamar controller, serializar resposta, definir status code. | Calcular regras de negócio ou persistir. |
| **Middlewares** | `middlewares/` | Erro centralizado, autenticação/autorização, logging, CORS. | Conter regra de negócio específica de um domínio. |
| **Entry point** | `app.py`, `server.js` | Composition root: instanciar config, DB, repositórios, services, registrar rotas e middlewares, iniciar servidor. | Conter regra de domínio ou SQL. |

## 2. Regra de dependência

```
Views/Routes  →  Controllers  →  Services  →  Models/Repositories
        ↓              ↓              ↓
     Middlewares   Config (injetado em todas as camadas)
```

- Models **nunca** importam framework HTTP.
- Controllers recebem dependências por parâmetro/construtor (P-05).
- Uma exceção controlada por camada (`ApiError`, `DomainError`) atravessa as camadas e é convertida em HTTP apenas no middleware de erro.
- Para projetos pequenos, `services/` pode ser omitido: o controller concentra o fluxo e o model concentra persistência. Nunca omita a separação entre rotas e regras.

## 3. Estruturas alvo por stack

### Python / Flask

```
<projeto>/
├── app.py                      # composition root (app factory ou app + register)
├── config/
│   └── settings.py             # Config.from_env()
├── database.py                 # extensão/fábrica de conexão, sem segredo
├── models/
│   ├── user_model.py
│   └── order_model.py
├── services/
│   └── order_service.py
├── controllers/
│   └── order_controller.py
├── views/
│   └── routes.py               # Blueprints
├── middlewares/
│   └── error_handler.py
└── requirements.txt
```

Convenções:
- `Config.from_env()` com valores padrão seguros (`debug=False`); `SECRET_KEY` obrigatória em produção.
- Blueprints registrados no entry point; `url_prefix` quando fizer sentido, mas **preserve os paths públicos**.
- `db.session.get(Model, id)` em vez de `Model.query.get(id)`.
- `datetime.now(timezone.utc)` (ou helper `utcnow()` normalizado para UTC naive quando o banco usa `DateTime` sem timezone).

### Node / Express

```
<projeto>/
├── src/
│   ├── app.js                  # composition root
│   ├── config/settings.js      # fromEnv()
│   ├── database/connection.js
│   ├── models/{user,course,order}.js
│   ├── services/{checkout,payment,report}.js
│   ├── controllers/{checkout,report,user}.js
│   ├── views/routes.js         # Router()
│   ├── middlewares/errorHandler.js
│   └── utils/{logger,cache,crypto}.js
└── package.json
```

Convenções:
- CommonJS ou ESM: mantenha o estilo existente; não misture.
- `async/await` com `promisify` para drivers callback-based; erros passados para `next(err)`.
- `express.json()` (não `bodyParser`).
- `res.status(código).json(...)`; nunca `res.send(status, body)`.
- `crypto.scrypt`/`bcrypt` com salt por usuário; nunca base64 repetido.

### Outras stacks

Aplique o mesmo mapa: manifesto → config, entidade/ORM → models, caso de uso → services, orquestração → controllers, rota/serialização → views, filtros/interceptadores → middlewares, `main()` → entry point.

## 4. Preservação de comportamento (checklist antes de mexer no código)

1. Liste **todos** os endpoints (método + path + arquivo:linha) na Fase 1.
2. Para cada endpoint, anote: status de sucesso, status de erro, chaves principais do payload.
3. Depois da refatoração, dispare uma requisição para cada item do inventário.
4. Mudanças de contrato só são aceitas quando corrigem um finding de segurança; liste cada uma no resumo final.

Exemplos de mudança aceitável e documentável:
- `/health` deixa de devolver `secret_key`, `debug` e `db_path`.
- `/admin/query` continua registrado, mas responde `403` com mensagem "endpoint desativado" (ou exige token de admin).
- `to_dict()` de usuário deixa de incluir `password`/hash.

## 5. Baseline de segurança obrigatório

- [ ] Nenhum segredo no código; todos vêm de ambiente/config criptografada.
- [ ] `debug=False` por padrão; ativável apenas por variável de ambiente.
- [ ] Todas as queries com placeholder/parâmetro — zero concatenação com input.
- [ ] Senhas com KDF salted e comparação em tempo constante.
- [ ] Nenhum dado sensível (senha, token, cartão completo) em log ou resposta.
- [ ] Rotas administrativas protegidas por token/perfil; rotas perigosas desativadas por padrão.
- [ ] Erros internos não são devolvidos ao cliente; middleware centralizado.
- [ ] Operações multi-write em transação com rollback.
- [ ] Integrity referencial em cascata ou bloqueio explícito.

## 6. Estrutura "pronta para a próxima fase"

Ao terminar uma refatoração, o projeto deve estar:

- executável com o mesmo comando de antes (`npm start`, `python app.py`, ...);
- com o mesmo arquivo de dependências atualizado apenas se uma nova lib **necessária** foi introduzida (justifique no resumo);
- sem arquivos duplicados das versões antigos (não deixe `AppManager.js` antigo convivendo com o novo — a menos que seja um shim de compatibilidade documentado);
- com a skill copiada intacta em `.claude/skills/refactor-arch/` (quando aplicável ao desafio);
- com os endpoints validados e o resultado registrado.

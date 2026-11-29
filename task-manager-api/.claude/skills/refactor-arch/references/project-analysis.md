# Referência — Análise de Projeto (Fase 1)

Este documento dá heurísticas **independentes de tecnologia** para descrever uma codebase antes de auditá-la. Aplique na ordem abaixo e pare no primeiro sinal conclusivo de cada categoria.

## 1. Inventário

Liste arquivos recursivamente, exceto:

```
.git/ node_modules/ __pycache__/ .venv/ venv/ dist/ build/ target/ vendor/
*.lock (use apenas para versões) .claude/skills/
```

Considere "arquivo-fonte" apenas arquivos de código: `.py .js .ts .jsx .tsx .go .java .kt .cs .rb .php .rs .c .cpp .sql` e equivalentes. Exclua docs, scripts de seed e testes da contagem principal, mas mencione-os separadamente se existirem.

Conte linhas com `wc -l` (ou equivalente) e arredonde: `~L LOC`.

## 2. Linguagem

| Sinal | Conclusão |
|-------|-----------|
| `requirements.txt`, `pyproject.toml`, `setup.py`, `Pipfile`, `*.py` | Python |
| `package.json`, `package-lock.json`, `yarn.lock`, `pnpm-lock.yaml`, `*.js`, `*.ts` | JavaScript/TypeScript (Node) |
| `go.mod`, `*.go` | Go |
| `pom.xml`, `build.gradle`, `*.java` | Java/JVM |
| `*.csproj`, `*.cs` | C#/.NET |
| `Gemfile`, `*.rb` | Ruby |
| `composer.json`, `*.php` | PHP |
| `Cargo.toml`, `*.rs` | Rust |

Se houver mais de um manifesto, compile uma linha: `Python + Node.js (monorepo)`.

## 3. Framework e versão

Procure imports/includes e manifestos:

| Ecossistema | Sinal no código | Framework | Onde buscar versão |
|-------------|-----------------|-----------|--------------------|
| Python | `from flask import`, `Flask(` | Flask | `requirements.txt`, `pyproject.toml` |
| Python | `from fastapi import`, `FastAPI(` | FastAPI | manifesto |
| Python | `from django...`, `settings.py` | Django | manifesto |
| Node | `require('express')`, `express()` | Express | `package.json` / lockfile |
| Node | `@nestjs/core` | NestJS | `package.json` |
| Node | `koa()` | Koa | `package.json` |
| Java | `spring-boot` em POM | Spring Boot | `pom.xml` |
| Go | `gin.Default()` | Gin | `go.mod` |
| Ruby | `Rails.application` | Rails | `Gemfile.lock` |
| C# | `WebApplication.CreateBuilder` | ASP.NET Core | `.csproj` |

Se a versão não estiver declarada, escreva `versão não declarada` — nunca inventar.

## 4. Dependências relevantes

Liste apenas o que muda a análise arquitetural: ORM/query builder, driver de banco, validação, auth, CORS, serialization, logger, cliente HTTP. Exemplo: `flask-cors`, `flask-sqlalchemy`, `sqlite3`, `express`, `body-parser`.

## 5. Banco de dados

Sinais, em ordem de confiança:

1. String de conexão/DSN: `sqlite:///`, `postgres://`, `mysql://`, `mongodb://`.
2. DDL: `CREATE TABLE`, `db.create_all()`, migrations (`alembic/`, `migrations/`).
3. ORM: `db.Model`, `SQLAlchemy(`, `sequelize.define`, `mongoose.model`, `EntityFramework`.
4. Extensões de arquivo: `*.db`, `*.sqlite`, `*.sqlite3`.
5. Nome de variável: `db`, `conn`, `pool`, `client`.

Reporte o tipo (SQLite/PostgreSQL/etc.) e as **tabelas/coleções** encontradas, separadas por vírgula. Se não houver banco, escreva `none detected`.

## 6. Domínio

Infera a partir de nomes de tabelas, entidades, rotas e casos de uso. Não copie nomes de variáveis crípticas (`u`, `e`, `cc`); traduza para o negócio:

- `produtos, pedidos, usuarios` + rotas `/checkout` → "API de e-commerce com catálogo, pedidos e checkout".
- `tasks, users, categories` + `/reports/summary` → "API de Task Manager com tarefas, usuários, categorias e relatórios".

Escreva uma frase curta com o domínio e os principais agregados.

## 7. Arquitetura atual

Classifique com base na distribuição de responsabilidades, **não apenas em pastas**:

| Classificação | Critério |
|---------------|----------|
| `Monolítica — tudo em N arquivos, sem separação de camadas` | Um único arquivo concentra rotas + SQL + regras, ou há poucos arquivos com responsabilidades misturadas. |
| `Camadas parciais — pastas de models/routes/services existem, mas a lógica está nas rotas` | Diretórios sugerem camadas, porém controllers/services estão vazios ou ausentes. |
| `Em camadas — controllers e services com responsabilidades separadas` | Rotas delegam a controllers, que delegam a services/repositórios. |
| `Hexagonal/Clean` | Ports e adapters explícitos, domínio sem dependência de framework. |

Anexe a evidência: "rotas em `app.py:11-30`, SQL em `models.py:1-314`".

## 8. APIs deprecated (sinal preliminar)

Mesmo na Fase 1, registre sinais óbvios para investigar na Fase 2:

- `datetime.utcnow()`, `Model.query.get()`, `flask.ext.*`, `werkzeug.contrib.*` (Python);
- `bodyParser`, `new Buffer(`, `crypto.createCipher(`, `res.send(status, body)`, `url.parse(` (Node);
- `"md5"`, `"sha1"` usados como hash de senha (qualquer stack).

## 9. Template obrigatório do resumo

```
================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      <linguagem>
Framework:     <framework> <versão ou "versão não declarada">
Dependencies:  <deps relevantes, separadas por vírgula>
Domain:        <frase de domínio>
Architecture:  <classificação + evidência curta>
Source files:  <N> files analyzed (~<L> LOC)
DB tables:     <tabelas/coleções>
Endpoints:     <N> (inventário: METHOD /path — arquivo:linha, ...)
================================
```

## 10. Exemplo preenchido (projeto 1)

```
================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      Python
Framework:     Flask 3.x
Dependencies:  flask-cors, sqlite3 (stdlib)
Domain:        API de e-commerce — produtos, usuários, pedidos e relatório de vendas
Architecture:  Monolítica — SQL em models.py, regras e validação em controllers.py,
               rotas em app.py; sem controllers por domínio nem camada de serviços
Source files:  4 files analyzed (~780 LOC)
DB tables:     produtos, usuarios, pedidos, itens_pedido
Endpoints:     17 (inventário capturado para validação)
================================
```

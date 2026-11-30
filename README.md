# Criação de Skills — Refatoração Arquitetural Automatizada

Este repositório contém a entrega do desafio de criação da skill **`refactor-arch`**: uma skill agnóstica de tecnologia que analisa, audita e refatora projetos legados para o padrão MVC.

> O enunciado original foi preservado em [`docs/enunciado.md`](docs/enunciado.md).

## Índice

- [A) Análise Manual](#a-análise-manual)
- [B) Construção da Skill](#b-construção-da-skill)
- [C) Resultados](#c-resultados)
- [D) Como Executar](#d-como-executar)
- [Histórico de fases e PRs](#histórico-de-fases-e-prs)

---

## A) Análise Manual

Antes de escrever a skill, li os três projetos e cataloguei os problemas que ela precisa detectar. A numeração de linhas abaixo refere-se ao código **original** (anterior à refatoração), para que sirva como referência da Fase 2 da skill.

A escala de severidade segue o enunciado:

- **CRITICAL** — falha de segurança, exposição de dados ou violação total da separação de responsabilidades.
- **HIGH** — violação forte de MVC/SOLID que dificulta manutenção e testes.
- **MEDIUM** — duplicação, validação ausente ou problema moderado de performance.
- **LOW** — legibilidade, nomenclatura e números mágicos.

### Projeto 1 — `code-smells-project/` (Python + Flask, e-commerce)

Stack detectada: Python, Flask 3.x, `flask-cors`, SQLite (`loja.db`). Domínio: produtos, usuários, pedidos e relatório de vendas. Arquitetura original: monolito em 4 arquivos.

| # | Severidade | Local (arquivo:linha) | Problema | Por que é relevante |
|---|------------|-----------------------|----------|---------------------|
| 1.1 | **CRITICAL** | `models.py:28`, `models.py:48-50`, `models.py:57-61`, `models.py:109-111`, `models.py:126-129`, `models.py:279-281`, `models.py:289-299` | SQL montado por concatenação de strings (`"..." + str(id)`, `LIKE '%" + termo + "%'`). | Qualquer parâmetro de request pode injetar SQL e destruir/ler o banco inteiro. É o achado de maior impacto do projeto. |
| 1.2 | **CRITICAL** | `app.py:7-8`, `controllers.py:289` | `SECRET_KEY` e `DEBUG=True` hardcoded; a chave ainda é devolvida em `/health`. | Vaza segredo de sessão em produção e habilita o debugger remoto. Exige configuração por ambiente e remoção do vazamento. |
| 1.3 | **CRITICAL** | `app.py:47-57`, `app.py:59-78` | `/admin/reset-db` e `/admin/query` sem autenticação; o segundo executa SQL arbitrária enviada pelo cliente. | Qualquer anônimo pode apagar o banco ou executar consultas livres — negação de serviço e exfiltração. |
| 1.4 | **HIGH** | `models.py:1-314`, `controllers.py:1-292` | "God module": quatro domínios, queries, regras de negócio, validação e notificações misturados; controllers também fazem validação e persistência. | Impossível testar um domínio isoladamente; uma alteração em pedidos afeta produtos. É o anti-pattern que justifica a refatoração MVC. |
| 1.5 | **MEDIUM** | `models.py:187-199`, `models.py:219-231` | Queries N+1: para cada pedido, consulta itens e depois consulta o nome de cada produto. | Com 1.000 pedidos há milhares de idas ao banco; a latência cresce linearmente. |
| 1.6 | **MEDIUM** | `database.py:76-79`, `models.py:105-120` | Senhas armazenadas e comparadas em texto puro. | Um vazamento do SQLite expõe todas as credenciais dos usuários. |
| 1.7 | **MEDIUM** | `controllers.py:30-54` vs `controllers.py:74-91`; `models.py:12-21` vs `models.py:304-313` | Validação e mapeamento de produto duplicados em criação/edição e listagem/busca. | Correções de regra de negócio precisam ser feitas em dois lugares; gera divergência de comportamento. |
| 1.8 | **LOW** | `controllers.py:52`, `controllers.py:242`, `models.py:256-262` | Listas de categorias/status e limiares de desconto espalhados como literais ("magic numbers"). | Regras de negócio mudam e ninguém sabe onde alterar; fácil esquecer uma ocorrência. |
| 1.9 | **LOW** | `controllers.py:8`, `controllers.py:57`, `controllers.py:208-210`, `app.py:56` | `print()` usado como log, inclusive dados de negócio e resets. | Sem nível, timestamp ou destino configurável; impossível auditar em produção. |

**Prioridade para a skill:** achados 1.1–1.4 devem ser CRITICAL/HIGH; 1.5–1.7 MEDIUM; 1.8–1.9 LOW.

### Projeto 2 — `ecommerce-api-legacy/` (Node.js + Express, LMS/checkout)

Stack detectada: Node.js, Express 4, `sqlite3` em memória. Domínio: cursos, usuários, matrículas, pagamentos e relatório financeiro. Arquitetura original: `AppManager` único com rotas, DB e regras de negócio.

| # | Severidade | Local (arquivo:linha) | Problema | Por que é relevante |
|---|------------|-----------------------|----------|---------------------|
| 2.1 | **CRITICAL** | `src/utils.js:2-6` | Credenciais hardcoded (`dbPass`, `paymentGatewayKey`, `smtpUser`). | Chave de gateway de pagamento em código-fonte permite fraude e é vazada em qualquer fork do repositório. |
| 2.2 | **CRITICAL** | `src/AppManager.js:45` | Número completo do cartão impresso no log. | Dado de pagamento sensível em log é violação de compliance (PCI) e facilita roubo de cartão. |
| 2.3 | **HIGH** | `src/AppManager.js:4-141` | God Class: construção de DB, seed, três rotas, pagamento, matrícula, auditoria e cache na mesma classe, com pirâmide de callbacks. | Nenhuma responsabilidade é isolada; fluxo de checkout impossível de testar sem subir a aplicação. |
| 2.4 | **HIGH** | `src/utils.js:17-23`, `src/AppManager.js:68` | Criptografia artesanal (base64 repetido) e senha padrão `"123456"`. | Hash reversível e previsível; credenciais podem ser recuperadas trivialmente. |
| 2.5 | **HIGH** | `src/AppManager.js:80-129`, `src/AppManager.js:131-137` | Relatório financeiro e exclusão de usuário sem autenticação/autorização. | Qualquer chamador lê receita e dados de alunos ou apaga usuários. |
| 2.6 | **MEDIUM** | `src/AppManager.js:89-126` | N+1: para cada curso, busca matrículas; para cada matrícula, busca usuário e pagamento. | Relatório com poucos cursos já gera centenas de queries assíncronas. |
| 2.7 | **MEDIUM** | `src/AppManager.js:131-136` | `DELETE` remove usuário, mas deixa matrículas e pagamentos órfãos. | Inconsistência referencial e dados contaminados no relatório. |
| 2.8 | **MEDIUM** | `src/AppManager.js:29-35` | Validação incompleta: `pwd` e `card` não são validados; `c_id` aceita qualquer valor. | Requests malformados chegam ao banco/gateway e geram 500 em vez de 400. |
| 2.9 | **LOW** | `src/AppManager.js:29-33` | Variáveis crípticas (`u`, `e`, `p`, `cid`, `cc`). | Dificulta leitura do fluxo de checkout e revisão de segurança. |
| 2.10 | **LOW** | `src/utils.js:9-10`, `src/AppManager.js:46` | Estado global mutável (`globalCache`, `totalRevenue`) e literais de status (`"PAID"`, `"DENIED"`). | Estado compartilhado entre requests cria acoplamento oculto; status repetido dificulta manutenção. |

**Prioridade para a skill:** achados 2.1–2.5 devem ser CRITICAL/HIGH; 2.6–2.8 MEDIUM; 2.9–2.10 LOW.

### Projeto 3 — `task-manager-api/` (Python + Flask, Task Manager com camadas parciais)

Stack detectada: Python, Flask, Flask-SQLAlchemy, SQLite (`tasks.db`). Domínio: tarefas, usuários, categorias e relatórios. Arquitetura original: `models/`, `routes/`, `services/` e `utils/`, mas as rotas concentram quase toda a lógica.

| # | Severidade | Local (arquivo:linha) | Problema | Por que é relevante |
|---|------------|-----------------------|----------|---------------------|
| 3.1 | **CRITICAL** | `models/user.py:29-32`, `models/user.py:21`, `routes/user_routes.py:209` | Senha com MD5 e devolvida em `to_dict()` (inclusive no login). | Hash MD5 é quebrado e a API expõe o hash a qualquer cliente autenticado. |
| 3.2 | **HIGH** | `app.py:13`, `app.py:34`, `services/notification_service.py:9-10` | `SECRET_KEY`, credenciais SMTP e `debug=True` hardcoded. | Vaza segredos e habilita debugger; precisa virar configuração por ambiente. |
| 3.3 | **HIGH** | `routes/task_routes.py:12-299`, `routes/user_routes.py:10-211`, `routes/report_routes.py:12-223` | Rotas com validação, persistência, serialização, cálculo e efeitos colaterais; controllers e services de domínio não existem. | A "separação de camadas" é só de diretórios: regras não são reutilizáveis nem testáveis. |
| 3.4 | **MEDIUM** | `routes/task_routes.py:16-59`, `routes/report_routes.py:53-68`, `routes/report_routes.py:157-165`, `routes/user_routes.py:22` | N+1: `User.query.get`/`Category.query.get` por tarefa, query por usuário no relatório e contagem por categoria. | Relatórios ficam lentos conforme o número de tarefas/usuários cresce. |
| 3.5 | **MEDIUM** | `routes/task_routes.py:67,117,158,188,227`, `routes/user_routes.py:29,94,136,155`, `routes/report_routes.py:105,192,213` | API legada `Model.query.get()`, preterida no SQLAlchemy 2.0 / Flask-SQLAlchemy 3.x. | Código deixa de funcionar na próxima atualização; a skill deve detectar APIs deprecated e sugerir `db.session.get()`. |
| 3.6 | **MEDIUM** | `routes/task_routes.py:62,137,204,236`, `routes/user_routes.py:130,149`, `routes/report_routes.py:186,221`, `utils/helpers.py:46-50` | `except:` sem tipo engole erros e devolve mensagens genéricas. | Esconde bugs e impossibilita diagnóstico; precisa de error handler centralizado. |
| 3.7 | **MEDIUM** | `routes/user_routes.py:64-65`, `routes/user_routes.py:210` | Senha mínima de 4 caracteres e token JWT falso (`"fake-jwt-token-" + id`). | Política de senha fraca e token forjável por qualquer cliente. |
| 3.8 | **LOW** | `utils/helpers.py:110-116`, `routes/task_routes.py:96-100,113-114`, `routes/user_routes.py:71` | Constantes duplicadas em vez de usar as já definidas em `helpers.py`. | Valores divergentes entre validação e documentação; manutenção propensa a erro. |
| 3.9 | **LOW** | `routes/task_routes.py:30-39,71-80`, `routes/user_routes.py:171-180`, `models/task.py:50-60` | Lógica de "overdue" copiada em quatro lugares. | Uma mudança na regra de atraso exige quatro edições. |
| 3.10 | **LOW** | `app.py:7`, `routes/task_routes.py:7`, `utils/helpers.py:4-7` | Imports não utilizados (`os`, `sys`, `json`, `math`, `hashlib`). | Ruído visual e sugestão de responsabilidades que não existem. |

**Prioridade para a skill:** achados 3.1–3.3 devem ser CRITICAL/HIGH; 3.4–3.7 MEDIUM; 3.8–3.10 LOW. O projeto 3 prova que a skill precisa detectar problemas mesmo quando já há pastas de camadas.

### Padrões que a skill precisa generalizar

A análise manual mostrou que os mesmos anti-patterns aparecem com sintaxes diferentes. Por isso a skill não pode depender de nomes de arquivos fixos:

| Padrão | Python/Flask | Node/Express |
|--------|--------------|--------------|
| Injeção de SQL | concatenação em `models.py` | interpolação em SQL (quando presente) |
| Segredos hardcoded | `app.config["SECRET_KEY"]` | objeto `config` em `utils.js` |
| God class | `models.py` / `controllers.py` | `AppManager.js` |
| N+1 | `cursor2`/`cursor3` em loop | `db.all` dentro de `forEach` |
| API deprecated | `Model.query.get()`, `datetime.utcnow()` | `bodyParser`, `new Buffer()` |
| Estado global | `db_connection` em `database.py` | `globalCache` em `utils.js` |
| Log com `print` | `print(...)` | `console.log(...)` |

---

## B) Construção da Skill

A skill vive em [`code-smells-project/.claude/skills/refactor-arch/`](code-smells-project/.claude/skills/refactor-arch/) e foi copiada integralmente para os outros dois projetos na Fase 3. Ela segue o formato de Custom Skills do Claude Code: `SKILL.md` com frontmatter (`name`, `description`) + arquivos Markdown de referência carregados sob demanda.

### Decisões de design

**`SKILL.md` como orquestrador, não como enciclopédia.** Ele contém apenas as regras absolutas, os três estados do fluxo (analisar → auditar → refatorar), o gate de confirmação e o índice das referências. Isso mantém o prompt principal curto e previsível; o conhecimento de domínio fica nos arquivos de referência e é lido no momento certo (progressive disclosure).

**Fases com fronteiras explícitas:**

| Fase | Entrada | Saída | Restrição |
|------|---------|-------|-----------|
| 1 — Análise | raiz do projeto | resumo padronizado + inventário de endpoints | somente leitura |
| 2 — Auditoria | inventário + catálogo | relatório com severidade/linha + pergunta `y/n` | **nenhuma escrita antes do `y`**; o relatório é salvo só após confirmação |
| 3 — Refatoração | relatório confirmado | estrutura MVC + validação de boot/endpoints | não altera contrato público salvo por correção de segurança documentada |

O gate da Fase 2 está no fim do `SKILL.md` e no template de relatório: a skill para, imprime `Proceed with refactoring (Phase 3)? [y/n]` e não toca em arquivos até receber `y`.

**Arquivos de referência (5 áreas obrigatórias):**

| Arquivo | Área coberta | Conteúdo resumido |
|---------|--------------|-------------------|
| `references/project-analysis.md` | Análise de projeto | Heurísticas por manifesto/import para linguagem, framework, versão, dependências, banco/tabelas e domínio; classificação da arquitetura; contagem de LOC; template do resumo da Fase 1. |
| `references/anti-patterns.md` | Catálogo | 19 anti-patterns (5 CRITICAL, 5 HIGH, 6 MEDIUM, 3 LOW) com sinais acionáveis, método de confirmação, impacto e ID do playbook; tabela de APIs deprecated e substitutos modernos. |
| `references/audit-report-template.md` | Template de relatório | Formato fixo do `ARCHITECTURE AUDIT REPORT`, regras de ordenação, evidência literal, contagem consistente e gate de confirmação. |
| `references/architecture-guidelines.md` | Guidelines de arquitetura | Responsabilidades de Config/Models/Services/Controllers/Views/Middlewares/Entry point, regra de dependência, estruturas alvo por stack, checklist de preservação de endpoints e baseline de segurança. |
| `references/refactor-playbook.md` | Playbook | 17 transformações (P-01…P-17) com código antes/depois em Python e Node, incluindo SQL parametrizado, split de God Module, N+1 → JOIN, KDF de senha, error handler, validação, transação e APIs deprecated. |

### Anti-patterns incluídos e por quê

Escolhi os padrões que apareceram na análise manual **e** que são detectáveis por sinal textual, não por adivinhação:

- **CRITICAL:** God Module (AP-01), segredos hardcoded (AP-02), injeção de SQL (AP-03), endpoint admin/debug sem proteção (AP-04), dado sensível em log/resposta (AP-05). São os que podem causar dano imediato e por isso lideram o relatório.
- **HIGH:** hash fraco/plaintext (AP-06), controller gordo (AP-07), estado global (AP-08), acoplamento sem DI (AP-09), debug/CORS irrestrito (AP-10). Correspondem às violações de MVC/SOLID que impedem testes.
- **MEDIUM:** N+1 (AP-11), validação duplicada/ausente (AP-12), transação/integridade (AP-13), APIs deprecated (AP-14), erro amplo (AP-15), serialização duplicada (AP-16). São achados que aparecem mesmo em projetos já parcialmente organizados (caso do projeto 3).
- **LOW:** magic numbers (AP-17), nomenclatura (AP-18), log rudimentar/imports mortos (AP-19). Garante que o relatório tenha findings mesmo em código relativamente limpo.

A detecção de **APIs deprecated** é explícita (AP-14): a tabela cobre `Model.query.get()` → `db.session.get()`, `datetime.utcnow()` → `datetime.now(timezone.utc)`, `flask.ext.*`/`werkzeug.contrib.*`, `express.bodyParser()` → `express.json()`, `res.send(status, body)` → `res.status(status).send(body)`, `new Buffer()` → `Buffer.from()`, `crypto.createCipher()` → `createCipheriv()`, pacote `request` → `fetch`, e MD5/SHA1 → KDF. A severidade sobe para HIGH quando a API já foi removida na versão declarada no manifesto.

### Como garanti o agnosticismo tecnológico

1. **Detecção por sinal, não por nome de arquivo:** as heurísticas usam manifestos (`requirements.txt`, `package.json`, `go.mod`, `pom.xml`, `Gemfile`, `Cargo.toml`) e imports, com tabela de equivalências. Nenhuma regra diz "abra `models.py`".
2. **Catálogo com tradução conceitual:** cada anti-pattern descreve a responsabilidade errada (ex.: "query dentro de loop"), com exemplos em Python e Node. O agente aplica o equivalente idiomático da stack.
3. **MVC como responsabilidade, não como pasta fixa:** as guidelines aceitam `views/` ou `routes/`, `controllers.py` ou `*Controller.js`, e definem a regra de dependência. A estrutura sugerida é adaptável ao framework detectado.
4. **Playbook bilingue:** cada transformação relevante traz versão Python/Flask e Node/Express (ex.: P-01, P-02, P-06, P-08, P-10, P-11).
5. **Validação guiada pelo inventário:** a checagem usa os endpoints descobertos na Fase 1, então funciona para qualquer framework HTTP.

### Desafios encontrados e soluções

| Desafio | Solução adotada |
|---------|-----------------|
| Evitar que a skill altere código antes da confirmação (a própria escrita do relatório é uma modificação). | A Fase 2 **imprime** o relatório, faz o gate e só depois grava `reports/audit-project-N.md`. |
| Relatórios com linhas inventadas pelo modelo. | O catálogo exige leitura do trecho ao redor do sinal e citação literal no campo `Signal`. |
| Mesmo anti-pattern aparecer 20 vezes e inflar o relatório. | Regra de agrupamento: um finding por (anti-pattern, arquivo), com intervalo `início-fim`. |
| Projetos parcialmente organizados (projeto 3) não terem "monolito" óbvio. | AP-07 e AP-16 detectam lógica de domínio dentro de rotas e serialização duplicada mesmo com pastas corretas. |
| Refatoração quebrar compatibilidade de API. | Inventário de endpoints na Fase 1 + comparação de método/status/chaves na validação; exceções de segurança são listadas explicitamente. |
| Skill "acoplada" ao projeto onde foi criada. | SKILL.md usa linguagem genérica e nunca menciona nomes dos projetos; a cópia para os outros projetos é byte a byte idêntica. |

---

## C) Resultados

### Projeto 1 — `code-smells-project` ([relatório](reports/audit-project-1.md) | [log de validação](reports/validation-project-1.log))

**Auditoria:** 17 findings — CRITICAL 5 | HIGH 5 | MEDIUM 4 | LOW 3. Todos os 9 problemas da análise manual foram detectados (1.1–1.9), além de estado global, transação sem rollback e serialização duplicada. APIs deprecated: nenhuma aplicável na stack.

**Antes → depois:**

```
app.py + controllers.py + models.py + database.py     # 4 arquivos, responsabilidades misturadas
↓
app.py (composition root) + config/ + database.py + models/ (3 repositórios)
+ services/ + controllers/ (5) + views/routes.py + middlewares/error_handler.py
```

**Checklist de validação:**

- Fase 1: linguagem Python ✓ | framework Flask 3.x ✓ | domínio e-commerce ✓ | 4 arquivos/~780 LOC ✓
- Fase 2: template seguido ✓ | `arquivo:linha` exatos ✓ | ordenado CRITICAL→LOW ✓ | 17 findings (≥5) ✓ | ≥1 CRITICAL/HIGH ✓ | gate `y/n` antes de qualquer escrita ✓
- Fase 3: MVC ✓ | config sem segredo ✓ | models por domínio ✓ | views separadas ✓ | controllers orquestrando ✓ | erro centralizado ✓ | entry point claro ✓ | boot sem erros ✓ | 19/19 endpoints respondendo ✓

**Mudanças de contrato documentadas:** `/health` sem segredos; usuários sem senha/hash; `/admin/query` desativado (403); `/admin/reset-db` exige token.

### Projeto 2 — `ecommerce-api-legacy` ([relatório](reports/audit-project-2.md) | [log de validação](reports/validation-project-2.log))

**Auditoria:** 12 findings — CRITICAL 3 | HIGH 4 | MEDIUM 3 | LOW 2. Todos os 10 problemas da análise manual foram detectados (2.1–2.10). APIs deprecated: nenhuma aplicável (Express 4.18 + sqlite3 5.x); o catálogo foi consultado e o resultado registrado.

**Antes → depois:**

```
src/app.js + src/AppManager.js + src/utils.js    # God Class com rotas, DB, pagamento e segredos
↓
src/app.js (composition root) + config/ + database/ + models/ (5 repositórios)
+ services/ (checkout, gateway, relatório) + controllers/ (4)
+ views/routes.js + middlewares/ (auth, erro) + errors/ + utils/
```

**Checklist de validação:**

- Fase 1: linguagem Node.js ✓ | framework Express 4.18.2 ✓ | domínio LMS/checkout ✓ | 3 arquivos/~180 LOC ✓
- Fase 2: template seguido ✓ | `arquivo:linha` exatos ✓ | ordenado CRITICAL→LOW ✓ | 12 findings (≥5) ✓ | ≥1 CRITICAL/HIGH ✓ | gate `y/n` antes de qualquer escrita ✓
- Fase 3: MVC ✓ | config sem segredo ✓ | models/repositórios ✓ | views separadas ✓ | controllers orquestrando ✓ | erro centralizado ✓ | entry point claro ✓ | boot sem erros ✓ | 3/3 endpoints originais + `/health` respondendo ✓

**Mudanças de contrato documentadas:** auth por token nas rotas administrativas; cascade na exclusão; novo `/health`.

### Projeto 3 — `task-manager-api` ([relatório](reports/audit-project-3.md) | [log de validação](reports/validation-project-3.log))

**Auditoria:** 15 findings — CRITICAL 2 | HIGH 4 | MEDIUM 5 | LOW 4. Todos os 10 problemas da análise manual foram detectados (3.1–3.10), além de token fake, integridade referencial de categorias e serialização inconsistente. Diferente dos outros projetos, aqui a detecção de APIs deprecated foi decisiva: `Model.query.get()` (12 ocorrências) e `datetime.utcnow()`.

**Antes → depois:**

```
app.py + routes/ (3 arquivos com regra de negócio) + services/ vazios
↓
app.py (composition root) + config/ + controllers/ (3)
+ services/ (task, user, report, category, notification)
+ models/ (entidades) + routes/ (views finas) + middlewares/ + errors/ + utils/
```

**Checklist de validação:**

- Fase 1: linguagem Python ✓ | framework Flask 3.x / Flask-SQLAlchemy 3.1.1 ✓ | domínio Task Manager ✓ | 12 arquivos/~1.300 LOC ✓
- Fase 2: template seguido ✓ | `arquivo:linha` exatos ✓ | ordenado CRITICAL→LOW ✓ | 15 findings (≥5) ✓ | ≥1 CRITICAL/HIGH ✓ | gate `y/n` antes de qualquer escrita ✓
- Fase 3: MVC real (não apenas pastas) ✓ | config sem segredo ✓ | services com regras de negócio ✓ | controllers orquestrando ✓ | rotas finas ✓ | erro centralizado ✓ | boot sem erros ✓ | 22/22 endpoints respondendo ✓
- APIs deprecated removidas: `Model.query.get()` → `db.session.get()` ✓ | `datetime.utcnow()` → `utils/time.py` ✓ | MD5 → scrypt ✓ | token fake → token assinado ✓

**Mudanças de contrato documentadas:** usuários sem senha/hash; token assinado no login; coluna `password_hash` (seed precisa ser recriado em bancos antigos); exclusão de categoria desassocia tarefas.

---

## D) Como Executar

### Pré-requisitos

- Claude Code com suporte a Custom Skills (a convenção usada é `.claude/skills/<nome>/SKILL.md`).
- Python 3.8+ com os requirements de cada projeto; Node.js 18+ e `npm ci` para o projeto 2.
- Variáveis de ambiente conforme o README de cada projeto (nenhum segredo é necessário para validar em desenvolvimento).

### Ordem sugerida

```bash
# Projeto 1
cd code-smells-project
claude "/refactor-arch"     # responda "y" no gate da Fase 2

# Projeto 2 (skill já copiada para o projeto)
cd ../ecommerce-api-legacy
claude "/refactor-arch"

# Projeto 3 (skill já copiada para o projeto)
cd ../task-manager-api
claude "/refactor-arch"
```

O relatório de cada execução é salvo na raiz do repositório em `reports/audit-project-{1,2,3}.md`.

### Como validar

```bash
# Projeto 1
cd code-smells-project && python scripts/validate_endpoints.py

# Projeto 2
cd ecommerce-api-legacy && node scripts/validate-endpoints.js

# Projeto 3 (roda o seed em um banco temporário antes de validar)
cd task-manager-api && python scripts/validate_endpoints.py
```

Cada script imprime o status de todos os endpoints do inventário da Fase 1 e encerra com erro se algum mudar de comportamento de forma não documentada.

---

## Histórico de fases e PRs

Cada fase foi desenvolvida em uma branch publicada em `origin`, na ordem abaixo. Como este repositório é um fork e o merge das PRs não foi possível, o conteúdo integrado foi publicado **diretamente em `main` por fast-forward** a partir de `phase/05-projeto-3`; os links de comparação são mantidos apenas como registro do ponto em que cada fase ficou pronta.

| PR | Branch | Conteúdo | Link |
|----|--------|----------|------|
| 1 | `phase/01-analise-manual` | Análise manual dos 3 projetos (seção A). | [abrir](https://github.com/brenda-martins/mba-ia-refactor-projects-skill/pull/new/phase/01-analise-manual) |
| 2 | `phase/02-skill` | Criação da skill e dos arquivos de referência (seção B). | [abrir](https://github.com/brenda-martins/mba-ia-refactor-projects-skill/pull/new/phase/02-skill) |
| 3 | `phase/03-projeto-1` | Execução da skill no projeto 1 + relatório + refatoração. | [abrir](https://github.com/brenda-martins/mba-ia-refactor-projects-skill/pull/new/phase/03-projeto-1) |
| 4 | `phase/04-projeto-2` | Execução da skill no projeto 2 + relatório + refatoração. | [abrir](https://github.com/brenda-martins/mba-ia-refactor-projects-skill/pull/new/phase/04-projeto-2) |
| 5 | `phase/05-projeto-3` | Execução da skill no projeto 3 + relatório + documentação final. | [abrir](https://github.com/brenda-martins/mba-ia-refactor-projects-skill/pull/new/phase/05-projeto-3) |

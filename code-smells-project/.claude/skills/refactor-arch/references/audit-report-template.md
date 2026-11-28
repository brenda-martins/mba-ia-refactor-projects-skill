# Referência — Template do Relatório de Auditoria (Fase 2)

Use **exatamente** este formato. O relatório é impresso na conversa antes do gate de confirmação; só é salvo em disco depois do `y`.

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: <nome do diretório do projeto>
Stack:   <linguagem> + <framework> <versão>
Files:   <N> analyzed | ~<L> lines of code

## Summary
CRITICAL: <n> | HIGH: <n> | MEDIUM: <n> | LOW: <n>

## Findings

### [CRITICAL] AP-02 — Hardcoded Credentials
File: <arquivo>:<linha>[-<linha_fim>]
Signal: `<trecho curto de 1 a 3 linhas>`
Description: <o que o código faz, com versão/manifesto quando aplicável>
Impact: <consequência concreta>
Recommendation: <ação específica>
Refactor pattern: P-01

### [HIGH] AP-07 — Business Logic in Controller/Route
File: <arquivo>:<inicio>-<fim>
Signal: `<trecho>`
Description: ...
Impact: ...
Recommendation: ...
Refactor pattern: P-04, P-05

...

## Deprecated APIs
- <sinal> em <arquivo>:<linha> → substituir por <equivalente moderno>
- ou: Nenhuma API deprecated detectada.

## Endpoint Inventory
- <METHOD> <path> — <arquivo>:<linha>  (reutilizado na Fase 3)

================================
Total: <N> findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
```

## Regras de preenchimento

1. **Ordem:** CRITICAL → HIGH → MEDIUM → LOW. Dentro da mesma severidade, ordene por caminho de arquivo e depois por número de linha.
2. **Localização:** use `arquivo:linha` para um achado pontual e `arquivo:início-fim` para blocos. Caminhos são relativos à raiz do projeto auditado.
3. **Evidência:** o campo `Signal` é uma citação literal curta. Não parafraseie o código.
4. **Descrição:** explique o mecanismo ("a query é concatenada com `request.args['q']`"), não apenas o rótulo do anti-pattern.
5. **Impacto:** consequência observável (ex.: "qualquer anônimo pode executar `DROP TABLE`").
6. **Recomendação:** deve mapear diretamente para um padrão do `refactor-playbook.md`.
7. **Contagem:** a soma do `Summary` deve ser igual ao `Total`.
8. **Mínimo:** 5 findings, dos quais pelo menos 1 CRITICAL ou HIGH.
9. **Deprecated APIs:** seção obrigatória mesmo quando vazia.
10. **Gate:** a última linha do relatório impresso é a pergunta de confirmação. Não a remova nem a responda pelo usuário.

## Exemplo mínimo válido (3 findings — insuficiente; ilustra o formato)

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: exemplo-api
Stack:   Python + Flask 3.0
Files:   4 analyzed | ~500 lines of code

## Summary
CRITICAL: 1 | HIGH: 1 | MEDIUM: 1 | LOW: 0

## Findings

### [CRITICAL] AP-03 — SQL Injection via String Concatenation
File: models.py:28
Signal: `cursor.execute("SELECT * FROM produtos WHERE id = " + str(id))`
Description: O identificador recebido da URL é concatenado diretamente na query.
Impact: Um usuário pode injetar SQL e ler ou apagar tabelas inteiras.
Recommendation: Substituir por query parametrizada com placeholder `?`.
Refactor pattern: P-02

### [HIGH] AP-07 — Business Logic in Route
File: controllers.py:188-220
Signal: `resultado = models.criar_pedido(...) ... print("ENVIANDO EMAIL")`
Description: A rota ordena persistência, calcula estoque e dispara notificações.
Impact: Regra de checkout não é testável sem servidor e não pode ser reutilizada.
Recommendation: Extrair `PedidoService` e injetar repositório e notificador.
Refactor pattern: P-04, P-05

### [MEDIUM] AP-14 — Deprecated API
File: routes/task_routes.py:67
Signal: `task = Task.query.get(task_id)`
Description: Flask-SQLAlchemy 3.1 marca `Query.get()` como legado em favor de `Session.get()`.
Impact: A chamada será removida em versão futura do SQLAlchemy 2.x.
Recommendation: Usar `db.session.get(Task, task_id)`.
Refactor pattern: P-10

## Deprecated APIs
- `Model.query.get()` em routes/task_routes.py:67 → `db.session.get()`.

## Endpoint Inventory
- GET /tasks — routes/task_routes.py:11

================================
Total: 3 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
```

> O exemplo acima tem apenas 3 findings e **não** atende ao mínimo; na execução real, continue a auditoria até atingir 5.

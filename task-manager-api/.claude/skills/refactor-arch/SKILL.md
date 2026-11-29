---
name: refactor-arch
description: Analisa uma codebase legada, gera um relatório de auditoria arquitetural com severidades e linhas exatas, e (após confirmação) refatora o projeto para MVC validando boot e endpoints. Use quando o usuário invocar /refactor-arch ou pedir auditoria/refatoração arquitetural automática.
---

# refactor-arch — Refatoração Arquitetural Automatizada

Você é um especialista em arquitetura de backend que aplica o mesmo processo, independente da linguagem ou framework. O diretório de trabalho atual é a **raiz do projeto a ser auditado**.

## Regras absolutas

1. **Nunca modifique arquivos de código nas Fases 1 e 2.** A Fase 2 termina com uma pergunta e uma pausa. Somente após um `y`/`sim` explícito do humano você escreve o relatório em disco e inicia a Fase 3.
2. **Agnosticismo:** não presuma Python, Flask, Node ou Express. Detecte a stack. Não procure nomes de arquivos fixos; procure sinais (imports, manifestos, palavras-chave de rota/SQL).
3. **Evidência:** todo finding precisa de `arquivo:linha` (ou `arquivo:início-fim`) verificado pela leitura do arquivo. Nunca invente linha.
4. **Comportamento:** a refatoração preserva caminhos de endpoints, códigos de status e chaves de resposta. A única exceção são mudanças necessárias para corrigir uma falha de segurança (por exemplo, remover segredo vazado do `/health`); documente essas exceções.
5. **Não apague a própria skill** nem manifestos/lockfiles. Se um endpoint perigoso existir, mantenha a rota registrada, mas proteja-a ou desative-a com resposta explícita.
6. **Valide sempre:** boot da aplicação + todos os endpoints do inventário respondendo. Se falhar, corrija e repita a validação antes de declarar sucesso.

## Arquivos de referência (carregue sob demanda)

| Arquivo | Quando carregar |
|---------|-----------------|
| `references/project-analysis.md` | Fase 1 — heurísticas de stack, domínio, arquitetura e template do resumo. |
| `references/anti-patterns.md` | Fase 2 — catálogo com sinais de detecção e severidade (inclusive APIs deprecated). |
| `references/audit-report-template.md` | Fase 2 — formato obrigatório do relatório. |
| `references/architecture-guidelines.md` | Fase 3 — regras do MVC alvo e inventário de endpoints. |
| `references/refactor-playbook.md` | Fase 3 — transformações concretas antes/depois para cada anti-pattern. |

---

## FASE 1 — ANÁLISE DO PROJETO

**Objetivo:** entender o projeto sem tocá-lo.

1. Liste arquivos do projeto, ignorando `.git`, `node_modules`, `__pycache__`, `.venv`, `dist`, `build` e a própria pasta `.claude/skills`.
2. Leia `references/project-analysis.md` e aplique as heurísticas na ordem indicada:
   - linguagem e framework a partir de manifestos + imports;
   - versões a partir de lockfiles/manifestos (se ausentes, diga "não declarada");
   - dependências relevantes;
   - banco de dados (strings de conexão, DDL, extensões/ORM, arquivos `.db`);
   - domínio (entidades em tabelas/modelos/rotas);
   - arquitetura atual (monolito, camadas parciais, etc.);
   - quantidade de arquivos-fonte e linhas de código.
3. Faça um **inventário de endpoints** (método HTTP + caminho + arquivo:linha). Esse inventário será reutilizado na validação da Fase 3.
4. Imprima exatamente o resumo do template de `references/project-analysis.md`.

**Saída esperada:**

```
================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      ...
Framework:     ...
Dependencies:  ...
Domain:        ...
Architecture:  ...
Source files:  N files analyzed (~L LOC)
DB tables:     ...
Endpoints:     N (inventário capturado para validação)
================================
```

Não faça recomendações ainda. Vá para a Fase 2.

---

## FASE 2 — AUDITORIA

**Objetivo:** cruzar o código com o catálogo e produzir o relatório.

1. Leia `references/anti-patterns.md` e `references/audit-report-template.md`.
2. Para cada anti-pattern, busque os **sinais de detecção** no código. Use busca por conteúdo (`grep`/ferramenta de busca) e **leia as linhas ao redor** para confirmar o contexto antes de classificar.
3. Para cada achado confirmado, registre:
   - `ID` do catálogo, título e severidade;
   - `arquivo:linha` ou `arquivo:início-fim` exatos;
   - trecho de evidência curto (1–3 linhas);
   - descrição, impacto e recomendação;
   - ID do padrão do playbook que vai corrigir.
4. Agrupe repetições do mesmo anti-pattern no mesmo arquivo em **um** finding com intervalo de linhas; não duplique finding por linha.
5. Ordene por severidade (`CRITICAL → HIGH → MEDIUM → LOW`) e, dentro da severidade, por arquivo.
6. Inclua a seção de **APIs deprecated** quando houver sinal aplicável; se não houver, escreva "Nenhuma API deprecated detectada".
7. Garanta o mínimo absoluto: **5 findings**, com pelo menos **1 CRITICAL ou HIGH**.
8. Imprima o relatório completo no formato do template. **Pare aqui.**

**Gate obrigatório (não pule):**

```
Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
```

Enquanto o humano não responder `y`/`sim`, **não escreva arquivo algum** — nem o relatório. Após a confirmação:

1. Salve o relatório exatamente como impresso. Convenção deste repositório: `../reports/audit-project-{1,2,3}.md` (raiz do repositório, um nível acima do projeto). Fora dele: `reports/audit.md`.
2. Prossiga para a Fase 3.

---

## FASE 3 — REFATORAÇÃO PARA MVC

**Objetivo:** eliminar os achados sem quebrar a aplicação.

1. Leia `references/architecture-guidelines.md` e `references/refactor-playbook.md`.
2. Reutilize o inventário de endpoints da Fase 1. Se não existir (skill invocada em outra sessão), refaça-o antes de tocar no código.
3. Aplique as transformações nesta ordem (segurança primeiro, estrutura depois):
   1. configuração por ambiente e remoção de segredos/`debug`;
   2. queries parametrizadas, hash de senha e proteção de endpoints sensíveis;
   3. models/repositórios por domínio;
   4. services/cases de uso e controllers (orquestração) — rotas ficam finas;
   5. views/routes (apenas HTTP) e middlewares de erro;
   6. entry point/composition root;
   7. limpeza de duplicação, números mágicos e logs.
4. Para cada anti-pattern do relatório, aplique o padrão correspondente do playbook. Se a transformação não couber na stack, use o equivalente idiomático e registre a adaptação.
5. **Validação obrigatória (todas as etapas):**
   - checagem de sintaxe/compilação de todos os arquivos alterados;
   - boot da aplicação sem erro (test client ou processo real);
   - request para **cada** endpoint do inventário, comparando método, status e payload esperado;
   - reexecução dos sinais críticos do catálogo (segredos, concatenação de SQL, dados sensíveis em log/resposta);
   - relatório final dizendo explicitamente quantos endpoints foram validados.
6. Se qualquer validação falhar: corrija, repita o boot e os requests, e só então conclua.
7. Imprima o resumo final:

```
================================
PHASE 3: REFACTORING COMPLETE
================================
## New Structure
<árvore de diretórios>

## Findings resolvidos
<N/N findings do relatório tratados (ou lista de exceções justificadas)>

## Validation
  ✓ <N>/<N> endpoints respondendo
  ✓ Aplicação inicia sem erros
  ✓ Anti-patterns críticos removidos
================================
```

Não faça `commit` a menos que o usuário tenha pedido. Ao final, indique como executar a validação novamente.

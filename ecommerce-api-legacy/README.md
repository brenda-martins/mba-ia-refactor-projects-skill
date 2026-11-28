# ecommerce-api-legacy — LMS API (refatorada)

API de LMS com fluxo de checkout, refatorada pela skill [`refactor-arch`](.claude/skills/refactor-arch/SKILL.md) para o padrão MVC. Auditoria: [`../reports/audit-project-2.md`](../reports/audit-project-2.md).

## Estrutura

```
src/
├── app.js                        # composition root
├── config/settings.js            # configuração por ambiente
├── database/connection.js        # conexão, schema, seed e transações
├── models/                       # repositórios por entidade (SQL parametrizado)
├── services/                     # checkout, gateway de pagamento e relatório
├── controllers/                  # orquestração + validação de entrada
├── views/routes.js               # rotas Express
├── middlewares/                  # auth de admin e error handler
├── errors/apiError.js
└── utils/                        # logger, cache e crypto (scrypt)
```

O antigo `src/AppManager.js` e o antigo `src/utils.js` foram removidos. `api.http` continua válido para os endpoints originais.

## Como rodar

```bash
npm ci
cp .env.example .env   # opcional; preencha os valores locais
npm start
```

Variáveis de ambiente: `PORT`, `APP_ENV`, `DATABASE_PATH`, `PAYMENT_GATEWAY_KEY` (obrigatória em produção), `SMTP_USER`, `ADMIN_TOKEN`.

## Endpoints

| Método | Rota | Observação |
|--------|------|------------|
| POST | `/api/checkout` | mesma regra legada: cartões iniciados em `4` são aprovados; agora só o último dígito é logado |
| GET | `/api/admin/financial-report` | exige `X-Admin-Token`; dois JOINs agregados no lugar de N+1 |
| DELETE | `/api/users/:id` | exige `X-Admin-Token`; exclusão em cascata (matrículas/pagamentos) |
| GET | `/health` | novo endpoint usado na validação |

## Validação

```bash
node scripts/validate-endpoints.js
```

O script sobe a API em uma porta isolada, valida os 3 endpoints originais + `/health`, verifica os casos de erro, a proteção administrativa e garante que cartão/segredos não aparecem nos logs. Log da execução: [`../reports/validation-project-2.log`](../reports/validation-project-2.log).

## Mudanças de contrato intencionais

- Rotas administrativas e de exclusão respondem `403` sem token válido.
- `DELETE /api/users/:id` agora remove dependentes em cascata e a mensagem reflete isso.
- Novo endpoint `/health` para checagem de boot.

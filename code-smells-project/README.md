# code-smells-project — API de E-commerce (refatorada)

API de e-commerce em Python/Flask refatorada pela skill [`refactor-arch`](.claude/skills/refactor-arch/SKILL.md) para o padrão MVC. O relatório da auditoria está em [`../reports/audit-project-1.md`](../reports/audit-project-1.md).

## Estrutura

```
.
├── app.py                       # composition root
├── config/settings.py           # configuração por variável de ambiente
├── database.py                  # schema, seed e fábrica de conexão
├── models/                      # repositórios por agregado + funções puras de mapeamento
│   ├── base.py
│   ├── pedido_model.py
│   ├── produto_model.py
│   └── usuario_model.py
├── services/notification_service.py
├── controllers/                 # orquestração dos casos de uso + validação
│   ├── admin_controller.py
│   ├── health_controller.py
│   ├── pedido_controller.py
│   ├── produto_controller.py
│   ├── usuario_controller.py
│   └── validators.py
├── views/routes.py              # rotas/serialização HTTP
├── middlewares/error_handler.py # erros centralizados
└── scripts/validate_endpoints.py
```

## Como rodar

```bash
pip install -r requirements.txt
python app.py
```

Variáveis de ambiente (todas opcionais em desenvolvimento):

| Variável | Default | Finalidade |
|----------|---------|------------|
| `APP_SECRET_KEY` | gerada aleatoriamente no boot | chave de sessão (obrigatória se `APP_ENV=production`) |
| `DATABASE_PATH` | `loja.db` | arquivo SQLite |
| `APP_DEBUG` | `0` | habilita o debugger apenas explicitamente |
| `CORS_ORIGINS` | vazio (CORS desligado) | origens permitidas, separadas por vírgula |
| `ADMIN_TOKEN` | vazio (admin desativado) | token para `/admin/reset-db` |
| `PORT` | `5000` | porta HTTP |
| `APP_ENV` | `development` | identifica o ambiente |

O banco é criado no primeiro boot com produtos e usuários de exemplo (senhas armazenadas com hash scrypt via Werkzeug). As credenciais de teste continuam sendo `admin@loja.com` / `admin123`.

## Validação

```bash
python scripts/validate_endpoints.py
```

O script valida os 19 endpoints do inventário (incluindo casos de erro), a neutralização da injeção de SQL e a ausência de segredos em `/health` e no login. O log da execução está em [`../reports/validation-project-1.log`](../reports/validation-project-1.log).

## Mudanças de contrato intencionais

- `/health` não devolve mais `secret_key`, `debug` nem `db_path`.
- `/usuarios` e `/login` não devolvem mais senha/hash.
- `/admin/query` continua registrado, mas responde `403` — execução de SQL arbitrária foi desativada.
- `/admin/reset-db` responde `403` sem `X-Admin-Token` válido.

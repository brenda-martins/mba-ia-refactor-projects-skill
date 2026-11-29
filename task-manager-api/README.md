# task-manager-api — Task Manager (refatorada)

API de Task Manager em Python/Flask refatorada pela skill [`refactor-arch`](.claude/skills/refactor-arch/SKILL.md). Este projeto já tinha diretórios `models/`, `routes/`, `services/` e `utils/`, mas quase toda a lógica estava nas rotas; a refatoração transformou essa separação de pastas em separação real de responsabilidades. Auditoria: [`../reports/audit-project-3.md`](../reports/audit-project-3.md).

## Estrutura

```text
.
├── app.py                       # composition root
├── config/settings.py           # configuração por variável de ambiente
├── database.py                  # instância do SQLAlchemy (injetada)
├── controllers/                 # orquestração HTTP dos casos de uso
│   ├── task_controller.py
│   ├── user_controller.py
│   └── report_controller.py
├── services/                    # regras de negócio e persistência
│   ├── task_service.py
│   ├── user_service.py
│   ├── report_service.py
│   ├── category_service.py
│   └── notification_service.py
├── models/                      # entidades e serialização pública
├── routes/                      # views: somente request → controller → response
├── middlewares/error_handler.py # erros centralizados
├── errors/api_error.py
├── utils/                       # constantes, datas e funções puras
├── seed.py                      # dados de exemplo (senhas com hash forte)
└── scripts/validate_endpoints.py
```

## Como rodar

```bash
pip install -r requirements.txt
python seed.py
python app.py
```

Variáveis de ambiente (todas opcionais em desenvolvimento):

| Variável | Default | Finalidade |
|----------|---------|------------|
| `APP_SECRET_KEY` | gerada aleatoriamente no boot | chave de sessão/token (obrigatória se `APP_ENV=production`) |
| `DATABASE_URL` | `sqlite:///tasks.db` | URL do SQLAlchemy (use `sqlite:////caminho/absoluto.db` para teste) |
| `APP_DEBUG` | `0` | habilita o debugger apenas explicitamente |
| `CORS_ORIGINS` | vazio (CORS desligado) | origens permitidas, separadas por vírgula |
| `SMTP_HOST` / `SMTP_PORT` / `SMTP_USER` / `SMTP_PASSWORD` | vazios | envio de e-mail; sem configuração, a notificação apenas registra log |
| `JWT_MAX_AGE` | `3600` | validade do token assinado, em segundos |
| `PORT` | `5000` | porta HTTP |
| `APP_ENV` | `development` | identifica o ambiente |

O `seed.py` continua populando 3 usuários, 4 categorias e 10 tarefas. As senhas de exemplo agora são `Senha1234` (admin), `Senha5678` e `Senha9012`, armazenadas com hash scrypt via Werkzeug — as antigas senhas de 4 caracteres foram removidas.

## Endpoints

Os 22 endpoints originais foram preservados: `/`, `/health`, 7 rotas de tasks, 7 de usuários (incluindo `/login`) e 6 de relatórios/categorias. As rotas agora delegam a controllers; a lógica de domínio vive em `services/`.

## Validação

```bash
python scripts/validate_endpoints.py
```

O script:

- roda `seed.py` em um banco temporário e valida os 22 endpoints (incluindo casos de erro e `/users/<id>/tasks`);
- confirma que senhas/hash não aparecem em respostas, que `/health` não vaza configuração e que o token de login é assinado e verificável;
- varre `app.py`, `routes/`, `services/`, `models/` e `utils/` para garantir a ausência de `Model.query.get()`, `datetime.utcnow()`, `hashlib.md5()`, token fake e segredos legados;
- sobe o servidor real em uma porta isolada e consulta `/health`, `/`, `/tasks`, `/categories` e `/reports/summary`.

Log da execução: [`../reports/validation-project-3.log`](../reports/validation-project-3.log).

## Mudanças de contrato intencionais

- Usuários não devolvem mais `password`/hash em nenhum endpoint; o campo passa a ser interno (`password_hash`).
- `/login` devolve um token assinado no lugar de `fake-jwt-token-<id>`.
- A coluna do banco muda de `password` para `password_hash`; é necessário recriar/rodar o seed em bancos legados.
- Excluir uma categoria desassocia suas tarefas (`category_id = None`) em vez de deixar referências órfãs.

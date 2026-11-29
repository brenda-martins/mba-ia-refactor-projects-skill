"""Smoke test: valida boot, endpoints, correções de segurança e APIs deprecated."""

import os
import pathlib
import subprocess
import sys
import tempfile
import time
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

DB_PATH = os.path.join(tempfile.gettempdir(), "tasks-validate.db")
BOOT_DB_PATH = os.path.join(tempfile.gettempdir(), "tasks-boot.db")
os.environ["APP_ENV"] = "test"
os.environ["APP_SECRET_KEY"] = "chave-de-validacao"
os.environ["DATABASE_URL"] = "sqlite:///" + DB_PATH
for path in (DB_PATH, BOOT_DB_PATH):
    if os.path.exists(path):
        os.remove(path)

from app import app  # noqa: E402  (import após configurar banco e segredo de teste)


def check(client, method, path, expected, **kwargs):
    response = client.open(path, method=method, **kwargs)
    status = response.status_code
    assert status == expected, f"{method} {path}: esperado {expected}, obtido {status}: {response.data[:200]}"
    print(f"  ✓ {method:6} {path:36} -> {status}")
    return response.get_json(silent=True) or {}


def validar_codigo_sem_apis_deprecated():
    padroes = (
        ".query.get(",
        "datetime.utcnow(",
        "hashlib.md5(",
        "fake-jwt-token-",
        "super-secret-key-123",
    )
    arquivos = [
        ROOT / "app.py",
        *sorted((ROOT / "routes").glob("*.py")),
        *sorted((ROOT / "services").glob("*.py")),
        *sorted((ROOT / "models").glob("*.py")),
        *sorted((ROOT / "utils").glob("*.py")),
    ]
    for arquivo in arquivos:
        conteudo = arquivo.read_text(encoding="utf-8")
        for padrao in padroes:
            assert padrao not in conteudo, f"{arquivo.name} ainda contém {padrao!r}"
    print("  ✓ nenhuma API deprecated/segredo legado no código")


def validar_boot_real():
    env = dict(
        os.environ,
        DATABASE_URL="sqlite:///" + BOOT_DB_PATH,
        PORT="5103",
        APP_DEBUG="0",
    )
    processo = subprocess.Popen(
        [sys.executable, "app.py"],
        cwd=ROOT,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    try:
        for _ in range(40):
            try:
                with urllib.request.urlopen("http://127.0.0.1:5103/health", timeout=1) as resposta:
                    assert resposta.status == 200
                    print("  ✓ boot real: GET /health -> 200")
                    break
            except Exception:
                time.sleep(0.25)
        else:
            raise RuntimeError("servidor não iniciou")
        for caminho in ("/", "/tasks", "/categories", "/reports/summary"):
            with urllib.request.urlopen("http://127.0.0.1:5103" + caminho, timeout=2) as resposta:
                assert resposta.status == 200
                print(f"  ✓ boot real: GET {caminho:20} -> {resposta.status}")
    finally:
        processo.terminate()
        processo.wait(timeout=5)


def main():
    from seed import seed_data

    seed_data()
    app.config["TESTING"] = True

    with app.test_client() as client:
        print("Validando os 22 endpoints do inventário (inclui casos de erro):")
        check(client, "GET", "/", 200)
        health = check(client, "GET", "/health", 200)
        for vazamento in ("secret", "password", "smtp"):
            assert vazamento not in str(health).lower(), f"{vazamento} vazou em /health"

        usuarios = check(client, "GET", "/users", 200)
        assert len(usuarios) == 3
        for usuario in usuarios:
            assert "password" not in usuario and "password_hash" not in usuario

        check(client, "POST", "/login", 200, json={
            "email": "joao@email.com", "password": "Senha1234",
        })
        login = check(client, "POST", "/login", 200, json={
            "email": "joao@email.com", "password": "Senha1234",
        })
        assert login["token"] != "fake-jwt-token-" + str(login["user"]["id"])
        from config.settings import Settings
        from services.user_service import UserService

        servico_usuarios = UserService(Settings.from_env())
        assert servico_usuarios.verificar_token(login["token"])["sub"] == login["user"]["id"]
        print("  ✓ token assinado é verificável (fake token removido)")
        check(client, "POST", "/login", 401, json={
            "email": "joao@email.com", "password": "errada",
        })

        novo_usuario = check(client, "POST", "/users", 201, json={
            "name": "Teste", "email": "teste@exemplo.com", "password": "SenhaTeste1",
        })
        usuario_id = novo_usuario["id"]
        assert "password" not in novo_usuario
        check(client, "GET", f"/users/{usuario_id}", 200)
        check(client, "GET", f"/users/{usuario_id}/tasks", 200)
        check(client, "PUT", f"/users/{usuario_id}", 200, json={"name": "Teste Atualizado"})

        tarefas = check(client, "GET", "/tasks", 200)
        assert len(tarefas) == 10
        assert tarefas[0]["user_name"] and tarefas[0]["category_name"]
        check(client, "GET", "/tasks/1", 200)
        check(client, "GET", "/tasks/search?q=autenticacao", 200)
        check(client, "GET", "/tasks/search?status=pending&priority=1", 200)
        stats = check(client, "GET", "/tasks/stats", 200)
        assert stats["total"] == 10

        tarefa = check(client, "POST", "/tasks", 201, json={
            "title": "Tarefa de validação",
            "description": "criada pelo smoke test",
            "status": "pending",
            "priority": 2,
            "user_id": usuario_id,
            "category_id": 1,
            "due_date": "2030-01-01",
            "tags": ["validacao", "smoke"],
        })
        tarefa_id = tarefa["id"]
        assert tarefa["tags"] == ["validacao", "smoke"]
        check(client, "PUT", f"/tasks/{tarefa_id}", 200, json={"title": "Tarefa atualizada", "status": "done"})
        check(client, "POST", "/tasks", 400, json={})
        check(client, "POST", "/tasks", 400, json={"title": "abc", "status": "invalido"})
        check(client, "GET", "/tasks/999999", 404)

        resumo = check(client, "GET", "/reports/summary", 200)
        assert resumo["overview"]["total_tasks"] == 11
        assert len(resumo["user_productivity"]) == 4
        check(client, "GET", "/reports/user/1", 200)
        check(client, "GET", "/reports/user/999999", 404)

        categorias = check(client, "GET", "/categories", 200)
        assert len(categorias) == 4 and all("task_count" in c for c in categorias)
        categoria = check(client, "POST", "/categories", 201, json={
            "name": "Validação", "description": "temporária", "color": "#123456",
        })
        categoria_id = categoria["id"]
        check(client, "PUT", f"/categories/{categoria_id}", 200, json={"name": "Validação 2"})
        check(client, "DELETE", f"/categories/{categoria_id}", 200)

        check(client, "DELETE", f"/tasks/{tarefa_id}", 200)
        check(client, "DELETE", f"/users/{usuario_id}", 200)
        check(client, "GET", "/users", 200)

        validar_codigo_sem_apis_deprecated()

    print("\nValidando boot real do servidor:")
    validar_boot_real()
    print("\n✓ 22 endpoints respondendo; segurança, tokens, contratos e boot verificados.")


if __name__ == "__main__":
    main()

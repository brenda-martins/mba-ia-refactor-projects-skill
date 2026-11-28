"""Smoke test: valida boot, endpoints e correções de segurança da API."""

import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("DATABASE_PATH", os.path.join(tempfile.gettempdir(), "loja-validate.db"))
if os.path.exists(os.environ["DATABASE_PATH"]):
    os.remove(os.environ["DATABASE_PATH"])

from app import app  # noqa: E402  (import após configurar o banco de teste)


def check(client, method, path, expected, **kwargs):
    response = client.open(path, method=method, **kwargs)
    status = response.status_code
    assert status == expected, f"{method} {path}: esperado {expected}, obtido {status}: {response.data[:200]}"
    print(f"  ✓ {method:6} {path:38} -> {status}")
    return response.get_json(silent=True) or {}


def main():
    app.config["TESTING"] = True
    with app.test_client() as client:
        print("Validando os 19 endpoints do inventário (inclui casos de erro):")
        check(client, "GET", "/", 200)
        produtos = check(client, "GET", "/produtos", 200)
        assert len(produtos["dados"]) == 10
        check(client, "GET", "/produtos/busca?q=Mouse", 200)
        injetado = check(client, "GET", "/produtos/busca?q=%27%20OR%201%3D1%20--", 200)
        assert injetado["total"] == 0, "a injeção de SQL não foi neutralizada"
        check(client, "GET", "/produtos/1", 200)

        criado = check(client, "POST", "/produtos", 201, json={
            "nome": "Produto Teste", "descricao": "validação", "preco": 10.5, "estoque": 3,
        })
        produto_id = criado["dados"]["id"]
        check(client, "PUT", f"/produtos/{produto_id}", 200, json={"preco": 12.0})
        check(client, "DELETE", f"/produtos/{produto_id}", 200)
        check(client, "GET", "/produtos/999999", 404)

        usuarios = check(client, "GET", "/usuarios", 200)
        assert "senha" not in usuarios["dados"][0] and "senha_hash" not in usuarios["dados"][0]
        check(client, "GET", "/usuarios/1", 200)
        novo_usuario = check(client, "POST", "/usuarios", 201, json={
            "nome": "Teste", "email": "teste@exemplo.com", "senha": "senha-forte",
        })
        usuario_id = novo_usuario["dados"]["id"]
        login = check(client, "POST", "/login", 200, json={"email": "admin@loja.com", "senha": "admin123"})
        assert "senha" not in str(login), "hash/senha vazou na resposta de login"
        check(client, "POST", "/login", 401, json={"email": "admin@loja.com", "senha": "errada"})

        pedido = check(client, "POST", "/pedidos", 201, json={
            "usuario_id": usuario_id, "itens": [{"produto_id": 2, "quantidade": 2}],
        })
        pedido_id = pedido["dados"]["pedido_id"]
        check(client, "GET", "/pedidos", 200)
        pedidos_usuario = check(client, "GET", f"/pedidos/usuario/{usuario_id}", 200)
        assert pedidos_usuario["dados"][0]["itens"][0]["produto_nome"] == "Mouse Wireless"
        check(client, "PUT", f"/pedidos/{pedido_id}/status", 200, json={"status": "aprovado"})
        check(client, "PUT", f"/pedidos/{pedido_id}/status", 400, json={"status": "invalido"})
        check(client, "GET", "/relatorios/vendas", 200)

        health = check(client, "GET", "/health", 200)
        for vazamento in ("secret_key", "debug", "db_path"):
            assert vazamento not in health, f"{vazamento} vazou em /health"

        check(client, "POST", "/admin/reset-db", 403)
        check(client, "POST", "/admin/query", 403, json={"sql": "DROP TABLE produtos"})
        check(client, "GET", "/produtos", 200)

    print("\n✓ 19 endpoints respondendo; segurança e contratos verificados.")


if __name__ == "__main__":
    main()

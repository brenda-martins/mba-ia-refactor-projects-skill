"""Camada de views: apenas tradução HTTP ↔ chamadas aos controllers."""

from flask import Blueprint, jsonify, request

routes = Blueprint("routes", __name__)


def register_routes(app, controllers):
    produtos = controllers["produtos"]
    usuarios = controllers["usuarios"]
    pedidos = controllers["pedidos"]
    health = controllers["health"]
    admin = controllers["admin"]

    @routes.get("/")
    def index():
        return jsonify({
            "mensagem": "Bem-vindo à API da Loja",
            "versao": "1.0.0",
            "endpoints": {
                "produtos": "/produtos",
                "usuarios": "/usuarios",
                "pedidos": "/pedidos",
                "login": "/login",
                "relatorios": "/relatorios/vendas",
                "health": "/health",
            },
        })

    @routes.get("/produtos")
    def listar_produtos():
        return jsonify({"dados": produtos.listar(), "sucesso": True}), 200

    @routes.get("/produtos/busca")
    def buscar_produtos():
        resultados = produtos.buscar_avancado(request.args)
        return jsonify({"dados": resultados, "total": len(resultados), "sucesso": True}), 200

    @routes.get("/produtos/<int:produto_id>")
    def buscar_produto(produto_id):
        return jsonify({"dados": produtos.buscar(produto_id), "sucesso": True}), 200

    @routes.post("/produtos")
    def criar_produto():
        resultado = produtos.criar(request.get_json(silent=True))
        return jsonify({"dados": resultado, "sucesso": True, "mensagem": "Produto criado"}), 201

    @routes.put("/produtos/<int:produto_id>")
    def atualizar_produto(produto_id):
        produtos.atualizar(produto_id, request.get_json(silent=True))
        return jsonify({"sucesso": True, "mensagem": "Produto atualizado"}), 200

    @routes.delete("/produtos/<int:produto_id>")
    def deletar_produto(produto_id):
        produtos.deletar(produto_id)
        return jsonify({"sucesso": True, "mensagem": "Produto deletado"}), 200

    @routes.get("/usuarios")
    def listar_usuarios():
        return jsonify({"dados": usuarios.listar(), "sucesso": True}), 200

    @routes.get("/usuarios/<int:usuario_id>")
    def buscar_usuario(usuario_id):
        return jsonify({"dados": usuarios.buscar(usuario_id), "sucesso": True}), 200

    @routes.post("/usuarios")
    def criar_usuario():
        resultado = usuarios.criar(request.get_json(silent=True))
        return jsonify({"dados": resultado, "sucesso": True}), 201

    @routes.post("/login")
    def login():
        usuario = usuarios.login(request.get_json(silent=True))
        return jsonify({"dados": usuario, "sucesso": True, "mensagem": "Login OK"}), 200

    @routes.post("/pedidos")
    def criar_pedido():
        pedido = pedidos.criar(request.get_json(silent=True))
        return jsonify({
            "dados": pedido,
            "sucesso": True,
            "mensagem": "Pedido criado com sucesso",
        }), 201

    @routes.get("/pedidos")
    def listar_todos_pedidos():
        return jsonify({"dados": pedidos.listar_todos(), "sucesso": True}), 200

    @routes.get("/pedidos/usuario/<int:usuario_id>")
    def listar_pedidos_usuario(usuario_id):
        return jsonify({"dados": pedidos.listar_por_usuario(usuario_id), "sucesso": True}), 200

    @routes.put("/pedidos/<int:pedido_id>/status")
    def atualizar_status_pedido(pedido_id):
        pedidos.atualizar_status(pedido_id, request.get_json(silent=True))
        return jsonify({"sucesso": True, "mensagem": "Status atualizado"}), 200

    @routes.get("/relatorios/vendas")
    def relatorio_vendas():
        return jsonify({"dados": pedidos.relatorio_vendas(), "sucesso": True}), 200

    @routes.get("/health")
    def health_check():
        return jsonify(health.check()), 200

    @routes.post("/admin/reset-db")
    def reset_database():
        mensagem = admin.reset(request.headers.get("X-Admin-Token"))
        return jsonify({"mensagem": mensagem, "sucesso": True}), 200

    @routes.post("/admin/query")
    def executar_query():
        admin.executar_query(request.headers.get("X-Admin-Token"))
        return jsonify({"erro": "Execução de SQL arbitrária foi desativada", "sucesso": False}), 403

    app.register_blueprint(routes)

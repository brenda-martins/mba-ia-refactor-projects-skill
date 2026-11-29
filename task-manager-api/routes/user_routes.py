"""Views: rotas HTTP de usuários e login."""

from flask import Blueprint, jsonify, request

user_bp = Blueprint("users", __name__)


def register_user_routes(controller):
    @user_bp.route("/users", methods=["GET"])
    def get_users():
        dados, status = controller.listar()
        return jsonify(dados), status

    @user_bp.route("/users/<int:user_id>", methods=["GET"])
    def get_user(user_id):
        dados, status = controller.buscar(user_id)
        return jsonify(dados), status

    @user_bp.route("/users", methods=["POST"])
    def create_user():
        dados, status = controller.criar(request.get_json(silent=True))
        return jsonify(dados), status

    @user_bp.route("/users/<int:user_id>", methods=["PUT"])
    def update_user(user_id):
        dados, status = controller.atualizar(user_id, request.get_json(silent=True))
        return jsonify(dados), status

    @user_bp.route("/users/<int:user_id>", methods=["DELETE"])
    def delete_user(user_id):
        dados, status = controller.deletar(user_id)
        return jsonify(dados), status

    @user_bp.route("/users/<int:user_id>/tasks", methods=["GET"])
    def get_user_tasks(user_id):
        dados, status = controller.listar_tarefas(user_id)
        return jsonify(dados), status

    @user_bp.route("/login", methods=["POST"])
    def login():
        dados, status = controller.login(request.get_json(silent=True))
        return jsonify(dados), status

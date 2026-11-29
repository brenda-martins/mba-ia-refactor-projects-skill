"""Views: rotas HTTP de tarefas (sem regras de negócio)."""

from flask import Blueprint, jsonify, request

task_bp = Blueprint("tasks", __name__)


def register_task_routes(controller):
    @task_bp.route("/tasks", methods=["GET"])
    def get_tasks():
        dados, status = controller.listar()
        return jsonify(dados), status

    @task_bp.route("/tasks/<int:task_id>", methods=["GET"])
    def get_task(task_id):
        dados, status = controller.buscar(task_id)
        return jsonify(dados), status

    @task_bp.route("/tasks", methods=["POST"])
    def create_task():
        dados, status = controller.criar(request.get_json(silent=True))
        return jsonify(dados), status

    @task_bp.route("/tasks/<int:task_id>", methods=["PUT"])
    def update_task(task_id):
        dados, status = controller.atualizar(task_id, request.get_json(silent=True))
        return jsonify(dados), status

    @task_bp.route("/tasks/<int:task_id>", methods=["DELETE"])
    def delete_task(task_id):
        dados, status = controller.deletar(task_id)
        return jsonify(dados), status

    @task_bp.route("/tasks/search", methods=["GET"])
    def search_tasks():
        dados, status = controller.buscar_com_filtros(request.args)
        return jsonify(dados), status

    @task_bp.route("/tasks/stats", methods=["GET"])
    def task_stats():
        dados, status = controller.estatisticas()
        return jsonify(dados), status

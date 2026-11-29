"""Views: rotas HTTP de relatórios e categorias (sem regras de negócio)."""

from flask import Blueprint, jsonify, request

report_bp = Blueprint("reports", __name__)


def register_report_routes(controller):
    @report_bp.route("/reports/summary", methods=["GET"])
    def summary_report():
        dados, status = controller.resumo()
        return jsonify(dados), status

    @report_bp.route("/reports/user/<int:user_id>", methods=["GET"])
    def user_report(user_id):
        dados, status = controller.por_usuario(user_id)
        return jsonify(dados), status

    @report_bp.route("/categories", methods=["GET"])
    def get_categories():
        dados, status = controller.listar_categorias()
        return jsonify(dados), status

    @report_bp.route("/categories", methods=["POST"])
    def create_category():
        dados, status = controller.criar_categoria(request.get_json(silent=True))
        return jsonify(dados), status

    @report_bp.route("/categories/<int:cat_id>", methods=["PUT"])
    def update_category(cat_id):
        dados, status = controller.atualizar_categoria(cat_id, request.get_json(silent=True))
        return jsonify(dados), status

    @report_bp.route("/categories/<int:cat_id>", methods=["DELETE"])
    def delete_category(cat_id):
        dados, status = controller.deletar_categoria(cat_id)
        return jsonify(dados), status

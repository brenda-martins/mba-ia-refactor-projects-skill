"""Tratamento centralizado de erros HTTP."""

from flask import jsonify
from werkzeug.exceptions import HTTPException

from errors.api_error import ApiError


def register_error_handlers(app):
    @app.errorhandler(ApiError)
    def handle_api_error(error):
        return jsonify({"error": error.message}), error.status

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        return jsonify({"error": error.description}), error.code

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        app.logger.exception("erro não tratado: %s", error)
        return jsonify({"error": "Erro interno"}), 500

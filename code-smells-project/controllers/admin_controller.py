"""Endpoints administrativos protegidos/desativados."""

import secrets

from middlewares.error_handler import ApiError


class AdminController:
    def __init__(self, db, settings):
        self._db = db
        self._settings = settings

    def _exigir_token(self, token):
        if not self._settings.admin_token or not token or not secrets.compare_digest(
            token, self._settings.admin_token
        ):
            raise ApiError("Endpoint desativado", 403)

    def reset(self, token):
        self._exigir_token(token)
        self._db.reset()
        return "Banco de dados resetado"

    def executar_query(self, token):
        self._exigir_token(token)
        raise ApiError("Execução de SQL arbitrária foi desativada", 403)

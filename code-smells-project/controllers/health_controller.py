"""Health check sem exposição de segredos."""

from middlewares.error_handler import ApiError


class HealthController:
    def __init__(self, db):
        self._db = db

    def check(self):
        connection = self._db.get_connection()
        try:
            connection.execute("SELECT 1").fetchone()
            counts = {
                tabela: connection.execute(f"SELECT COUNT(*) FROM {tabela}").fetchone()[0]
                for tabela in ("produtos", "usuarios", "pedidos")
            }
        except Exception as error:
            raise ApiError("Database indisponível", 503) from error

        return {
            "status": "ok",
            "database": "connected",
            "counts": counts,
            "versao": "1.0.0",
            "ambiente": "producao",
        }

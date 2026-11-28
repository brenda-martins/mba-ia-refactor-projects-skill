"""Composition root da API de e-commerce."""

import logging

from flask import Flask
from flask_cors import CORS

from config.settings import Settings
from controllers.admin_controller import AdminController
from controllers.health_controller import HealthController
from controllers.pedido_controller import PedidoController
from controllers.produto_controller import ProdutoController
from controllers.usuario_controller import UsuarioController
from database import Database
from middlewares.error_handler import register_error_handlers
from models.pedido_model import PedidoRepository
from models.produto_model import ProdutoRepository
from models.usuario_model import UsuarioRepository
from services.notification_service import NotificationService
from views.routes import register_routes


def create_app(settings=None):
    settings = settings or Settings.from_env()

    app = Flask(__name__)
    app.config["SECRET_KEY"] = settings.secret_key
    app.config["DEBUG"] = settings.debug
    CORS(app, origins=settings.cors_origins)

    database = Database(settings.database_path)
    database.get_connection()

    controllers = {
        "produtos": ProdutoController(ProdutoRepository(database)),
        "usuarios": UsuarioController(UsuarioRepository(database)),
        "pedidos": PedidoController(
            PedidoRepository(database), UsuarioRepository(database), NotificationService()
        ),
        "health": HealthController(database),
        "admin": AdminController(database, settings),
    }

    register_routes(app, controllers)
    register_error_handlers(app)
    app.extensions["settings"] = settings
    app.extensions["database"] = database
    return app


app = create_app()

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    settings = app.extensions["settings"]
    app.run(host="0.0.0.0", port=settings.port, debug=settings.debug)

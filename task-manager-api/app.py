"""Composition root da Task Manager API."""

import logging

from flask import Flask, jsonify
from flask_cors import CORS

from config.settings import Settings
from controllers.report_controller import ReportController
from controllers.task_controller import TaskController
from controllers.user_controller import UserController
from database import db
from middlewares.error_handler import register_error_handlers
from routes.report_routes import register_report_routes, report_bp
from routes.task_routes import register_task_routes, task_bp
from routes.user_routes import register_user_routes, user_bp
from services.category_service import CategoryService
from services.notification_service import NotificationService
from services.report_service import ReportService
from services.task_service import TaskService
from services.user_service import UserService
from utils.time import utcnow


def create_app(settings=None):
    settings = settings or Settings.from_env()

    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = settings.database_url
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["SECRET_KEY"] = settings.secret_key
    app.config["DEBUG"] = settings.debug

    CORS(app, origins=settings.cors_origins)
    db.init_app(app)

    notifier = NotificationService(settings.smtp)
    controllers = {
        "tasks": TaskController(TaskService(notifier=notifier)),
        "users": UserController(UserService(settings)),
        "reports": ReportController(ReportService(), CategoryService()),
    }

    register_task_routes(controllers["tasks"])
    register_user_routes(controllers["users"])
    register_report_routes(controllers["reports"])
    app.register_blueprint(task_bp)
    app.register_blueprint(user_bp)
    app.register_blueprint(report_bp)

    @app.route("/health")
    def health():
        return jsonify({"status": "ok", "timestamp": str(utcnow())}), 200

    @app.route("/")
    def index():
        return jsonify({"message": "Task Manager API", "version": "1.0"}), 200

    register_error_handlers(app)

    with app.app_context():
        db.create_all()

    app.extensions["settings"] = settings
    return app


app = create_app()

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    settings = app.extensions["settings"]
    app.run(host="0.0.0.0", port=settings.port, debug=settings.debug)

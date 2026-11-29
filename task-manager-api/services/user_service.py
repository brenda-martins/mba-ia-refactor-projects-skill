"""Regras de negócio e persistência do agregado User."""

from itsdangerous import BadSignature, URLSafeTimedSerializer
from sqlalchemy import func

from database import db
from errors.api_error import ApiError
from models.task import Task
from models.user import User
from utils.constants import MIN_PASSWORD_LENGTH, VALID_ROLES
from utils.helpers import validate_email


class UserService:
    def __init__(self, settings):
        self.settings = settings
        self.serializer = URLSafeTimedSerializer(settings.secret_key)

    def listar(self):
        rows = (
            db.session.query(User, func.count(Task.id).label("task_count"))
            .outerjoin(Task, Task.user_id == User.id)
            .group_by(User.id)
            .order_by(User.id)
            .all()
        )
        return [{**user.to_dict(), "task_count": total} for user, total in rows]

    def buscar(self, user_id):
        user = db.session.get(User, user_id)
        if not user:
            raise ApiError("Usuário não encontrado", 404)
        tasks = db.session.query(Task).filter_by(user_id=user_id).order_by(Task.id).all()
        return {**user.to_dict(), "tasks": [task.to_dict() for task in tasks]}

    def criar(self, payload):
        if not isinstance(payload, dict):
            raise ApiError("Dados inválidos")
        nome = payload.get("name")
        email = payload.get("email")
        senha = payload.get("password")
        role = payload.get("role", "user")

        if not nome or not email or not senha:
            raise ApiError("Nome, email e senha são obrigatórios")
        if not validate_email(email):
            raise ApiError("Email inválido")
        if len(senha) < MIN_PASSWORD_LENGTH:
            raise ApiError(f"Senha deve ter no mínimo {MIN_PASSWORD_LENGTH} caracteres")
        if role not in VALID_ROLES:
            raise ApiError("Role inválido")
        if db.session.query(User.id).filter_by(email=email).first():
            raise ApiError("Email já cadastrado", 409)

        user = User(name=nome, email=email, role=role)
        user.set_password(senha)
        db.session.add(user)
        try:
            db.session.commit()
        except Exception:
            db.session.rollback()
            raise
        return user.to_dict()

    def atualizar(self, user_id, payload):
        user = db.session.get(User, user_id)
        if not user:
            raise ApiError("Usuário não encontrado", 404)
        if not isinstance(payload, dict):
            raise ApiError("Dados inválidos")

        if "name" in payload:
            user.name = payload["name"]
        if "email" in payload:
            if not validate_email(payload["email"]):
                raise ApiError("Email inválido")
            existe = db.session.query(User.id).filter_by(email=payload["email"]).first()
            if existe and existe.id != user_id:
                raise ApiError("Email já cadastrado", 409)
            user.email = payload["email"]
        if "password" in payload:
            if len(payload["password"]) < MIN_PASSWORD_LENGTH:
                raise ApiError(f"Senha muito curta (mínimo {MIN_PASSWORD_LENGTH})")
            user.set_password(payload["password"])
        if "role" in payload:
            if payload["role"] not in VALID_ROLES:
                raise ApiError("Role inválido")
            user.role = payload["role"]
        if "active" in payload:
            user.active = bool(payload["active"])

        try:
            db.session.commit()
        except Exception:
            db.session.rollback()
            raise
        return user.to_dict()

    def deletar(self, user_id):
        user = db.session.get(User, user_id)
        if not user:
            raise ApiError("Usuário não encontrado", 404)
        for task in db.session.query(Task).filter_by(user_id=user_id).all():
            db.session.delete(task)
        db.session.delete(user)
        try:
            db.session.commit()
        except Exception:
            db.session.rollback()
            raise

    def listar_tarefas(self, user_id):
        if not db.session.get(User, user_id):
            raise ApiError("Usuário não encontrado", 404)
        tasks = db.session.query(Task).filter_by(user_id=user_id).order_by(Task.id).all()
        return [{
            "id": task.id,
            "title": task.title,
            "description": task.description,
            "status": task.status,
            "priority": task.priority,
            "created_at": str(task.created_at),
            "due_date": str(task.due_date) if task.due_date else None,
            "overdue": task.is_overdue(),
        } for task in tasks]

    def autenticar(self, payload):
        if not isinstance(payload, dict):
            raise ApiError("Dados inválidos")
        email = payload.get("email")
        senha = payload.get("password")
        if not email or not senha:
            raise ApiError("Email e senha são obrigatórios")

        user = db.session.query(User).filter_by(email=email).first()
        if not user or not user.check_password(senha):
            raise ApiError("Credenciais inválidas", 401)
        if not user.active:
            raise ApiError("Usuário inativo", 403)

        token = self.serializer.dumps({"sub": user.id, "role": user.role})
        return {
            "message": "Login realizado com sucesso",
            "user": user.to_dict(),
            "token": token,
        }

    def verificar_token(self, token):
        try:
            return self.serializer.loads(token, max_age=self.settings.jwt_max_age)
        except BadSignature as error:
            raise ApiError("Token inválido", 401) from error

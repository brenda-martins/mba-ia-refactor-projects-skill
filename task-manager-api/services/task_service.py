"""Regras de negócio e persistência do agregado Task."""

from sqlalchemy import func, or_
from sqlalchemy.orm import joinedload

from database import db
from errors.api_error import ApiError
from models.category import Category
from models.task import Task
from models.user import User
from utils.helpers import process_task_data


class TaskService:
    def __init__(self, notifier=None):
        self.notifier = notifier

    def listar(self):
        tasks = (
            db.session.query(Task)
            .options(joinedload(Task.user), joinedload(Task.category))
            .order_by(Task.id)
            .all()
        )
        return [{
            **task.to_dict(),
            "overdue": task.is_overdue(),
            "user_name": task.user.name if task.user else None,
            "category_name": task.category.name if task.category else None,
        } for task in tasks]

    def buscar(self, task_id):
        task = db.session.get(Task, task_id)
        if not task:
            raise ApiError("Task não encontrada", 404)
        return {**task.to_dict(), "overdue": task.is_overdue()}

    def criar(self, payload):
        dados = process_task_data(payload)
        if dados.get("user_id") and not db.session.get(User, dados["user_id"]):
            raise ApiError("Usuário não encontrado", 404)
        if dados.get("category_id") and not db.session.get(Category, dados["category_id"]):
            raise ApiError("Categoria não encontrada", 404)

        task = Task()
        for campo in ("title", "description", "status", "priority", "user_id", "category_id", "due_date", "tags"):
            if campo in dados:
                setattr(task, campo, dados[campo])
        db.session.add(task)
        try:
            db.session.commit()
        except Exception:
            db.session.rollback()
            raise
        if self.notifier and task.user_id:
            self.notifier.notify_task_assigned(task.user, task)
        return task.to_dict()

    def atualizar(self, task_id, payload):
        task = db.session.get(Task, task_id)
        if not task:
            raise ApiError("Task não encontrada", 404)
        dados = process_task_data(payload, existing=task.to_dict())

        if "user_id" in dados and dados["user_id"] and not db.session.get(User, dados["user_id"]):
            raise ApiError("Usuário não encontrado", 404)
        if "category_id" in dados and dados["category_id"] and not db.session.get(Category, dados["category_id"]):
            raise ApiError("Categoria não encontrada", 404)

        for campo in ("title", "description", "status", "priority", "user_id", "category_id", "due_date", "tags"):
            if campo in dados:
                setattr(task, campo, dados[campo])
        try:
            db.session.commit()
        except Exception:
            db.session.rollback()
            raise
        return task.to_dict()

    def deletar(self, task_id):
        task = db.session.get(Task, task_id)
        if not task:
            raise ApiError("Task não encontrada", 404)
        db.session.delete(task)
        try:
            db.session.commit()
        except Exception:
            db.session.rollback()
            raise

    def buscar_com_filtros(self, filtros):
        query = db.session.query(Task)
        if filtros.get("q"):
            termo = f"%{filtros['q']}%"
            query = query.filter(or_(Task.title.like(termo), Task.description.like(termo)))
        if filtros.get("status"):
            query = query.filter(Task.status == filtros["status"])
        for campo, coluna in (("priority", Task.priority), ("user_id", Task.user_id)):
            if filtros.get(campo):
                try:
                    valor = int(filtros[campo])
                except (TypeError, ValueError):
                    raise ApiError(f"{campo} inválido", 400)
                query = query.filter(coluna == valor)
        return [task.to_dict() for task in query.order_by(Task.id).all()]

    def estatisticas(self):
        total = db.session.query(func.count(Task.id)).scalar()
        por_status = dict(
            db.session.query(Task.status, func.count(Task.id)).group_by(Task.status).all()
        )
        from utils.time import utcnow

        atrasadas = (
            db.session.query(func.count(Task.id))
            .filter(Task.due_date < utcnow(), Task.status.notin_(("done", "cancelled")))
            .scalar()
        )
        done = por_status.get("done", 0)
        return {
            "total": total,
            "pending": por_status.get("pending", 0),
            "in_progress": por_status.get("in_progress", 0),
            "done": done,
            "cancelled": por_status.get("cancelled", 0),
            "overdue": atrasadas,
            "completion_rate": round((done / total) * 100, 2) if total else 0,
        }

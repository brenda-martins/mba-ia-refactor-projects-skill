"""Agregações de relatório em consultas únicas (sem N+1)."""

from datetime import timedelta

from sqlalchemy import case, func

from database import db
from errors.api_error import ApiError
from models.category import Category
from models.task import Task
from models.user import User
from utils.time import utcnow


class ReportService:
    def resumo(self):
        total_tasks = db.session.query(func.count(Task.id)).scalar()
        total_users = db.session.query(func.count(User.id)).scalar()
        total_categories = db.session.query(func.count(Category.id)).scalar()

        por_status = dict(db.session.query(Task.status, func.count(Task.id)).group_by(Task.status).all())
        por_prioridade = dict(db.session.query(Task.priority, func.count(Task.id)).group_by(Task.priority).all())

        atrasadas = (
            db.session.query(Task.id, Task.title, Task.due_date)
            .filter(Task.due_date < utcnow(), Task.status.notin_(("done", "cancelled")))
            .order_by(Task.id)
            .all()
        )
        agora = utcnow()
        sete_dias = agora - timedelta(days=7)
        recentes = db.session.query(func.count(Task.id)).filter(Task.created_at >= sete_dias).scalar()
        recentes_concluidas = (
            db.session.query(func.count(Task.id))
            .filter(Task.status == "done", Task.updated_at >= sete_dias)
            .scalar()
        )

        produtividade = (
            db.session.query(
                User.id.label("user_id"),
                User.name.label("user_name"),
                func.count(Task.id).label("total_tasks"),
                func.sum(case((Task.status == "done", 1), else_=0)).label("completed_tasks"),
            )
            .outerjoin(Task, Task.user_id == User.id)
            .group_by(User.id, User.name)
            .order_by(User.id)
            .all()
        )

        return {
            "generated_at": str(agora),
            "overview": {
                "total_tasks": total_tasks,
                "total_users": total_users,
                "total_categories": total_categories,
            },
            "tasks_by_status": {status: por_status.get(status, 0) for status in
                                ("pending", "in_progress", "done", "cancelled")},
            "tasks_by_priority": {
                nome: por_prioridade.get(prioridade, 0)
                for prioridade, nome in enumerate(("critical", "high", "medium", "low", "minimal"), start=1)
            },
            "overdue": {
                "count": len(atrasadas),
                "tasks": [{
                    "id": tarefa.id,
                    "title": tarefa.title,
                    "due_date": str(tarefa.due_date),
                    "days_overdue": (agora - tarefa.due_date).days,
                } for tarefa in atrasadas],
            },
            "recent_activity": {
                "tasks_created_last_7_days": recentes,
                "tasks_completed_last_7_days": recentes_concluidas,
            },
            "user_productivity": [{
                "user_id": linha.user_id,
                "user_name": linha.user_name,
                "total_tasks": linha.total_tasks,
                "completed_tasks": linha.completed_tasks or 0,
                "completion_rate": round(((linha.completed_tasks or 0) / linha.total_tasks) * 100, 2)
                if linha.total_tasks else 0,
            } for linha in produtividade],
        }

    def por_usuario(self, user_id):
        user = db.session.get(User, user_id)
        if not user:
            raise ApiError("Usuário não encontrado", 404)
        tasks = db.session.query(Task).filter_by(user_id=user_id).all()
        total = len(tasks)
        done = sum(1 for task in tasks if task.status == "done")
        return {
            "user": {"id": user.id, "name": user.name, "email": user.email},
            "statistics": {
                "total_tasks": total,
                "done": done,
                "pending": sum(1 for task in tasks if task.status == "pending"),
                "in_progress": sum(1 for task in tasks if task.status == "in_progress"),
                "cancelled": sum(1 for task in tasks if task.status == "cancelled"),
                "overdue": sum(1 for task in tasks if task.is_overdue()),
                "high_priority": sum(1 for task in tasks if task.priority <= 2),
                "completion_rate": round((done / total) * 100, 2) if total else 0,
            },
        }

    def categorias(self):
        rows = (
            db.session.query(Category, func.count(Task.id).label("task_count"))
            .outerjoin(Task, Task.category_id == Category.id)
            .group_by(Category.id)
            .order_by(Category.id)
            .all()
        )
        return [{**categoria.to_dict(), "task_count": total} for categoria, total in rows]

"""Regras de negócio e persistência do agregado Category."""

from database import db
from errors.api_error import ApiError
from models.category import Category
from models.task import Task
from utils.constants import DEFAULT_COLOR
from utils.helpers import is_valid_color


class CategoryService:
    def criar(self, payload):
        if not isinstance(payload, dict) or not payload.get("name"):
            raise ApiError("Nome é obrigatório")
        color = payload.get("color", DEFAULT_COLOR)
        if not is_valid_color(color):
            raise ApiError("Cor inválida")
        category = Category(name=payload["name"], description=payload.get("description", ""), color=color)
        db.session.add(category)
        try:
            db.session.commit()
        except Exception:
            db.session.rollback()
            raise
        return category.to_dict()

    def atualizar(self, category_id, payload):
        category = db.session.get(Category, category_id)
        if not category:
            raise ApiError("Categoria não encontrada", 404)
        if not isinstance(payload, dict):
            raise ApiError("Dados inválidos")
        for campo in ("name", "description", "color"):
            if campo in payload:
                if campo == "color" and not is_valid_color(payload[campo]):
                    raise ApiError("Cor inválida")
                setattr(category, campo, payload[campo])
        try:
            db.session.commit()
        except Exception:
            db.session.rollback()
            raise
        return category.to_dict()

    def deletar(self, category_id):
        category = db.session.get(Category, category_id)
        if not category:
            raise ApiError("Categoria não encontrada", 404)
        for task in db.session.query(Task).filter_by(category_id=category_id).all():
            task.category_id = None
        db.session.delete(category)
        try:
            db.session.commit()
        except Exception:
            db.session.rollback()
            raise

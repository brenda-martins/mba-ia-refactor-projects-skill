"""Funções puras de apoio (sem dependência de Flask)."""

import re

from errors.api_error import ApiError
from utils.constants import MAX_TITLE_LENGTH, MIN_PRIORITY, MIN_TITLE_LENGTH, MAX_PRIORITY, VALID_STATUSES
from utils.time import parse_date as parse_date_value


def format_date(date_obj):
    return str(date_obj) if date_obj else None


def calculate_percentage(part, total):
    return round((part / total) * 100, 2) if total else 0


def validate_email(email):
    return bool(re.match(r"^[a-zA-Z0-9+_.-]+@[a-zA-Z0-9.-]+$", email or ""))


def sanitize_string(value):
    return value.strip() if value else value


def parse_date(value):
    return parse_date_value(value)


def is_valid_color(color):
    return bool(color and len(color) == 7 and color.startswith("#"))


def process_task_data(payload, existing=None):
    """Validação única para criação e atualização de tarefa."""
    if not isinstance(payload, dict):
        raise ApiError("Dados inválidos")
    result = {}
    base = existing or {}

    if "title" in payload or existing is None:
        title = sanitize_string(payload.get("title"))
        if not title or not MIN_TITLE_LENGTH <= len(title) <= MAX_TITLE_LENGTH:
            raise ApiError(f"Título deve ter entre {MIN_TITLE_LENGTH} e {MAX_TITLE_LENGTH} caracteres")
        result["title"] = title

    if "description" in payload:
        result["description"] = payload.get("description") or ""

    if "status" in payload:
        if payload["status"] not in VALID_STATUSES:
            raise ApiError("Status inválido")
        result["status"] = payload["status"]

    if "priority" in payload:
        try:
            priority = int(payload["priority"])
        except (TypeError, ValueError):
            raise ApiError("Prioridade inválida")
        if not MIN_PRIORITY <= priority <= MAX_PRIORITY:
            raise ApiError(f"Prioridade deve ser entre {MIN_PRIORITY} e {MAX_PRIORITY}")
        result["priority"] = priority

    if "due_date" in payload:
        parsed = parse_date_value(payload["due_date"])
        if payload["due_date"] and not parsed:
            raise ApiError("Data inválida")
        result["due_date"] = parsed

    if "tags" in payload:
        tags = payload["tags"]
        result["tags"] = ",".join(tags) if isinstance(tags, list) else tags

    for campo in ("user_id", "category_id"):
        if campo in payload:
            result[campo] = payload[campo]
        elif existing is None:
            result[campo] = None
    return {**{k: base.get(k) for k in ("user_id", "category_id") if k in base}, **result}

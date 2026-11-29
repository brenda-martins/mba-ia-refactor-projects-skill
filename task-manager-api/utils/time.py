"""Utilitários de data sem APIs de fuso horário deprecadas no Python 3.12."""

from datetime import datetime, timezone


def utcnow():
    """UTC naive, compatível com colunas DateTime sem timezone do SQLite."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def parse_date(value):
    if not value:
        return None
    if isinstance(value, datetime):
        return value
    for formato in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(str(value), formato)
        except ValueError:
            continue
    return None

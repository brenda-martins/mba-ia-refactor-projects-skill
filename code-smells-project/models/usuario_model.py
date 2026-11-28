"""Persistência e autenticação do agregado Usuario."""

from werkzeug.security import check_password_hash, generate_password_hash

from .base import usuario_para_dict


USUARIO_COLUMNS = "id, nome, email, senha_hash, tipo, criado_em"


class UsuarioRepository:
    def __init__(self, db):
        self._db = db

    def listar_todos(self):
        connection = self._db.get_connection()
        rows = connection.execute(f"SELECT {USUARIO_COLUMNS} FROM usuarios ORDER BY id").fetchall()
        return [usuario_para_dict(row) for row in rows]

    def buscar_por_id(self, usuario_id):
        connection = self._db.get_connection()
        row = connection.execute(
            f"SELECT {USUARIO_COLUMNS} FROM usuarios WHERE id = ?", (usuario_id,)
        ).fetchone()
        return usuario_para_dict(row) if row else None

    def buscar_por_email(self, email):
        connection = self._db.get_connection()
        row = connection.execute(
            f"SELECT {USUARIO_COLUMNS} FROM usuarios WHERE email = ?", (email,)
        ).fetchone()
        return usuario_para_dict(row, incluir_hash=True) if row else None

    def criar(self, usuario, senha):
        connection = self._db.get_connection()
        cursor = connection.execute(
            "INSERT INTO usuarios (nome, email, senha_hash, tipo) VALUES (?, ?, ?, ?)",
            (usuario["nome"], usuario["email"], generate_password_hash(senha), usuario.get("tipo", "cliente")),
        )
        connection.commit()
        return cursor.lastrowid

    def autenticar(self, email, senha):
        usuario = self.buscar_por_email(email)
        if not usuario:
            return None
        try:
            if not check_password_hash(usuario["senha_hash"], senha):
                return None
        except (TypeError, ValueError):
            return None
        return usuario_para_dict(
            {"id": usuario["id"], "nome": usuario["nome"], "email": usuario["email"],
             "tipo": usuario["tipo"], "criado_em": usuario["criado_em"]}
        )

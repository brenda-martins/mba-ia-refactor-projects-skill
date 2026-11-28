"""Orquestração dos casos de uso de Usuario."""

from middlewares.error_handler import ApiError
from models.usuario_model import UsuarioRepository


class UsuarioController:
    def __init__(self, repositorio):
        self.repositorio = repositorio

    def listar(self):
        return self.repositorio.listar_todos()

    def buscar(self, usuario_id):
        usuario = self.repositorio.buscar_por_id(usuario_id)
        if not usuario:
            raise ApiError("Usuário não encontrado", 404)
        return usuario

    def criar(self, payload):
        from .validators import validar_usuario

        usuario = validar_usuario(payload)
        if self.repositorio.buscar_por_email(usuario["email"]):
            raise ApiError("Email já cadastrado", 409)
        usuario_id = self.repositorio.criar(usuario, usuario.pop("senha"))
        return {"id": usuario_id}

    def login(self, payload):
        if not isinstance(payload, dict):
            raise ApiError("Dados inválidos", 400)
        email = payload.get("email")
        senha = payload.get("senha")
        if not email or not senha:
            raise ApiError("Email e senha são obrigatórios", 400)

        usuario = self.repositorio.autenticar(email, senha)
        if not usuario:
            raise ApiError("Email ou senha inválidos", 401)
        return usuario

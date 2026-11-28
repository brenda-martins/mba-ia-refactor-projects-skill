"""Orquestração dos casos de uso de Pedido."""

from middlewares.error_handler import ApiError
from models.base import STATUS_VALIDOS
from models.pedido_model import EstoqueInsuficiente, ProdutoNaoEncontrado


class PedidoController:
    def __init__(self, repositorio, usuarios, notificador):
        self.repositorio = repositorio
        self.usuarios = usuarios
        self.notificador = notificador

    def criar(self, payload):
        from .validators import validar_itens_pedido

        usuario_id, itens = validar_itens_pedido(payload)
        if not self.usuarios.buscar_por_id(usuario_id):
            raise ApiError("Usuário não encontrado", 404)

        try:
            pedido = self.repositorio.criar(usuario_id, itens)
        except (ProdutoNaoEncontrado, EstoqueInsuficiente) as error:
            raise ApiError(str(error), 400)

        self.notificador.pedido_criado(pedido["pedido_id"], usuario_id)
        return pedido

    def listar_todos(self):
        return self.repositorio.listar_todos()

    def listar_por_usuario(self, usuario_id):
        return self.repositorio.listar_por_usuario(usuario_id)

    def atualizar_status(self, pedido_id, payload):
        status = payload.get("status") if isinstance(payload, dict) else None
        if status not in STATUS_VALIDOS:
            raise ApiError("Status inválido", 400)
        self.repositorio.atualizar_status(pedido_id, status)
        self.notificador.status_alterado(pedido_id, status)
        return {"status": status}

    def relatorio_vendas(self):
        return self.repositorio.relatorio_vendas()

"""Orquestração dos casos de uso de Produto."""

from middlewares.error_handler import ApiError
from models.produto_model import ProdutoRepository


class ProdutoController:
    def __init__(self, repositorio):
        self.repositorio = repositorio

    def listar(self):
        return self.repositorio.listar_todos()

    def buscar(self, produto_id):
        produto = self.repositorio.buscar_por_id(produto_id)
        if not produto:
            raise ApiError("Produto não encontrado", 404)
        return produto

    def criar(self, payload):
        from .validators import validar_produto

        produto = validar_produto(payload)
        produto_id = self.repositorio.criar(produto)
        return {"id": produto_id}

    def atualizar(self, produto_id, payload):
        from .validators import validar_produto

        existente = self.repositorio.buscar_por_id(produto_id)
        if not existente:
            raise ApiError("Produto não encontrado", 404)
        if not isinstance(payload, dict):
            raise ApiError("Dados inválidos", 400)

        combinado = {**existente, **payload}
        produto = validar_produto(combinado)
        self.repositorio.atualizar(produto_id, produto)
        return {"id": produto_id}

    def deletar(self, produto_id):
        if not self.repositorio.buscar_por_id(produto_id):
            raise ApiError("Produto não encontrado", 404)
        self.repositorio.deletar(produto_id)

    def buscar_avancado(self, params):
        try:
            preco_min = float(params["preco_min"]) if params.get("preco_min") else None
            preco_max = float(params["preco_max"]) if params.get("preco_max") else None
        except (TypeError, ValueError):
            raise ApiError("Filtro de preço inválido", 400)
        return self.repositorio.buscar(
            termo=params.get("q", ""),
            categoria=params.get("categoria"),
            preco_min=preco_min,
            preco_max=preco_max,
        )

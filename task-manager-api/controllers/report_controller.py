"""Orquestração HTTP dos relatórios e categorias."""


class ReportController:
    def __init__(self, report_service, category_service):
        self.relatorios = report_service
        self.categorias = category_service

    def resumo(self):
        return self.relatorios.resumo(), 200

    def por_usuario(self, user_id):
        return self.relatorios.por_usuario(user_id), 200

    def listar_categorias(self):
        return self.relatorios.categorias(), 200

    def criar_categoria(self, payload):
        return self.categorias.criar(payload), 201

    def atualizar_categoria(self, category_id, payload):
        return self.categorias.atualizar(category_id, payload), 200

    def deletar_categoria(self, category_id):
        self.categorias.deletar(category_id)
        return {"message": "Categoria deletada"}, 200

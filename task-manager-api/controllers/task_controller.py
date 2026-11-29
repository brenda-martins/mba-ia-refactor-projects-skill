"""Orquestração HTTP dos casos de uso de Task."""


class TaskController:
    def __init__(self, task_service):
        self.service = task_service

    def listar(self):
        return self.service.listar(), 200

    def buscar(self, task_id):
        return self.service.buscar(task_id), 200

    def criar(self, payload):
        return self.service.criar(payload), 201

    def atualizar(self, task_id, payload):
        return self.service.atualizar(task_id, payload), 200

    def deletar(self, task_id):
        self.service.deletar(task_id)
        return {"message": "Task deletada com sucesso"}, 200

    def buscar_com_filtros(self, filtros):
        return self.service.buscar_com_filtros(filtros), 200

    def estatisticas(self):
        return self.service.estatisticas(), 200

"""Orquestração HTTP dos casos de uso de User."""


class UserController:
    def __init__(self, user_service):
        self.service = user_service

    def listar(self):
        return self.service.listar(), 200

    def buscar(self, user_id):
        return self.service.buscar(user_id), 200

    def criar(self, payload):
        return self.service.criar(payload), 201

    def atualizar(self, user_id, payload):
        return self.service.atualizar(user_id, payload), 200

    def deletar(self, user_id):
        self.service.deletar(user_id)
        return {"message": "Usuário deletado com sucesso"}, 200

    def listar_tarefas(self, user_id):
        return self.service.listar_tarefas(user_id), 200

    def login(self, payload):
        return self.service.autenticar(payload), 200

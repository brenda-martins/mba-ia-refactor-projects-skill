'use strict';

class UserController {
  constructor(userRepository) {
    this.users = userRepository;
  }

  async delete(req, res, next) {
    try {
      const userId = Number(req.params.id);
      if (!Number.isInteger(userId) || userId <= 0) {
        return res.status(400).send('ID inválido');
      }
      const resultado = await this.users.deleteById(userId);
      if (!resultado.changes) return res.status(404).send('Usuário não encontrado');
      return res.status(200).send('Usuário deletado; matrículas e pagamentos foram removidos em cascata.');
    } catch (error) {
      return next(error);
    }
  }
}

module.exports = { UserController };

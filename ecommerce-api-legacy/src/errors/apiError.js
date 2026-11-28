'use strict';

/** Erro de domínio com status HTTP associado (convertido no middleware). */
class ApiError extends Error {
  constructor(message, status = 400) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

module.exports = { ApiError };

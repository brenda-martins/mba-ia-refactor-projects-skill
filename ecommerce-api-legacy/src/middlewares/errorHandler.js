'use strict';

const logger = require('../utils/logger');

function errorHandler(error, req, res, next) { // eslint-disable-line no-unused-vars
  const status = error.status || 500;
  if (status >= 500) logger.error('erro.interno', { message: error.message });
  const body = status >= 500
    ? { error: 'Erro interno' }
    : { error: error.message };
  return res.status(status).json(body);
}

module.exports = { errorHandler };

'use strict';

const crypto = require('crypto');
const { ApiError } = require('../errors/apiError');

function requireAdmin(settings) {
  return (req, res, next) => {
    const token = req.get('X-Admin-Token');
    if (!settings.adminToken || !token ||
        token.length !== settings.adminToken.length ||
        !crypto.timingSafeEqual(Buffer.from(token), Buffer.from(settings.adminToken))) {
      return next(new ApiError('Endpoint desativado', 403));
    }
    return next();
  };
}

module.exports = { requireAdmin };

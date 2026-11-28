'use strict';

const express = require('express');
const { requireAdmin } = require('../middlewares/requireAdmin');

/** Camada de views: somente roteamento e delegação aos controllers. */
function createRouter(controllers, settings) {
  const router = express.Router();

  router.get('/', (req, res) => res.status(200).json({
    message: 'Frankenstein LMS API',
    endpoints: ['/api/checkout', '/api/admin/financial-report', '/api/users/:id', '/health'],
  }));

  router.get('/health', (req, res, next) => controllers.health.check(req, res, next));
  router.post('/api/checkout', (req, res, next) => controllers.checkout.checkout(req, res, next));
  router.get('/api/admin/financial-report', requireAdmin(settings), (req, res, next) =>
    controllers.report.financialReport(req, res, next));
  router.delete('/api/users/:id', requireAdmin(settings), (req, res, next) =>
    controllers.user.delete(req, res, next));

  return router;
}

module.exports = { createRouter };

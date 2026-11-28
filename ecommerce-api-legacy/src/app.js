'use strict';

const express = require('express');

const { fromEnv } = require('./config/settings');
const { createConnection, initialize } = require('./database/connection');
const { errorHandler } = require('./middlewares/errorHandler');
const { CheckoutController } = require('./controllers/checkoutController');
const { HealthController } = require('./controllers/healthController');
const { ReportController } = require('./controllers/reportController');
const { UserController } = require('./controllers/userController');
const { AuditLogRepository } = require('./models/auditLogRepository');
const { CourseRepository } = require('./models/courseRepository');
const { EnrollmentRepository } = require('./models/enrollmentRepository');
const { PaymentRepository } = require('./models/paymentRepository');
const { UserRepository } = require('./models/userRepository');
const { CheckoutService } = require('./services/checkoutService');
const { PaymentGateway } = require('./services/paymentGateway');
const { ReportService } = require('./services/reportService');
const { Cache } = require('./utils/cache');
const { createRouter } = require('./views/routes');

/** Composition root: cria dependências uma única vez e as injeta. */
async function createApp(settings = fromEnv()) {
  const app = express();
  app.use(express.json());

  const db = createConnection(settings.databasePath);
  const client = await initialize(db);
  const cache = new Cache();

  const repositories = {
    courses: new CourseRepository(client),
    users: new UserRepository(client),
    enrollments: new EnrollmentRepository(client),
    payments: new PaymentRepository(client),
    auditLogs: new AuditLogRepository(client),
  };

  const checkoutService = new CheckoutService({
    ...repositories,
    client,
    cache,
    gateway: new PaymentGateway(settings.paymentGatewayKey),
  });

  const controllers = {
    checkout: new CheckoutController(checkoutService),
    report: new ReportController(new ReportService(client)),
    user: new UserController(repositories.users),
    health: new HealthController(client),
  };

  app.use(createRouter(controllers, settings));
  app.use(errorHandler);

  app.locals.settings = settings;
  app.locals.database = db;
  return app;
}

async function start() {
  const settings = fromEnv();
  const app = await createApp(settings);
  app.listen(settings.port, () => {
    console.log(`LMS API rodando na porta ${settings.port} (ambiente: ${settings.env})`);
  });
}

if (require.main === module) {
  start().catch((error) => {
    console.error('Falha ao iniciar aplicação:', error.message);
    process.exitCode = 1;
  });
}

module.exports = { createApp };

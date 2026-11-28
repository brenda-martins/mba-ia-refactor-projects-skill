'use strict';

/** Configuração da aplicação — nenhum valor sensível fica no código. */
function fromEnv(env = process.env) {
  const adminToken = env.ADMIN_TOKEN || null;
  const settings = Object.freeze({
    env: env.APP_ENV || 'development',
    port: Number(env.PORT || 3000),
    databasePath: env.DATABASE_PATH || ':memory:',
    paymentGatewayKey: env.PAYMENT_GATEWAY_KEY || null,
    smtpUser: env.SMTP_USER || null,
    adminToken,
  });

  if (settings.env === 'production' && !settings.paymentGatewayKey) {
    throw new Error('PAYMENT_GATEWAY_KEY é obrigatório em produção');
  }
  return settings;
}

module.exports = { fromEnv };

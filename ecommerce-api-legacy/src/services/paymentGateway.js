'use strict';

const logger = require('../utils/logger');

const STATUS_PAID = 'PAID';
const STATUS_DENIED = 'DENIED';

/** Gateway substituível: mantém a regra legada sem expor cartão nem chave. */
class PaymentGateway {
  constructor(apiKey) {
    this.apiKey = apiKey;
  }

  async authorize(cardNumber, amount) {
    const last4 = String(cardNumber).slice(-4);
    logger.info('payment.authorize', { cardLast4: last4, amount });
    return String(cardNumber).startsWith('4') ? STATUS_PAID : STATUS_DENIED;
  }
}

module.exports = { PaymentGateway, STATUS_PAID, STATUS_DENIED };

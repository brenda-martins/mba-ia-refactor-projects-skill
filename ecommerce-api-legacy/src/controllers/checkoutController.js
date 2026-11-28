'use strict';

const { validateCheckoutInput } = require('./validators');

class CheckoutController {
  constructor(checkoutService) {
    this.checkoutService = checkoutService;
  }

  async checkout(req, res, next) {
    try {
      const input = validateCheckoutInput(req.body);
      const resultado = await this.checkoutService.executar(input);
      return res.status(200).json({ msg: 'Sucesso', enrollment_id: resultado.enrollment_id });
    } catch (error) {
      return next(error);
    }
  }
}

module.exports = { CheckoutController };

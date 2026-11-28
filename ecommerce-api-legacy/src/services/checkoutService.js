'use strict';

const { ApiError } = require('../errors/apiError');
const { withTransaction } = require('../database/connection');
const { hashPassword, DEFAULT_PASSWORD } = require('../utils/crypto');
const { STATUS_DENIED } = require('./paymentGateway');

class CheckoutService {
  constructor({ courses, users, enrollments, payments, auditLogs, gateway, cache, client }) {
    this.courses = courses;
    this.users = users;
    this.enrollments = enrollments;
    this.payments = payments;
    this.auditLogs = auditLogs;
    this.gateway = gateway;
    this.cache = cache;
    this.client = client;
  }

  async executar(input) {
    const course = await this.courses.findById(input.courseId);
    if (!course) throw new ApiError('Curso não encontrado', 404);

    let user = await this.users.findByEmail(input.email);
    if (!user) {
      const criado = await this.users.create(
        input.name,
        input.email,
        hashPassword(input.password || DEFAULT_PASSWORD),
      );
      user = { id: criado.lastID };
    }

    const status = await this.gateway.authorize(input.cardNumber, course.price);
    if (status === STATUS_DENIED) throw new ApiError('Pagamento recusado', 400);

    return withTransaction(this.client, async () => {
      const matricula = await this.enrollments.create(user.id, course.id);
      await this.payments.create(matricula.lastID, course.price, status);
      await this.auditLogs.register(`Checkout curso ${course.id} por ${user.id}`);
      this.cache.set(`last_checkout_${user.id}`, course.title);
      return { enrollment_id: matricula.lastID };
    });
  }
}

module.exports = { CheckoutService };

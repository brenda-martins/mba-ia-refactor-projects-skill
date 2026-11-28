'use strict';

class PaymentRepository {
  constructor(client) {
    this.client = client;
  }

  create(enrollmentId, amount, status) {
    return this.client.run(
      'INSERT INTO payments (enrollment_id, amount, status) VALUES (?, ?, ?)',
      [enrollmentId, amount, status],
    );
  }
}

module.exports = { PaymentRepository };

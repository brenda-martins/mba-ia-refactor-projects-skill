'use strict';

class HealthController {
  constructor(client) {
    this.client = client;
  }

  async check(req, res, next) {
    try {
      const row = await this.client.get('SELECT COUNT(*) AS total FROM courses');
      return res.status(200).json({ status: 'ok', database: 'connected', courses: row.total });
    } catch (error) {
      return next(error);
    }
  }
}

module.exports = { HealthController };

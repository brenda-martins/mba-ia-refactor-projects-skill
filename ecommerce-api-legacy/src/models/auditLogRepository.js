'use strict';

class AuditLogRepository {
  constructor(client) {
    this.client = client;
  }

  register(action) {
    return this.client.run(
      "INSERT INTO audit_logs (action, created_at) VALUES (?, datetime('now'))",
      [action],
    );
  }
}

module.exports = { AuditLogRepository };

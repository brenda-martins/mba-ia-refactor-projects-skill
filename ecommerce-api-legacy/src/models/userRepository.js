'use strict';

class UserRepository {
  constructor(client) {
    this.client = client;
  }

  findByEmail(email) {
    return this.client.get('SELECT id, name, email, pass_hash FROM users WHERE email = ?', [email]);
  }

  create(name, email, passwordHash) {
    return this.client.run('INSERT INTO users (name, email, pass_hash) VALUES (?, ?, ?)', [name, email, passwordHash]);
  }

  deleteById(userId) {
    return this.client.run('DELETE FROM users WHERE id = ?', [userId]);
  }
}

module.exports = { UserRepository };

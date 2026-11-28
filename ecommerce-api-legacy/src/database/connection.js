'use strict';

const sqlite3 = require('sqlite3');
const { hashPassword } = require('../utils/crypto');

const SCHEMA = `
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,
  email TEXT UNIQUE NOT NULL,
  pass_hash TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS courses (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  title TEXT NOT NULL,
  price REAL NOT NULL,
  active INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS enrollments (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  course_id INTEGER NOT NULL REFERENCES courses(id)
);
CREATE TABLE IF NOT EXISTS payments (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  enrollment_id INTEGER NOT NULL REFERENCES enrollments(id) ON DELETE CASCADE,
  amount REAL NOT NULL,
  status TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS audit_logs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  action TEXT NOT NULL,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
`;

function createConnection(path) {
  return new sqlite3.Database(path);
}

function promisify(db) {
  return {
    get(sql, params = []) {
      return new Promise((resolve, reject) => {
        db.get(sql, params, (error, row) => (error ? reject(error) : resolve(row)));
      });
    },
    all(sql, params = []) {
      return new Promise((resolve, reject) => {
        db.all(sql, params, (error, rows) => (error ? reject(error) : resolve(rows)));
      });
    },
    run(sql, params = []) {
      return new Promise((resolve, reject) => {
        db.run(sql, params, function onRun(error) {
          if (error) reject(error);
          else resolve({ lastID: this.lastID, changes: this.changes });
        });
      });
    },
    exec(sql) {
      return new Promise((resolve, reject) => {
        db.exec(sql, (error) => (error ? reject(error) : resolve()));
      });
    },
  };
}

async function initialize(db) {
  const client = promisify(db);
  await client.exec(SCHEMA);
  const total = await client.get('SELECT COUNT(*) AS total FROM users');
  if (total.total === 0) {
    await client.run(
      'INSERT INTO users (name, email, pass_hash) VALUES (?, ?, ?)',
      ['Leonan', 'leonan@fullcycle.com.br', hashPassword('123')],
    );
    await client.run(
      "INSERT INTO courses (title, price, active) VALUES ('Clean Architecture', 997.00, 1), ('Docker', 497.00, 1)",
    );
    await client.run('INSERT INTO enrollments (user_id, course_id) VALUES (1, 1)');
    await client.run("INSERT INTO payments (enrollment_id, amount, status) VALUES (1, 997.00, 'PAID')");
  }
  return client;
}

async function withTransaction(client, callback) {
  await client.exec('BEGIN TRANSACTION');
  try {
    const result = await callback();
    await client.exec('COMMIT');
    return result;
  } catch (error) {
    await client.exec('ROLLBACK');
    throw error;
  }
}

module.exports = { createConnection, initialize, promisify, withTransaction };

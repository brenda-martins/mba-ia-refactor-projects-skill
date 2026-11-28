'use strict';

class CourseRepository {
  constructor(client) {
    this.client = client;
  }

  findById(courseId) {
    return this.client.get('SELECT id, title, price, active FROM courses WHERE id = ? AND active = 1', [courseId]);
  }

  listAll() {
    return this.client.all('SELECT id, title, price FROM courses ORDER BY id');
  }
}

module.exports = { CourseRepository };

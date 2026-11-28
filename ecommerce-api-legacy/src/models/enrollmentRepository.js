'use strict';

class EnrollmentRepository {
  constructor(client) {
    this.client = client;
  }

  create(userId, courseId) {
    return this.client.run('INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)', [userId, courseId]);
  }
}

module.exports = { EnrollmentRepository };

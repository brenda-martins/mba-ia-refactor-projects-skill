'use strict';

const REVENUE_QUERY = `
  SELECT c.id AS course_id, c.title AS course,
         COALESCE(SUM(CASE WHEN pay.status = 'PAID' THEN pay.amount ELSE 0 END), 0) AS revenue
  FROM courses c
  LEFT JOIN enrollments e ON e.course_id = c.id
  LEFT JOIN payments pay ON pay.enrollment_id = e.id
  GROUP BY c.id, c.title
  ORDER BY c.id
`;

const STUDENTS_QUERY = `
  SELECT e.course_id, u.name AS student, COALESCE(pay.amount, 0) AS paid
  FROM enrollments e
  LEFT JOIN users u ON u.id = e.user_id
  LEFT JOIN payments pay ON pay.enrollment_id = e.id
  ORDER BY e.course_id, e.id
`;

class ReportService {
  constructor(client) {
    this.client = client;
  }

  /** Duas consultas agregadas no lugar de uma por curso/matrícula (N+1). */
  async financial() {
    const [courses, students] = await Promise.all([
      this.client.all(REVENUE_QUERY),
      this.client.all(STUDENTS_QUERY),
    ]);

    const byCourse = new Map(courses.map((curso) => [curso.course_id, {
      course: curso.course,
      revenue: curso.revenue,
      students: [],
    }]));
    for (const student of students) {
      const course = byCourse.get(student.course_id);
      if (course) course.students.push({ student: student.student, paid: student.paid });
    }
    return Array.from(byCourse.values());
  }
}

module.exports = { ReportService };

from django.test import TestCase

from catalog.models import Course, Enrollment, Lesson
from users.models import User
from users.security import create_access_token


class LessonEnrollmentAPITest(TestCase):
    def setUp(self):
        self.lecturer = User.objects.create_user(
            username="dosen_test", password="test12345", role="LECTURER"
        )
        self.student = User.objects.create_user(
            username="mhs_test", password="test12345", role="STUDENT"
        )
        self.course = Course.objects.create(
            code="LES_TEST", title="Course Lesson Test", lecturer=self.lecturer
        )
        self.lesson = Lesson.objects.create(
            course=self.course, title="Lesson Awal", content="isi", order=1
        )

    def _bearer(self, user):
        return {"HTTP_AUTHORIZATION": "Bearer " + create_access_token(user)}

    # ---------- Lesson (dosen pemilik Course) ----------
    def test_create_lesson_success(self):
        response = self.client.post(
            "/api/lessons",
            data={
                "course_id": self.course.id,
                "title": "Lesson Baru",
                "content": "isi baru",
                "order": 2,
            },
            content_type="application/json",
            **self._bearer(self.lecturer),
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["title"], "Lesson Baru")
        self.assertTrue(
            Lesson.objects.filter(course=self.course, order=2).exists()
        )

    def test_update_lesson_success(self):
        response = self.client.patch(
            f"/api/lessons/{self.lesson.id}",
            data={"title": "Judul Diperbarui"},
            content_type="application/json",
            **self._bearer(self.lecturer),
        )
        self.assertEqual(response.status_code, 200)
        self.lesson.refresh_from_db()
        self.assertEqual(self.lesson.title, "Judul Diperbarui")
        self.assertEqual(self.lesson.order, 1)

    def test_delete_lesson_success(self):
        response = self.client.delete(
            f"/api/lessons/{self.lesson.id}",
            **self._bearer(self.lecturer),
        )
        self.assertEqual(response.status_code, 204)
        self.assertFalse(Lesson.objects.filter(id=self.lesson.id).exists())

    def test_create_lesson_course_not_found(self):
        response = self.client.post(
            "/api/lessons",
            data={
                "course_id": 99999999,
                "title": "Lesson Yatim",
                "content": "x",
                "order": 1,
            },
            content_type="application/json",
            **self._bearer(self.lecturer),
        )
        self.assertEqual(response.status_code, 404)

    def test_create_lesson_duplicate_order(self):
        response = self.client.post(
            "/api/lessons",
            data={
                "course_id": self.course.id,
                "title": "Order Kembar",
                "content": "x",
                "order": 1,
            },
            content_type="application/json",
            **self._bearer(self.lecturer),
        )
        self.assertEqual(response.status_code, 400)

    # ---------- Enrollment ----------
    def test_enroll_student_success(self):
        response = self.client.post(
            "/api/enrollments",
            data={"student_id": self.student.id, "course_id": self.course.id},
            content_type="application/json",
            **self._bearer(self.student),
        )
        self.assertEqual(response.status_code, 201)
        self.assertTrue(
            Enrollment.objects.filter(
                student=self.student, course=self.course
            ).exists()
        )

    def test_enroll_student_twice_fails(self):
        Enrollment.objects.create(student=self.student, course=self.course)
        response = self.client.post(
            "/api/enrollments",
            data={"student_id": self.student.id, "course_id": self.course.id},
            content_type="application/json",
            **self._bearer(self.student),
        )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            Enrollment.objects.filter(
                student=self.student, course=self.course
            ).count(),
            1,
        )

    def test_enroll_lecturer_rejected(self):
        response = self.client.post(
            "/api/enrollments",
            data={"student_id": self.lecturer.id, "course_id": self.course.id},
            content_type="application/json",
            **self._bearer(self.lecturer),
        )
        self.assertEqual(response.status_code, 403)
from django.test import TestCase
from django.utils import timezone
from users.models import User
from users.security import create_access_token
from catalog.models import (
    Course, Lesson, Enrollment, Assignment, Submission
)


class Modul8SecurityTest(TestCase):
    def setUp(self):
        def user(name, role):
            return User.objects.create_user(
                username=name, password="TestPass123!", role=role
            )

        self.a = user("dosen_a", "LECTURER")
        self.b = user("dosen_b", "LECTURER")
        self.s1 = user("student_a", "STUDENT")
        self.s2 = user("student_b", "STUDENT")
        self.course = Course.objects.create(
            code="M8", title="Modul 8", lecturer=self.a
        )
        Enrollment.objects.create(student=self.s1, course=self.course)
        self.lesson = Lesson.objects.create(
            course=self.course, title="Lesson", content="Materi", order=1
        )
        self.task = Assignment.objects.create(
            course=self.course, title="Tugas", deadline=timezone.now()
        )
        self.sub = Submission.objects.create(
            assignment=self.task, student=self.s1, content="Jawaban"
        )

    def auth(self, user):
        return {"HTTP_AUTHORIZATION": "Bearer " + create_access_token(user)}

    # ---------- test contoh dari modul ----------
    def test_enroll_other(self):
        r = self.client.post("/api/enrollments", data={
            "student_id": self.s2.pk, "course_id": self.course.pk
        }, content_type="application/json", **self.auth(self.s1))
        self.assertEqual(r.status_code, 403)

    def test_lesson_nonmember(self):
        r = self.client.get(f"/api/lessons/{self.lesson.pk}",
                            **self.auth(self.s2))
        self.assertEqual(r.status_code, 403)

    def test_assignment_other_lecturer(self):
        r = self.client.patch(f"/api/assignments/{self.task.pk}",
                              data={"title": "Baru"},
                              content_type="application/json",
                              **self.auth(self.b))
        self.assertEqual(r.status_code, 403)

    def test_student_cannot_grade(self):
        r = self.client.patch(f"/api/submissions/{self.sub.pk}",
                              data={"grade": 90},
                              content_type="application/json",
                              **self.auth(self.s1))
        self.assertEqual(r.status_code, 403)
        self.sub.refresh_from_db()
        self.assertIsNone(self.sub.grade)

    # ---------- test tambahan ----------
    def test_enroll_duplicate_conflict(self):
        r = self.client.post("/api/enrollments", data={
            "student_id": self.s1.pk, "course_id": self.course.pk
        }, content_type="application/json", **self.auth(self.s1))
        self.assertEqual(r.status_code, 409)

    def test_lessons_without_token(self):
        self.assertEqual(self.client.get("/api/lessons").status_code, 401)

    def test_assignment_with_submission_cannot_move(self):
        other = Course.objects.create(
            code="M8B", title="Modul 8 B", lecturer=self.a
        )
        r = self.client.patch(f"/api/assignments/{self.task.pk}",
                              data={"course_id": other.pk},
                              content_type="application/json",
                              **self.auth(self.a))
        self.assertEqual(r.status_code, 409)
        self.task.refresh_from_db()
        self.assertEqual(self.task.course_id, self.course.pk)

    def test_student_post_submission_with_grade_forbidden(self):
        r = self.client.post("/api/submissions", data={
            "assignment_id": self.task.pk,
            "student_id": self.s1.pk,
            "content": "Curang",
            "grade": 0,
        }, content_type="application/json", **self.auth(self.s1))
        self.assertEqual(r.status_code, 403)

    def test_lecturer_can_grade(self):
        r = self.client.patch(f"/api/submissions/{self.sub.pk}",
                              data={"grade": 90},
                              content_type="application/json",
                              **self.auth(self.a))
        self.assertEqual(r.status_code, 200)
        self.sub.refresh_from_db()
        self.assertEqual(int(self.sub.grade), 90)

    def test_grade_out_of_range(self):
        r = self.client.patch(f"/api/submissions/{self.sub.pk}",
                              data={"grade": 101},
                              content_type="application/json",
                              **self.auth(self.a))
        self.assertEqual(r.status_code, 400)

    def test_student_cannot_revise_after_graded(self):
        self.client.patch(f"/api/submissions/{self.sub.pk}",
                          data={"grade": 85},
                          content_type="application/json",
                          **self.auth(self.a))
        r = self.client.patch(f"/api/submissions/{self.sub.pk}",
                              data={"content": "Terlambat"},
                              content_type="application/json",
                              **self.auth(self.s1))
        self.assertEqual(r.status_code, 403)
        self.sub.refresh_from_db()
        self.assertEqual(self.sub.content, "Jawaban")
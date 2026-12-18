from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone

from catalog.models import Assignment, Course, Enrollment, Lesson
from users.models import User
from users.security import create_access_token


class CacheLessonAssignmentTest(TestCase):
    def setUp(self):
        def user(name, role):
            return User.objects.create_user(
                username=name, password="test12345", role=role
            )

        self.owner = user("t9_owner", "LECTURER")
        self.student = user("t9_student", "STUDENT")
        self.outsider = user("t9_outsider", "STUDENT")
        self.course = Course.objects.create(
            code="T9", title="Tugas 9", lecturer=self.owner
        )
        Enrollment.objects.create(student=self.student, course=self.course)
        self.lesson = Lesson.objects.create(
            course=self.course, title="L1", content="x", order=1
        )
        self.task = Assignment.objects.create(
            course=self.course,
            title="A1",
            description="x",
            deadline=timezone.now(),
        )
        self.lkey = f"course:lessons:{self.course.pk}"
        self.akey = f"course:assignments:{self.course.pk}"
        self.lurl = f"/api/courses/{self.course.pk}/lessons"
        self.aurl = f"/api/courses/{self.course.pk}/assignments"
        self.keys = [self.lkey, self.akey]
        cache.delete_many(self.keys)
        self.addCleanup(cache.delete_many, self.keys)

    def auth(self, user):
        return {"HTTP_AUTHORIZATION": "Bearer " + create_access_token(user)}

    def test_lessons_miss_then_hit(self):
        self.assertIsNone(cache.get(self.lkey))
        r1 = self.client.get(self.lurl, **self.auth(self.owner))
        self.assertEqual(r1.status_code, 200)
        self.assertIsNotNone(cache.get(self.lkey))
        # Data dihapus langsung lewat ORM (tanpa API): hasil harus tetap
        # sama karena dilayani dari cache
        Lesson.objects.all().delete()
        r2 = self.client.get(self.lurl, **self.auth(self.owner))
        self.assertEqual(r2.json(), r1.json())

    def test_assignments_miss_then_hit(self):
        self.assertIsNone(cache.get(self.akey))
        r1 = self.client.get(self.aurl, **self.auth(self.owner))
        self.assertEqual(r1.status_code, 200)
        self.assertIsNotNone(cache.get(self.akey))
        Assignment.objects.all().delete()
        r2 = self.client.get(self.aurl, **self.auth(self.owner))
        self.assertEqual(r2.json(), r1.json())

    def test_without_token_401(self):
        self.assertEqual(self.client.get(self.lurl).status_code, 401)
        self.assertEqual(self.client.get(self.aurl).status_code, 401)

    def test_outsider_forbidden_even_if_cached(self):
        self.client.get(self.lurl, **self.auth(self.owner))
        self.assertIsNotNone(cache.get(self.lkey))
        r = self.client.get(self.lurl, **self.auth(self.outsider))
        self.assertEqual(r.status_code, 403)

    def test_revoked_membership_forbidden(self):
        r = self.client.get(self.lurl, **self.auth(self.student))
        self.assertEqual(r.status_code, 200)
        Enrollment.objects.filter(
            student=self.student, course=self.course
        ).delete()
        r = self.client.get(self.lurl, **self.auth(self.student))
        self.assertEqual(r.status_code, 403)
        r = self.client.get(self.aurl, **self.auth(self.student))
        self.assertEqual(r.status_code, 403)

    def test_create_lesson_invalidates(self):
        self.client.get(self.lurl, **self.auth(self.owner))
        self.assertIsNotNone(cache.get(self.lkey))
        with self.captureOnCommitCallbacks(execute=True):
            r = self.client.post(
                "/api/lessons",
                data={
                    "course_id": self.course.pk,
                    "title": "L2",
                    "content": "y",
                    "order": 2,
                },
                content_type="application/json",
                **self.auth(self.owner),
            )
        self.assertEqual(r.status_code, 201)
        self.assertIsNone(cache.get(self.lkey))
        r = self.client.get(self.lurl, **self.auth(self.owner))
        self.assertEqual(len(r.json()["lessons"]), 2)

    def test_patch_assignment_invalidates(self):
        self.client.get(self.aurl, **self.auth(self.owner))
        self.assertIsNotNone(cache.get(self.akey))
        with self.captureOnCommitCallbacks(execute=True):
            r = self.client.patch(
                f"/api/assignments/{self.task.pk}",
                data={"title": "A1 Baru"},
                content_type="application/json",
                **self.auth(self.owner),
            )
        self.assertEqual(r.status_code, 200)
        self.assertIsNone(cache.get(self.akey))

    def test_move_lesson_invalidates_both_courses(self):
        other = Course.objects.create(
            code="T9B", title="Tugas 9 B", lecturer=self.owner
        )
        other_key = f"course:lessons:{other.pk}"
        self.addCleanup(cache.delete, other_key)
        self.client.get(self.lurl, **self.auth(self.owner))
        self.client.get(
            f"/api/courses/{other.pk}/lessons", **self.auth(self.owner)
        )
        self.assertIsNotNone(cache.get(self.lkey))
        self.assertIsNotNone(cache.get(other_key))
        with self.captureOnCommitCallbacks(execute=True):
            r = self.client.patch(
                f"/api/lessons/{self.lesson.pk}",
                data={"course_id": other.pk},
                content_type="application/json",
                **self.auth(self.owner),
            )
        self.assertEqual(r.status_code, 200)
        self.assertIsNone(cache.get(self.lkey))
        self.assertIsNone(cache.get(other_key))

    def test_delete_course_invalidates(self):
        self.client.get(self.lurl, **self.auth(self.owner))
        self.client.get(self.aurl, **self.auth(self.owner))
        with self.captureOnCommitCallbacks(execute=True):
            r = self.client.delete(
                f"/api/courses/{self.course.pk}",
                **self.auth(self.owner),
            )
        self.assertEqual(r.status_code, 204)
        self.assertIsNone(cache.get(self.lkey))
        self.assertIsNone(cache.get(self.akey))
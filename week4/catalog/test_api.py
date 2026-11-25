from django.test import TestCase

from catalog.models import Course
from users.models import User


class CourseAPITest(TestCase):
    def setUp(self):
        self.lecturer = User.objects.create_user(
            username="api_lecturer", password="test12345", role="LECTURER"
        )
        self.course = Course.objects.create(
            code="API_TEST", title="Course API Test", lecturer=self.lecturer
        )

    def test_list_courses(self):
        response = self.client.get("/api/courses?limit=5")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(any(row["code"] == "API_TEST" for row in response.json()))

    def test_detail_course(self):
        response = self.client.get(f"/api/courses/{self.course.id}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["code"], "API_TEST")

    def test_course_not_found(self):
        response = self.client.get("/api/courses/99999999")
        self.assertEqual(response.status_code, 404)

    def test_put_course(self):
        response = self.client.put(
            f"/api/courses/{self.course.id}",
            data={
                "code": "API_UPDATED",
                "title": "Course Diperbarui",
                "lecturer_id": self.lecturer.id,
                "description": "Update dengan PUT",
                "is_active": True,
            },
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.course.refresh_from_db()
        self.assertEqual(self.course.title, "Course Diperbarui")

    def test_patch_course(self):
        response = self.client.patch(
            f"/api/courses/{self.course.id}",
            data={"title": "Judul Baru"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.course.refresh_from_db()
        self.assertEqual(self.course.title, "Judul Baru")
        self.assertEqual(self.course.code, "API_TEST")

    def test_delete_course(self):
        response = self.client.delete(f"/api/courses/{self.course.id}")
        self.assertEqual(response.status_code, 204)
        self.assertFalse(Course.objects.filter(id=self.course.id).exists())
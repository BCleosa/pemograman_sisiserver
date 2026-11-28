from django.test import TestCase

from catalog.models import Course
from users.models import User
from users.security import create_access_token


class CourseAPITest(TestCase):
    def setUp(self):
        self.lecturer = User.objects.create_user(
            username="api_lecturer", password="test12345", role="LECTURER"
        )
        self.course = Course.objects.create(
            code="API_TEST", title="Course API Test", lecturer=self.lecturer
        )
        # JWT untuk dosen pemilik Course
        self.token = create_access_token(self.lecturer)
        self.auth_header = f"Bearer {self.token}"

    def test_list_courses(self):
        response = self.client.get("/api/courses?limit=5")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(
            any(row["code"] == "API_TEST" for row in response.json())
        )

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
            HTTP_AUTHORIZATION=self.auth_header,
        )
        self.assertEqual(response.status_code, 200)
        self.course.refresh_from_db()
        self.assertEqual(self.course.title, "Course Diperbarui")

    def test_patch_course(self):
        response = self.client.patch(
            f"/api/courses/{self.course.id}",
            data={"title": "Judul Baru"},
            content_type="application/json",
            HTTP_AUTHORIZATION=self.auth_header,
        )
        self.assertEqual(response.status_code, 200)
        self.course.refresh_from_db()
        self.assertEqual(self.course.title, "Judul Baru")
        self.assertEqual(self.course.code, "API_TEST")

    def test_delete_course(self):
        response = self.client.delete(
            f"/api/courses/{self.course.id}",
            HTTP_AUTHORIZATION=self.auth_header,
        )
        self.assertEqual(response.status_code, 204)
        self.assertFalse(
            Course.objects.filter(id=self.course.id).exists()
        )


class CourseSecurityTest(TestCase):
    """Test keamanan: autentikasi, RBAC, dan ownership."""

    def setUp(self):
        self.lecturer_a = User.objects.create_user(
            username="sec_lecturer_a", password="test12345", role="LECTURER"
        )
        self.lecturer_b = User.objects.create_user(
            username="sec_lecturer_b", password="test12345", role="LECTURER"
        )
        self.student = User.objects.create_user(
            username="sec_student", password="test12345", role="STUDENT"
        )
        self.course = Course.objects.create(
            code="SEC_A", title="Course Milik A", lecturer=self.lecturer_a
        )

    def bearer(self, user):
        return f"Bearer {create_access_token(user)}"

    def test_update_course_without_token(self):
        response = self.client.patch(
            f"/api/courses/{self.course.id}",
            data={"title": "Tanpa Token"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 401)
        self.course.refresh_from_db()
        self.assertEqual(self.course.title, "Course Milik A")

    def test_student_cannot_create_course(self):
        response = self.client.post(
            "/api/courses",
            data={
                "code": "STU01",
                "title": "Dibuat Mahasiswa",
                "lecturer_id": self.lecturer_a.id,
            },
            content_type="application/json",
            HTTP_AUTHORIZATION=self.bearer(self.student),
        )
        self.assertEqual(response.status_code, 403)
        self.assertFalse(Course.objects.filter(code="STU01").exists())

    def test_lecturer_cannot_update_other_lecturer_course(self):
        response = self.client.patch(
            f"/api/courses/{self.course.id}",
            data={"title": "Dibajak Dosen B"},
            content_type="application/json",
            HTTP_AUTHORIZATION=self.bearer(self.lecturer_b),
        )
        self.assertEqual(response.status_code, 403)
        self.course.refresh_from_db()
        self.assertEqual(self.course.title, "Course Milik A")

    def test_lecturer_cannot_transfer_course_ownership(self):
        response = self.client.patch(
            f"/api/courses/{self.course.id}",
            data={"lecturer_id": self.lecturer_b.id},
            content_type="application/json",
            HTTP_AUTHORIZATION=self.bearer(self.lecturer_a),
        )
        self.assertEqual(response.status_code, 403)
        self.course.refresh_from_db()
        self.assertEqual(self.course.lecturer_id, self.lecturer_a.id)
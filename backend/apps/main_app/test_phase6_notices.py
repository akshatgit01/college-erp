"""
Phase 6 — Class Notices & Announcements Tests
Comprehensive test suite covering:
- Notice model: scopes (COLLEGE, CLASS), relationships, ordering, pinned state, cascade
- Admin college notice management: create, edit, delete (POST), view, dashboard propagation
- Faculty class notice management: create, edit, delete (POST), workspace integration, role isolation
- Student read-only access: view college notices, view enrolled class notices, access control
- Security & RBAC: unauthenticated redirect, role escalation prevention, cross-class isolation,
  CSRF & non-destructive GET, attachment validation (.exe rejection, 10MB limit, authorized downloads)
"""

import os
import tempfile
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, Client
from django.urls import reverse

from .models import (
    AcademicClass, ClassEnrollment, Course, Session, Staff, Student, Subject, Notice
)

User = get_user_model()


class Phase6TestBase(TestCase):
    """Shared setup for all Phase 6 tests."""

    @classmethod
    def setUpTestData(cls):
        # 1. Admin / HOD
        cls.admin_user = User.objects.create_user(
            email="admin@test.com",
            password="testpass123",
            user_type=1,
            first_name="Admin",
            last_name="User",
        )

        # 2. Session & Course
        cls.session = Session.objects.create(
            start_year="2025-01-01", end_year="2026-01-01"
        )
        cls.course = Course.objects.create(name="Computer Science")

        # 3. Faculty 1 (Class 1 Owner)
        cls.staff_user = User.objects.create_user(
            email="faculty1@test.com",
            password="testpass123",
            user_type=2,
            first_name="Faculty",
            last_name="One",
        )
        cls.staff = cls.staff_user.staff
        cls.staff.course = cls.course
        cls.staff.save()

        # Subject for Class 1
        cls.subject = Subject.objects.create(
            name="Data Structures", course=cls.course, staff=cls.staff
        )

        # 4. Faculty 2 (Class 2 Owner — for ownership & isolation tests)
        cls.staff_user2 = User.objects.create_user(
            email="faculty2@test.com",
            password="testpass123",
            user_type=2,
            first_name="Faculty",
            last_name="Two",
        )
        cls.staff2 = cls.staff_user2.staff
        cls.staff2.course = cls.course
        cls.staff2.save()

        # 5. Student 1 (Enrolled in Class 1)
        cls.student_user = User.objects.create_user(
            email="student1@test.com",
            password="testpass123",
            user_type=3,
            first_name="Student",
            last_name="One",
        )
        cls.student = cls.student_user.student
        cls.student.course = cls.course
        cls.student.session = cls.session
        cls.student.save()

        # 6. Student 2 (Enrolled in Class 1)
        cls.student_user2 = User.objects.create_user(
            email="student2@test.com",
            password="testpass123",
            user_type=3,
            first_name="Student",
            last_name="Two",
        )
        cls.student2 = cls.student_user2.student
        cls.student2.course = cls.course
        cls.student2.session = cls.session
        cls.student2.save()

        # 7. Student 3 (NOT enrolled in Class 1 — for access control tests)
        cls.student_user3 = User.objects.create_user(
            email="student3@test.com",
            password="testpass123",
            user_type=3,
            first_name="Student",
            last_name="Three",
        )
        cls.student3 = cls.student_user3.student
        cls.student3.course = cls.course
        cls.student3.session = cls.session
        cls.student3.save()

        # 8. Academic Class 1 (owned by Faculty 1)
        cls.academic_class = AcademicClass.objects.create(
            name="DS Fall 2025",
            staff=cls.staff,
            course=cls.course,
            subject=cls.subject,
            session=cls.session,
        )

        # 9. Academic Class 2 (owned by Faculty 2)
        cls.academic_class2 = AcademicClass.objects.create(
            name="Algorithms Spring 2026",
            staff=cls.staff2,
            course=cls.course,
            subject=cls.subject,
            session=cls.session,
        )

        # 10. Enroll Students 1 & 2 in Class 1
        cls.enrollment1 = ClassEnrollment.objects.create(
            student=cls.student, academic_class=cls.academic_class, is_active=True
        )
        cls.enrollment2 = ClassEnrollment.objects.create(
            student=cls.student2, academic_class=cls.academic_class, is_active=True
        )


class NoticeModelTests(Phase6TestBase):
    """Test Notice model creation, scoping, relationships, and ordering."""

    def test_create_college_notice(self):
        notice = Notice.objects.create(
            title="Campus Holiday Notice",
            content="Campus will be closed on Friday for University Day.",
            scope="COLLEGE",
            created_by=self.admin_user,
        )
        self.assertEqual(notice.title, "Campus Holiday Notice")
        self.assertEqual(notice.scope, "COLLEGE")
        self.assertIsNone(notice.academic_class)
        self.assertEqual(notice.created_by, self.admin_user)
        self.assertFalse(notice.is_pinned)
        self.assertEqual(str(notice), "[College] Campus Holiday Notice")

    def test_create_class_notice(self):
        notice = Notice.objects.create(
            title="Midterm Exam Instructions",
            content="Please bring a 2B pencil and a calculator.",
            scope="CLASS",
            academic_class=self.academic_class,
            created_by=self.staff_user,
            is_pinned=True,
        )
        self.assertEqual(notice.title, "Midterm Exam Instructions")
        self.assertEqual(notice.scope, "CLASS")
        self.assertEqual(notice.academic_class, self.academic_class)
        self.assertEqual(notice.created_by, self.staff_user)
        self.assertTrue(notice.is_pinned)
        self.assertEqual(str(notice), "[DS Fall 2025] Midterm Exam Instructions")

    def test_notice_ordering_pinned_first(self):
        n1 = Notice.objects.create(
            title="Older Normal Notice",
            content="Text",
            scope="COLLEGE",
            created_by=self.admin_user,
            is_pinned=False,
        )
        n2 = Notice.objects.create(
            title="Newer Normal Notice",
            content="Text",
            scope="COLLEGE",
            created_by=self.admin_user,
            is_pinned=False,
        )
        n3 = Notice.objects.create(
            title="Pinned Notice",
            content="Text",
            scope="COLLEGE",
            created_by=self.admin_user,
            is_pinned=True,
        )

        notices = list(Notice.objects.filter(scope="COLLEGE"))
        self.assertEqual(notices[0], n3)  # Pinned notice comes first
        self.assertEqual(notices[1], n2)  # Newer normal notice next
        self.assertEqual(notices[2], n1)  # Older normal notice last

    def test_class_deletion_cascades_notices(self):
        notice = Notice.objects.create(
            title="Class Notice for Deletion",
            content="Content",
            scope="CLASS",
            academic_class=self.academic_class2,
            created_by=self.staff_user2,
        )
        notice_id = notice.id
        self.academic_class2.delete()
        self.assertFalse(Notice.objects.filter(id=notice_id).exists())


class AdminCollegeNoticeTests(Phase6TestBase):
    """Test Admin college notice management workflows."""

    def test_admin_manage_notices_get(self):
        self.client.login(username="admin@test.com", password="testpass123")
        Notice.objects.create(
            title="Annual Sports Day",
            content="All students are invited.",
            scope="COLLEGE",
            created_by=self.admin_user,
        )
        resp = self.client.get(reverse("admin_manage_notices"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Annual Sports Day")

    def test_admin_create_college_notice_post(self):
        self.client.login(username="admin@test.com", password="testpass123")
        post_data = {
            "title": "Fall Convocation 2026",
            "content": "Convocation will be held in the main auditorium.",
            "is_pinned": True,
        }
        resp = self.client.post(reverse("admin_create_notice"), post_data)
        self.assertRedirects(resp, reverse("admin_manage_notices"))

        notice = Notice.objects.filter(title="Fall Convocation 2026").first()
        self.assertIsNotNone(notice)
        self.assertEqual(notice.scope, "COLLEGE")
        self.assertIsNone(notice.academic_class)
        self.assertEqual(notice.created_by, self.admin_user)
        self.assertTrue(notice.is_pinned)

    def test_admin_edit_college_notice_post(self):
        self.client.login(username="admin@test.com", password="testpass123")
        notice = Notice.objects.create(
            title="Old Title",
            content="Old Content",
            scope="COLLEGE",
            created_by=self.admin_user,
        )
        edit_data = {
            "title": "Updated Notice Title",
            "content": "Updated content with fresh information.",
            "is_pinned": False,
        }
        resp = self.client.post(reverse("admin_edit_notice", kwargs={"notice_id": notice.id}), edit_data)
        self.assertRedirects(resp, reverse("admin_manage_notices"))

        notice.refresh_from_db()
        self.assertEqual(notice.title, "Updated Notice Title")
        self.assertEqual(notice.content, "Updated content with fresh information.")

    def test_admin_delete_college_notice_post(self):
        self.client.login(username="admin@test.com", password="testpass123")
        notice = Notice.objects.create(
            title="Notice to Delete",
            content="Temporary notice",
            scope="COLLEGE",
            created_by=self.admin_user,
        )
        resp = self.client.post(reverse("admin_delete_notice", kwargs={"notice_id": notice.id}))
        self.assertRedirects(resp, reverse("admin_manage_notices"))
        self.assertFalse(Notice.objects.filter(id=notice.id).exists())

    def test_admin_delete_get_rejected(self):
        self.client.login(username="admin@test.com", password="testpass123")
        notice = Notice.objects.create(
            title="Do Not Delete On GET",
            content="Temporary",
            scope="COLLEGE",
            created_by=self.admin_user,
        )
        resp = self.client.get(reverse("admin_delete_notice", kwargs={"notice_id": notice.id}))
        self.assertRedirects(resp, reverse("admin_manage_notices"))
        self.assertTrue(Notice.objects.filter(id=notice.id).exists())

    def test_college_notice_appears_on_student_home(self):
        Notice.objects.create(
            title="Important College Circular",
            content="Notice content for all students.",
            scope="COLLEGE",
            created_by=self.admin_user,
        )
        self.client.login(username="student1@test.com", password="testpass123")
        resp = self.client.get(reverse("student_home"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Important College Circular")

    def test_college_notice_appears_on_staff_home(self):
        Notice.objects.create(
            title="Faculty Senate Meeting",
            content="All faculty must attend.",
            scope="COLLEGE",
            created_by=self.admin_user,
        )
        self.client.login(username="faculty1@test.com", password="testpass123")
        resp = self.client.get(reverse("staff_home"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Faculty Senate Meeting")


class FacultyClassNoticeTests(Phase6TestBase):
    """Test Faculty class notice creation, editing, deletion, and class boundaries."""

    def test_faculty_create_class_notice_post(self):
        self.client.login(username="faculty1@test.com", password="testpass123")
        post_data = {
            "title": "Lab 3 Assignment Released",
            "content": "Complete exercises 1 through 5 in the lab handout.",
            "is_pinned": True,
        }
        resp = self.client.post(
            reverse("staff_create_class_notice", kwargs={"class_id": self.academic_class.id}),
            post_data
        )
        expected_url = reverse("staff_class_workspace", kwargs={"class_id": self.academic_class.id})
        self.assertRedirects(resp, expected_url)

        notice = Notice.objects.filter(title="Lab 3 Assignment Released").first()
        self.assertIsNotNone(notice)
        self.assertEqual(notice.scope, "CLASS")
        self.assertEqual(notice.academic_class, self.academic_class)
        self.assertEqual(notice.created_by, self.staff_user)

    def test_class_notice_visible_in_faculty_workspace(self):
        Notice.objects.create(
            title="Lecture Schedule Change",
            content="Next lecture will be held in Room 204.",
            scope="CLASS",
            academic_class=self.academic_class,
            created_by=self.staff_user,
        )
        self.client.login(username="faculty1@test.com", password="testpass123")
        resp = self.client.get(
            reverse("staff_class_workspace", kwargs={"class_id": self.academic_class.id})
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Lecture Schedule Change")

    def test_faculty_edit_class_notice_post(self):
        notice = Notice.objects.create(
            title="Original Notice",
            content="Original content.",
            scope="CLASS",
            academic_class=self.academic_class,
            created_by=self.staff_user,
        )
        self.client.login(username="faculty1@test.com", password="testpass123")
        post_data = {
            "title": "Revised Notice Title",
            "content": "Revised content for students.",
            "is_pinned": False,
        }
        resp = self.client.post(
            reverse("staff_edit_class_notice", kwargs={"notice_id": notice.id}),
            post_data
        )
        self.assertRedirects(
            resp, reverse("staff_class_workspace", kwargs={"class_id": self.academic_class.id})
        )
        notice.refresh_from_db()
        self.assertEqual(notice.title, "Revised Notice Title")

    def test_faculty_delete_class_notice_post(self):
        notice = Notice.objects.create(
            title="Notice to be Removed",
            content="Content",
            scope="CLASS",
            academic_class=self.academic_class,
            created_by=self.staff_user,
        )
        self.client.login(username="faculty1@test.com", password="testpass123")
        resp = self.client.post(
            reverse("staff_delete_class_notice", kwargs={"notice_id": notice.id})
        )
        self.assertRedirects(
            resp, reverse("staff_class_workspace", kwargs={"class_id": self.academic_class.id})
        )
        self.assertFalse(Notice.objects.filter(id=notice.id).exists())

    def test_faculty_delete_get_rejected(self):
        notice = Notice.objects.create(
            title="Notice Survives GET",
            content="Content",
            scope="CLASS",
            academic_class=self.academic_class,
            created_by=self.staff_user,
        )
        self.client.login(username="faculty1@test.com", password="testpass123")
        resp = self.client.get(
            reverse("staff_delete_class_notice", kwargs={"notice_id": notice.id})
        )
        self.assertRedirects(resp, reverse("staff_my_classes"))
        self.assertTrue(Notice.objects.filter(id=notice.id).exists())

    def test_faculty_cannot_create_notice_for_other_class(self):
        # Faculty 1 attempts to create notice for Academic Class 2 (owned by Faculty 2)
        self.client.login(username="faculty1@test.com", password="testpass123")
        resp = self.client.get(
            reverse("staff_create_class_notice", kwargs={"class_id": self.academic_class2.id})
        )
        self.assertRedirects(resp, reverse("staff_my_classes"))

    def test_faculty_cannot_edit_other_faculty_notice(self):
        notice = Notice.objects.create(
            title="Faculty 2 Notice",
            content="Belongs to Class 2",
            scope="CLASS",
            academic_class=self.academic_class2,
            created_by=self.staff_user2,
        )
        # Faculty 1 attempts to edit Faculty 2's notice
        self.client.login(username="faculty1@test.com", password="testpass123")
        resp = self.client.get(
            reverse("staff_edit_class_notice", kwargs={"notice_id": notice.id})
        )
        self.assertRedirects(resp, reverse("staff_my_classes"))

    def test_faculty_cannot_delete_other_faculty_notice(self):
        notice = Notice.objects.create(
            title="Faculty 2 Notice To Keep",
            content="Belongs to Class 2",
            scope="CLASS",
            academic_class=self.academic_class2,
            created_by=self.staff_user2,
        )
        # Faculty 1 attempts to delete Faculty 2's notice
        self.client.login(username="faculty1@test.com", password="testpass123")
        resp = self.client.post(
            reverse("staff_delete_class_notice", kwargs={"notice_id": notice.id})
        )
        self.assertRedirects(resp, reverse("staff_my_classes"))
        self.assertTrue(Notice.objects.filter(id=notice.id).exists())

    def test_faculty_cannot_create_college_notice(self):
        # Faculty 1 attempts to access admin create notice
        self.client.login(username="faculty1@test.com", password="testpass123")
        resp = self.client.get(reverse("admin_create_notice"))
        self.assertRedirects(resp, reverse("staff_home"))


class StudentNoticeTests(Phase6TestBase):
    """Test Student read-only access and authorization boundaries."""

    def test_student_can_view_college_notice_detail(self):
        notice = Notice.objects.create(
            title="Annual Convocation Announcement",
            content="Detailed instructions for graduating students.",
            scope="COLLEGE",
            created_by=self.admin_user,
        )
        self.client.login(username="student1@test.com", password="testpass123")
        resp = self.client.get(reverse("view_notice_detail", kwargs={"notice_id": notice.id}))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Annual Convocation Announcement")
        self.assertContains(resp, "Detailed instructions for graduating students.")

    def test_enrolled_student_can_view_class_notice_in_workspace(self):
        Notice.objects.create(
            title="Project Milestone 1 Due Date",
            content="Milestone 1 is due next Tuesday.",
            scope="CLASS",
            academic_class=self.academic_class,
            created_by=self.staff_user,
        )
        self.client.login(username="student1@test.com", password="testpass123")
        resp = self.client.get(
            reverse("student_class_workspace", kwargs={"class_id": self.academic_class.id})
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Project Milestone 1 Due Date")

    def test_enrolled_student_can_view_class_notice_detail(self):
        notice = Notice.objects.create(
            title="Quiz 2 Topics",
            content="Quiz will cover sorting and searching algorithms.",
            scope="CLASS",
            academic_class=self.academic_class,
            created_by=self.staff_user,
        )
        self.client.login(username="student1@test.com", password="testpass123")
        resp = self.client.get(reverse("view_notice_detail", kwargs={"notice_id": notice.id}))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Quiz 2 Topics")

    def test_unenrolled_student_cannot_view_class_notice(self):
        notice = Notice.objects.create(
            title="Private Class Notice",
            content="Only for enrolled students.",
            scope="CLASS",
            academic_class=self.academic_class,
            created_by=self.staff_user,
        )
        # Student 3 is NOT enrolled in Academic Class 1
        self.client.login(username="student3@test.com", password="testpass123")
        resp = self.client.get(reverse("view_notice_detail", kwargs={"notice_id": notice.id}))
        self.assertRedirects(resp, reverse("student_my_classes"))

    def test_student_cannot_access_create_class_notice(self):
        self.client.login(username="student1@test.com", password="testpass123")
        resp = self.client.get(
            reverse("staff_create_class_notice", kwargs={"class_id": self.academic_class.id})
        )
        self.assertRedirects(resp, reverse("student_home"))

    def test_student_cannot_post_create_notice(self):
        self.client.login(username="student1@test.com", password="testpass123")
        resp = self.client.post(
            reverse("staff_create_class_notice", kwargs={"class_id": self.academic_class.id}),
            {"title": "Hacked Notice", "content": "Bad"}
        )
        self.assertRedirects(resp, reverse("student_home"))
        self.assertFalse(Notice.objects.filter(title="Hacked Notice").exists())

    def test_student_cannot_post_edit_notice(self):
        notice = Notice.objects.create(
            title="Legitimate Notice",
            content="Content",
            scope="CLASS",
            academic_class=self.academic_class,
            created_by=self.staff_user,
        )
        self.client.login(username="student1@test.com", password="testpass123")
        resp = self.client.post(
            reverse("staff_edit_class_notice", kwargs={"notice_id": notice.id}),
            {"title": "Modified by Student", "content": "Modified"}
        )
        self.assertRedirects(resp, reverse("student_home"))
        notice.refresh_from_db()
        self.assertEqual(notice.title, "Legitimate Notice")

    def test_student_cannot_post_delete_notice(self):
        notice = Notice.objects.create(
            title="Notice Survives Student Attack",
            content="Content",
            scope="CLASS",
            academic_class=self.academic_class,
            created_by=self.staff_user,
        )
        self.client.login(username="student1@test.com", password="testpass123")
        resp = self.client.post(
            reverse("staff_delete_class_notice", kwargs={"notice_id": notice.id})
        )
        self.assertRedirects(resp, reverse("student_home"))
        self.assertTrue(Notice.objects.filter(id=notice.id).exists())


class SecurityAndAttachmentTests(Phase6TestBase):
    """Test security guards, authentication, and safe file attachment downloads."""

    def test_unauthenticated_user_redirected(self):
        client = Client()
        resp = client.get(reverse("admin_manage_notices"))
        self.assertRedirects(resp, reverse("login_page"))

        resp2 = client.get(
            reverse("staff_create_class_notice", kwargs={"class_id": self.academic_class.id})
        )
        self.assertRedirects(resp2, reverse("login_page"))

    def test_invalid_notice_id_returns_404(self):
        self.client.login(username="admin@test.com", password="testpass123")
        resp = self.client.get(reverse("view_notice_detail", kwargs={"notice_id": 99999}))
        self.assertEqual(resp.status_code, 404)

    def test_invalid_class_id_returns_404(self):
        self.client.login(username="faculty1@test.com", password="testpass123")
        resp = self.client.get(
            reverse("staff_create_class_notice", kwargs={"class_id": 99999})
        )
        self.assertEqual(resp.status_code, 404)

    def test_prohibited_executable_attachment_rejected(self):
        from .forms import validate_notice_file
        from django.core.exceptions import ValidationError

        bad_file = SimpleUploadedFile("malicious.exe", b"binary content", content_type="application/octet-stream")
        with self.assertRaises(ValidationError) as ctx:
            validate_notice_file(bad_file)
        self.assertIn("prohibited for security reasons", str(ctx.exception))

    def test_oversized_attachment_rejected(self):
        from .forms import validate_notice_file
        from django.core.exceptions import ValidationError

        # Create a file object with fake large size
        large_file = SimpleUploadedFile("large.pdf", b"data", content_type="application/pdf")
        large_file.size = 11 * 1024 * 1024  # 11 MB
        with self.assertRaises(ValidationError) as ctx:
            validate_notice_file(large_file)
        self.assertIn("exceeds 10MB limit", str(ctx.exception))

    def test_authenticated_download_of_attachment(self):
        pdf_file = SimpleUploadedFile("syllabus.pdf", b"%PDF-1.4 test content", content_type="application/pdf")
        notice = Notice.objects.create(
            title="Course Syllabus",
            content="Please download and review.",
            scope="CLASS",
            academic_class=self.academic_class,
            created_by=self.staff_user,
            attachment=pdf_file,
        )

        # Enrolled student can download
        self.client.login(username="student1@test.com", password="testpass123")
        resp = self.client.get(reverse("download_notice_attachment", kwargs={"notice_id": notice.id}))
        self.assertEqual(resp.status_code, 200)
        self.assertIn("attachment", resp["Content-Disposition"])
        resp.close()

        # Unenrolled student cannot download
        self.client.login(username="student3@test.com", password="testpass123")
        resp_blocked = self.client.get(reverse("download_notice_attachment", kwargs={"notice_id": notice.id}))
        self.assertRedirects(resp_blocked, reverse("student_my_classes"))

        # Clean up created file
        if notice.attachment and os.path.exists(notice.attachment.path):
            notice.attachment.delete(save=False)

    def test_download_missing_attachment_raises_404(self):
        notice = Notice.objects.create(
            title="Notice Without File",
            content="No file attached.",
            scope="COLLEGE",
            created_by=self.admin_user,
        )
        self.client.login(username="student1@test.com", password="testpass123")
        resp = self.client.get(reverse("download_notice_attachment", kwargs={"notice_id": notice.id}))
        self.assertEqual(resp.status_code, 404)

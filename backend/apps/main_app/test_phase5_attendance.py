"""
Phase 5 — Class-Based Attendance Management Tests
Comprehensive test suite covering:
  - Faculty take attendance workflow
  - Faculty attendance history
  - Faculty edit attendance
  - Faculty ownership authorization
  - Student read-only attendance view
  - Student cannot modify attendance
  - Student cannot access unjoined class
  - Duplicate date prevention / update
  - Attendance calculation correctness
  - CSRF enforcement
  - Model integrity (Attendance + AttendanceReport)
"""
import json
from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.test import TestCase, Client
from django.urls import reverse

from .models import (
    AcademicClass, Attendance, AttendanceReport,
    ClassEnrollment, Course, Session, Staff, Student, Subject, Admin,
)

User = get_user_model()


class Phase5TestBase(TestCase):
    """Shared setup for all Phase 5 tests."""

    @classmethod
    def setUpTestData(cls):
        # Admin / HOD
        cls.admin_user = User.objects.create_user(
            email="admin@test.com",
            password="testpass123",
            user_type=1,
            first_name="Admin",
            last_name="User",
        )
        # Session
        cls.session = Session.objects.create(
            start_year="2025-01-01", end_year="2026-01-01"
        )
        # Course
        cls.course = Course.objects.create(name="Computer Science")

        # Faculty 1 (create before Subject since Subject requires staff FK)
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

        # Subject (requires staff FK)
        cls.subject = Subject.objects.create(
            name="Data Structures", course=cls.course, staff=cls.staff
        )

        # Faculty 2 (for ownership tests)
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

        # Student 1 (enrolled)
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

        # Student 2 (enrolled)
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

        # Student 3 (NOT enrolled — for access control tests)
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

        # Academic Class (owned by faculty1)
        cls.academic_class = AcademicClass.objects.create(
            name="DS Fall 2025",
            staff=cls.staff,
            course=cls.course,
            subject=cls.subject,
            session=cls.session,
        )

        # Academic Class 2 (owned by faculty2 — for ownership tests)
        cls.academic_class2 = AcademicClass.objects.create(
            name="DS Spring 2026",
            staff=cls.staff2,
            course=cls.course,
            subject=cls.subject,
            session=cls.session,
        )

        # Enroll students 1 & 2 in class 1
        cls.enrollment1 = ClassEnrollment.objects.create(
            student=cls.student, academic_class=cls.academic_class
        )
        cls.enrollment2 = ClassEnrollment.objects.create(
            student=cls.student2, academic_class=cls.academic_class
        )

    def setUp(self):
        self.client = Client()


# =========================================================================
# FACULTY — TAKE ATTENDANCE
# =========================================================================
class StaffTakeAttendanceTests(Phase5TestBase):
    """Test faculty take attendance workflow."""

    def test_take_attendance_get_page(self):
        """Faculty can access the take attendance page."""
        self.client.login(username="faculty1@test.com", password="testpass123")
        url = reverse("staff_class_take_attendance", kwargs={"class_id": self.academic_class.id})
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Take Attendance")
        self.assertContains(resp, "Student One")
        self.assertContains(resp, "Student Two")
        # Student 3 (not enrolled) should NOT appear
        self.assertNotContains(resp, "Student Three")

    def test_take_attendance_post_all_present(self):
        """Faculty posts all students present."""
        self.client.login(username="faculty1@test.com", password="testpass123")
        url = reverse("staff_class_take_attendance", kwargs={"class_id": self.academic_class.id})
        today = date.today().isoformat()
        resp = self.client.post(url, {
            "attendance_date": today,
            "present_students": [self.student.id, self.student2.id],
        })
        self.assertEqual(resp.status_code, 302)

        # Verify Attendance record
        att = Attendance.objects.get(academic_class=self.academic_class, date=today)
        self.assertEqual(att.subject, self.subject)
        self.assertEqual(att.session, self.session)
        self.assertEqual(att.academic_class, self.academic_class)

        # Verify both students present
        reports = AttendanceReport.objects.filter(attendance=att)
        self.assertEqual(reports.count(), 2)
        self.assertTrue(reports.get(student=self.student).status)
        self.assertTrue(reports.get(student=self.student2).status)

    def test_take_attendance_post_partial(self):
        """Faculty marks only one student present."""
        self.client.login(username="faculty1@test.com", password="testpass123")
        url = reverse("staff_class_take_attendance", kwargs={"class_id": self.academic_class.id})
        yesterday = (date.today() - timedelta(days=1)).isoformat()
        resp = self.client.post(url, {
            "attendance_date": yesterday,
            "present_students": [self.student.id],
        })
        self.assertEqual(resp.status_code, 302)
        att = Attendance.objects.get(academic_class=self.academic_class, date=yesterday)
        self.assertTrue(AttendanceReport.objects.get(attendance=att, student=self.student).status)
        self.assertFalse(AttendanceReport.objects.get(attendance=att, student=self.student2).status)

    def test_take_attendance_post_all_absent(self):
        """Faculty marks no students present (all absent)."""
        self.client.login(username="faculty1@test.com", password="testpass123")
        url = reverse("staff_class_take_attendance", kwargs={"class_id": self.academic_class.id})
        day = (date.today() - timedelta(days=2)).isoformat()
        resp = self.client.post(url, {
            "attendance_date": day,
        })
        self.assertEqual(resp.status_code, 302)
        att = Attendance.objects.get(academic_class=self.academic_class, date=day)
        reports = AttendanceReport.objects.filter(attendance=att)
        self.assertEqual(reports.count(), 2)
        for r in reports:
            self.assertFalse(r.status)

    def test_take_attendance_duplicate_date_updates(self):
        """Posting attendance for the same date updates records instead of duplicating."""
        self.client.login(username="faculty1@test.com", password="testpass123")
        url = reverse("staff_class_take_attendance", kwargs={"class_id": self.academic_class.id})
        day = (date.today() - timedelta(days=3)).isoformat()

        # First post — all present
        self.client.post(url, {
            "attendance_date": day,
            "present_students": [self.student.id, self.student2.id],
        })
        self.assertEqual(Attendance.objects.filter(academic_class=self.academic_class, date=day).count(), 1)

        # Second post — only student1 present
        self.client.post(url, {
            "attendance_date": day,
            "present_students": [self.student.id],
        })
        self.assertEqual(Attendance.objects.filter(academic_class=self.academic_class, date=day).count(), 1)
        att = Attendance.objects.get(academic_class=self.academic_class, date=day)
        self.assertTrue(AttendanceReport.objects.get(attendance=att, student=self.student).status)
        self.assertFalse(AttendanceReport.objects.get(attendance=att, student=self.student2).status)

    def test_take_attendance_no_date_error(self):
        """POST without attendance_date should redirect with error."""
        self.client.login(username="faculty1@test.com", password="testpass123")
        url = reverse("staff_class_take_attendance", kwargs={"class_id": self.academic_class.id})
        resp = self.client.post(url, {})
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(Attendance.objects.filter(academic_class=self.academic_class).count(), 0)

    def test_take_attendance_ignores_non_enrolled_student(self):
        """Injecting a non-enrolled student ID should be silently ignored."""
        self.client.login(username="faculty1@test.com", password="testpass123")
        url = reverse("staff_class_take_attendance", kwargs={"class_id": self.academic_class.id})
        day = (date.today() - timedelta(days=4)).isoformat()
        resp = self.client.post(url, {
            "attendance_date": day,
            "present_students": [self.student.id, self.student3.id],  # student3 not enrolled
        })
        self.assertEqual(resp.status_code, 302)
        att = Attendance.objects.get(academic_class=self.academic_class, date=day)
        reports = AttendanceReport.objects.filter(attendance=att)
        self.assertEqual(reports.count(), 2)  # Only 2 enrolled students
        student_ids = set(reports.values_list("student_id", flat=True))
        self.assertNotIn(self.student3.id, student_ids)

    def test_take_attendance_requires_login(self):
        """Unauthenticated user should be redirected."""
        url = reverse("staff_class_take_attendance", kwargs={"class_id": self.academic_class.id})
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 302)
        self.assertRedirects(resp, reverse('login_page'))


# =========================================================================
# FACULTY — OWNERSHIP AUTHORIZATION
# =========================================================================
class StaffOwnershipTests(Phase5TestBase):
    """Faculty can only manage attendance for their own classes."""

    def test_faculty_cannot_take_attendance_other_class(self):
        """Faculty1 should not be able to take attendance for Faculty2's class."""
        self.client.login(username="faculty1@test.com", password="testpass123")
        url = reverse("staff_class_take_attendance", kwargs={"class_id": self.academic_class2.id})
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 302)  # Redirected away

    def test_faculty_cannot_view_history_other_class(self):
        self.client.login(username="faculty1@test.com", password="testpass123")
        url = reverse("staff_class_attendance_history", kwargs={"class_id": self.academic_class2.id})
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 302)

    def test_faculty_cannot_edit_attendance_other_class(self):
        """Faculty1 cannot edit attendance for Faculty2's class."""
        self.client.login(username="faculty2@test.com", password="testpass123")
        # Create attendance in class2 first
        att = Attendance.objects.create(
            academic_class=self.academic_class2,
            subject=self.subject,
            session=self.session,
            date=date.today(),
        )
        # Faculty1 tries to edit it
        self.client.logout()
        self.client.login(username="faculty1@test.com", password="testpass123")
        url = reverse("staff_class_edit_attendance", kwargs={
            "class_id": self.academic_class2.id,
            "attendance_id": att.id,
        })
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 302)

    def test_student_cannot_access_staff_take_attendance(self):
        """Student should not be able to access staff attendance pages."""
        self.client.login(username="student1@test.com", password="testpass123")
        url = reverse("staff_class_take_attendance", kwargs={"class_id": self.academic_class.id})
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 302)

    def test_student_cannot_post_take_attendance(self):
        """Student should not be able to POST to take attendance."""
        self.client.login(username="student1@test.com", password="testpass123")
        url = reverse("staff_class_take_attendance", kwargs={"class_id": self.academic_class.id})
        resp = self.client.post(url, {
            "attendance_date": date.today().isoformat(),
            "present_students": [self.student.id],
        })
        self.assertEqual(resp.status_code, 302)
        # No attendance should be created
        self.assertEqual(Attendance.objects.filter(academic_class=self.academic_class).count(), 0)


# =========================================================================
# FACULTY — ATTENDANCE HISTORY
# =========================================================================
class StaffAttendanceHistoryTests(Phase5TestBase):
    """Test faculty attendance history view."""

    def test_history_page_empty(self):
        self.client.login(username="faculty1@test.com", password="testpass123")
        url = reverse("staff_class_attendance_history", kwargs={"class_id": self.academic_class.id})
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "No Attendance Recorded Yet")

    def test_history_page_with_records(self):
        self.client.login(username="faculty1@test.com", password="testpass123")
        # Create some attendance
        att = Attendance.objects.create(
            academic_class=self.academic_class,
            subject=self.subject, session=self.session,
            date=date.today(),
        )
        AttendanceReport.objects.create(student=self.student, attendance=att, status=True)
        AttendanceReport.objects.create(student=self.student2, attendance=att, status=False)

        url = reverse("staff_class_attendance_history", kwargs={"class_id": self.academic_class.id})
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Edit")
        self.assertContains(resp, date.today().strftime("%b"))


# =========================================================================
# FACULTY — EDIT ATTENDANCE
# =========================================================================
class StaffEditAttendanceTests(Phase5TestBase):
    """Test faculty edit attendance workflow."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.att = Attendance.objects.create(
            academic_class=cls.academic_class,
            subject=cls.subject, session=cls.session,
            date=date.today() - timedelta(days=10),
        )
        AttendanceReport.objects.create(student=cls.student, attendance=cls.att, status=True)
        AttendanceReport.objects.create(student=cls.student2, attendance=cls.att, status=False)

    def test_edit_get_page(self):
        self.client.login(username="faculty1@test.com", password="testpass123")
        url = reverse("staff_class_edit_attendance", kwargs={
            "class_id": self.academic_class.id,
            "attendance_id": self.att.id,
        })
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Edit Attendance")
        self.assertContains(resp, "Student One")
        self.assertContains(resp, "Student Two")

    def test_edit_post_updates_records(self):
        self.client.login(username="faculty1@test.com", password="testpass123")
        url = reverse("staff_class_edit_attendance", kwargs={
            "class_id": self.academic_class.id,
            "attendance_id": self.att.id,
        })
        # Reverse: student1 absent, student2 present
        resp = self.client.post(url, {
            "present_students": [self.student2.id],
        })
        self.assertEqual(resp.status_code, 302)
        self.assertFalse(AttendanceReport.objects.get(attendance=self.att, student=self.student).status)
        self.assertTrue(AttendanceReport.objects.get(attendance=self.att, student=self.student2).status)

    def test_edit_nonexistent_attendance(self):
        self.client.login(username="faculty1@test.com", password="testpass123")
        url = reverse("staff_class_edit_attendance", kwargs={
            "class_id": self.academic_class.id,
            "attendance_id": 99999,
        })
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 404)


# =========================================================================
# STUDENT — VIEW ATTENDANCE (READ-ONLY)
# =========================================================================
class StudentViewAttendanceTests(Phase5TestBase):
    """Test student read-only attendance views."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        # Create 3 days of attendance
        for i in range(3):
            att = Attendance.objects.create(
                academic_class=cls.academic_class,
                subject=cls.subject, session=cls.session,
                date=date.today() - timedelta(days=i),
            )
            # Student1: present on days 0,1 / absent on day 2
            AttendanceReport.objects.create(
                student=cls.student, attendance=att,
                status=(i < 2)
            )
            # Student2: present on day 0 only
            AttendanceReport.objects.create(
                student=cls.student2, attendance=att,
                status=(i == 0)
            )

    def test_student_workspace_shows_attendance_summary(self):
        """Student workspace should show attendance stats."""
        self.client.login(username="student1@test.com", password="testpass123")
        url = reverse("student_class_workspace", kwargs={"class_id": self.academic_class.id})
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        # Student1 has 2/3 present = 66.7%
        self.assertContains(resp, "66.7%")

    def test_student_class_attendance_page(self):
        """Student can view detailed attendance page."""
        self.client.login(username="student1@test.com", password="testpass123")
        url = reverse("student_class_attendance", kwargs={"class_id": self.academic_class.id})
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "My Attendance")
        self.assertContains(resp, "66.7%")
        self.assertContains(resp, "Present")
        self.assertContains(resp, "Absent")

    def test_student2_attendance_summary(self):
        """Student2 has 1/3 present = 33.3%."""
        self.client.login(username="student2@test.com", password="testpass123")
        url = reverse("student_class_attendance", kwargs={"class_id": self.academic_class.id})
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "33.3%")


# =========================================================================
# STUDENT — ACCESS CONTROL
# =========================================================================
class StudentAccessControlTests(Phase5TestBase):
    """Student access control for attendance."""

    def test_unenrolled_student_cannot_view_attendance(self):
        """Student3 (not enrolled) cannot access class attendance."""
        self.client.login(username="student3@test.com", password="testpass123")
        url = reverse("student_class_attendance", kwargs={"class_id": self.academic_class.id})
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 302)  # Redirected

    def test_unenrolled_student_cannot_view_workspace(self):
        """Student3 cannot access the workspace."""
        self.client.login(username="student3@test.com", password="testpass123")
        url = reverse("student_class_workspace", kwargs={"class_id": self.academic_class.id})
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 302)

    def test_student_cannot_access_faculty_attendance_history(self):
        self.client.login(username="student1@test.com", password="testpass123")
        url = reverse("staff_class_attendance_history", kwargs={"class_id": self.academic_class.id})
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 302)

    def test_student_cannot_access_faculty_edit_attendance(self):
        att = Attendance.objects.create(
            academic_class=self.academic_class,
            subject=self.subject, session=self.session,
            date=date.today() - timedelta(days=20),
        )
        self.client.login(username="student1@test.com", password="testpass123")
        url = reverse("staff_class_edit_attendance", kwargs={
            "class_id": self.academic_class.id,
            "attendance_id": att.id,
        })
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 302)


# =========================================================================
# MODEL INTEGRITY
# =========================================================================
class AttendanceModelTests(Phase5TestBase):
    """Test Attendance model integrity."""

    def test_attendance_academic_class_field(self):
        """Attendance can be created with academic_class FK."""
        att = Attendance.objects.create(
            academic_class=self.academic_class,
            subject=self.subject,
            session=self.session,
            date=date.today(),
        )
        self.assertEqual(att.academic_class, self.academic_class)
        self.assertEqual(att.subject, self.subject)

    def test_attendance_without_class_still_works(self):
        """Existing subject-only attendance still works (academic_class=null)."""
        att = Attendance.objects.create(
            subject=self.subject,
            session=self.session,
            date=date.today() - timedelta(days=100),
        )
        self.assertIsNone(att.academic_class)
        self.assertEqual(att.subject, self.subject)

    def test_attendance_ordering(self):
        """Attendance should be ordered by -date."""
        att1 = Attendance.objects.create(
            subject=self.subject, session=self.session,
            date=date.today() - timedelta(days=5),
        )
        att2 = Attendance.objects.create(
            subject=self.subject, session=self.session,
            date=date.today(),
        )
        all_att = list(Attendance.objects.all())
        self.assertEqual(all_att[0], att2)  # Newer first

    def test_attendance_str(self):
        """Test __str__ for attendance with and without class."""
        att_with_class = Attendance.objects.create(
            academic_class=self.academic_class,
            subject=self.subject, session=self.session,
            date=date.today(),
        )
        self.assertIn(self.academic_class.name, str(att_with_class))

        att_without_class = Attendance.objects.create(
            subject=self.subject, session=self.session,
            date=date.today() - timedelta(days=50),
        )
        self.assertIn(self.subject.name, str(att_without_class))

    def test_attendance_cascade_delete(self):
        """Deleting academic_class should cascade delete related attendance."""
        temp_class = AcademicClass.objects.create(
            name="Temp Class", staff=self.staff,
            course=self.course, subject=self.subject, session=self.session,
        )
        att = Attendance.objects.create(
            academic_class=temp_class,
            subject=self.subject, session=self.session,
            date=date.today(),
        )
        att_id = att.id
        temp_class.delete()
        self.assertFalse(Attendance.objects.filter(id=att_id).exists())

    def test_attendance_report_creation(self):
        """AttendanceReport correctly links student to attendance."""
        att = Attendance.objects.create(
            academic_class=self.academic_class,
            subject=self.subject, session=self.session,
            date=date.today(),
        )
        report = AttendanceReport.objects.create(
            student=self.student, attendance=att, status=True
        )
        self.assertTrue(report.status)
        self.assertEqual(report.student, self.student)
        self.assertEqual(report.attendance, att)


# =========================================================================
# STAFF WORKSPACE CONTEXT (Phase 5 attendance data in workspace)
# =========================================================================
class StaffWorkspaceAttendanceContextTests(Phase5TestBase):
    """Verify staff workspace includes attendance summary context."""

    def test_workspace_no_attendance(self):
        self.client.login(username="faculty1@test.com", password="testpass123")
        url = reverse("staff_class_workspace", kwargs={"class_id": self.academic_class.id})
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        # Should show 0 sessions, avg 0%
        self.assertContains(resp, "0%")

    def test_workspace_with_attendance(self):
        self.client.login(username="faculty1@test.com", password="testpass123")
        att = Attendance.objects.create(
            academic_class=self.academic_class,
            subject=self.subject, session=self.session,
            date=date.today(),
        )
        AttendanceReport.objects.create(student=self.student, attendance=att, status=True)
        AttendanceReport.objects.create(student=self.student2, attendance=att, status=True)

        url = reverse("staff_class_workspace", kwargs={"class_id": self.academic_class.id})
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Take Attendance")
        self.assertContains(resp, "View History")


# =========================================================================
# REGRESSION — EXISTING SUBJECT-BASED ATTENDANCE
# =========================================================================
class ExistingAttendanceRegressionTests(Phase5TestBase):
    """Ensure existing subject-based attendance system still works."""

    def test_staff_take_attendance_page(self):
        """The legacy staff take attendance page should still load."""
        self.client.login(username="faculty1@test.com", password="testpass123")
        url = reverse("staff_take_attendance")
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)

    def test_student_view_attendance_page(self):
        """The legacy student view attendance page should still load."""
        self.client.login(username="student1@test.com", password="testpass123")
        url = reverse("student_view_attendance")
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)


# =========================================================================
# DATABASE CONSTRAINTS & DUPLICATE PREVENTION
# =========================================================================
class DatabaseConstraintTests(Phase5TestBase):
    """Verify database-level constraints prevent duplicate attendance records."""

    def test_duplicate_attendance_session_prevented_by_constraint(self):
        """Database constraint prevents duplicate attendance sessions for the same class and date."""
        today = date.today()
        Attendance.objects.create(
            academic_class=self.academic_class,
            subject=self.subject,
            session=self.session,
            date=today,
        )
        with self.assertRaises(IntegrityError):
            Attendance.objects.create(
                academic_class=self.academic_class,
                subject=self.subject,
                session=self.session,
                date=today,
            )

    def test_duplicate_attendance_report_prevented_by_constraint(self):
        """Database constraint prevents duplicate attendance reports for same student in a session."""
        att = Attendance.objects.create(
            academic_class=self.academic_class,
            subject=self.subject,
            session=self.session,
            date=date.today() - timedelta(days=15),
        )
        AttendanceReport.objects.create(
            attendance=att,
            student=self.student,
            status=True,
        )
        with self.assertRaises(IntegrityError):
            AttendanceReport.objects.create(
                attendance=att,
                student=self.student,
                status=False,
            )


# =========================================================================
# STUDENT OVERALL ATTENDANCE CALCULATION (DASHBOARD)
# =========================================================================
class StudentOverallAttendanceTests(Phase5TestBase):
    """Verify student dashboard overall attendance calculation."""

    def test_overall_attendance_zero_sessions(self):
        """Student enrolled in a class with 0 sessions has 0% attendance, no division error."""
        self.client.login(username="student1@test.com", password="testpass123")
        resp = self.client.get(reverse('student_home'))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.context['total_attendance'], 0)
        self.assertEqual(resp.context['percent_present'], 0)
        self.assertEqual(resp.context['percent_absent'], 0)

    def test_overall_attendance_multi_class_aggregation(self):
        """Student enrolled in multiple classes has attendance aggregated across all active classes."""
        # Class 1: 2 sessions (1 present, 1 absent)
        att1 = Attendance.objects.create(
            academic_class=self.academic_class,
            subject=self.subject, session=self.session,
            date=date.today() - timedelta(days=1),
        )
        AttendanceReport.objects.create(attendance=att1, student=self.student, status=True)
        att2 = Attendance.objects.create(
            academic_class=self.academic_class,
            subject=self.subject, session=self.session,
            date=date.today() - timedelta(days=2),
        )
        AttendanceReport.objects.create(attendance=att2, student=self.student, status=False)

        # Enroll student1 in Class 2 as well
        ClassEnrollment.objects.create(student=self.student, academic_class=self.academic_class2)
        # Class 2: 2 sessions (both present)
        att3 = Attendance.objects.create(
            academic_class=self.academic_class2,
            subject=self.subject, session=self.session,
            date=date.today() - timedelta(days=1),
        )
        AttendanceReport.objects.create(attendance=att3, student=self.student, status=True)
        att4 = Attendance.objects.create(
            academic_class=self.academic_class2,
            subject=self.subject, session=self.session,
            date=date.today() - timedelta(days=2),
        )
        AttendanceReport.objects.create(attendance=att4, student=self.student, status=True)

        self.client.login(username="student1@test.com", password="testpass123")
        resp = self.client.get(reverse('student_home'))
        self.assertEqual(resp.status_code, 200)
        # Total: 4 sessions, 3 present = 75%
        self.assertEqual(resp.context['total_attendance'], 4)
        self.assertEqual(resp.context['percent_present'], 75)
        self.assertEqual(resp.context['percent_absent'], 25)

    def test_overall_attendance_ignores_unjoined_class(self):
        """Attendance from classes the student has not joined does NOT count toward their total."""
        # Student 1 is enrolled in academic_class, NOT in academic_class2
        att_other = Attendance.objects.create(
            academic_class=self.academic_class2,
            subject=self.subject, session=self.session,
            date=date.today() - timedelta(days=5),
        )
        # Rogue report somehow created in class2
        AttendanceReport.objects.create(attendance=att_other, student=self.student, status=True)

        # Enrolled class has 1 session (absent)
        att_own = Attendance.objects.create(
            academic_class=self.academic_class,
            subject=self.subject, session=self.session,
            date=date.today() - timedelta(days=5),
        )
        AttendanceReport.objects.create(attendance=att_own, student=self.student, status=False)

        self.client.login(username="student1@test.com", password="testpass123")
        resp = self.client.get(reverse('student_home'))
        self.assertEqual(resp.status_code, 200)
        # Only the enrolled class session is counted: 1 total, 0 present = 0%
        self.assertEqual(resp.context['total_attendance'], 1)
        self.assertEqual(resp.context['percent_present'], 0)
        self.assertEqual(resp.context['percent_absent'], 100)


# =========================================================================
# ADMIN ATTENDANCE REGRESSION
# =========================================================================
class AdminAttendanceTests(Phase5TestBase):
    """Verify existing admin attendance functionality works with class attendance."""

    def test_admin_view_attendance_page(self):
        """HOD can load the admin view attendance page."""
        self.client.login(username="admin@test.com", password="testpass123")
        url = reverse("admin_view_attendance")
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "View Attendance")

    def test_admin_get_attendance_ajax(self):
        """HOD can fetch attendance records for a session via AJAX endpoint."""
        att = Attendance.objects.create(
            academic_class=self.academic_class,
            subject=self.subject,
            session=self.session,
            date=date.today(),
        )
        AttendanceReport.objects.create(attendance=att, student=self.student, status=True)

        self.client.login(username="admin@test.com", password="testpass123")
        url = reverse("get_admin_attendance")
        resp = self.client.post(url, {
            "attendance_date_id": att.id,
            "session": self.session.id,
            "subject": self.subject.id,
        })
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.content.decode("utf-8"))
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]['status'], "True")


# =========================================================================
# SECURITY & EDGE CASE TESTS
# =========================================================================
class SecurityAndEdgeCaseTests(Phase5TestBase):
    """Test security constraints and edge cases."""

    def test_invalid_class_id_take_attendance_404(self):
        """Invalid class_id returns 404."""
        self.client.login(username="faculty1@test.com", password="testpass123")
        url = reverse("staff_class_take_attendance", kwargs={"class_id": 99999})
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 404)

    def test_invalid_class_id_history_404(self):
        """Invalid class_id on history returns 404."""
        self.client.login(username="faculty1@test.com", password="testpass123")
        url = reverse("staff_class_attendance_history", kwargs={"class_id": 99999})
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 404)

    def test_destructive_get_does_not_create_attendance(self):
        """GET request to take attendance never creates an Attendance session."""
        self.client.login(username="faculty1@test.com", password="testpass123")
        url = reverse("staff_class_take_attendance", kwargs={"class_id": self.academic_class.id})
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(Attendance.objects.filter(academic_class=self.academic_class).count(), 0)

    def test_csrf_protection_on_take_attendance(self):
        """POST without valid CSRF token is rejected when CSRF checks are enforced."""
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.login(username="faculty1@test.com", password="testpass123")
        url = reverse("staff_class_take_attendance", kwargs={"class_id": self.academic_class.id})
        resp = csrf_client.post(url, {
            "attendance_date": date.today().isoformat(),
            "present_students": [self.student.id],
        })
        self.assertEqual(resp.status_code, 403)


"""
Phase 8 — Unified Academic Dashboard Tests
Comprehensive test suite covering:
- Student Dashboard: access control, active class scoping, inactive enrollment exclusion,
  attendance summary (Phase 5 formula), coursework summary (Phase 4), marks weighted calculation (Phase 7),
  notice authorization (Phase 6), student data isolation, and empty states.
- Faculty Dashboard: access control, faculty class isolation, active enrollment counts,
  pending submission reviews, attendance sessions overview, assessments overview,
  notices display, and empty states.
- Admin Dashboard: access control, institutional academic counts, recent classes and circulars,
  preservation of legacy analytics.
- Security & RBAC: role-based redirects, unauthenticated rejection, cross-tenant isolation,
  tampered parameter immunity, read-only GET safety.
- Calculation & Division-by-Zero safety.
"""

from datetime import timedelta
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone

from .models import (
    AcademicClass, ClassEnrollment, Course, Session, Staff, Student, Subject,
    Assignment, StudentSubmission, Attendance, AttendanceReport, Notice,
    Assessment, StudentMark
)

User = get_user_model()


class Phase8DashboardTestBase(TestCase):
    """Shared test fixtures for Phase 8 Unified Academic Dashboard tests."""

    @classmethod
    def setUpTestData(cls):
        # 1. Admin / HOD
        cls.admin_user = User.objects.create_user(
            email="admin@dashboard.test",
            password="testpass123",
            user_type=1,
            first_name="Admin",
            last_name="Director",
        )

        # 2. Session & Course
        cls.session = Session.objects.create(
            start_year="2025-01-01", end_year="2026-01-01"
        )
        cls.course = Course.objects.create(name="Computer Science & Engineering")

        # 3. Faculty 1 (Alan Turing - Class 1)
        cls.staff_user1 = User.objects.create_user(
            email="faculty1@dashboard.test",
            password="testpass123",
            user_type=2,
            first_name="Alan",
            last_name="Turing",
        )
        cls.staff1 = cls.staff_user1.staff
        cls.staff1.course = cls.course
        cls.staff1.save()

        cls.subject1 = Subject.objects.create(
            name="Algorithms", course=cls.course, staff=cls.staff1
        )
        cls.class1 = AcademicClass.objects.create(
            name="CS-Algo-101",
            course=cls.course,
            subject=cls.subject1,
            session=cls.session,
            staff=cls.staff1,
            join_code="ALGO101",
        )

        # 4. Faculty 2 (Ada Lovelace - Class 2)
        cls.staff_user2 = User.objects.create_user(
            email="faculty2@dashboard.test",
            password="testpass123",
            user_type=2,
            first_name="Ada",
            last_name="Lovelace",
        )
        cls.staff2 = cls.staff_user2.staff
        cls.staff2.course = cls.course
        cls.staff2.save()

        cls.subject2 = Subject.objects.create(
            name="Database Systems", course=cls.course, staff=cls.staff2
        )
        cls.class2 = AcademicClass.objects.create(
            name="CS-DBMS-201",
            course=cls.course,
            subject=cls.subject2,
            session=cls.session,
            staff=cls.staff2,
            join_code="DBMS201",
        )

        # 5. Faculty 3 (Grace Hopper - No Classes yet for empty state)
        cls.staff_user3 = User.objects.create_user(
            email="faculty3@dashboard.test",
            password="testpass123",
            user_type=2,
            first_name="Grace",
            last_name="Hopper",
        )
        cls.staff3 = cls.staff_user3.staff
        cls.staff3.course = cls.course
        cls.staff3.save()

        # 6. Student 1 (Alice - Enrolled in Class 1)
        cls.student_user1 = User.objects.create_user(
            email="alice@dashboard.test",
            password="testpass123",
            user_type=3,
            first_name="Alice",
            last_name="Smith",
        )
        cls.student1 = cls.student_user1.student
        cls.student1.course = cls.course
        cls.student1.session = cls.session
        cls.student1.save()

        cls.enrollment1 = ClassEnrollment.objects.create(
            academic_class=cls.class1,
            student=cls.student1,
            is_active=True
        )

        # 7. Student 2 (Bob - Enrolled in Class 2)
        cls.student_user2 = User.objects.create_user(
            email="bob@dashboard.test",
            password="testpass123",
            user_type=3,
            first_name="Bob",
            last_name="Jones",
        )
        cls.student2 = cls.student_user2.student
        cls.student2.course = cls.course
        cls.student2.session = cls.session
        cls.student2.save()

        cls.enrollment2 = ClassEnrollment.objects.create(
            academic_class=cls.class2,
            student=cls.student2,
            is_active=True
        )

        # 8. Student 3 (Charlie - Inactive Enrollment in Class 1)
        cls.student_user3 = User.objects.create_user(
            email="charlie@dashboard.test",
            password="testpass123",
            user_type=3,
            first_name="Charlie",
            last_name="Brown",
        )
        cls.student3 = cls.student_user3.student
        cls.student3.course = cls.course
        cls.student3.session = cls.session
        cls.student3.save()

        cls.enrollment3 = ClassEnrollment.objects.create(
            academic_class=cls.class1,
            student=cls.student3,
            is_active=False  # INACTIVE!
        )

        # 9. Student 4 (Diana - 0 classes enrolled for empty state)
        cls.student_user4 = User.objects.create_user(
            email="diana@dashboard.test",
            password="testpass123",
            user_type=3,
            first_name="Diana",
            last_name="Prince",
        )
        cls.student4 = cls.student_user4.student
        cls.student4.course = cls.course
        cls.student4.session = cls.session
        cls.student4.save()

        # 10. Assignments
        now = timezone.now()
        # Assignment 1: in Class 1, due in future, student 1 submitted
        cls.assign1 = Assignment.objects.create(
            title="Graph Algorithms",
            description="Implement BFS and DFS",
            academic_class=cls.class1,
            created_by=cls.staff1,
            due_date=now + timedelta(days=7),
            is_active=True
        )
        cls.sub1 = StudentSubmission.objects.create(
            assignment=cls.assign1,
            student=cls.student1,
            status='SUBMITTED',
            submission_text="Graph code completed."
        )

        # Assignment 2: in Class 1, due in past, student 1 NOT submitted (overdue)
        cls.assign2 = Assignment.objects.create(
            title="Sorting Complexity",
            description="Write a paper on sorting bounds",
            academic_class=cls.class1,
            created_by=cls.staff1,
            due_date=now - timedelta(days=3),
            is_active=True
        )

        # Assignment 3: in Class 2 (Faculty 2, Student 2)
        cls.assign3 = Assignment.objects.create(
            title="SQL Normalization",
            description="3NF to BCNF decompositions",
            academic_class=cls.class2,
            created_by=cls.staff2,
            due_date=now + timedelta(days=5),
            is_active=True
        )
        cls.sub3 = StudentSubmission.objects.create(
            assignment=cls.assign3,
            student=cls.student2,
            status='APPROVED',
            submission_text="Normalization exercises."
        )

        # 11. Attendance Sessions & Records
        # Session 1 for Class 1: Alice present
        cls.att1 = Attendance.objects.create(
            session=cls.session,
            subject=cls.subject1,
            academic_class=cls.class1,
            date="2026-03-01"
        )
        AttendanceReport.objects.create(
            attendance=cls.att1,
            student=cls.student1,
            status=True
        )

        # Session 2 for Class 1: Alice absent
        cls.att2 = Attendance.objects.create(
            session=cls.session,
            subject=cls.subject1,
            academic_class=cls.class1,
            date="2026-03-02"
        )
        AttendanceReport.objects.create(
            attendance=cls.att2,
            student=cls.student1,
            status=False
        )

        # Session 3 for Class 2: Bob present
        cls.att3 = Attendance.objects.create(
            session=cls.session,
            subject=cls.subject2,
            academic_class=cls.class2,
            date="2026-03-01"
        )
        AttendanceReport.objects.create(
            attendance=cls.att3,
            student=cls.student2,
            status=True
        )

        # 12. Assessments & Marks
        # Assessment 1: max 50, Alice got 40 (80%)
        cls.asm1 = Assessment.objects.create(
            academic_class=cls.class1,
            title="Quiz 1 - Big O",
            assessment_type="INTERNAL",
            max_marks=Decimal("50.00"),
            date="2026-03-05",
            created_by=cls.staff1
        )
        StudentMark.objects.create(
            assessment=cls.asm1,
            student=cls.student1,
            marks_obtained=Decimal("40.00")
        )

        # Assessment 2: max 100, Alice got 80 (80%)
        # Weighted total: (40 + 80) / (50 + 100) * 100 = 120 / 150 * 100 = 80.0%
        cls.asm2 = Assessment.objects.create(
            academic_class=cls.class1,
            title="Mid-Term Exam",
            assessment_type="MID_TERM",
            max_marks=Decimal("100.00"),
            date="2026-03-15",
            created_by=cls.staff1
        )
        StudentMark.objects.create(
            assessment=cls.asm2,
            student=cls.student1,
            marks_obtained=Decimal("80.00")
        )

        # Assessment 3 in Class 2: Bob got 95/100
        cls.asm3 = Assessment.objects.create(
            academic_class=cls.class2,
            title="DBMS Lab Exam",
            assessment_type="PRACTICAL",
            max_marks=Decimal("100.00"),
            date="2026-03-18",
            created_by=cls.staff2
        )
        StudentMark.objects.create(
            assessment=cls.asm3,
            student=cls.student2,
            marks_obtained=Decimal("95.00")
        )

        # 13. Notices
        # College notice
        cls.notice_college = Notice.objects.create(
            title="Annual Sports Day Announcement",
            content="Sports day will be held on April 10.",
            scope="COLLEGE",
            created_by=cls.admin_user,
            is_pinned=True
        )
        # Class 1 notice
        cls.notice_class1 = Notice.objects.create(
            title="Algorithm Paper Format",
            content="Please adhere to IEEE double-column format.",
            scope="CLASS",
            academic_class=cls.class1,
            created_by=cls.staff_user1
        )
        # Class 2 notice
        cls.notice_class2 = Notice.objects.create(
            title="Postgres Database Credentials",
            content="Check the portal for lab cluster credentials.",
            scope="CLASS",
            academic_class=cls.class2,
            created_by=cls.staff_user2
        )


class StudentDashboardTests(Phase8DashboardTestBase):
    """Test suite for Student Dashboard functionality, data isolation, and calculations."""

    def setUp(self):
        self.client = Client()

    def test_student_dashboard_access_and_template(self):
        """Student can successfully view student_home rendered with correct template."""
        self.client.login(username="alice@dashboard.test", password="testpass123")
        response = self.client.get(reverse('student_home'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'student/home.html')
        self.assertContains(response, "Welcome back, Alice!")

    def test_student_active_classes_scoping(self):
        """Student dashboard displays only actively enrolled classes."""
        self.client.login(username="alice@dashboard.test", password="testpass123")
        response = self.client.get(reverse('student_home'))
        self.assertEqual(response.status_code, 200)
        # Alice is actively enrolled in Class 1
        self.assertEqual(response.context['enrolled_classes_count'], 1)
        self.assertIn(self.class1, response.context['all_enrolled_classes'])
        self.assertNotIn(self.class2, response.context['all_enrolled_classes'])

    def test_student_inactive_enrollment_excluded(self):
        """Inactive enrollments (is_active=False) are excluded from the student dashboard."""
        self.client.login(username="charlie@dashboard.test", password="testpass123")
        response = self.client.get(reverse('student_home'))
        self.assertEqual(response.status_code, 200)
        # Charlie has an inactive enrollment in Class 1, so active count must be 0
        self.assertEqual(response.context['enrolled_classes_count'], 0)
        self.assertNotIn(self.class1, response.context['all_enrolled_classes'])

    def test_student_attendance_summary_calculation(self):
        """Attendance summary accurately calculates overall percentage and counts using Phase 5 formula."""
        self.client.login(username="alice@dashboard.test", password="testpass123")
        response = self.client.get(reverse('student_home'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['total_attendance'], 2)
        self.assertEqual(response.context['total_present'], 1)
        self.assertEqual(response.context['total_absent'], 1)
        # 1 present out of 2 total = 50%
        self.assertEqual(response.context['percent_present'], 50)
        self.assertEqual(response.context['percent_absent'], 50)

    def test_student_coursework_summary_classification(self):
        """Coursework summary correctly identifies pending, submitted, and overdue assignments."""
        self.client.login(username="alice@dashboard.test", password="testpass123")
        response = self.client.get(reverse('student_home'))
        self.assertEqual(response.status_code, 200)
        # Total assignments in Class 1 = 2
        self.assertEqual(response.context['total_assignments_count'], 2)
        # Alice submitted Assign 1
        self.assertEqual(response.context['submitted_assignments_count'], 1)
        # Assign 2 is past due and unsubmitted -> overdue
        self.assertEqual(response.context['overdue_assignments_count'], 1)
        self.assertEqual(response.context['pending_assignments_count'], 0)

    def test_student_marks_weighted_percentage_calculation(self):
        """Marks summary computes total obtained / total max * 100 without simple averaging."""
        self.client.login(username="alice@dashboard.test", password="testpass123")
        response = self.client.get(reverse('student_home'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['graded_assessments_count'], 2)
        self.assertEqual(response.context['total_marks_obtained'], Decimal("120.00"))
        self.assertEqual(response.context['total_marks_max'], Decimal("150.00"))
        # 120 / 150 * 100 = 80.0%
        self.assertEqual(response.context['overall_marks_percentage'], 80.0)

    def test_student_notices_isolation(self):
        """Student sees college notices and notices from enrolled classes only."""
        self.client.login(username="alice@dashboard.test", password="testpass123")
        response = self.client.get(reverse('student_home'))
        self.assertEqual(response.status_code, 200)
        # Sees College notice
        self.assertIn(self.notice_college, response.context['college_notices'])
        # Sees Class 1 notice
        self.assertIn(self.notice_class1, response.context['class_notices'])
        # Does NOT see Class 2 notice
        self.assertNotIn(self.notice_class2, response.context['class_notices'])

    def test_student_data_isolation_between_students(self):
        """Student A cannot see Student B's submissions or marks."""
        # Alice check
        self.client.login(username="alice@dashboard.test", password="testpass123")
        res_alice = self.client.get(reverse('student_home'))
        recent_marks_alice = [m['assessment'].id for m in res_alice.context['recent_marks']]
        self.assertNotIn(self.asm3.id, recent_marks_alice)

        # Bob check
        self.client.login(username="bob@dashboard.test", password="testpass123")
        res_bob = self.client.get(reverse('student_home'))
        recent_marks_bob = [m['assessment'].id for m in res_bob.context['recent_marks']]
        self.assertIn(self.asm3.id, recent_marks_bob)
        self.assertNotIn(self.asm1.id, recent_marks_bob)

    def test_student_empty_state_zero_classes(self):
        """Student with zero enrolled classes renders gracefully without division-by-zero or crash."""
        self.client.login(username="diana@dashboard.test", password="testpass123")
        response = self.client.get(reverse('student_home'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['enrolled_classes_count'], 0)
        self.assertEqual(response.context['total_attendance'], 0)
        self.assertEqual(response.context['percent_present'], 0)
        self.assertIsNone(response.context['overall_marks_percentage'])
        self.assertEqual(response.context['total_assignments_count'], 0)
        self.assertContains(response, "You are not enrolled in any classes yet")


class FacultyDashboardTests(Phase8DashboardTestBase):
    """Test suite for Faculty Dashboard functionality, class isolation, and summaries."""

    def setUp(self):
        self.client = Client()

    def test_faculty_dashboard_access_and_template(self):
        """Faculty can successfully view staff_home rendered with correct template."""
        self.client.login(username="faculty1@dashboard.test", password="testpass123")
        response = self.client.get(reverse('staff_home'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'staff/home.html')
        self.assertContains(response, "Faculty Dashboard")
        self.assertContains(response, "Alan Turing")

    def test_faculty_class_isolation(self):
        """Faculty member sees only their own classes and cannot see another faculty's classes."""
        self.client.login(username="faculty1@dashboard.test", password="testpass123")
        response = self.client.get(reverse('staff_home'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['faculty_classes_count'], 1)
        self.assertIn(self.class1, response.context['all_faculty_classes'])
        self.assertNotIn(self.class2, response.context['all_faculty_classes'])

    def test_faculty_active_student_count(self):
        """Faculty sees correct active student enrollment count (excluding inactive enrollments)."""
        self.client.login(username="faculty1@dashboard.test", password="testpass123")
        response = self.client.get(reverse('staff_home'))
        self.assertEqual(response.status_code, 200)
        # Class 1 has Alice (active) and Charlie (inactive) -> count should be 1
        self.assertEqual(response.context['total_enrolled_students'], 1)

    def test_faculty_submissions_awaiting_review(self):
        """Faculty sees pending submissions awaiting review for their own assignments."""
        self.client.login(username="faculty1@dashboard.test", password="testpass123")
        response = self.client.get(reverse('staff_home'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['pending_submissions_count'], 1)
        self.assertIn(self.sub1, response.context['recent_pending_submissions'])
        # Sub 3 belongs to Faculty 2
        self.assertNotIn(self.sub3, response.context['recent_pending_submissions'])

    def test_faculty_attendance_sessions_overview(self):
        """Faculty dashboard shows count and log of attendance sessions conducted."""
        self.client.login(username="faculty1@dashboard.test", password="testpass123")
        response = self.client.get(reverse('staff_home'))
        self.assertEqual(response.status_code, 200)
        # Class 1 has 2 attendance sessions
        self.assertEqual(response.context['total_attendance_sessions'], 2)
        sessions_in_context = [s['attendance'].id for s in response.context['recent_attendance_sessions']]
        self.assertIn(self.att1.id, sessions_in_context)
        self.assertIn(self.att2.id, sessions_in_context)
        self.assertNotIn(self.att3.id, sessions_in_context)

    def test_faculty_notices_overview(self):
        """Faculty sees class notices they created alongside college-wide circulars."""
        self.client.login(username="faculty1@dashboard.test", password="testpass123")
        response = self.client.get(reverse('staff_home'))
        self.assertEqual(response.status_code, 200)
        self.assertIn(self.notice_class1, response.context['faculty_class_notices'])
        self.assertNotIn(self.notice_class2, response.context['faculty_class_notices'])
        self.assertIn(self.notice_college, response.context['college_notices'])

    def test_faculty_empty_state_zero_classes(self):
        """Faculty with zero classes renders cleanly without errors."""
        self.client.login(username="faculty3@dashboard.test", password="testpass123")
        response = self.client.get(reverse('staff_home'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['faculty_classes_count'], 0)
        self.assertEqual(response.context['total_enrolled_students'], 0)
        self.assertEqual(response.context['pending_submissions_count'], 0)
        self.assertEqual(response.context['total_attendance_sessions'], 0)
        self.assertContains(response, "No academic classes created yet")


class AdminDashboardTests(Phase8DashboardTestBase):
    """Test suite for Admin Dashboard institutional metrics, recent classes, and notices."""

    def setUp(self):
        self.client = Client()

    def test_admin_dashboard_access_and_template(self):
        """Administrator can access admin_home rendered with correct template."""
        self.client.login(username="admin@dashboard.test", password="testpass123")
        response = self.client.get(reverse('admin_home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Institutional Overview")

    def test_admin_dashboard_institutional_metrics(self):
        """Admin dashboard accurately aggregates campus-wide academic metrics."""
        self.client.login(username="admin@dashboard.test", password="testpass123")
        response = self.client.get(reverse('admin_home'))
        self.assertEqual(response.status_code, 200)
        # Total academic classes = 2
        self.assertEqual(response.context['total_active_classes'], 2)
        # Total active enrollments = 2 (Alice in Class 1, Bob in Class 2)
        self.assertEqual(response.context['total_active_enrollments'], 2)
        # Total assignments = 3
        self.assertEqual(response.context['total_assignments'], 3)
        # Total assessments = 3
        self.assertEqual(response.context['total_assessments'], 3)

    def test_admin_dashboard_recent_classes_and_notices(self):
        """Admin dashboard provides recent academic classes and official circulars."""
        self.client.login(username="admin@dashboard.test", password="testpass123")
        response = self.client.get(reverse('admin_home'))
        self.assertEqual(response.status_code, 200)
        recent_classes = list(response.context['recent_classes'])
        self.assertIn(self.class1, recent_classes)
        self.assertIn(self.class2, recent_classes)
        recent_notices = list(response.context['recent_college_notices'])
        self.assertIn(self.notice_college, recent_notices)

    def test_admin_legacy_analytics_preserved(self):
        """Legacy user and course metrics remain intact for backward compatibility."""
        self.client.login(username="admin@dashboard.test", password="testpass123")
        response = self.client.get(reverse('admin_home'))
        self.assertEqual(response.status_code, 200)
        self.assertIn('total_students', response.context)
        self.assertIn('total_staff', response.context)
        self.assertIn('total_course', response.context)
        self.assertIn('total_subject', response.context)


class DashboardSecurityAndRBACTests(Phase8DashboardTestBase):
    """Test suite for security boundaries, cross-role isolation, and parameter tampering."""

    def setUp(self):
        self.client = Client()

    def test_unauthenticated_dashboard_redirects(self):
        """Unauthenticated requests to any dashboard route redirect to login."""
        r1 = self.client.get(reverse('student_home'))
        self.assertEqual(r1.status_code, 302)
        self.assertIn(reverse('login_page'), r1.url)

        r2 = self.client.get(reverse('staff_home'))
        self.assertEqual(r2.status_code, 302)
        self.assertIn(reverse('login_page'), r2.url)

        r3 = self.client.get(reverse('admin_home'))
        self.assertEqual(r3.status_code, 302)
        self.assertIn(reverse('login_page'), r3.url)

    def test_student_cannot_access_staff_or_admin_dashboard(self):
        """Student cannot access staff or admin dashboards."""
        self.client.login(username="alice@dashboard.test", password="testpass123")
        r_staff = self.client.get(reverse('staff_home'))
        self.assertEqual(r_staff.status_code, 302)

        r_admin = self.client.get(reverse('admin_home'))
        self.assertEqual(r_admin.status_code, 302)

    def test_faculty_cannot_access_student_or_admin_dashboard(self):
        """Faculty cannot access student or admin dashboards."""
        self.client.login(username="faculty1@dashboard.test", password="testpass123")
        r_student = self.client.get(reverse('student_home'))
        self.assertEqual(r_student.status_code, 302)

        r_admin = self.client.get(reverse('admin_home'))
        self.assertEqual(r_admin.status_code, 302)

    def test_tampered_query_parameters_do_not_affect_dashboard(self):
        """Supplying student_id or staff_id in GET query params has no effect on authenticated scope."""
        self.client.login(username="alice@dashboard.test", password="testpass123")
        # Try to view Bob's data by tampering GET param
        response = self.client.get(reverse('student_home') + f"?student_id={self.student2.id}")
        self.assertEqual(response.status_code, 200)
        # Context student must still be Alice
        self.assertEqual(response.context['student'].id, self.student1.id)
        self.assertIn(self.class1, response.context['all_enrolled_classes'])
        self.assertNotIn(self.class2, response.context['all_enrolled_classes'])

    def test_dashboard_is_read_only_get(self):
        """Dashboard endpoints do not mutate state on GET requests."""
        self.client.login(username="alice@dashboard.test", password="testpass123")
        enrollment_count_before = ClassEnrollment.objects.count()
        submission_count_before = StudentSubmission.objects.count()

        self.client.get(reverse('student_home'))

        self.assertEqual(ClassEnrollment.objects.count(), enrollment_count_before)
        self.assertEqual(StudentSubmission.objects.count(), submission_count_before)

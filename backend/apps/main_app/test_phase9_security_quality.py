"""
Phase 9 — Security, Code Quality, Project Cleanup & UI Rendering Tests
Comprehensive test suite verifying:
1. No raw JavaScript source code leaked outside <script> tags on any rendered pages.
2. Perfect balance of <script> and </script> tags across all rendered HTML responses.
3. Strict HTTP method enforcement (all destructive actions reject GET).
4. Zero @csrf_exempt views across the application.
5. Immunity against query parameter tampering / IDOR.
6. Role-based access control (RBAC) and data isolation across all user roles.
7. Defensive Chart.js handling on empty datasets and missing elements.
"""

import re
from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse, get_resolver
from django.utils import timezone

from .models import (
    CustomUser, Staff, Student, Course, Subject, Session,
    AcademicClass, ClassEnrollment, Assignment, Assessment, Notice
)


class Phase9SecurityAndQualityTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        # 1. Admin
        cls.admin_user = CustomUser.objects.create_user(
            email="admin@phase9.test",
            password="testpass123",
            user_type=1,
            first_name="Admin",
            last_name="Super"
        )

        # 2. Course & Session
        cls.course = Course.objects.create(name="Computer Science")
        cls.session = Session.objects.create(
            start_year="2026-01-01",
            end_year="2026-12-31"
        )

        # 3. Faculty 1
        cls.faculty1_user = CustomUser.objects.create_user(
            email="faculty1@phase9.test",
            password="testpass123",
            user_type=2,
            first_name="Grace",
            last_name="Hopper"
        )
        cls.staff1 = cls.faculty1_user.staff
        cls.staff1.course = cls.course
        cls.staff1.save()

        cls.subject1 = Subject.objects.create(
            name="Operating Systems",
            course=cls.course,
            staff=cls.staff1
        )

        # 4. Faculty 2
        cls.faculty2_user = CustomUser.objects.create_user(
            email="faculty2@phase9.test",
            password="testpass123",
            user_type=2,
            first_name="Ada",
            last_name="Lovelace"
        )
        cls.staff2 = cls.faculty2_user.staff
        cls.staff2.course = cls.course
        cls.staff2.save()

        cls.subject2 = Subject.objects.create(
            name="Compiler Design",
            course=cls.course,
            staff=cls.staff2
        )

        # 5. Student 1
        cls.student1_user = CustomUser.objects.create_user(
            email="student1@phase9.test",
            password="testpass123",
            user_type=3,
            first_name="Linus",
            last_name="Torvalds"
        )
        cls.student1 = cls.student1_user.student
        cls.student1.course = cls.course
        cls.student1.session = cls.session
        cls.student1.save()

        # 6. Student 2
        cls.student2_user = CustomUser.objects.create_user(
            email="student2@phase9.test",
            password="testpass123",
            user_type=3,
            first_name="Ken",
            last_name="Thompson"
        )
        cls.student2 = cls.student2_user.student
        cls.student2.course = cls.course
        cls.student2.session = cls.session
        cls.student2.save()

        # 7. Academic Classes
        cls.class1 = AcademicClass.objects.create(
            name="CS-OS-101",
            course=cls.course,
            subject=cls.subject1,
            session=cls.session,
            staff=cls.staff1,
            join_code="OS9001"
        )
        cls.class2 = AcademicClass.objects.create(
            name="CS-CD-102",
            course=cls.course,
            subject=cls.subject2,
            session=cls.session,
            staff=cls.staff2,
            join_code="CD9002"
        )

        # 8. Enrollments
        cls.enrollment1 = ClassEnrollment.objects.create(
            student=cls.student1,
            academic_class=cls.class1,
            is_active=True
        )

        cls.assignment = Assignment.objects.create(
            academic_class=cls.class1,
            title="Kernel Threading Lab",
            description="Implement pthreads synchronization",
            due_date=timezone.now() + timezone.timedelta(days=7),
            created_by=cls.staff1
        )

        # 10. Assessment
        cls.assessment = Assessment.objects.create(
            academic_class=cls.class1,
            title="OS Midterm",
            assessment_type="MID_TERM",
            max_marks=Decimal("100.00"),
            date="2026-03-20",
            created_by=cls.staff1
        )

        # 11. Class Notice
        cls.class_notice = Notice.objects.create(
            title="Class 1 Notice",
            content="Read chapter 3 before next lecture",
            scope="CLASS",
            academic_class=cls.class1,
            created_by=cls.faculty1_user
        )

        # 12. College Notice
        cls.college_notice = Notice.objects.create(
            title="Campus Holiday Notice",
            content="Campus closed next Monday for Spring Break",
            scope="COLLEGE",
            created_by=cls.admin_user
        )

    def setUp(self):
        self.client = Client()

    # =========================================================================
    # 1. RAW JAVASCRIPT RENDERING BUG TESTS
    # =========================================================================

    def _assert_no_raw_javascript(self, response):
        """Helper to ensure no JavaScript source code leaks outside <script> tags."""
        content = response.content.decode('utf-8', errors='ignore')

        # 1. Verify script tag balance
        open_scripts = len(re.findall(r'<script\b', content, re.IGNORECASE))
        close_scripts = len(re.findall(r'</script>', content, re.IGNORECASE))
        self.assertEqual(
            open_scripts, close_scripts,
            f"Mismatched script tags in rendered HTML: <script>={open_scripts}, </script>={close_scripts}"
        )

        # 2. Strip all <script>...</script> blocks and HTML comments
        no_scripts = re.sub(r'<script\b[^>]*>.*?</script>', '', content, flags=re.DOTALL | re.IGNORECASE)
        no_scripts = re.sub(r'<!--.*?-->', '', no_scripts, flags=re.DOTALL)

        # 3. Check for specific JavaScript code patterns that previously leaked
        forbidden_patterns = [
            r'function\s+toggleSidebar\b',
            r'localStorage\.getItem\([\'"]sidebarOpen[\'"]\)',
            r'window\.chartCreators',
            r'window\.recreateAllCharts',
            r'document\.addEventListener\([\'"]DOMContentLoaded[\'"]',
            r'isSidebarOpen\s*=\s*',
            r'Auto-hide alerts after',
            r'Chart\.defaults\.color',
            r'updateChartColors\(\)'
        ]

        for pattern in forbidden_patterns:
            match = re.search(pattern, no_scripts)
            self.assertIsNone(
                match,
                f"Raw JavaScript matched outside <script> tag: '{pattern}' found in visible body!"
            )

    def test_student_dashboard_has_no_raw_js(self):
        """Student dashboard renders cleanly without raw JavaScript visible."""
        self.client.login(username="student1@phase9.test", password="testpass123")
        response = self.client.get(reverse('student_home'))
        self.assertEqual(response.status_code, 200)
        self._assert_no_raw_javascript(response)

    def test_faculty_dashboard_has_no_raw_js(self):
        """Faculty dashboard renders cleanly without raw JavaScript visible."""
        self.client.login(username="faculty1@phase9.test", password="testpass123")
        response = self.client.get(reverse('staff_home'))
        self.assertEqual(response.status_code, 200)
        self._assert_no_raw_javascript(response)

    def test_admin_dashboard_has_no_raw_js(self):
        """Admin dashboard renders cleanly without raw JavaScript visible."""
        self.client.login(username="admin@phase9.test", password="testpass123")
        response = self.client.get(reverse('admin_home'))
        self.assertEqual(response.status_code, 200)
        self._assert_no_raw_javascript(response)

    def test_login_page_has_no_raw_js(self):
        """Login page renders cleanly without raw JavaScript visible."""
        response = self.client.get(reverse('login_page'))
        self.assertEqual(response.status_code, 200)
        self._assert_no_raw_javascript(response)

    def test_student_class_workspace_has_no_raw_js(self):
        """Student class workspace renders cleanly without raw JavaScript visible."""
        self.client.login(username="student1@phase9.test", password="testpass123")
        response = self.client.get(reverse('student_class_workspace', kwargs={'class_id': self.class1.id}))
        self.assertEqual(response.status_code, 200)
        self._assert_no_raw_javascript(response)

    def test_faculty_class_workspace_has_no_raw_js(self):
        """Faculty class workspace renders cleanly without raw JavaScript visible."""
        self.client.login(username="faculty1@phase9.test", password="testpass123")
        response = self.client.get(reverse('staff_class_workspace', kwargs={'class_id': self.class1.id}))
        self.assertEqual(response.status_code, 200)
        self._assert_no_raw_javascript(response)

    # =========================================================================
    # 2. HTTP METHOD ENFORCEMENT (DESTRUCTIVE ACTIONS REJECT GET)
    # =========================================================================

    def test_faculty_delete_assignment_rejects_get(self):
        """staff_delete_assignment must reject GET requests."""
        self.client.login(username="faculty1@phase9.test", password="testpass123")
        response = self.client.get(reverse('staff_delete_assignment', kwargs={'assignment_id': self.assignment.id}))
        # Redirects with error message, does NOT delete
        self.assertTrue(Assignment.objects.filter(id=self.assignment.id).exists())

    def test_faculty_delete_class_notice_rejects_get(self):
        """staff_delete_class_notice must reject GET requests."""
        self.client.login(username="faculty1@phase9.test", password="testpass123")
        response = self.client.get(reverse('staff_delete_class_notice', kwargs={'notice_id': self.class_notice.id}))
        self.assertTrue(Notice.objects.filter(id=self.class_notice.id).exists())

    def test_faculty_delete_assessment_rejects_get(self):
        """staff_delete_assessment must reject GET requests."""
        self.client.login(username="faculty1@phase9.test", password="testpass123")
        response = self.client.get(reverse('staff_delete_assessment', kwargs={'assessment_id': self.assessment.id}))
        self.assertTrue(Assessment.objects.filter(id=self.assessment.id).exists())

    def test_admin_delete_staff_rejects_get(self):
        """delete_staff must reject GET requests."""
        self.client.login(username="admin@phase9.test", password="testpass123")
        response = self.client.get(reverse('delete_staff', kwargs={'staff_id': self.staff2.id}))
        self.assertTrue(Staff.objects.filter(id=self.staff2.id).exists())

    def test_admin_delete_student_rejects_get(self):
        """delete_student must reject GET requests."""
        self.client.login(username="admin@phase9.test", password="testpass123")
        response = self.client.get(reverse('delete_student', kwargs={'student_id': self.student2.id}))
        self.assertTrue(Student.objects.filter(id=self.student2.id).exists())

    def test_admin_delete_course_rejects_get(self):
        """delete_course must reject GET requests."""
        test_course = Course.objects.create(name="Ephemeral Course")
        self.client.login(username="admin@phase9.test", password="testpass123")
        response = self.client.get(reverse('delete_course', kwargs={'course_id': test_course.id}))
        self.assertTrue(Course.objects.filter(id=test_course.id).exists())

    def test_admin_delete_session_rejects_get(self):
        """delete_session must reject GET requests."""
        test_session = Session.objects.create(start_year="2028-01-01", end_year="2028-12-31")
        self.client.login(username="admin@phase9.test", password="testpass123")
        response = self.client.get(reverse('delete_session', kwargs={'session_id': test_session.id}))
        self.assertTrue(Session.objects.filter(id=test_session.id).exists())

    def test_admin_delete_notice_rejects_get(self):
        """admin_delete_notice must reject GET requests."""
        self.client.login(username="admin@phase9.test", password="testpass123")
        response = self.client.get(reverse('admin_delete_notice', kwargs={'notice_id': self.college_notice.id}))
        self.assertTrue(Notice.objects.filter(id=self.college_notice.id).exists())

    # =========================================================================
    # 3. ZERO @csrf_exempt CHECK ACROSS APPLICATION
    # =========================================================================

    def test_zero_csrf_exempt_views_in_application(self):
        """Verify no registered view is decorated with @csrf_exempt."""
        resolver = get_resolver()
        
        def check_patterns(patterns):
            for pattern in patterns:
                if hasattr(pattern, 'url_patterns'):
                    check_patterns(pattern.url_patterns)
                elif hasattr(pattern, 'callback'):
                    callback = pattern.callback
                    # csrf_exempt marks callback.csrf_exempt = True
                    is_exempt = getattr(callback, 'csrf_exempt', False)
                    # Ignore django built-in admin logout or static handlers if any
                    func_name = getattr(callback, '__name__', str(callback))
                    if 'main_app' in getattr(callback, '__module__', ''):
                        self.assertFalse(
                            is_exempt,
                            f"View '{func_name}' in main_app is decorated with @csrf_exempt!"
                        )

        check_patterns(resolver.url_patterns)

    # =========================================================================
    # 4. QUERY PARAMETER TAMPERING / IDOR SECURITY
    # =========================================================================

    def test_student_dashboard_ignores_tampered_query_params(self):
        """Student dashboard ignores ?student_id=999 tampering."""
        self.client.login(username="student1@phase9.test", password="testpass123")
        response = self.client.get(reverse('student_home') + f"?student_id={self.student2.id}")
        self.assertEqual(response.status_code, 200)
        # Sourced strictly from authenticated user student1
        self.assertEqual(response.context['student'], self.student1)

    def test_faculty_dashboard_ignores_tampered_query_params(self):
        """Faculty dashboard ignores ?faculty_id=999 tampering."""
        self.client.login(username="faculty1@phase9.test", password="testpass123")
        response = self.client.get(reverse('staff_home') + f"?faculty_id={self.staff2.id}")
        self.assertEqual(response.status_code, 200)
        # Sourced strictly from authenticated staff1
        self.assertEqual(response.context['staff'], self.staff1)

    # =========================================================================
    # 5. ROLE-BASED ACCESS CONTROL (RBAC) SEPARATION
    # =========================================================================

    def test_student_forbidden_from_faculty_dashboard(self):
        """Student attempting to access staff_home is redirected to their own dashboard."""
        self.client.login(username="student1@phase9.test", password="testpass123")
        response = self.client.get(reverse('staff_home'))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('student_home'))

    def test_student_forbidden_from_admin_dashboard(self):
        """Student attempting to access admin_home is redirected to their own dashboard."""
        self.client.login(username="student1@phase9.test", password="testpass123")
        response = self.client.get(reverse('admin_home'))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('student_home'))

    def test_faculty_forbidden_from_admin_dashboard(self):
        """Faculty attempting to access admin_home is redirected to their own dashboard."""
        self.client.login(username="faculty1@phase9.test", password="testpass123")
        response = self.client.get(reverse('admin_home'))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('staff_home'))

    def test_faculty_forbidden_from_student_dashboard(self):
        """Faculty attempting to access student_home is redirected to their own dashboard."""
        self.client.login(username="faculty1@phase9.test", password="testpass123")
        response = self.client.get(reverse('student_home'))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('staff_home'))

    def test_unauthenticated_redirected_to_login(self):
        """Unauthenticated user accessing dashboards is redirected to login."""
        for route_name in ['student_home', 'staff_home', 'admin_home']:
            response = self.client.get(reverse(route_name))
            self.assertEqual(response.status_code, 302)
            self.assertIn(reverse('login_page'), response.url)

    # =========================================================================
    # 6. DEFENSIVE EMPTY-STATE STABILITY
    # =========================================================================

    def test_new_faculty_zero_classes_zero_subjects_renders_cleanly(self):
        """New faculty with zero classes and subjects renders cleanly with no template errors."""
        new_faculty_user = CustomUser.objects.create_user(
            email="newfaculty@phase9.test",
            password="testpass123",
            user_type=2,
            first_name="New",
            last_name="Prof"
        )
        staff = new_faculty_user.staff
        staff.course = None
        staff.save()
        self.client.login(username="newfaculty@phase9.test", password="testpass123")
        response = self.client.get(reverse('staff_home'))
        self.assertEqual(response.status_code, 200)
        self._assert_no_raw_javascript(response)

    def test_new_student_zero_classes_zero_attendance_renders_cleanly(self):
        """New student with zero classes and attendance renders cleanly without zero-division."""
        new_student_user = CustomUser.objects.create_user(
            email="newstudent@phase9.test",
            password="testpass123",
            user_type=3,
            first_name="New",
            last_name="Pupil"
        )
        student = new_student_user.student
        student.course = self.course
        student.session = self.session
        student.save()
        self.client.login(username="newstudent@phase9.test", password="testpass123")
        response = self.client.get(reverse('student_home'))
        self.assertEqual(response.status_code, 200)
        self._assert_no_raw_javascript(response)

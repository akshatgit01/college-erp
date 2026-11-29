"""
Phase 7 — Marks & Examination Grading Tests
Comprehensive test suite covering:
- Assessment & StudentMark models: relationships, ordering, uniqueness, cascade deletion, percentage
- Faculty assessment management: create, edit, delete (POST-only), validation, overview
- Faculty mark entry: roster filtering (enrolled only), save, update without duplicates, clear, bounds validation
- Server-side mark validation: 0 <= marks <= max_marks, non-numeric rejection, max_marks > 0
- Student read-only view: enrolled class access, unjoined rejection, data isolation (only own marks visible)
- Weighted percentage calculations: sum(obtained)/sum(max)*100, differing max marks, zero marks, division by zero safety
- Security & RBAC: unauthenticated redirect, student role escalation, cross-faculty class isolation, tampered student IDs
"""

from decimal import Decimal
from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone

from .models import (
    AcademicClass, ClassEnrollment, Course, Session, Staff, Student, Subject,
    Assessment, StudentMark
)
from .forms import AssessmentForm

User = get_user_model()


class Phase7TestBase(TestCase):
    """Shared test fixtures for Phase 7."""

    @classmethod
    def setUpTestData(cls):
        # 1. Admin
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

        # 3. Faculty 1 (Owner of Class 1)
        cls.staff_user1 = User.objects.create_user(
            email="faculty1@test.com",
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

        # 4. Faculty 2 (Owner of Class 2)
        cls.staff_user2 = User.objects.create_user(
            email="faculty2@test.com",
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
            name="CS-DB-201",
            course=cls.course,
            subject=cls.subject2,
            session=cls.session,
            staff=cls.staff2,
            join_code="DBMS201",
        )

        # 5. Student 1 (Enrolled in Class 1)
        cls.student_user1 = User.objects.create_user(
            email="student1@test.com",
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
            is_active=True,
        )

        # 6. Student 2 (Enrolled in Class 1 & Class 2)
        cls.student_user2 = User.objects.create_user(
            email="student2@test.com",
            password="testpass123",
            user_type=3,
            first_name="Bob",
            last_name="Jones",
        )
        cls.student2 = cls.student_user2.student
        cls.student2.course = cls.course
        cls.student2.session = cls.session
        cls.student2.save()

        cls.enrollment2_c1 = ClassEnrollment.objects.create(
            academic_class=cls.class1,
            student=cls.student2,
            is_active=True,
        )
        cls.enrollment2_c2 = ClassEnrollment.objects.create(
            academic_class=cls.class2,
            student=cls.student2,
            is_active=True,
        )

        # 7. Student 3 (Unenrolled in Class 1)
        cls.student_user3 = User.objects.create_user(
            email="student3@test.com",
            password="testpass123",
            user_type=3,
            first_name="Charlie",
            last_name="Brown",
        )
        cls.student3 = cls.student_user3.student
        cls.student3.course = cls.course
        cls.student3.session = cls.session
        cls.student3.save()

    def setUp(self):
        self.client = Client()


# ==============================================================================
# 1. MODEL TESTS
# ==============================================================================
class Phase7ModelTests(Phase7TestBase):
    """Verify Assessment and StudentMark model behaviors and constraints."""

    def test_assessment_creation_and_str(self):
        assessment = Assessment.objects.create(
            academic_class=self.class1,
            title="Mid-Term Exam",
            assessment_type="MID_TERM",
            max_marks=Decimal("50.00"),
            created_by=self.staff1,
        )
        self.assertEqual(assessment.title, "Mid-Term Exam")
        self.assertEqual(assessment.max_marks, Decimal("50.00"))
        self.assertIn("Mid-Term Exam", str(assessment))
        self.assertIn("CS-Algo-101", str(assessment))

    def test_student_mark_creation_and_str(self):
        assessment = Assessment.objects.create(
            academic_class=self.class1,
            title="Quiz 1",
            max_marks=Decimal("20.00"),
            created_by=self.staff1,
        )
        mark = StudentMark.objects.create(
            assessment=assessment,
            student=self.student1,
            marks_obtained=Decimal("18.00"),
            remarks="Excellent work",
        )
        self.assertEqual(mark.marks_obtained, Decimal("18.00"))
        self.assertEqual(mark.percentage, 90.0)
        self.assertIn("Quiz 1", str(mark))
        self.assertIn("18", str(mark))

    def test_duplicate_mark_prevented(self):
        assessment = Assessment.objects.create(
            academic_class=self.class1,
            title="Practical Exam",
            max_marks=Decimal("30.00"),
            created_by=self.staff1,
        )
        StudentMark.objects.create(
            assessment=assessment,
            student=self.student1,
            marks_obtained=Decimal("25.00"),
        )
        with self.assertRaises(IntegrityError):
            StudentMark.objects.create(
                assessment=assessment,
                student=self.student1,
                marks_obtained=Decimal("28.00"),
            )

    def test_assessment_cascade_deletion(self):
        assessment = Assessment.objects.create(
            academic_class=self.class1,
            title="Unit Test",
            max_marks=Decimal("25.00"),
            created_by=self.staff1,
        )
        StudentMark.objects.create(
            assessment=assessment,
            student=self.student1,
            marks_obtained=Decimal("20.00"),
        )
        self.assertEqual(StudentMark.objects.filter(assessment=assessment).count(), 1)
        assessment.delete()
        self.assertEqual(StudentMark.objects.filter(assessment_id=assessment.id).count(), 0)
        # Verify student and class remain untouched
        self.assertTrue(Student.objects.filter(id=self.student1.id).exists())
        self.assertTrue(AcademicClass.objects.filter(id=self.class1.id).exists())

    def test_percentage_calculation_zero_and_bounds(self):
        assessment = Assessment.objects.create(
            academic_class=self.class1,
            title="Exam",
            max_marks=Decimal("100.00"),
            created_by=self.staff1,
        )
        mark_zero = StudentMark.objects.create(
            assessment=assessment,
            student=self.student1,
            marks_obtained=Decimal("0.00"),
        )
        self.assertEqual(mark_zero.percentage, 0.0)

        mark_full = StudentMark(
            assessment=assessment,
            student=self.student2,
            marks_obtained=Decimal("100.00"),
        )
        self.assertEqual(mark_full.percentage, 100.0)


# ==============================================================================
# 2. FACULTY ASSESSMENT MANAGEMENT TESTS
# ==============================================================================
class Phase7FacultyAssessmentTests(Phase7TestBase):
    """Verify faculty creation, modification, and deletion of assessments."""

    def test_faculty_can_create_assessment_for_own_class(self):
        self.client.login(username="faculty1@test.com", password="testpass123")
        url = reverse("staff_create_assessment", kwargs={"class_id": self.class1.id})
        response = self.client.post(url, {
            "title": "Mid-Term Examination",
            "assessment_type": "MID_TERM",
            "max_marks": "50.00",
            "date": "2026-09-25",
        })
        self.assertEqual(response.status_code, 302)
        assessment = Assessment.objects.filter(academic_class=self.class1, title="Mid-Term Examination").first()
        self.assertIsNotNone(assessment)
        self.assertEqual(assessment.max_marks, Decimal("50.00"))
        self.assertEqual(assessment.created_by, self.staff1)

    def test_faculty_cannot_create_assessment_for_other_class(self):
        # Faculty 2 attempts to create assessment in Class 1
        self.client.login(username="faculty2@test.com", password="testpass123")
        url = reverse("staff_create_assessment", kwargs={"class_id": self.class1.id})
        response = self.client.post(url, {
            "title": "Unauthorized Exam",
            "assessment_type": "INTERNAL",
            "max_marks": "30.00",
            "date": "2026-09-25",
        })
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Assessment.objects.filter(title="Unauthorized Exam").exists())

    def test_faculty_can_edit_own_assessment(self):
        self.client.login(username="faculty1@test.com", password="testpass123")
        assessment = Assessment.objects.create(
            academic_class=self.class1,
            title="Old Title",
            assessment_type="UNIT_TEST",
            max_marks=Decimal("20.00"),
            created_by=self.staff1,
        )
        url = reverse("staff_edit_assessment", kwargs={"assessment_id": assessment.id})
        response = self.client.post(url, {
            "title": "Updated Title",
            "assessment_type": "UNIT_TEST",
            "max_marks": "25.00",
            "date": "2026-09-26",
        })
        self.assertEqual(response.status_code, 302)
        assessment.refresh_from_db()
        self.assertEqual(assessment.title, "Updated Title")
        self.assertEqual(assessment.max_marks, Decimal("25.00"))

    def test_faculty_cannot_lower_max_marks_below_existing_student_mark(self):
        self.client.login(username="faculty1@test.com", password="testpass123")
        assessment = Assessment.objects.create(
            academic_class=self.class1,
            title="Lab Test",
            assessment_type="PRACTICAL",
            max_marks=Decimal("50.00"),
            created_by=self.staff1,
        )
        StudentMark.objects.create(
            assessment=assessment,
            student=self.student1,
            marks_obtained=Decimal("45.00"),
        )
        url = reverse("staff_edit_assessment", kwargs={"assessment_id": assessment.id})
        # Attempt to lower max marks to 40 when highest mark is 45
        response = self.client.post(url, {
            "title": "Lab Test",
            "assessment_type": "PRACTICAL",
            "max_marks": "40.00",
            "date": "2026-09-26",
        })
        assessment.refresh_from_db()
        self.assertEqual(assessment.max_marks, Decimal("50.00"))  # Not changed

    def test_faculty_can_delete_own_assessment_post_only(self):
        self.client.login(username="faculty1@test.com", password="testpass123")
        assessment = Assessment.objects.create(
            academic_class=self.class1,
            title="To Be Deleted",
            max_marks=Decimal("20.00"),
            created_by=self.staff1,
        )
        url = reverse("staff_delete_assessment", kwargs={"assessment_id": assessment.id})

        # Non-destructive GET rejected
        get_resp = self.client.get(url)
        self.assertEqual(get_resp.status_code, 302)
        self.assertTrue(Assessment.objects.filter(id=assessment.id).exists())

        # Valid POST deletes
        post_resp = self.client.post(url)
        self.assertEqual(post_resp.status_code, 302)
        self.assertFalse(Assessment.objects.filter(id=assessment.id).exists())

    def test_faculty_cannot_delete_other_faculty_assessment(self):
        self.client.login(username="faculty2@test.com", password="testpass123")
        assessment = Assessment.objects.create(
            academic_class=self.class1,
            title="Class 1 Assessment",
            max_marks=Decimal("50.00"),
            created_by=self.staff1,
        )
        url = reverse("staff_delete_assessment", kwargs={"assessment_id": assessment.id})
        response = self.client.post(url)
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Assessment.objects.filter(id=assessment.id).exists())

    def test_faculty_class_marks_overview(self):
        self.client.login(username="faculty1@test.com", password="testpass123")
        Assessment.objects.create(
            academic_class=self.class1,
            title="Overview Test",
            max_marks=Decimal("30.00"),
            created_by=self.staff1,
        )
        url = reverse("staff_class_marks_overview", kwargs={"class_id": self.class1.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Overview Test")
        self.assertContains(response, "CS-Algo-101")


# ==============================================================================
# 3. FACULTY MARK ENTRY & VALIDATION TESTS
# ==============================================================================
class Phase7FacultyMarkEntryTests(Phase7TestBase):
    """Verify faculty gradebook entry, bounds validation, and enrolled student filtering."""

    def setUp(self):
        super().setUp()
        self.assessment = Assessment.objects.create(
            academic_class=self.class1,
            title="Mid-Term",
            assessment_type="MID_TERM",
            max_marks=Decimal("50.00"),
            created_by=self.staff1,
        )

    def test_gradebook_roster_shows_only_enrolled_students(self):
        self.client.login(username="faculty1@test.com", password="testpass123")
        url = reverse("staff_enter_class_marks", kwargs={"assessment_id": self.assessment.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        # Enrolled students: Alice, Bob
        self.assertContains(response, "Alice")
        self.assertContains(response, "Bob")
        # Unenrolled student: Charlie
        self.assertNotContains(response, "Charlie")

    def test_faculty_can_enter_valid_marks(self):
        self.client.login(username="faculty1@test.com", password="testpass123")
        url = reverse("staff_enter_class_marks", kwargs={"assessment_id": self.assessment.id})
        response = self.client.post(url, {
            f"mark_{self.student1.id}": "42.50",
            f"remark_{self.student1.id}": "Good performance",
            f"mark_{self.student2.id}": "37.00",
            f"remark_{self.student2.id}": "Solid effort",
        })
        self.assertEqual(response.status_code, 302)

        mark1 = StudentMark.objects.get(assessment=self.assessment, student=self.student1)
        self.assertEqual(mark1.marks_obtained, Decimal("42.50"))
        self.assertEqual(mark1.remarks, "Good performance")

        mark2 = StudentMark.objects.get(assessment=self.assessment, student=self.student2)
        self.assertEqual(mark2.marks_obtained, Decimal("37.00"))

    def test_faculty_can_update_existing_marks_without_duplicates(self):
        self.client.login(username="faculty1@test.com", password="testpass123")
        StudentMark.objects.create(
            assessment=self.assessment,
            student=self.student1,
            marks_obtained=Decimal("40.00"),
        )
        url = reverse("staff_enter_class_marks", kwargs={"assessment_id": self.assessment.id})
        # Update mark to 45.00
        response = self.client.post(url, {
            f"mark_{self.student1.id}": "45.00",
            f"remark_{self.student1.id}": "Re-evaluated after review",
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(StudentMark.objects.filter(assessment=self.assessment, student=self.student1).count(), 1)
        mark1 = StudentMark.objects.get(assessment=self.assessment, student=self.student1)
        self.assertEqual(mark1.marks_obtained, Decimal("45.00"))

    def test_blank_mark_clears_existing_entry(self):
        self.client.login(username="faculty1@test.com", password="testpass123")
        StudentMark.objects.create(
            assessment=self.assessment,
            student=self.student1,
            marks_obtained=Decimal("40.00"),
        )
        url = reverse("staff_enter_class_marks", kwargs={"assessment_id": self.assessment.id})
        # Submit blank mark
        response = self.client.post(url, {
            f"mark_{self.student1.id}": "",
            f"remark_{self.student1.id}": "",
        })
        self.assertEqual(response.status_code, 302)
        self.assertFalse(StudentMark.objects.filter(assessment=self.assessment, student=self.student1).exists())

    def test_reject_negative_marks(self):
        self.client.login(username="faculty1@test.com", password="testpass123")
        url = reverse("staff_enter_class_marks", kwargs={"assessment_id": self.assessment.id})
        response = self.client.post(url, {
            f"mark_{self.student1.id}": "-5.00",
        })
        self.assertFalse(StudentMark.objects.filter(assessment=self.assessment, student=self.student1).exists())

    def test_reject_marks_exceeding_max(self):
        # Max marks is 50.00; submit 51.00
        self.client.login(username="faculty1@test.com", password="testpass123")
        url = reverse("staff_enter_class_marks", kwargs={"assessment_id": self.assessment.id})
        response = self.client.post(url, {
            f"mark_{self.student1.id}": "51.00",
        })
        self.assertFalse(StudentMark.objects.filter(assessment=self.assessment, student=self.student1).exists())

    def test_reject_non_numeric_marks(self):
        self.client.login(username="faculty1@test.com", password="testpass123")
        url = reverse("staff_enter_class_marks", kwargs={"assessment_id": self.assessment.id})
        response = self.client.post(url, {
            f"mark_{self.student1.id}": "excellent",
        })
        self.assertFalse(StudentMark.objects.filter(assessment=self.assessment, student=self.student1).exists())

    def test_reject_unenrolled_student_injection(self):
        self.client.login(username="faculty1@test.com", password="testpass123")
        url = reverse("staff_enter_class_marks", kwargs={"assessment_id": self.assessment.id})
        # Charlie (student3) is NOT enrolled in class1
        response = self.client.post(url, {
            f"mark_{self.student1.id}": "40.00",
            f"mark_{self.student3.id}": "40.00",
        })
        self.assertFalse(StudentMark.objects.filter(assessment=self.assessment, student=self.student3).exists())


# ==============================================================================
# 4. STUDENT READ-ONLY MARKS & DATA ISOLATION TESTS
# ==============================================================================
class Phase7StudentMarksTests(Phase7TestBase):
    """Verify student read-only marks view, enrollment authorization, and data isolation."""

    def setUp(self):
        super().setUp()
        self.assessment1 = Assessment.objects.create(
            academic_class=self.class1,
            title="Mid-Term",
            max_marks=Decimal("50.00"),
            created_by=self.staff1,
        )
        self.assessment2 = Assessment.objects.create(
            academic_class=self.class1,
            title="Unit Test",
            max_marks=Decimal("20.00"),
            created_by=self.staff1,
        )
        # Student 1 marks
        self.mark1_s1 = StudentMark.objects.create(
            assessment=self.assessment1,
            student=self.student1,
            marks_obtained=Decimal("42.00"),
            remarks="Great job Alice",
        )
        self.mark2_s1 = StudentMark.objects.create(
            assessment=self.assessment2,
            student=self.student1,
            marks_obtained=Decimal("18.00"),
            remarks="Good Alice",
        )
        # Student 2 marks
        self.mark1_s2 = StudentMark.objects.create(
            assessment=self.assessment1,
            student=self.student2,
            marks_obtained=Decimal("35.00"),
            remarks="Private remarks for Bob",
        )

    def test_enrolled_student_can_view_own_marks(self):
        self.client.login(username="student1@test.com", password="testpass123")
        url = reverse("student_class_marks", kwargs={"class_id": self.class1.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Mid-Term")
        self.assertContains(response, "42")
        self.assertContains(response, "Great job Alice")

    def test_student_data_isolation_cannot_see_other_student_marks(self):
        self.client.login(username="student1@test.com", password="testpass123")
        url = reverse("student_class_marks", kwargs={"class_id": self.class1.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        # Alice MUST NOT see Bob's marks or remarks
        self.assertNotContains(response, "Private remarks for Bob")
        self.assertNotContains(response, "35.00")

    def test_unenrolled_student_cannot_view_class_marks(self):
        # Charlie (student3) is NOT enrolled in class1
        self.client.login(username="student3@test.com", password="testpass123")
        url = reverse("student_class_marks", kwargs={"class_id": self.class1.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 302)  # Redirect with error

    def test_student_marks_view_is_strictly_read_only(self):
        self.client.login(username="student1@test.com", password="testpass123")
        url = reverse("student_class_marks", kwargs={"class_id": self.class1.id})
        response = self.client.post(url, {"marks": 100})
        self.assertEqual(response.status_code, 302)

    def test_student_cannot_access_faculty_endpoints(self):
        self.client.login(username="student1@test.com", password="testpass123")

        create_url = reverse("staff_create_assessment", kwargs={"class_id": self.class1.id})
        self.assertEqual(self.client.get(create_url).status_code, 302)

        entry_url = reverse("staff_enter_class_marks", kwargs={"assessment_id": self.assessment1.id})
        self.assertEqual(self.client.get(entry_url).status_code, 302)


# ==============================================================================
# 5. WEIGHTED PERCENTAGE & EDGE CASE TESTS
# ==============================================================================
class Phase7WeightedCalculationTests(Phase7TestBase):
    """Verify exact weighted percentage calculations and division-by-zero guards."""

    def test_weighted_percentage_different_max_marks(self):
        """
        Assessment 1: 40 / 50 (80%)
        Assessment 2: 90 / 100 (90%)
        Correct weighted total: 130 / 150 * 100 = 86.67%
        NOT simple average: (80 + 90) / 2 = 85.0%
        """
        ass1 = Assessment.objects.create(
            academic_class=self.class1,
            title="Test 1",
            max_marks=Decimal("50.00"),
            created_by=self.staff1,
        )
        ass2 = Assessment.objects.create(
            academic_class=self.class1,
            title="Test 2",
            max_marks=Decimal("100.00"),
            created_by=self.staff1,
        )

        StudentMark.objects.create(
            assessment=ass1,
            student=self.student1,
            marks_obtained=Decimal("40.00"),
        )
        StudentMark.objects.create(
            assessment=ass2,
            student=self.student1,
            marks_obtained=Decimal("90.00"),
        )

        self.client.login(username="student1@test.com", password="testpass123")
        url = reverse("student_class_marks", kwargs={"class_id": self.class1.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["overall_percentage"], 86.67)
        self.assertEqual(response.context["total_obtained"], Decimal("130.00"))
        self.assertEqual(response.context["total_max"], Decimal("150.00"))

    def test_zero_marks_handled(self):
        ass = Assessment.objects.create(
            academic_class=self.class1,
            title="Test Zero",
            max_marks=Decimal("50.00"),
            created_by=self.staff1,
        )
        StudentMark.objects.create(
            assessment=ass,
            student=self.student1,
            marks_obtained=Decimal("0.00"),
        )
        self.client.login(username="student1@test.com", password="testpass123")
        url = reverse("student_class_marks", kwargs={"class_id": self.class1.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["overall_percentage"], 0.0)

    def test_no_assessments_handled(self):
        self.client.login(username="student1@test.com", password="testpass123")
        url = reverse("student_class_marks", kwargs={"class_id": self.class1.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.context["overall_percentage"])
        self.assertEqual(response.context["total_obtained"], Decimal("0.00"))
        self.assertEqual(response.context["total_max"], Decimal("0.00"))

    def test_partially_graded_assessments(self):
        # 2 assessments, student only graded in 1
        ass1 = Assessment.objects.create(
            academic_class=self.class1,
            title="Graded Exam",
            max_marks=Decimal("50.00"),
            created_by=self.staff1,
        )
        Assessment.objects.create(
            academic_class=self.class1,
            title="Ungraded Exam",
            max_marks=Decimal("50.00"),
            created_by=self.staff1,
        )
        StudentMark.objects.create(
            assessment=ass1,
            student=self.student1,
            marks_obtained=Decimal("45.00"),
        )
        self.client.login(username="student1@test.com", password="testpass123")
        url = reverse("student_class_marks", kwargs={"class_id": self.class1.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        # Weighted total should only reflect the graded assessment: 45 / 50 = 90.0%
        self.assertEqual(response.context["overall_percentage"], 90.0)
        self.assertEqual(response.context["total_obtained"], Decimal("45.00"))
        self.assertEqual(response.context["total_max"], Decimal("50.00"))


# ==============================================================================
# 6. SECURITY & RBAC TESTS
# ==============================================================================
class Phase7SecurityTests(Phase7TestBase):
    """Verify role-based access control and security boundaries."""

    def test_unauthenticated_requests_redirect(self):
        url = reverse("staff_class_marks_overview", kwargs={"class_id": self.class1.id})
        self.assertEqual(self.client.get(url).status_code, 302)

        student_url = reverse("student_class_marks", kwargs={"class_id": self.class1.id})
        self.assertEqual(self.client.get(student_url).status_code, 302)

    def test_invalid_assessment_id_returns_404(self):
        self.client.login(username="faculty1@test.com", password="testpass123")
        url = reverse("staff_enter_class_marks", kwargs={"assessment_id": 999999})
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_invalid_class_id_returns_404(self):
        self.client.login(username="faculty1@test.com", password="testpass123")
        url = reverse("staff_class_marks_overview", kwargs={"class_id": 999999})
        self.assertEqual(self.client.get(url).status_code, 404)

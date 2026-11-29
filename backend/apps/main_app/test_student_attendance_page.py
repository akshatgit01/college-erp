from django.test import TestCase
from django.urls import reverse

from .models import Course, CustomUser, Student, Subject, Staff


class StudentViewAttendancePageTests(TestCase):
    """Regression tests for the student 'View Attendance' page."""

    def _make_student(self, email, course=None):
        user = CustomUser.objects.create_user(
            email=email, password='testpass123', user_type=3,
            first_name='Test', last_name='Student', gender='M', address='x')
        student = Student.objects.get(admin=user)
        student.course = course
        student.save()
        return user

    def test_page_loads_for_student_without_course(self):
        """Self-registered students have no course; the page must not 500."""
        self._make_student('nocourse@test.com')
        self.client.login(username='nocourse@test.com', password='testpass123')
        response = self.client.get(reverse('student_view_attendance'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'No course is assigned to your account yet')

    def test_page_lists_course_subjects(self):
        course = Course.objects.create(name='BSc CS')
        staff_user = CustomUser.objects.create_user(
            email='t@test.com', password='testpass123', user_type=2, gender='M', address='x')
        Subject.objects.create(name='Algorithms', staff=Staff.objects.get(admin=staff_user), course=course)
        self._make_student('withcourse@test.com', course=course)
        self.client.login(username='withcourse@test.com', password='testpass123')
        response = self.client.get(reverse('student_view_attendance'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Algorithms')
        self.assertNotContains(response, 'No course is assigned')

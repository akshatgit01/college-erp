import json
from datetime import date, timedelta
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from django.core.files.uploadedfile import SimpleUploadedFile
from .models import (
    CustomUser, Session, Course, Subject, Student, Staff, Admin,
    Attendance, AttendanceReport, LeaveReportStudent, LeaveReportStaff,
    FeedbackStudent, FeedbackStaff, StudentResult, AcademicClass, ClassEnrollment,
    Assignment, StudentSubmission
)


class BaseTestCase(TestCase):
    def setUp(self):
        self.session = Session.objects.create(
            start_year=date(2025, 1, 1),
            end_year=date(2025, 12, 31)
        )
        self.course = Course.objects.create(name="Computer Science")

        # Admin user
        self.admin_user = CustomUser.objects.create_user(
            email="testadmin@college.edu",
            password="adminpassword",
            user_type=1,
            first_name="System",
            last_name="Admin"
        )

        # Staff user
        self.staff_user = CustomUser.objects.create_user(
            email="teststaff@college.edu",
            password="staffpassword",
            user_type=2,
            first_name="Staff",
            last_name="Member"
        )
        self.staff = self.staff_user.staff
        self.staff.course = self.course
        self.staff.save()

        # Subject
        self.subject = Subject.objects.create(
            name="Data Structures",
            staff=self.staff,
            course=self.course
        )

        # Student user
        self.student_user = CustomUser.objects.create_user(
            email="teststudent@college.edu",
            password="studentpassword",
            user_type=3,
            first_name="Alice",
            last_name="Smith"
        )
        self.student = self.student_user.student
        self.student.course = self.course
        self.student.session = self.session
        self.student.save()


class ModelAndAuthTests(BaseTestCase):
    def test_custom_user_str_and_profile_pic_url(self):
        self.assertEqual(str(self.student_user), "Alice Smith")
        # Empty profile pic
        self.assertEqual(self.student_user.profile_pic_url, "")

        # Profile pic with leading /media/
        self.student_user.profile_pic = "/media/sample.jpg"
        self.assertEqual(self.student_user.profile_pic_url, "/media/sample.jpg")

        # Profile pic without leading slash
        self.student_user.profile_pic = "media/sample.jpg"
        self.assertEqual(self.student_user.profile_pic_url, "/media/sample.jpg")

        # Profile pic standard relative
        self.student_user.profile_pic = "uploads/avatar.jpg"
        self.assertEqual(self.student_user.profile_pic_url, "/media/uploads/avatar.jpg")

    def test_authentication_success_and_logout(self):
        client = Client()
        response = client.post(reverse('user_login'), {
            'email': 'teststudent@college.edu',
            'password': 'studentpassword'
        })
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('student_home'))

        # Logout
        logout_response = client.get(reverse('user_logout'))
        self.assertEqual(logout_response.status_code, 302)
        self.assertRedirects(logout_response, '/')

    def test_authentication_invalid_password(self):
        client = Client()
        response = client.post(reverse('user_login'), {
            'email': 'teststudent@college.edu',
            'password': 'wrongpassword'
        })
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('login_page'))


class RoleBasedAccessTests(BaseTestCase):
    def test_anonymous_redirected_to_login(self):
        client = Client()
        response = client.get(reverse('admin_home'))
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('login_page'))

        response = client.get(reverse('staff_home'))
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('login_page'))

        response = client.get(reverse('student_home'))
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('login_page'))

    def test_student_cross_role_access_prevented(self):
        client = Client()
        client.login(username="teststudent@college.edu", password="studentpassword")

        # Student cannot access HOD dashboard
        response = client.get(reverse('admin_home'))
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('student_home'))

        # Student cannot access Staff dashboard
        response = client.get(reverse('staff_home'))
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('student_home'))

    def test_staff_cross_role_access_prevented(self):
        client = Client()
        client.login(username="teststaff@college.edu", password="staffpassword")

        # Staff cannot access HOD dashboard
        response = client.get(reverse('admin_home'))
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('staff_home'))

        # Staff cannot access Student dashboard
        response = client.get(reverse('student_home'))
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('staff_home'))

    def test_admin_cross_role_access_prevented(self):
        client = Client()
        client.login(username="testadmin@college.edu", password="adminpassword")

        # Admin cannot access Staff dashboard
        response = client.get(reverse('staff_home'))
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('admin_home'))

        # Admin cannot access Student dashboard
        response = client.get(reverse('student_home'))
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('admin_home'))


class DestructiveOperationsSecurityTests(BaseTestCase):
    def setUp(self):
        super().setUp()
        self.client = Client()
        self.client.login(username="testadmin@college.edu", password="adminpassword")

    def test_get_deletion_rejected(self):
        # GET should be rejected and NOT delete the course
        course_id = self.course.id
        response = self.client.get(reverse('delete_course', args=[course_id]))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Course.objects.filter(id=course_id).exists())

    def test_post_deletion_succeeds(self):
        # Create a disposable course with no foreign keys
        disposable_course = Course.objects.create(name="Disposable Course")
        cid = disposable_course.id
        response = self.client.post(reverse('delete_course', args=[cid]))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Course.objects.filter(id=cid).exists())

    def test_delete_session_via_post(self):
        disposable_session = Session.objects.create(
            start_year=date(2027, 1, 1),
            end_year=date(2027, 12, 31)
        )
        sid = disposable_session.id
        response = self.client.post(reverse('delete_session', args=[sid]))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Session.objects.filter(id=sid).exists())


class AttendanceAndResultsTests(BaseTestCase):
    def setUp(self):
        super().setUp()
        self.staff_client = Client()
        self.staff_client.login(username="teststaff@college.edu", password="staffpassword")

        self.student_client = Client()
        self.student_client.login(username="teststudent@college.edu", password="studentpassword")

    def test_attendance_save_and_duplicate_prevention(self):
        # Take attendance
        attendance_date = "2025-05-10"
        student_data = json.dumps([{'id': self.student.id, 'status': 1}])

        response = self.staff_client.post(reverse('save_attendance'), {
            'date': attendance_date,
            'student_ids': student_data,
            'subject': self.subject.id,
            'session': self.session.id
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content.decode(), "OK")

        # Verify 1 attendance record
        self.assertEqual(Attendance.objects.filter(date=attendance_date, subject=self.subject).count(), 1)
        self.assertEqual(AttendanceReport.objects.filter(student=self.student).count(), 1)

        # Submit attendance again for same subject, session, and date (update attendance)
        updated_data = json.dumps([{'id': self.student.id, 'status': 0}])
        response2 = self.staff_client.post(reverse('save_attendance'), {
            'date': attendance_date,
            'student_ids': updated_data,
            'subject': self.subject.id,
            'session': self.session.id
        })
        self.assertEqual(response2.status_code, 200)
        # Verify still only 1 attendance record (no duplicates created!)
        self.assertEqual(Attendance.objects.filter(date=attendance_date, subject=self.subject).count(), 1)
        self.assertEqual(AttendanceReport.objects.filter(student=self.student).count(), 1)
        # Status updated to False (0)
        report = AttendanceReport.objects.get(student=self.student)
        self.assertFalse(report.status)

    def test_student_view_attendance_date_range_validation(self):
        # Invalid date range: start > end
        response = self.student_client.post(reverse('student_view_attendance'), {
            'subject': self.subject.id,
            'start_date': '2025-12-31',
            'end_date': '2025-01-01'
        })
        self.assertEqual(response.status_code, 400)
        self.assertIn("cannot be after", response.json().get('error', ''))

    def test_results_marks_validation(self):
        # Marks > 100 should be rejected
        response = self.staff_client.post(reverse('staff_add_result'), {
            'student_list': self.student.id,
            'subject': self.subject.id,
            'test': '105',
            'exam': '90'
        })
        self.assertFalse(StudentResult.objects.filter(student=self.student, subject=self.subject).exists())

        # Marks < 0 should be rejected
        response = self.staff_client.post(reverse('staff_add_result'), {
            'student_list': self.student.id,
            'subject': self.subject.id,
            'test': '-5',
            'exam': '90'
        })
        self.assertFalse(StudentResult.objects.filter(student=self.student, subject=self.subject).exists())

        # Valid marks 0-100 should succeed
        response = self.staff_client.post(reverse('staff_add_result'), {
            'student_list': self.student.id,
            'subject': self.subject.id,
            'test': '25.5',
            'exam': '68.0'
        })
        self.assertTrue(StudentResult.objects.filter(student=self.student, subject=self.subject).exists())
        res = StudentResult.objects.get(student=self.student, subject=self.subject)
        self.assertEqual(res.test, 25.5)
        self.assertEqual(res.exam, 68.0)


class LeaveAndFeedbackTests(BaseTestCase):
    def setUp(self):
        super().setUp()
        self.admin_client = Client()
        self.admin_client.login(username="testadmin@college.edu", password="adminpassword")

        self.student_client = Client()
        self.student_client.login(username="teststudent@college.edu", password="studentpassword")

    def test_student_leave_application_and_admin_approval(self):
        # Student applies for leave
        apply_res = self.student_client.post(reverse('student_apply_leave'), {
            'date': '2025-06-15',
            'message': 'Attending family event'
        })
        self.assertEqual(apply_res.status_code, 302)
        leave = LeaveReportStudent.objects.filter(student=self.student).first()
        self.assertIsNotNone(leave)
        self.assertEqual(leave.status, 0)  # Pending

        # Admin approves leave
        approve_res = self.admin_client.post(reverse('view_student_leave'), {
            'id': leave.id,
            'status': '1'
        })
        self.assertEqual(approve_res.status_code, 200)
        leave.refresh_from_db()
        self.assertEqual(leave.status, 1)  # Approved

    def test_feedback_and_reply(self):
        # Student submits feedback
        fb_res = self.student_client.post(reverse('student_feedback'), {
            'feedback': 'Great library resources'
        })
        self.assertEqual(fb_res.status_code, 302)
        fb = FeedbackStudent.objects.filter(student=self.student).first()
        self.assertIsNotNone(fb)

        # Admin replies
        reply_res = self.admin_client.post(reverse('student_feedback_message'), {
            'id': fb.id,
            'reply': 'Thank you for your feedback!'
        })
        self.assertEqual(reply_res.status_code, 200)
        fb.refresh_from_db()
        self.assertEqual(fb.reply, 'Thank you for your feedback!')


class AcademicClassTests(BaseTestCase):
    def setUp(self):
        super().setUp()
        self.staff_client = Client()
        self.staff_client.login(username="teststaff@college.edu", password="staffpassword")

        # Second staff member for isolation testing
        self.staff_user2 = CustomUser.objects.create_user(
            email="faculty2@college.edu", password="faculty2pass",
            user_type='2', first_name="Second", last_name="Faculty"
        )
        self.staff2 = Staff.objects.create(admin=self.staff_user2, course=self.course)
        self.staff2_client = Client()
        self.staff2_client.login(username="faculty2@college.edu", password="faculty2pass")

        # Student client
        self.student_client = Client()
        self.student_client.login(username="teststudent@college.edu", password="studentpassword")

        # Second student for unjoined testing
        self.student_user2 = CustomUser.objects.create_user(
            email="student2@college.edu", password="student2pass",
            user_type='3', first_name="Unjoined", last_name="Student"
        )
        self.student2 = Student.objects.create(admin=self.student_user2, course=self.course, session=self.session)
        self.student2_client = Client()
        self.student2_client.login(username="student2@college.edu", password="student2pass")

    def test_faculty_create_class_and_join_code(self):
        response = self.staff_client.post(reverse('staff_create_class'), {
            'name': 'Data Structures & Algorithms',
            'course': self.course.id,
            'subject': self.subject.id,
            'session': self.session.id,
            'semester': 'Semester 4',
            'section': 'Section A',
            'description': 'Core CS foundations and algorithmic problem solving.'
        })
        self.assertEqual(response.status_code, 302)
        created_class = AcademicClass.objects.filter(name='Data Structures & Algorithms').first()
        self.assertIsNotNone(created_class)
        self.assertEqual(created_class.staff, self.staff)
        self.assertTrue(len(created_class.join_code) >= 6)
        self.assertIn('-', created_class.join_code)

    def test_faculty_my_classes_and_workspace(self):
        cls = AcademicClass.objects.create(
            name='Web Development', course=self.course,
            session=self.session, staff=self.staff
        )
        # Owner can view list
        res_list = self.staff_client.get(reverse('staff_my_classes'))
        self.assertEqual(res_list.status_code, 200)
        self.assertContains(res_list, 'Web Development')

        # Owner can access workspace
        res_ws = self.staff_client.get(reverse('staff_class_workspace', kwargs={'class_id': cls.id}))
        self.assertEqual(res_ws.status_code, 200)
        self.assertContains(res_ws, cls.join_code)

        # Other faculty cannot access workspace (role isolation)
        res_other = self.staff2_client.get(reverse('staff_class_workspace', kwargs={'class_id': cls.id}))
        self.assertEqual(res_other.status_code, 302)
        self.assertEqual(res_other.url, reverse('staff_my_classes'))

    def test_student_join_class_success(self):
        cls = AcademicClass.objects.create(
            name='Computer Networks', course=self.course,
            session=self.session, staff=self.staff
        )
        # Student enters valid join code
        res = self.student_client.post(reverse('student_join_class'), {
            'join_code': cls.join_code
        })
        self.assertEqual(res.status_code, 302)
        self.assertEqual(res.url, reverse('student_class_workspace', kwargs={'class_id': cls.id}))

        # Verify enrollment record exists
        enrollment = ClassEnrollment.objects.filter(academic_class=cls, student=self.student).first()
        self.assertIsNotNone(enrollment)
        self.assertTrue(enrollment.is_active)

    def test_student_join_class_invalid_code(self):
        res = self.student_client.post(reverse('student_join_class'), {
            'join_code': 'INVALID-CODE-999'
        })
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'No academic class found')
        self.assertEqual(ClassEnrollment.objects.count(), 0)

    def test_student_duplicate_join_handled(self):
        cls = AcademicClass.objects.create(
            name='Operating Systems', course=self.course,
            session=self.session, staff=self.staff
        )
        ClassEnrollment.objects.create(academic_class=cls, student=self.student)
        
        # Second attempt with same code
        res = self.student_client.post(reverse('student_join_class'), {
            'join_code': cls.join_code
        })
        self.assertEqual(res.status_code, 302)
        self.assertEqual(ClassEnrollment.objects.filter(academic_class=cls, student=self.student).count(), 1)

    def test_student_workspace_access_control(self):
        cls = AcademicClass.objects.create(
            name='Database Systems', course=self.course,
            session=self.session, staff=self.staff
        )
        ClassEnrollment.objects.create(academic_class=cls, student=self.student)

        # Enrolled student can access
        res = self.student_client.get(reverse('student_class_workspace', kwargs={'class_id': cls.id}))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'Database Systems')

        # Unjoined student is denied access
        res_unjoined = self.student2_client.get(reverse('student_class_workspace', kwargs={'class_id': cls.id}))
        self.assertEqual(res_unjoined.status_code, 302)
        self.assertEqual(res_unjoined.url, reverse('student_my_classes'))

    def test_student_cannot_create_class(self):
        # Student cannot access staff class creation
        res = self.student_client.get(reverse('staff_create_class'))
        self.assertEqual(res.status_code, 302)


class AssignmentManagementTests(BaseTestCase):
    def setUp(self):
        super().setUp()
        self.staff_client = Client()
        self.staff_client.login(username="teststaff@college.edu", password="staffpassword")

        self.student_client = Client()
        self.student_client.login(username="teststudent@college.edu", password="studentpassword")

        # Second staff
        self.staff_user2 = CustomUser.objects.create_user(
            email="staff2@college.edu", password="staff2pass", user_type='2',
            first_name="Faculty", last_name="Two"
        )
        self.staff2 = Staff.objects.filter(admin=self.staff_user2).first()
        if not self.staff2:
            self.staff2 = Staff.objects.create(admin=self.staff_user2, course=self.course)
        else:
            self.staff2.course = self.course
            self.staff2.save()
        self.staff2_client = Client()
        self.staff2_client.login(username="staff2@college.edu", password="staff2pass")

        # Second student
        self.student_user2 = CustomUser.objects.create_user(
            email="student2@college.edu", password="student2pass", user_type='3',
            first_name="Jane", last_name="Smith"
        )
        self.student2 = Student.objects.filter(admin=self.student_user2).first()
        if not self.student2:
            self.student2 = Student.objects.create(admin=self.student_user2, course=self.course, session=self.session)
        else:
            self.student2.course = self.course
            self.student2.session = self.session
            self.student2.save()
        self.student2_client = Client()
        self.student2_client.login(username="student2@college.edu", password="student2pass")

        # Academic Class owned by self.staff
        self.academic_class = AcademicClass.objects.create(
            name="Data Structures",
            course=self.course,
            session=self.session,
            staff=self.staff,
            section="A"
        )

        # Enroll self.student in academic_class
        self.enrollment = ClassEnrollment.objects.create(
            academic_class=self.academic_class,
            student=self.student,
            is_active=True
        )

    def test_faculty_create_assignment_and_class_association(self):
        due = timezone.now() + timedelta(days=7)
        due_str = due.strftime('%Y-%m-%dT%H:%M')

        response = self.staff_client.post(reverse('staff_create_assignment', kwargs={'class_id': self.academic_class.id}), {
            'title': 'Binary Search Tree',
            'description': 'Implement an AVL tree in Python.',
            'due_date': due_str
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('staff_class_workspace', kwargs={'class_id': self.academic_class.id}))

        assignment = Assignment.objects.filter(title='Binary Search Tree').first()
        self.assertIsNotNone(assignment)
        self.assertEqual(assignment.academic_class, self.academic_class)
        self.assertEqual(assignment.created_by, self.staff)
        self.assertFalse(assignment.is_past_due)

    def test_faculty_cannot_create_assignment_for_other_faculty_class(self):
        due = timezone.now() + timedelta(days=5)
        due_str = due.strftime('%Y-%m-%dT%H:%M')

        # Staff 2 tries to create assignment for Staff 1's class
        response = self.staff2_client.post(reverse('staff_create_assignment', kwargs={'class_id': self.academic_class.id}), {
            'title': 'Unauthorized Assignment',
            'description': 'This should fail.',
            'due_date': due_str
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Assignment.objects.filter(title='Unauthorized Assignment').count(), 0)

    def test_faculty_edit_and_delete_assignment(self):
        assignment = Assignment.objects.create(
            title='Old Title',
            description='Old Description',
            academic_class=self.academic_class,
            created_by=self.staff,
            due_date=timezone.now() + timedelta(days=3)
        )

        # Faculty edits own assignment
        new_due = (timezone.now() + timedelta(days=10)).strftime('%Y-%m-%dT%H:%M')
        edit_res = self.staff_client.post(reverse('staff_edit_assignment', kwargs={'assignment_id': assignment.id}), {
            'title': 'Updated Title',
            'description': 'Updated Description',
            'due_date': new_due
        })
        self.assertEqual(edit_res.status_code, 302)
        assignment.refresh_from_db()
        self.assertEqual(assignment.title, 'Updated Title')
        self.assertEqual(assignment.description, 'Updated Description')

        # Other faculty cannot edit
        other_edit = self.staff2_client.post(reverse('staff_edit_assignment', kwargs={'assignment_id': assignment.id}), {
            'title': 'Malicious Edit',
            'description': 'Hacked',
            'due_date': new_due
        })
        self.assertEqual(other_edit.status_code, 302)
        assignment.refresh_from_db()
        self.assertEqual(assignment.title, 'Updated Title')

        # GET delete should be rejected (destructive GET prevention)
        get_del = self.staff_client.get(reverse('staff_delete_assignment', kwargs={'assignment_id': assignment.id}))
        self.assertEqual(get_del.status_code, 302)
        self.assertTrue(Assignment.objects.filter(id=assignment.id).exists())

        # POST delete by owner succeeds
        post_del = self.staff_client.post(reverse('staff_delete_assignment', kwargs={'assignment_id': assignment.id}))
        self.assertEqual(post_del.status_code, 302)
        self.assertFalse(Assignment.objects.filter(id=assignment.id).exists())

    def test_student_views_class_assignments_and_detail(self):
        assignment = Assignment.objects.create(
            title='Sorting Algorithms Lab',
            description='Compare QuickSort vs MergeSort.',
            academic_class=self.academic_class,
            created_by=self.staff,
            due_date=timezone.now() + timedelta(days=4)
        )

        # Enrolled student sees assignment in workspace
        ws_res = self.student_client.get(reverse('student_class_workspace', kwargs={'class_id': self.academic_class.id}))
        self.assertEqual(ws_res.status_code, 200)
        self.assertContains(ws_res, 'Sorting Algorithms Lab')

        # Enrolled student can open assignment
        view_res = self.student_client.get(reverse('student_view_assignment', kwargs={'assignment_id': assignment.id}))
        self.assertEqual(view_res.status_code, 200)
        self.assertContains(view_res, 'Compare QuickSort vs MergeSort.')

        # Unenrolled student (student2) cannot access assignment
        unjoined_res = self.student2_client.get(reverse('student_view_assignment', kwargs={'assignment_id': assignment.id}))
        self.assertEqual(unjoined_res.status_code, 302)
        self.assertEqual(unjoined_res.url, reverse('student_my_classes'))

    def test_student_submit_assignment_hand_in(self):
        assignment = Assignment.objects.create(
            title='Graph Traversals',
            description='BFS and DFS implementation.',
            academic_class=self.academic_class,
            created_by=self.staff,
            due_date=timezone.now() + timedelta(days=5)
        )

        dummy_file = SimpleUploadedFile("graph.py", b"def bfs(): pass", content_type="text/x-python")
        sub_res = self.student_client.post(reverse('student_view_assignment', kwargs={'assignment_id': assignment.id}), {
            'submission_text': 'Here is my implementation in Python.',
            'submission_file': dummy_file
        })
        self.assertEqual(sub_res.status_code, 302)

        sub = StudentSubmission.objects.filter(assignment=assignment, student=self.student).first()
        self.assertIsNotNone(sub)
        self.assertEqual(sub.status, 'SUBMITTED')
        self.assertIn('Here is my implementation', sub.submission_text)
        self.assertTrue(sub.submission_file.name.endswith('.py'))

    def test_student_resubmission_updates_record_without_duplicate(self):
        assignment = Assignment.objects.create(
            title='Hash Tables',
            description='Chaining vs Open Addressing.',
            academic_class=self.academic_class,
            created_by=self.staff,
            due_date=timezone.now() + timedelta(days=3)
        )

        # First submission
        self.student_client.post(reverse('student_view_assignment', kwargs={'assignment_id': assignment.id}), {
            'submission_text': 'Initial submission.'
        })
        self.assertEqual(StudentSubmission.objects.filter(assignment=assignment, student=self.student).count(), 1)

        # Second submission before deadline (resubmission)
        self.student_client.post(reverse('student_view_assignment', kwargs={'assignment_id': assignment.id}), {
            'submission_text': 'Revised and corrected submission.'
        })

        # Must NOT create a duplicate record
        self.assertEqual(StudentSubmission.objects.filter(assignment=assignment, student=self.student).count(), 1)
        updated_sub = StudentSubmission.objects.get(assignment=assignment, student=self.student)
        self.assertEqual(updated_sub.submission_text, 'Revised and corrected submission.')

    def test_deadline_enforcement_blocks_past_due_submission(self):
        expired_assignment = Assignment.objects.create(
            title='Expired Homework',
            description='This was due yesterday.',
            academic_class=self.academic_class,
            created_by=self.staff,
            due_date=timezone.now() - timedelta(days=1)
        )
        self.assertTrue(expired_assignment.is_past_due)

        response = self.student_client.post(reverse('student_view_assignment', kwargs={'assignment_id': expired_assignment.id}), {
            'submission_text': 'Late submission attempt.'
        })
        self.assertEqual(response.status_code, 302)
        self.assertFalse(StudentSubmission.objects.filter(assignment=expired_assignment, student=self.student).exists())

    def test_submission_tracking_counts_and_roster(self):
        # Enroll student 2 as well
        ClassEnrollment.objects.create(academic_class=self.academic_class, student=self.student2, is_active=True)

        assignment = Assignment.objects.create(
            title='Dynamic Programming',
            description='Knapsack problem.',
            academic_class=self.academic_class,
            created_by=self.staff,
            due_date=timezone.now() + timedelta(days=4)
        )

        # Student 1 submits, Student 2 does not
        StudentSubmission.objects.create(
            assignment=assignment,
            student=self.student,
            submission_text='DP solution'
        )

        tracking_res = self.staff_client.get(reverse('staff_assignment_submissions', kwargs={'assignment_id': assignment.id}))
        self.assertEqual(tracking_res.status_code, 200)
        self.assertEqual(tracking_res.context['total_enrolled'], 2)
        self.assertEqual(tracking_res.context['submitted_count'], 1)
        self.assertEqual(tracking_res.context['pending_count'], 1)

    def test_faculty_review_and_feedback(self):
        assignment = Assignment.objects.create(
            title='Recursion Lab',
            description='Tower of Hanoi.',
            academic_class=self.academic_class,
            created_by=self.staff,
            due_date=timezone.now() + timedelta(days=2)
        )
        submission = StudentSubmission.objects.create(
            assignment=assignment,
            student=self.student,
            submission_text='Recursive solution'
        )

        review_res = self.staff_client.post(reverse('staff_review_submission', kwargs={'submission_id': submission.id}), {
            'status': 'APPROVED',
            'faculty_feedback': 'Great recursion logic!'
        })
        self.assertEqual(review_res.status_code, 302)

        submission.refresh_from_db()
        self.assertEqual(submission.status, 'APPROVED')
        self.assertEqual(submission.faculty_feedback, 'Great recursion logic!')
        self.assertIsNotNone(submission.reviewed_at)

        # Student views own submission and sees review
        st_view = self.student_client.get(reverse('student_view_assignment', kwargs={'assignment_id': assignment.id}))
        self.assertEqual(st_view.status_code, 200)
        self.assertContains(st_view, 'Great recursion logic!')
        self.assertContains(st_view, 'Approved')

    def test_file_upload_validation(self):
        from .forms import validate_assignment_file
        from django.core.exceptions import ValidationError

        # Dangerous file rejected
        bad_file = SimpleUploadedFile("script.exe", b"malicious code", content_type="application/octet-stream")
        with self.assertRaises(ValidationError):
            validate_assignment_file(bad_file)

        # Safe file accepted
        good_file = SimpleUploadedFile("notes.pdf", b"%PDF-1.4 test document", content_type="application/pdf")
        validated = validate_assignment_file(good_file)
        self.assertEqual(validated.name, "notes.pdf")

    def test_unauthorized_submission_file_download_prevented(self):
        assignment = Assignment.objects.create(
            title='Project Report',
            description='Final term report.',
            academic_class=self.academic_class,
            created_by=self.staff,
            due_date=timezone.now() + timedelta(days=2)
        )
        sub_file = SimpleUploadedFile("my_report.pdf", b"%PDF-1.4 personal work", content_type="application/pdf")
        submission = StudentSubmission.objects.create(
            assignment=assignment,
            student=self.student,
            submission_file=sub_file
        )

        # Student 2 tries to download Student 1's submission file
        res_unauthorized = self.student2_client.get(reverse('student_download_submission_file', kwargs={'submission_id': submission.id}))
        self.assertEqual(res_unauthorized.status_code, 302)
        self.assertEqual(res_unauthorized.url, reverse('student_my_classes'))



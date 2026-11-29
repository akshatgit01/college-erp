import os
import sys
import django

# Setup Django environment
sys.path.insert(0, r"d:\College-ERP-main\backend")
sys.path.insert(0, r"d:\College-ERP-main\backend\apps")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()
from django.test.utils import setup_test_environment
setup_test_environment()

import json
from datetime import date, timedelta
from django.utils import timezone
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from django.urls import reverse
from django.db import IntegrityError

# pyrefly: ignore [missing-import]
from main_app.models import (
    CustomUser, Course, Subject, Session, Staff, Student,
    Attendance, AttendanceReport, AcademicClass, ClassEnrollment,
    Assignment, StudentSubmission
)

def run_tests():
    print("=" * 65)
    print("PHASE 5 COMPREHENSIVE VERIFICATION SUITE — ATTENDANCE MANAGEMENT")
    print("=" * 65)

    client = Client()

    # 1. Unauthenticated Login Route
    res = client.get(reverse('login_page'))
    assert res.status_code == 200, f"login_page failed: {res.status_code}"
    print("[PASS] Unauthenticated access to login_page -> 200 OK")

    # 2. Verify Library routes return 404
    print("\n--- Verifying Library Routes Remain Removed ---")
    lib_routes = [
        "/staff/addbook/",
        "/staff/issue_book/",
        "/staff/view_issued_book/",
        "/student/viewbooks/"
    ]
    for route in lib_routes:
        res = client.get(route)
        assert res.status_code == 404, f"Route {route} expected 404, got {res.status_code}"
        print(f"[PASS] Legacy library route '{route}' -> 404 Not Found")

    # 3. Admin Pages & Attendance Regression
    print("\n--- Testing Admin Pages & Attendance Inspection (Regression) ---")
    admin_logged = client.login(username="admin@admin.com", password="admin")
    assert admin_logged, "Admin login failed"
    admin_routes = [
        ('admin_home', reverse('admin_home')),
        ('manage_staff', reverse('manage_staff')),
        ('manage_student', reverse('manage_student')),
        ('manage_course', reverse('manage_course')),
        ('manage_subject', reverse('manage_subject')),
        ('manage_session', reverse('manage_session')),
        ('admin_view_attendance', reverse('admin_view_attendance')),
    ]
    for name, url in admin_routes:
        res = client.get(url)
        assert res.status_code == 200, f"Admin route {name} ({url}) failed: {res.status_code}"
        print(f"[PASS] [ADMIN] {name} -> 200 OK")
    client.logout()

    # 4. Faculty Attendance Workflow
    print("\n--- Testing Faculty Attendance Lifecycle ---")
    staff_logged = client.login(username="staffone@staff.com", password="staffone")
    assert staff_logged, "Staff login failed"

    staff_user = CustomUser.objects.get(email="staffone@staff.com")
    staff_profile = Staff.objects.get(admin=staff_user)
    course = Course.objects.first()
    session = Session.objects.first()
    subject = Subject.objects.filter(course=course, staff=staff_profile).first()
    if not subject:
        subject = Subject.objects.create(name="E2E Attendance Subject", course=course, staff=staff_profile)

    # Get or create test class
    academic_class, _ = AcademicClass.objects.get_or_create(
        name="Phase 5 Attendance Management E2E Class",
        defaults={
            'course': course,
            'session': session,
            'subject': subject,
            'staff': staff_profile,
            'semester': 'Semester 4',
            'section': 'Section A',
            'description': 'Dedicated class for Phase 5 Attendance verification.'
        }
    )
    if not academic_class.subject:
        academic_class.subject = subject
        academic_class.save()

    # Setup enrolled students
    student1_user = CustomUser.objects.get(email="studentone@student.com")
    student1 = Student.objects.get(admin=student1_user)
    student2_user = CustomUser.objects.get(email="studenttwo@student.com")
    student2 = Student.objects.get(admin=student2_user)

    enr1, _ = ClassEnrollment.objects.get_or_create(academic_class=academic_class, student=student1, defaults={'is_active': True})
    enr2, _ = ClassEnrollment.objects.get_or_create(academic_class=academic_class, student=student2, defaults={'is_active': True})

    # Faculty class workspace
    ws_res = client.get(reverse('staff_class_workspace', kwargs={'class_id': academic_class.id}))
    assert ws_res.status_code == 200, f"Staff workspace failed: {ws_res.status_code}"
    assert "Class Attendance" in ws_res.content.decode(), "Attendance tab missing in faculty workspace"
    print(f"[PASS] Faculty accessed workspace for '{academic_class.name}' with Attendance tab -> 200 OK")

    # Faculty Take Attendance Page
    take_url = reverse('staff_class_take_attendance', kwargs={'class_id': academic_class.id})
    take_get_res = client.get(take_url)
    assert take_get_res.status_code == 200, f"Take attendance page failed: {take_get_res.status_code}"
    assert student1_user.first_name in take_get_res.content.decode(), "Enrolled student1 missing on take attendance page"
    assert student2_user.first_name in take_get_res.content.decode(), "Enrolled student2 missing on take attendance page"
    print("[PASS] Faculty take attendance page lists enrolled students -> 200 OK")

    # Faculty Takes Attendance (POST): student1 present, student2 absent
    test_date_1 = (date.today() - timedelta(days=2)).isoformat()
    Attendance.objects.filter(academic_class=academic_class, date=test_date_1).delete()

    take_post_res = client.post(take_url, {
        'attendance_date': test_date_1,
        'present_students': [student1.id],
    })
    assert take_post_res.status_code == 302, f"Take attendance POST failed: {take_post_res.status_code}"

    # Verify session and reports in database
    att_session_1 = Attendance.objects.filter(academic_class=academic_class, date=test_date_1).first()
    assert att_session_1 is not None, "Attendance session not created in DB"
    assert att_session_1.subject == academic_class.subject, "Attendance subject mismatch"
    assert att_session_1.session == academic_class.session, "Attendance session FK mismatch"

    rep1 = AttendanceReport.objects.filter(attendance=att_session_1, student=student1).first()
    rep2 = AttendanceReport.objects.filter(attendance=att_session_1, student=student2).first()
    assert rep1 is not None and rep1.status is True, "Student1 expected Present"
    assert rep2 is not None and rep2.status is False, "Student2 expected Absent"
    print(f"[PASS] Faculty marked attendance for {test_date_1} (1 Present, 1 Absent)")

    # Faculty Attendance History
    hist_url = reverse('staff_class_attendance_history', kwargs={'class_id': academic_class.id})
    hist_res = client.get(hist_url)
    assert hist_res.status_code == 200, f"History page failed: {hist_res.status_code}"
    assert "Attendance History" in hist_res.content.decode(), "History heading missing"
    print(f"[PASS] Faculty accessed attendance history -> 200 OK")

    # Faculty Edit Attendance
    edit_url = reverse('staff_class_edit_attendance', kwargs={'class_id': academic_class.id, 'attendance_id': att_session_1.id})
    edit_get_res = client.get(edit_url)
    assert edit_get_res.status_code == 200, f"Edit attendance GET failed: {edit_get_res.status_code}"

    # Update: flip both (student1 absent, student2 present)
    edit_post_res = client.post(edit_url, {
        'present_students': [student2.id],
    })
    assert edit_post_res.status_code == 302, f"Edit attendance POST failed: {edit_post_res.status_code}"

    rep1.refresh_from_db()
    rep2.refresh_from_db()
    assert rep1.status is False, "Student1 status should be updated to Absent"
    assert rep2.status is True, "Student2 status should be updated to Present"
    print(f"[PASS] Faculty updated attendance for {test_date_1} (persisted in DB)")

    # Re-posting to take attendance on the same date updates rather than duplicating
    take_repost = client.post(take_url, {
        'attendance_date': test_date_1,
        'present_students': [student1.id, student2.id],
    })
    assert take_repost.status_code == 302, "Reposting same date failed"
    session_count = Attendance.objects.filter(academic_class=academic_class, date=test_date_1).count()
    assert session_count == 1, f"Duplicate session created: count={session_count}"
    rep1.refresh_from_db()
    rep2.refresh_from_db()
    assert rep1.status is True and rep2.status is True, "Both students should be updated to Present"
    print(f"[PASS] Duplicate attendance prevention / in-place update verified (count: 1)")

    client.logout()

    # 5. Student Attendance Workflow (Read-Only)
    print("\n--- Testing Student Attendance Workflow (Read-Only) ---")
    student_logged = client.login(username="studentone@student.com", password="studentone")
    assert student_logged, "Student login failed"

    # Student workspace check
    st_ws_res = client.get(reverse('student_class_workspace', kwargs={'class_id': academic_class.id}))
    assert st_ws_res.status_code == 200, f"Student workspace failed: {st_ws_res.status_code}"
    assert "My Attendance" in st_ws_res.content.decode(), "Attendance tab missing in student workspace"
    print("[PASS] Student sees Attendance tab in class workspace -> 200 OK")

    # Student detailed attendance view
    st_att_url = reverse('student_class_attendance', kwargs={'class_id': academic_class.id})
    st_att_res = client.get(st_att_url)
    assert st_att_res.status_code == 200, f"Student attendance detail failed: {st_att_res.status_code}"
    assert "My Attendance" in st_att_res.content.decode(), "Student attendance page heading missing"
    assert "100.0%" in st_att_res.content.decode() or "100%" in st_att_res.content.decode(), "Attendance percentage missing"
    print("[PASS] Student accessed class attendance page with correct percentage -> 200 OK")

    # Student cannot create / edit / delete attendance
    st_take_attempt = client.get(take_url)
    assert st_take_attempt.status_code == 302, f"Student should not access take attendance: {st_take_attempt.status_code}"
    st_edit_attempt = client.get(edit_url)
    assert st_edit_attempt.status_code == 302, f"Student should not access edit attendance: {st_edit_attempt.status_code}"
    st_post_attempt = client.post(take_url, {'attendance_date': date.today().isoformat(), 'present_students': [student1.id]})
    assert st_post_attempt.status_code == 302, f"Student POST should be rejected: {st_post_attempt.status_code}"
    print("[PASS] Security Guard: Student blocked from creating/editing attendance (Read-Only enforced)")

    # 6. Student Dashboard Overall Attendance Calculation
    print("\n--- Testing Student Dashboard Overall Attendance Calculation ---")
    st_home_res = client.get(reverse('student_home'))
    assert st_home_res.status_code == 200, f"Student home failed: {st_home_res.status_code}"
    assert st_home_res.context['total_attendance'] >= 1, "Overall attendance should count active class attendance"
    assert st_home_res.context['percent_present'] >= 0, "Overall percent present must be calculated"
    print(f"[PASS] Student dashboard calculated overall attendance: {st_home_res.context['total_attendance']} total, {st_home_res.context['percent_present']}% present")

    client.logout()

    # 7. Security & Authorization Guards
    print("\n--- Testing Security & Authorization Guards ---")
    # Non-enrolled student access to class attendance
    student_other_user = CustomUser.objects.filter(user_type='3').exclude(id__in=[student1_user.id, student2_user.id]).first()
    if student_other_user:
        client.force_login(student_other_user)
        unenrolled_att = client.get(st_att_url)
        assert unenrolled_att.status_code == 302, f"Unenrolled student expected 302, got {unenrolled_att.status_code}"
        print("[PASS] Security Guard: Unenrolled student blocked from class attendance -> 302 Redirect")
        client.logout()

    # Faculty ownership isolation: faculty2 cannot access faculty1's class attendance
    staff2_user = CustomUser.objects.filter(user_type='2').exclude(id=staff_user.id).first()
    if staff2_user:
        client.force_login(staff2_user)
        unauth_take = client.get(take_url)
        assert unauth_take.status_code == 302, f"Non-owner staff expected 302, got {unauth_take.status_code}"
        unauth_hist = client.get(hist_url)
        assert unauth_hist.status_code == 302, f"Non-owner staff expected 302, got {unauth_hist.status_code}"
        unauth_edit = client.get(edit_url)
        assert unauth_edit.status_code == 302, f"Non-owner staff expected 302, got {unauth_edit.status_code}"
        print("[PASS] Security Guard: Non-owner faculty blocked from attendance endpoints -> 302 Redirect")
        client.logout()

    # Invalid class ID handling
    client.force_login(staff_user)
    bad_take = client.get(reverse('staff_class_take_attendance', kwargs={'class_id': 99999}))
    assert bad_take.status_code == 404, f"Expected 404 for invalid class_id, got {bad_take.status_code}"
    print("[PASS] Security Guard: Invalid class_id returns 404 Not Found")
    client.logout()

    # 8. Database-Level Constraints Verification
    print("\n--- Testing Database-Level Constraints ---")
    dup_date = date(2026, 5, 20)
    Attendance.objects.filter(academic_class=academic_class, date=dup_date).delete()
    att_a = Attendance.objects.create(
        academic_class=academic_class,
        subject=subject,
        session=session,
        date=dup_date
    )
    dup_raised = False
    try:
        Attendance.objects.create(
            academic_class=academic_class,
            subject=subject,
            session=session,
            date=dup_date
        )
    except IntegrityError:
        dup_raised = True
    assert dup_raised, "Database constraint failed to prevent duplicate Attendance session"
    print("[PASS] Database Constraint: Duplicate Attendance session for (academic_class, date) blocked by DB")

    report_dup_raised = False
    AttendanceReport.objects.create(attendance=att_a, student=student1, status=True)
    try:
        AttendanceReport.objects.create(attendance=att_a, student=student1, status=False)
    except IntegrityError:
        report_dup_raised = True
    assert report_dup_raised, "Database constraint failed to prevent duplicate AttendanceReport"
    print("[PASS] Database Constraint: Duplicate AttendanceReport for (attendance, student) blocked by DB")
    att_a.delete()

    # 9. Phase 4 Assignment Management Regression Workflow
    print("\n--- Phase 4 Assignment Management Regression Workflow ---")
    client.force_login(staff_user)
    due_future = (timezone.now() + timedelta(days=7)).strftime('%Y-%m-%dT%H:%M')
    res_file = SimpleUploadedFile("phase5_reg_test.pdf", b"%PDF-1.4 test spec", content_type="application/pdf")
    create_assign_res = client.post(reverse('staff_create_assignment', kwargs={'class_id': academic_class.id}), {
        'title': 'Phase 5 Attendance Regression Assignment',
        'description': 'Regression check for Phase 4 assignment system.',
        'due_date': due_future,
        'attachment': res_file
    })
    assert create_assign_res.status_code == 302, f"Assignment creation failed: {create_assign_res.status_code}"
    test_assign = Assignment.objects.filter(title='Phase 5 Attendance Regression Assignment', academic_class=academic_class).first()
    assert test_assign is not None, "Regression assignment not found in DB"
    print("[PASS] Faculty created regression assignment -> 302 Redirect")

    client.force_login(student1_user)
    sub_res = client.post(reverse('student_view_assignment', kwargs={'assignment_id': test_assign.id}), {
        'submission_text': 'Phase 5 hand-in verified.'
    })
    assert sub_res.status_code == 302, f"Student submission failed: {sub_res.status_code}"
    sub_obj = StudentSubmission.objects.filter(assignment=test_assign, student=student1).first()
    assert sub_obj is not None and sub_obj.status == 'SUBMITTED', "Student submission record incorrect"
    print("[PASS] Student submitted assignment -> Status: SUBMITTED")

    client.force_login(staff_user)
    review_res = client.post(reverse('staff_review_submission', kwargs={'submission_id': sub_obj.id}), {
        'status': 'APPROVED',
        'faculty_feedback': 'Phase 5 regression check passed with excellence!'
    })
    assert review_res.status_code == 302, f"Faculty review failed: {review_res.status_code}"
    sub_obj.refresh_from_db()
    assert sub_obj.status == 'APPROVED', "Submission not approved"
    print("[PASS] Faculty approved submission -> Status: APPROVED")

    # Cleanup regression assignment via safe POST
    del_res = client.post(reverse('staff_delete_assignment', kwargs={'assignment_id': test_assign.id}))
    assert del_res.status_code == 302, "Assignment deletion failed"
    print("[PASS] Faculty safely deleted regression assignment via POST")
    client.logout()

    # 10. Verify Database Integrity
    print("\n--- Verifying Database Integrity ---")
    users_cnt = CustomUser.objects.count()
    courses_cnt = Course.objects.count()
    subjects_cnt = Subject.objects.count()
    sessions_cnt = Session.objects.count()
    att_sessions_cnt = Attendance.objects.count()
    att_reports_cnt = AttendanceReport.objects.count()
    classes_cnt = AcademicClass.objects.count()
    enrollments_cnt = ClassEnrollment.objects.count()

    print(f"Total CustomUsers: {users_cnt} (expected >= 8)")
    print(f"Total Courses: {courses_cnt} (expected >= 7)")
    print(f"Total Subjects: {subjects_cnt} (expected >= 5)")
    print(f"Total Sessions: {sessions_cnt} (expected >= 1)")
    print(f"Total Attendance Sessions: {att_sessions_cnt} (expected >= 3)")
    print(f"Total Attendance Reports: {att_reports_cnt} (expected >= 12)")
    print(f"Total Academic Classes: {classes_cnt} (expected >= 1)")
    print(f"Total Class Enrollments: {enrollments_cnt} (expected >= 1)")

    assert users_cnt >= 8, f"CustomUser count {users_cnt} < 8"
    assert courses_cnt >= 7, f"Course count {courses_cnt} < 7"
    assert subjects_cnt >= 5, f"Subject count {subjects_cnt} < 5"
    assert sessions_cnt >= 1, f"Session count {sessions_cnt} < 1"
    assert att_sessions_cnt >= 3, f"Attendance count {att_sessions_cnt} < 3"
    assert att_reports_cnt >= 12, f"AttendanceReport count {att_reports_cnt} < 12"
    assert classes_cnt >= 1, f"AcademicClass count {classes_cnt} < 1"
    assert enrollments_cnt >= 1, f"ClassEnrollment count {enrollments_cnt} < 1"

    print("\n" + "=" * 65)
    print("ALL PHASE 5 SUITE TESTS PASSED WITH 100% SUCCESS!")
    print("=" * 65)

if __name__ == '__main__':
    run_tests()

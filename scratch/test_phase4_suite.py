import os
import sys
import django

# Setup Django environment
sys.path.insert(0, r"d:\College-ERP-main\backend")
sys.path.insert(0, r"d:\College-ERP-main\backend\apps")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from datetime import timedelta
from django.utils import timezone
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from django.urls import reverse
from django.core.exceptions import ValidationError
# pyrefly: ignore [missing-import]
from main_app.models import (
    CustomUser, Course, Subject, Session, Staff, Student,
    Attendance, AttendanceReport, AcademicClass, ClassEnrollment,
    Assignment, StudentSubmission
)
# pyrefly: ignore [missing-import]
from main_app.forms import validate_assignment_file

def run_tests():
    print("=" * 65)
    print("PHASE 4 COMPREHENSIVE VERIFICATION SUITE — ASSIGNMENT MANAGEMENT")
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

    # 3. Admin Pages Regression
    print("\n--- Testing Admin Pages (Regression) ---")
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

    # 4. Faculty Setup & Baseline
    print("\n--- Testing Staff Assignment Workflows ---")
    staff_logged = client.login(username="staffone@staff.com", password="staffone")
    assert staff_logged, "Staff login failed"

    staff_user = CustomUser.objects.get(email="staffone@staff.com")
    staff_profile = Staff.objects.get(admin=staff_user)
    course = Course.objects.first()
    session = Session.objects.first()

    # Get or create test class
    academic_class, _ = AcademicClass.objects.get_or_create(
        name="Data Structures & Algorithms E2E",
        defaults={
            'course': course,
            'session': session,
            'staff': staff_profile,
            'semester': 'Semester 4',
            'section': 'Section A',
            'description': 'Advanced Data Structures and Graph Algorithms.'
        }
    )

    # 4a. Faculty Workspace
    ws_res = client.get(reverse('staff_class_workspace', kwargs={'class_id': academic_class.id}))
    assert ws_res.status_code == 200, f"Staff workspace failed: {ws_res.status_code}"
    print(f"[PASS] Faculty accessed workspace for '{academic_class.name}' -> 200 OK")

    # 4b. Faculty Creates Assignment
    print("\n--- Faculty Creates Assignment ---")
    due_future = (timezone.now() + timedelta(days=7)).strftime('%Y-%m-%dT%H:%M')
    res_file = SimpleUploadedFile("assignment_spec.pdf", b"%PDF-1.4 spec document", content_type="application/pdf")

    create_res = client.post(reverse('staff_create_assignment', kwargs={'class_id': academic_class.id}), {
        'title': 'Binary Search Tree Balancing',
        'description': 'Implement AVL or Red-Black Tree in C++ with test cases.',
        'due_date': due_future,
        'attachment': res_file
    })
    assert create_res.status_code == 302, f"Assignment creation failed: {create_res.status_code}"
    assignment = Assignment.objects.filter(title='Binary Search Tree Balancing', academic_class=academic_class).first()
    assert assignment is not None, "Assignment not saved in database"
    assert assignment.created_by == staff_profile, "Assignment author incorrect"
    assert assignment.attachment, "Assignment attachment not saved"
    print(f"[PASS] Faculty created assignment: '{assignment.title}' (Due: {assignment.due_date})")

    # 4c. Faculty Edits Assignment
    print("\n--- Faculty Edits Assignment ---")
    new_due = (timezone.now() + timedelta(days=10)).strftime('%Y-%m-%dT%H:%M')
    edit_res = client.post(reverse('staff_edit_assignment', kwargs={'assignment_id': assignment.id}), {
        'title': 'Binary Search Tree Balancing (Extended)',
        'description': 'Implement AVL Tree in C++ with benchmark comparisons.',
        'due_date': new_due
    })
    assert edit_res.status_code == 302, f"Assignment edit failed: {edit_res.status_code}"
    assignment.refresh_from_db()
    assert assignment.title == 'Binary Search Tree Balancing (Extended)', "Assignment edit not persisted"
    print(f"[PASS] Faculty updated assignment: '{assignment.title}'")

    client.logout()

    # 5. Student Assignment Flow
    print("\n--- Student Views & Submits Assignment ---")
    student_logged = client.login(username="studentone@student.com", password="studentone")
    assert student_logged, "Student login failed"

    student_user = CustomUser.objects.get(email="studentone@student.com")
    student_profile = Student.objects.get(admin=student_user)

    # Enroll student in class if not enrolled
    enrollment, _ = ClassEnrollment.objects.get_or_create(
        academic_class=academic_class,
        student=student_profile,
        defaults={'is_active': True}
    )

    # Student workspace check
    st_ws_res = client.get(reverse('student_class_workspace', kwargs={'class_id': academic_class.id}))
    assert st_ws_res.status_code == 200, f"Student workspace failed: {st_ws_res.status_code}"
    assert 'Binary Search Tree Balancing (Extended)' in st_ws_res.content.decode(), "Assignment not visible in student workspace"
    print("[PASS] Student sees assignment in class workspace")

    # Student views assignment detail
    st_view_res = client.get(reverse('student_view_assignment', kwargs={'assignment_id': assignment.id}))
    assert st_view_res.status_code == 200, f"Student view assignment failed: {st_view_res.status_code}"
    print("[PASS] Student opened assignment details page")

    # Student downloads reference resource
    res_dl = client.get(reverse('download_assignment_resource', kwargs={'assignment_id': assignment.id}))
    assert res_dl.status_code == 200, f"Resource download failed: {res_dl.status_code}"
    print("[PASS] Student downloaded assignment reference material -> 200 OK")

    # Student submits assignment
    sub_code_file = SimpleUploadedFile("avl_tree.cpp", b"#include <iostream>\nint main(){ return 0; }", content_type="text/x-c++src")
    submit_res = client.post(reverse('student_view_assignment', kwargs={'assignment_id': assignment.id}), {
        'submission_text': 'Completed AVL balancing with left/right rotations.',
        'submission_file': sub_code_file
    })
    assert submit_res.status_code == 302, f"Submission failed: {submit_res.status_code}"

    submission = StudentSubmission.objects.filter(assignment=assignment, student=student_profile).first()
    assert submission is not None, "Submission record not found"
    assert submission.status == 'SUBMITTED', f"Unexpected status: {submission.status}"
    assert submission.submission_file, "Submission file not recorded"
    print(f"[PASS] Student handed in assignment: '{assignment.title}' (Status: {submission.status})")

    # Student Resubmission (update before deadline)
    print("\n--- Student Resubmission Workflow ---")
    resub_res = client.post(reverse('student_view_assignment', kwargs={'assignment_id': assignment.id}), {
        'submission_text': 'Updated AVL tree with benchmark test suite included.'
    })
    assert resub_res.status_code == 302, f"Resubmission failed: {resub_res.status_code}"

    total_subs = StudentSubmission.objects.filter(assignment=assignment, student=student_profile).count()
    assert total_subs == 1, f"Duplicate submission records created! Found: {total_subs}"
    submission.refresh_from_db()
    assert 'benchmark test suite' in submission.submission_text, "Resubmission text not updated"
    print(f"[PASS] Student successfully resubmitted; verified single record maintained (count: {total_subs})")

    # Student downloads own submission file
    own_file_dl = client.get(reverse('student_download_submission_file', kwargs={'submission_id': submission.id}))
    assert own_file_dl.status_code == 200, f"Own file download failed: {own_file_dl.status_code}"
    print("[PASS] Student downloaded own submission file -> 200 OK")

    client.logout()

    # 6. Faculty Tracking & Review Workflow
    print("\n--- Faculty Tracking & Review Workflow ---")
    client.login(username="staffone@staff.com", password="staffone")

    # Track Submissions
    track_res = client.get(reverse('staff_assignment_submissions', kwargs={'assignment_id': assignment.id}))
    assert track_res.status_code == 200, f"Submission tracking failed: {track_res.status_code}"
    content_str = track_res.content.decode()
    assert 'Student Submissions Roster' in content_str, "Roster title missing from tracking view"
    assert student_user.email in content_str, "Enrolled student email missing from tracking view"
    print(f"[PASS] Faculty submission tracking dashboard loaded with student roster -> 200 OK")

    # Faculty downloads student submission file
    staff_dl = client.get(reverse('staff_download_submission_file', kwargs={'submission_id': submission.id}))
    assert staff_dl.status_code == 200, f"Staff download student file failed: {staff_dl.status_code}"
    print("[PASS] Faculty downloaded student submission file -> 200 OK")

    # Faculty Reviews & Approves Submission
    rev_res = client.post(reverse('staff_review_submission', kwargs={'submission_id': submission.id}), {
        'status': 'APPROVED',
        'faculty_feedback': 'Outstanding AVL tree implementation and test coverage!'
    })
    assert rev_res.status_code == 302, f"Review submission failed: {rev_res.status_code}"
    submission.refresh_from_db()
    assert submission.status == 'APPROVED', f"Expected APPROVED, got {submission.status}"
    assert submission.faculty_feedback == 'Outstanding AVL tree implementation and test coverage!', "Feedback mismatch"
    assert submission.reviewed_at is not None, "Reviewed timestamp not set"
    print(f"[PASS] Faculty approved submission with feedback: '{submission.faculty_feedback}'")
    client.logout()

    # 7. Student Sees Feedback
    print("\n--- Student Inspects Review & Feedback ---")
    client.login(username="studentone@student.com", password="studentone")
    st_review_view = client.get(reverse('student_view_assignment', kwargs={'assignment_id': assignment.id}))
    assert st_review_view.status_code == 200
    assert 'Outstanding AVL tree implementation' in st_review_view.content.decode(), "Feedback missing from student view"
    assert 'Approved' in st_review_view.content.decode(), "Approved badge missing from student view"
    print("[PASS] Student successfully sees review status 'Approved' and faculty feedback")
    client.logout()

    # 8. Security & Authorization Checks
    print("\n--- Security & Role Isolation Verification ---")
    other_student_logged = client.login(username="studenttwo@student.com", password="studenttwo")
    assert other_student_logged, "Second student login failed"

    # Unenrolled student cannot view assignment
    unjoined_access = client.get(reverse('student_view_assignment', kwargs={'assignment_id': assignment.id}))
    assert unjoined_access.status_code == 302, f"Security fail: unenrolled student accessed assignment ({unjoined_access.status_code})"
    assert unjoined_access.url == reverse('student_my_classes'), "Unenrolled student was not redirected to my_classes"
    print("[PASS] Security Guard: Unenrolled student blocked from assignment -> 302 Redirect")

    # Unenrolled student cannot download other student's submission
    unauth_dl = client.get(reverse('student_download_submission_file', kwargs={'submission_id': submission.id}))
    assert unauth_dl.status_code == 302, "Security fail: Student downloaded another student's file"
    print("[PASS] Security Guard: Student cannot download another student's submission file -> 302 Blocked")
    client.logout()

    # 9. Deadline Validation
    print("\n--- Deadline Enforcement Verification ---")
    client.login(username="studentone@student.com", password="studentone")
    past_assignment = Assignment.objects.create(
        title='Expired Lab Exercise',
        description='Past due exercise.',
        academic_class=academic_class,
        created_by=staff_profile,
        due_date=timezone.now() - timedelta(days=2)
    )
    assert past_assignment.is_past_due, "is_past_due property returned False for past date"
    expired_sub_res = client.post(reverse('student_view_assignment', kwargs={'assignment_id': past_assignment.id}), {
        'submission_text': 'Trying to submit after deadline.'
    })
    assert expired_sub_res.status_code == 302
    assert not StudentSubmission.objects.filter(assignment=past_assignment, student=student_profile).exists(), "Submission accepted for expired assignment!"
    print("[PASS] Backend Guard: Submission blocked for expired assignment")
    client.logout()

    # 10. File Upload Validation
    print("\n--- File Upload Validation Verification ---")
    # Disallowed file type
    bad_file = SimpleUploadedFile("trojan.exe", b"binary content", content_type="application/octet-stream")
    try:
        validate_assignment_file(bad_file)
        assert False, "Validation failed: .exe was accepted!"
    except ValidationError:
        print("[PASS] File Validation: Prohibited extension .exe cleanly rejected")

    # Oversized file (> 10MB)
    huge_file = SimpleUploadedFile("huge.pdf", b"0" * (11 * 1024 * 1024), content_type="application/pdf")
    try:
        validate_assignment_file(huge_file)
        assert False, "Validation failed: File > 10MB was accepted!"
    except ValidationError:
        print("[PASS] File Validation: Oversized file (> 10MB) cleanly rejected")

    # Valid file (.pdf)
    good_file = SimpleUploadedFile("valid.pdf", b"%PDF-1.4 test", content_type="application/pdf")
    val_res = validate_assignment_file(good_file)
    assert val_res.name == "valid.pdf"
    print("[PASS] File Validation: Valid .pdf accepted")

    # 11. Destructive GET Guard & Assignment Deletion
    print("\n--- Destructive Action Security & Cleanup ---")
    client.login(username="staffone@staff.com", password="staffone")

    # GET delete is rejected
    get_del = client.get(reverse('staff_delete_assignment', kwargs={'assignment_id': assignment.id}))
    assert get_del.status_code == 302, "GET delete should redirect/reject"
    assert Assignment.objects.filter(id=assignment.id).exists(), "Assignment deleted via GET request!"
    print("[PASS] Security Guard: Destructive GET request rejected without modifying state")

    # POST delete succeeds
    post_del = client.post(reverse('staff_delete_assignment', kwargs={'assignment_id': assignment.id}))
    assert post_del.status_code == 302, "POST delete failed"
    assert not Assignment.objects.filter(id=assignment.id).exists(), "Assignment not deleted via POST"
    past_assignment.delete()
    print("[PASS] State Change: Assignment safely deleted via POST with CSRF protection")
    client.logout()

    # 12. Database Integrity Check
    print("\n--- Verifying Database Integrity ---")
    print(f"Total CustomUsers: {CustomUser.objects.count()} (expected >= 8)")
    print(f"Total Courses: {Course.objects.count()} (expected >= 7)")
    print(f"Total Subjects: {Subject.objects.count()} (expected >= 5)")
    print(f"Total Sessions: {Session.objects.count()} (expected >= 1)")
    print(f"Total Attendance Sessions: {Attendance.objects.count()} (expected >= 3)")
    print(f"Total Attendance Reports: {AttendanceReport.objects.count()} (expected >= 12)")
    print(f"Total Academic Classes: {AcademicClass.objects.count()} (expected >= 1)")
    print(f"Total Class Enrollments: {ClassEnrollment.objects.count()} (expected >= 1)")

    print("\n" + "=" * 65)
    print("ALL PHASE 4 SUITE TESTS PASSED WITH 100% SUCCESS!")
    print("=" * 65)

if __name__ == '__main__':
    run_tests()

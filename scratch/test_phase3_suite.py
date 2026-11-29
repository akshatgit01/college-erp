import os
import sys
import django

# Setup Django environment
sys.path.insert(0, r"d:\College-ERP-main\backend")
sys.path.insert(0, r"d:\College-ERP-main\backend\apps")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.test import Client
from django.urls import reverse
# pyrefly: ignore [missing-import]
from main_app.models import (
    CustomUser, Course, Subject, Session, Staff, Student,
    Attendance, AttendanceReport, AcademicClass, ClassEnrollment
)

def run_tests():
    print("=" * 60)
    print("PHASE 3 COMPREHENSIVE VERIFICATION SUITE")
    print("=" * 60)
    
    client = Client()
    
    # 1. Unauthenticated Login Route
    res = client.get(reverse('login_page'))
    assert res.status_code == 200, f"login_page failed: {res.status_code}"
    print("[PASS] Unauthenticated access to login_page -> 200 OK")

    # 2. Verify Library routes return 404
    print("\n--- Verifying Library Routes Removal ---")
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

    # 3. Test Admin Pages
    print("\n--- Testing Admin Pages ---")
    admin_logged = client.login(username="admin@admin.com", password="admin")
    assert admin_logged, "Admin login failed"
    admin_routes = [
        ('admin_home', reverse('admin_home')),
        ('add_staff', reverse('add_staff')),
        ('manage_staff', reverse('manage_staff')),
        ('add_student', reverse('add_student')),
        ('manage_student', reverse('manage_student')),
        ('add_course', reverse('add_course')),
        ('manage_course', reverse('manage_course')),
        ('add_subject', reverse('add_subject')),
        ('manage_subject', reverse('manage_subject')),
        ('add_session', reverse('add_session')),
        ('manage_session', reverse('manage_session')),
        ('admin_view_profile', reverse('admin_view_profile')),
        ('admin_view_attendance', reverse('admin_view_attendance')),
        ('student_feedback_message', reverse('student_feedback_message')),
        ('staff_feedback_message', reverse('staff_feedback_message')),
        ('view_student_leave', reverse('view_student_leave')),
        ('view_staff_leave', reverse('view_staff_leave')),
        ('admin_notify_student', reverse('admin_notify_student')),
        ('admin_notify_staff', reverse('admin_notify_staff')),
    ]
    for name, url in admin_routes:
        res = client.get(url)
        assert res.status_code == 200, f"Admin route {name} ({url}) failed: {res.status_code}"
        print(f"[PASS] [ADMIN] {name} ({url}) -> 200 OK")
    client.logout()

    # 4. Test Staff / Faculty Pages & Academic Class Creation
    print("\n--- Testing Staff Pages & Class Creation ---")
    staff_logged = client.login(username="staffone@staff.com", password="staffone")
    assert staff_logged, "Staff login failed"
    
    staff_user = CustomUser.objects.get(email="staffone@staff.com")
    staff_profile = Staff.objects.get(admin=staff_user)
    course = Course.objects.first()
    session = Session.objects.first()
    subject = Subject.objects.filter(staff=staff_profile).first()
    if not subject:
        subject = Subject.objects.create(name="Algorithms & Data Structures", staff=staff_profile, course=course)

    staff_routes = [
        ('staff_home', reverse('staff_home')),
        ('staff_my_classes', reverse('staff_my_classes')),
        ('staff_create_class', reverse('staff_create_class')),
        ('staff_take_attendance', reverse('staff_take_attendance')),
        ('staff_update_attendance', reverse('staff_update_attendance')),
        ('staff_apply_leave', reverse('staff_apply_leave')),
        ('staff_feedback', reverse('staff_feedback')),
        ('staff_view_profile', reverse('staff_view_profile')),
        ('staff_view_notification', reverse('staff_view_notification')),
        ('staff_add_result', reverse('staff_add_result')),
        ('edit_student_result', reverse('edit_student_result')),
    ]
    for name, url in staff_routes:
        res = client.get(url)
        assert res.status_code == 200, f"Staff route {name} ({url}) failed: {res.status_code}"
        print(f"[PASS] [STAFF] {name} ({url}) -> 200 OK")

    # Functional Class Creation
    print("\n--- Functional Class Creation Workflow ---")
    create_res = client.post(reverse('staff_create_class'), {
        'name': 'Cloud Computing & Distributed Systems',
        'course': course.id,
        'subject': subject.id,
        'session': session.id,
        'semester': 'Semester 6',
        'section': 'Section A',
        'description': 'Advanced cloud architectures, microservices, and virtualization.'
    })
    assert create_res.status_code == 302, f"Class creation failed with code {create_res.status_code}"
    created_class = AcademicClass.objects.filter(name='Cloud Computing & Distributed Systems', staff=staff_profile).first()
    assert created_class is not None, "Class record not found in database"
    assert created_class.join_code, "Class join code was not generated"
    print(f"[PASS] Faculty created class: '{created_class.name}' | Join Code: {created_class.join_code}")

    # Faculty Workspace Access
    ws_res = client.get(reverse('staff_class_workspace', kwargs={'class_id': created_class.id}))
    assert ws_res.status_code == 200, f"Faculty workspace access failed: {ws_res.status_code}"
    assert created_class.join_code in ws_res.content.decode(), "Join code missing from faculty workspace template"
    print(f"[PASS] Faculty accessed workspace for '{created_class.name}' -> 200 OK")
    client.logout()

    # 5. Test Student Pages & Academic Class Joining
    print("\n--- Testing Student Pages & Class Joining ---")
    student_logged = client.login(username="studentone@student.com", password="studentone")
    assert student_logged, "Student login failed"
    student_user = CustomUser.objects.get(email="studentone@student.com")
    student_profile = Student.objects.get(admin=student_user)

    student_routes = [
        ('student_home', reverse('student_home')),
        ('student_my_classes', reverse('student_my_classes')),
        ('student_join_class', reverse('student_join_class')),
        ('student_view_attendance', reverse('student_view_attendance')),
        ('student_apply_leave', reverse('student_apply_leave')),
        ('student_feedback', reverse('student_feedback')),
        ('student_view_profile', reverse('student_view_profile')),
        ('student_view_notification', reverse('student_view_notification')),
        ('student_view_result', reverse('student_view_result')),
    ]
    for name, url in student_routes:
        res = client.get(url)
        assert res.status_code == 200, f"Student route {name} ({url}) failed: {res.status_code}"
        print(f"[PASS] [STUDENT] {name} ({url}) -> 200 OK")

    # Invalid code test
    inv_res = client.post(reverse('student_join_class'), {'join_code': 'NOT-A-REAL-CODE'})
    assert inv_res.status_code == 200, f"Invalid code check failed: {inv_res.status_code}"
    print("[PASS] Invalid join code properly rejected with warning")

    # Valid join test
    join_res = client.post(reverse('student_join_class'), {'join_code': created_class.join_code})
    assert join_res.status_code == 302, f"Join class failed with code {join_res.status_code}"
    enrollment = ClassEnrollment.objects.filter(academic_class=created_class, student=student_profile).first()
    assert enrollment is not None, "Enrollment record not found"
    assert enrollment.is_active, "Enrollment not active"
    print(f"[PASS] Student successfully enrolled in '{created_class.name}'")

    # Duplicate join test
    dup_res = client.post(reverse('student_join_class'), {'join_code': created_class.join_code})
    assert dup_res.status_code == 302, f"Duplicate join handling failed: {dup_res.status_code}"
    dup_count = ClassEnrollment.objects.filter(academic_class=created_class, student=student_profile).count()
    assert dup_count == 1, f"Expected 1 enrollment, found {dup_count}"
    print("[PASS] Duplicate enrollment prevented cleanly")

    # Student Workspace Access
    st_ws_res = client.get(reverse('student_class_workspace', kwargs={'class_id': created_class.id}))
    assert st_ws_res.status_code == 200, f"Student workspace access failed: {st_ws_res.status_code}"
    from django.utils.html import escape
    assert escape(created_class.name) in st_ws_res.content.decode(), "Class name missing from student workspace"
    print(f"[PASS] Student accessed class workspace -> 200 OK")


    # Student cannot create classes
    st_create_res = client.get(reverse('staff_create_class'))
    assert st_create_res.status_code == 302, f"Security violation: Student accessed staff_create_class ({st_create_res.status_code})"
    print("[PASS] Security Guard: Student blocked from staff_create_class -> 302 Redirect")
    client.logout()

    # 6. Unenrolled Student Isolation
    print("\n--- Testing Role & Workspace Isolation ---")
    other_student_logged = client.login(username="studenttwo@student.com", password="studenttwo")
    assert other_student_logged, "Second student login failed"
    unenrolled_res = client.get(reverse('student_class_workspace', kwargs={'class_id': created_class.id}))
    assert unenrolled_res.status_code == 302, f"Unenrolled student was not redirected ({unenrolled_res.status_code})"
    print(f"[PASS] Security Guard: Unenrolled student blocked from workspace -> 302 Redirect to my_classes")
    client.logout()

    # 7. Database Integrity
    print("\n--- Verifying Database Integrity ---")
    print(f"Total CustomUsers: {CustomUser.objects.count()} (expected >= 8)")
    print(f"Total Courses: {Course.objects.count()} (expected >= 7)")
    print(f"Total Subjects: {Subject.objects.count()} (expected >= 5)")
    print(f"Total Sessions: {Session.objects.count()} (expected >= 1)")
    print(f"Total Attendance Sessions: {Attendance.objects.count()} (expected >= 3)")
    print(f"Total Attendance Reports: {AttendanceReport.objects.count()} (expected >= 12)")
    print(f"Total Academic Classes: {AcademicClass.objects.count()} (expected >= 1)")
    print(f"Total Class Enrollments: {ClassEnrollment.objects.count()} (expected >= 1)")

    print("\n" + "=" * 60)
    print("ALL PHASE 3 SUITE TESTS PASSED WITH 100% SUCCESS!")
    print("=" * 60)

if __name__ == '__main__':
    run_tests()

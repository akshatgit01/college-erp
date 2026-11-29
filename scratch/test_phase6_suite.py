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
    Assignment, StudentSubmission, Notice
)


def run_tests():
    print("=" * 65)
    print("PHASE 6 COMPREHENSIVE VERIFICATION SUITE — NOTICES & ANNOUNCEMENTS")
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

    # 3. Admin Pages & Notice Management
    print("\n--- Testing Admin Pages & College Notice Lifecycle ---")
    admin_logged = client.login(username="admin@admin.com", password="admin")
    assert admin_logged, "Admin login failed"

    admin_routes = [
        ('admin_home', reverse('admin_home')),
        ('manage_staff', reverse('manage_staff')),
        ('manage_student', reverse('manage_student')),
        ('manage_course', reverse('manage_course')),
        ('manage_subject', reverse('manage_subject')),
        ('manage_session', reverse('manage_session')),
        ('admin_manage_notices', reverse('admin_manage_notices')),
        ('admin_create_notice', reverse('admin_create_notice')),
    ]
    for name, url in admin_routes:
        res = client.get(url)
        assert res.status_code == 200, f"Admin route {name} ({url}) failed: {res.status_code}"
        print(f"[PASS] [ADMIN] {name} -> 200 OK")

    # Admin Creates College Notice
    admin_user = CustomUser.objects.get(email="admin@admin.com")
    post_data = {
        "title": "E2E Annual College Convocation 2026",
        "content": "All students and faculty are invited to the main auditorium for Convocation 2026.",
        "is_pinned": True,
    }
    res = client.post(reverse('admin_create_notice'), post_data)
    assert res.status_code == 302, f"admin_create_notice POST failed: {res.status_code}"
    college_notice = Notice.objects.filter(title="E2E Annual College Convocation 2026").first()
    assert college_notice is not None, "College notice was not persisted in DB"
    assert college_notice.scope == "COLLEGE", f"Expected COLLEGE scope, got {college_notice.scope}"
    assert college_notice.academic_class is None, "College notice should have no academic_class"
    assert college_notice.is_pinned is True, "College notice should be pinned"
    print(f"[PASS] Admin created college-wide notice: '{college_notice.title}' (Pinned: True)")

    # Admin Edits College Notice
    edit_url = reverse('admin_edit_notice', kwargs={'notice_id': college_notice.id})
    edit_data = {
        "title": "E2E Annual College Convocation 2026 (Updated Schedule)",
        "content": "Updated content: Schedule starts at 9:00 AM sharp in the main auditorium.",
        "is_pinned": True,
    }
    res = client.post(edit_url, edit_data)
    assert res.status_code == 302, f"admin_edit_notice POST failed: {res.status_code}"
    college_notice.refresh_from_db()
    assert college_notice.title == "E2E Annual College Convocation 2026 (Updated Schedule)"
    print(f"[PASS] Admin updated college notice: '{college_notice.title}'")

    # Destructive GET rejected
    del_url = reverse('admin_delete_notice', kwargs={'notice_id': college_notice.id})
    res_get_del = client.get(del_url)
    assert res_get_del.status_code == 302, f"GET delete should redirect, got {res_get_del.status_code}"
    assert Notice.objects.filter(id=college_notice.id).exists(), "GET request must not delete notice"
    print("[PASS] Security Guard: Destructive GET request rejected without deleting notice")

    client.logout()

    # 4. Faculty Class Notice Lifecycle
    print("\n--- Testing Faculty Class Notice Lifecycle ---")
    staff_logged = client.login(username="staffone@staff.com", password="staffone")
    assert staff_logged, "Staff login failed"

    staff_user = CustomUser.objects.get(email="staffone@staff.com")
    staff_obj = staff_user.staff

    # Fetch or create an academic class for testing
    course = Course.objects.first()
    session = Session.objects.first()
    subject = Subject.objects.filter(staff=staff_obj).first()
    if not subject:
        subject = Subject.objects.create(name="E2E Notice Subject", course=course, staff=staff_obj)

    academic_class, _ = AcademicClass.objects.get_or_create(
        name="Phase 6 Notice Management E2E Class",
        defaults={
            'course': course,
            'subject': subject,
            'session': session,
            'staff': staff_obj,
            'description': 'Class for testing Phase 6 Notice features'
        }
    )

    # Enroll studentone
    student_user = CustomUser.objects.get(email="studentone@student.com")
    student_obj = student_user.student
    ClassEnrollment.objects.get_or_create(
        academic_class=academic_class,
        student=student_obj,
        defaults={'is_active': True}
    )

    # Faculty accesses workspace with Tab 4 Notices
    ws_url = reverse('staff_class_workspace', kwargs={'class_id': academic_class.id})
    res = client.get(ws_url)
    assert res.status_code == 200, f"staff_class_workspace failed: {res.status_code}"
    assert b"id=\"notices\"" in res.content, "Notices tab missing in faculty workspace"
    print(f"[PASS] Faculty accessed workspace for '{academic_class.name}' with Notices tab -> 200 OK")

    # Faculty opens create notice page
    create_notice_url = reverse('staff_create_class_notice', kwargs={'class_id': academic_class.id})
    res = client.get(create_notice_url)
    assert res.status_code == 200, f"staff_create_class_notice GET failed: {res.status_code}"
    print("[PASS] Faculty accessed create class notice page -> 200 OK")

    # Faculty creates class notice via POST
    class_notice_data = {
        "title": "Midterm Lab Examination Instructions",
        "content": "Please review binary trees and hash maps before Thursday lab session.",
        "is_pinned": True,
    }
    res = client.post(create_notice_url, class_notice_data)
    assert res.status_code == 302, f"staff_create_class_notice POST failed: {res.status_code}"
    class_notice = Notice.objects.filter(title="Midterm Lab Examination Instructions").first()
    assert class_notice is not None, "Class notice was not saved in DB"
    assert class_notice.scope == "CLASS", f"Expected CLASS scope, got {class_notice.scope}"
    assert class_notice.academic_class == academic_class, "Notice must belong to academic_class"
    assert class_notice.created_by == staff_user, "Notice created_by must be staff_user"
    print(f"[PASS] Faculty posted class notice: '{class_notice.title}' (Scope: CLASS)")

    # Verify notice rendered in workspace
    res = client.get(ws_url)
    assert b"Midterm Lab Examination Instructions" in res.content, "Class notice not found in workspace"
    print("[PASS] Class notice confirmed displayed in faculty workspace Tab 4")

    # Faculty edits class notice
    edit_class_notice_url = reverse('staff_edit_class_notice', kwargs={'notice_id': class_notice.id})
    edit_post_data = {
        "title": "Midterm Lab Examination Instructions (Updated)",
        "content": "Updated instructions: Calculators will be permitted.",
        "is_pinned": True,
    }
    res = client.post(edit_class_notice_url, edit_post_data)
    assert res.status_code == 302, f"staff_edit_class_notice POST failed: {res.status_code}"
    class_notice.refresh_from_db()
    assert class_notice.title == "Midterm Lab Examination Instructions (Updated)"
    print(f"[PASS] Faculty updated class notice: '{class_notice.title}'")

    # Faculty views college notices on dashboard
    res = client.get(reverse('staff_home'))
    assert res.status_code == 200
    assert b"College Notices &amp; Announcements" in res.content or b"College Notices & Announcements" in res.content
    print("[PASS] Faculty dashboard displays College Notices & Announcements card -> 200 OK")

    client.logout()

    # 5. Student Read-Only Workflow
    print("\n--- Testing Student Read-Only Notice Workflow ---")
    student_logged = client.login(username="studentone@student.com", password="studentone")
    assert student_logged, "Student login failed"

    # Student home displays college notices
    res = client.get(reverse('student_home'))
    assert res.status_code == 200
    assert b"College Notices &amp; Announcements" in res.content or b"College Notices & Announcements" in res.content
    print("[PASS] Student dashboard displays College Notices card -> 200 OK")

    # Student views class workspace with Notices Tab
    student_ws_url = reverse('student_class_workspace', kwargs={'class_id': academic_class.id})
    res = client.get(student_ws_url)
    assert res.status_code == 200
    assert b"Midterm Lab Examination Instructions" in res.content, "Student does not see class notice in workspace"
    assert b"staff_edit_class_notice" not in res.content, "Student must NOT see edit controls"
    assert b"staff_delete_class_notice" not in res.content, "Student must NOT see delete controls"
    print("[PASS] Student sees class notice in workspace; edit/delete controls absent (Read-Only verified)")

    # Student opens notice detail view
    detail_url = reverse('view_notice_detail', kwargs={'notice_id': class_notice.id})
    res = client.get(detail_url)
    assert res.status_code == 200
    assert b"Midterm Lab Examination Instructions (Updated)" in res.content
    print(f"[PASS] Student viewed class notice detail page -> 200 OK")

    # Student opens college notice detail view
    college_detail_url = reverse('view_notice_detail', kwargs={'notice_id': college_notice.id})
    res = client.get(college_detail_url)
    assert res.status_code == 200
    assert b"Convocation" in res.content
    print("[PASS] Student viewed college notice detail page -> 200 OK")

    # Student blocked from creating class notice
    res = client.get(create_notice_url)
    assert res.status_code == 302, f"Student should be redirected, got {res.status_code}"
    print("[PASS] Security Guard: Student blocked from accessing staff notice creation -> 302 Redirect")

    # Student blocked from POST create notice
    res = client.post(create_notice_url, {"title": "Exploit Notice", "content": "Bad"})
    assert res.status_code == 302
    assert not Notice.objects.filter(title="Exploit Notice").exists(), "Student must NOT create notice"
    print("[PASS] Security Guard: Student POST to notice creation rejected -> No notice created")

    # Student blocked from POST edit notice
    res = client.post(edit_class_notice_url, {"title": "Hacked Title", "content": "Hacked"})
    assert res.status_code == 302
    class_notice.refresh_from_db()
    assert class_notice.title != "Hacked Title", "Student must NOT edit notice"
    print("[PASS] Security Guard: Student POST to notice edit rejected -> Notice unmodified")

    # Student blocked from POST delete notice
    res = client.post(reverse('staff_delete_class_notice', kwargs={'notice_id': class_notice.id}))
    assert res.status_code == 302
    assert Notice.objects.filter(id=class_notice.id).exists(), "Student must NOT delete notice"
    print("[PASS] Security Guard: Student POST to notice delete rejected -> Notice preserved")

    client.logout()

    # 6. Security & Object-Level Access Isolation
    print("\n--- Testing Security, Isolation & Attachment Guards ---")

    # Unenrolled student blocked from viewing class notice
    # Create an unenrolled student
    unenrolled_user, _ = CustomUser.objects.get_or_create(
        email="unenrolled_phase6@test.com",
        defaults={'user_type': '3', 'first_name': 'Unenrolled', 'last_name': 'Student'}
    )
    if not hasattr(unenrolled_user, 'student'):
        Student.objects.create(admin=unenrolled_user, course=course, session=session)
    unenrolled_user.set_password("pass123")
    unenrolled_user.save()

    client.login(username="unenrolled_phase6@test.com", password="pass123")
    res = client.get(detail_url)
    assert res.status_code == 302, f"Unenrolled student should be redirected, got {res.status_code}"
    print("[PASS] Security Guard: Unenrolled student blocked from class notice detail -> 302 Redirect")
    client.logout()

    # Faculty 2 blocked from editing Faculty 1's class notice
    faculty2_user, _ = CustomUser.objects.get_or_create(
        email="faculty2_phase6@test.com",
        defaults={'user_type': '2', 'first_name': 'Faculty', 'last_name': 'Two'}
    )
    if not hasattr(faculty2_user, 'staff'):
        Staff.objects.create(admin=faculty2_user, course=course)
    faculty2_user.set_password("pass123")
    faculty2_user.save()

    client.login(username="faculty2_phase6@test.com", password="pass123")
    res = client.get(edit_class_notice_url)
    assert res.status_code == 302, f"Faculty 2 should be blocked from editing Class 1 notice, got {res.status_code}"
    print("[PASS] Security Guard: Faculty 2 blocked from editing Class 1 notice -> 302 Redirect")

    # Faculty blocked from creating college notices
    res = client.get(reverse('admin_create_notice'))
    assert res.status_code == 302, f"Faculty should be blocked from admin notice creation, got {res.status_code}"
    print("[PASS] Security Guard: Faculty blocked from creating college notices -> 302 Redirect")
    client.logout()

    # 7. File Attachment Upload & Secure Download
    print("\n--- Testing File Attachment Validation & Secure Download ---")
    client.login(username="staffone@staff.com", password="staffone")

    pdf_file = SimpleUploadedFile("reading_materials.pdf", b"%PDF-1.4 E2E Phase 6 content", content_type="application/pdf")
    notice_with_file = Notice.objects.create(
        title="Class Reading Materials (PDF)",
        content="Download the attached reading materials.",
        scope="CLASS",
        academic_class=academic_class,
        created_by=staff_user,
        attachment=pdf_file,
    )
    download_url = reverse('download_notice_attachment', kwargs={'notice_id': notice_with_file.id})

    # Faculty owner can download
    res = client.get(download_url)
    assert res.status_code == 200, f"Faculty download failed: {res.status_code}"
    assert "attachment" in res["Content-Disposition"]
    res.close()
    print("[PASS] Faculty owner successfully downloaded notice attachment -> 200 OK")
    client.logout()

    # Enrolled student can download
    client.login(username="studentone@student.com", password="studentone")
    res = client.get(download_url)
    assert res.status_code == 200, f"Student download failed: {res.status_code}"
    assert "attachment" in res["Content-Disposition"]
    res.close()
    print("[PASS] Enrolled student successfully downloaded notice attachment -> 200 OK")

    # Unenrolled student blocked from download
    client.login(username="unenrolled_phase6@test.com", password="pass123")
    res = client.get(download_url)
    assert res.status_code == 302, f"Unenrolled student download should be blocked, got {res.status_code}"
    print("[PASS] Security Guard: Unenrolled student blocked from downloading class attachment -> 302 Redirect")
    client.logout()

    # Clean up test notice attachment
    if notice_with_file.attachment and os.path.exists(notice_with_file.attachment.path):
        notice_with_file.attachment.delete(save=False)
    notice_with_file.delete()

    # Faculty deletes test class notice via POST
    client.login(username="staffone@staff.com", password="staffone")
    del_class_url = reverse('staff_delete_class_notice', kwargs={'notice_id': class_notice.id})
    res = client.post(del_class_url)
    assert res.status_code == 302
    assert not Notice.objects.filter(id=class_notice.id).exists(), "Class notice must be deleted"
    print("[PASS] Faculty safely deleted class notice via POST")
    client.logout()

    # Admin deletes test college notice via POST
    client.login(username="admin@admin.com", password="admin")
    del_college_url = reverse('admin_delete_notice', kwargs={'notice_id': college_notice.id})
    res = client.post(del_college_url)
    assert res.status_code == 302
    assert not Notice.objects.filter(id=college_notice.id).exists(), "College notice must be deleted"
    print("[PASS] Admin safely deleted college notice via POST")
    client.logout()

    # 8. Database Integrity
    print("\n--- Verifying Database Integrity ---")
    custom_users_count = CustomUser.objects.count()
    courses_count = Course.objects.count()
    subjects_count = Subject.objects.count()
    sessions_count = Session.objects.count()
    classes_count = AcademicClass.objects.count()
    enrollments_count = ClassEnrollment.objects.count()

    print(f"Total CustomUsers: {custom_users_count} (expected >= 8)")
    print(f"Total Courses: {courses_count} (expected >= 7)")
    print(f"Total Subjects: {subjects_count} (expected >= 5)")
    print(f"Total Sessions: {sessions_count} (expected >= 1)")
    print(f"Total Academic Classes: {classes_count} (expected >= 1)")
    print(f"Total Class Enrollments: {enrollments_count} (expected >= 1)")

    assert custom_users_count >= 8, f"CustomUsers count too low: {custom_users_count}"
    assert courses_count >= 7, f"Courses count too low: {courses_count}"
    assert subjects_count >= 5, f"Subjects count too low: {subjects_count}"
    assert sessions_count >= 1, f"Sessions count too low: {sessions_count}"
    assert classes_count >= 1, f"AcademicClasses count too low: {classes_count}"
    assert enrollments_count >= 1, f"Enrollments count too low: {enrollments_count}"

    print("\n" + "=" * 65)
    print("ALL PHASE 6 SUITE TESTS PASSED WITH 100% SUCCESS!")
    print("=" * 65)


if __name__ == "__main__":
    run_tests()

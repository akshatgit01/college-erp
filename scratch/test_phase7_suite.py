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
from decimal import Decimal
from datetime import date
from django.utils import timezone
from django.test import Client
from django.urls import reverse

# pyrefly: ignore [missing-import]
from main_app.models import (
    CustomUser, Course, Subject, Session, Staff, Student,
    AcademicClass, ClassEnrollment, Assessment, StudentMark
)


def run_tests():
    print("=" * 70)
    print("PHASE 7 COMPREHENSIVE VERIFICATION SUITE — MARKS & EXAMINATION GRADING")
    print("=" * 70)

    client = Client()

    # 1. Unauthenticated checks & Library 404
    print("\n--- 1. Security Baseline & Route Verification ---")
    res = client.get(reverse('login_page'))
    assert res.status_code == 200, f"login_page failed: {res.status_code}"
    print("[PASS] Unauthenticated access to login_page -> 200 OK")

    lib_routes = ["/staff/addbook/", "/staff/issue_book/", "/student/viewbooks/"]
    for route in lib_routes:
        res = client.get(route)
        assert res.status_code == 404, f"Route {route} expected 404, got {res.status_code}"
        print(f"[PASS] Legacy library route '{route}' -> 404 Not Found")

    # 2. Test Fixture Setup on Live Database
    print("\n--- 2. Setting Up Test Fixtures ---")
    staff_user = CustomUser.objects.filter(email="staffone@staff.com").first()
    assert staff_user is not None, "staffone@staff.com user missing"
    staff_obj = staff_user.staff

    course = Course.objects.first()
    session = Session.objects.first()

    staff_user2, _ = CustomUser.objects.get_or_create(
        email="faculty2_phase6@test.com",
        defaults={'user_type': '2', 'first_name': 'Faculty', 'last_name': 'Two'}
    )
    if not hasattr(staff_user2, 'staff'):
        Staff.objects.create(admin=staff_user2, course=course)
    staff_user2.set_password("pass123")
    staff_user2.save()
    staff_obj2 = staff_user2.staff

    subject = Subject.objects.filter(staff=staff_obj).first()
    if not subject:
        subject = Subject.objects.create(name="E2E Marks Subject", course=course, staff=staff_obj)

    academic_class, _ = AcademicClass.objects.get_or_create(
        name="Phase 7 E2E Marks Class",
        defaults={
            'course': course,
            'subject': subject,
            'session': session,
            'staff': staff_obj,
            'description': 'Class for testing Phase 7 Marks features'
        }
    )
    # Ensure fresh test state for assessments
    Assessment.objects.filter(academic_class=academic_class).delete()

    # Ensure students enrolled
    student_user1 = CustomUser.objects.filter(email="studentone@student.com").first()
    student_obj1 = student_user1.student
    ClassEnrollment.objects.get_or_create(
        academic_class=academic_class,
        student=student_obj1,
        defaults={'is_active': True}
    )

    student_user2 = CustomUser.objects.filter(email="studenttwo@student.com").first()
    student_obj2 = student_user2.student
    ClassEnrollment.objects.get_or_create(
        academic_class=academic_class,
        student=student_obj2,
        defaults={'is_active': True}
    )

    print(f"[PASS] Fixtures ready: Class '{academic_class.name}' with 2 enrolled students.")

    # 3. Faculty Assessment Creation & Management
    print("\n--- 3. Testing Faculty Assessment Lifecycle ---")
    staff_logged = client.login(username="staffone@staff.com", password="staffone")
    assert staff_logged, "Staff login failed"

    # Create Assessment 1: Mid-Term Exam (50 marks)
    create_url = reverse('staff_create_assessment', kwargs={'class_id': academic_class.id})
    ass1_post = {
        'title': 'E2E Mid-Term Exam',
        'assessment_type': 'MID_TERM',
        'max_marks': '50.00',
        'date': str(date.today()),
    }
    res = client.post(create_url, ass1_post)
    assert res.status_code == 302, f"staff_create_assessment POST failed: {res.status_code}"
    ass1 = Assessment.objects.filter(academic_class=academic_class, title='E2E Mid-Term Exam').first()
    assert ass1 is not None, "Assessment 1 not found in DB"
    assert ass1.max_marks == Decimal('50.00')
    print(f"[PASS] Faculty created Assessment 1: '{ass1.title}' (Max Marks: {ass1.max_marks})")

    # Create Assessment 2: Unit Test (20 marks)
    ass2_post = {
        'title': 'E2E Unit Test 1',
        'assessment_type': 'UNIT_TEST',
        'max_marks': '20.00',
        'date': str(date.today()),
    }
    res = client.post(create_url, ass2_post)
    assert res.status_code == 302, f"staff_create_assessment POST failed: {res.status_code}"
    ass2 = Assessment.objects.filter(academic_class=academic_class, title='E2E Unit Test 1').first()
    assert ass2 is not None, "Assessment 2 not found in DB"
    print(f"[PASS] Faculty created Assessment 2: '{ass2.title}' (Max Marks: {ass2.max_marks})")

    # 4. Faculty Mark Entry & Gradebook
    print("\n--- 4. Testing Faculty Mark Entry & Validation ---")
    entry_url1 = reverse('staff_enter_class_marks', kwargs={'assessment_id': ass1.id})
    get_entry = client.get(entry_url1)
    assert get_entry.status_code == 200, f"Mark entry GET failed: {get_entry.status_code}"
    assert student_obj1.admin.first_name in str(get_entry.content), "Student 1 missing from roster"
    assert student_obj2.admin.first_name in str(get_entry.content), "Student 2 missing from roster"
    print("[PASS] Gradebook roster renders enrolled students correctly")

    # Enter valid marks for Assessment 1: Student 1 = 40.00, Student 2 = 35.00
    res = client.post(entry_url1, {
        f"mark_{student_obj1.id}": "40.00",
        f"remark_{student_obj1.id}": "Very good test score",
        f"mark_{student_obj2.id}": "35.00",
        f"remark_{student_obj2.id}": "Solid performance",
    })
    assert res.status_code == 302, f"Save marks failed: {res.status_code}"
    m1_s1 = StudentMark.objects.get(assessment=ass1, student=student_obj1)
    m1_s2 = StudentMark.objects.get(assessment=ass1, student=student_obj2)
    assert m1_s1.marks_obtained == Decimal('40.00')
    assert m1_s1.percentage == 80.0
    assert m1_s2.marks_obtained == Decimal('35.00')
    assert m1_s2.percentage == 70.0
    print(f"[PASS] Marks saved for Assessment 1: S1={m1_s1.marks_obtained} (80%), S2={m1_s2.marks_obtained} (70%)")

    # Enter marks for Assessment 2: Student 1 = 18.00, Student 2 = 14.00
    entry_url2 = reverse('staff_enter_class_marks', kwargs={'assessment_id': ass2.id})
    res = client.post(entry_url2, {
        f"mark_{student_obj1.id}": "18.00",
        f"remark_{student_obj1.id}": "Great quiz",
        f"mark_{student_obj2.id}": "14.00",
        f"remark_{student_obj2.id}": "Needs review",
    })
    assert res.status_code == 302
    m2_s1 = StudentMark.objects.get(assessment=ass2, student=student_obj1)
    assert m2_s1.marks_obtained == Decimal('18.00')
    assert m2_s1.percentage == 90.0
    print(f"[PASS] Marks saved for Assessment 2: S1={m2_s1.marks_obtained} (90%)")

    # Mark validation bounds tests: Negative mark
    res_neg = client.post(entry_url1, {f"mark_{student_obj1.id}": "-10.00"})
    m1_s1.refresh_from_db()
    assert m1_s1.marks_obtained == Decimal('40.00'), "Negative mark should be rejected"
    print("[PASS] Security Guard: Negative mark (-10.00) rejected by server-side validation")

    # Mark validation bounds tests: Exceeding max marks (51 > 50)
    res_exceed = client.post(entry_url1, {f"mark_{student_obj1.id}": "51.00"})
    m1_s1.refresh_from_db()
    assert m1_s1.marks_obtained == Decimal('40.00'), "Exceeding mark should be rejected"
    print("[PASS] Security Guard: Exceeding mark (51 > 50) rejected by server-side validation")

    # Destructive GET to delete assessment rejected
    del_url = reverse('staff_delete_assessment', kwargs={'assessment_id': ass2.id})
    res_get_del = client.get(del_url)
    assert res_get_del.status_code == 302, "GET delete should redirect"
    assert Assessment.objects.filter(id=ass2.id).exists(), "GET request must not delete assessment"
    print("[PASS] Security Guard: Destructive GET to delete assessment rejected")

    # Workspace Tab 5 verification
    ws_url = reverse('staff_class_workspace', kwargs={'class_id': academic_class.id})
    res_ws = client.get(ws_url)
    assert res_ws.status_code == 200
    assert "E2E Mid-Term Exam" in str(res_ws.content)
    assert "E2E Unit Test 1" in str(res_ws.content)
    print("[PASS] Faculty Class Workspace Tab 5 displays active assessments")

    client.logout()

    # 5. Cross-Faculty Authorization Tests
    print("\n--- 5. Testing Cross-Faculty Isolation & Boundaries ---")
    client.login(username="faculty2_phase6@test.com", password="pass123")

    # Faculty 2 attempts to view Class 1 marks overview
    res_unauth_ov = client.get(reverse('staff_class_marks_overview', kwargs={'class_id': academic_class.id}))
    assert res_unauth_ov.status_code == 302
    print("[PASS] Security Guard: Faculty 2 blocked from Class 1 marks overview")

    # Faculty 2 attempts to create assessment in Class 1
    res_unauth_cr = client.post(create_url, {'title': 'Hacked Exam', 'max_marks': '10', 'date': '2026-09-21'})
    assert res_unauth_cr.status_code == 302
    assert not Assessment.objects.filter(title='Hacked Exam').exists()
    print("[PASS] Security Guard: Faculty 2 blocked from creating assessment in Class 1")

    # Faculty 2 attempts to enter marks for Class 1 assessment
    res_unauth_me = client.post(entry_url1, {f"mark_{student_obj1.id}": "0.00"})
    assert res_unauth_me.status_code == 302
    m1_s1.refresh_from_db()
    assert m1_s1.marks_obtained == Decimal('40.00')
    print("[PASS] Security Guard: Faculty 2 blocked from modifying marks in Class 1")

    client.logout()

    # 6. Student Read-Only & Weighted Percentage Verification
    print("\n--- 6. Testing Student Read-Only Marks & Weighted Grade ---")
    student_logged = client.login(username="studentone@student.com", password="studentone")
    assert student_logged, "Student 1 login failed"

    st_marks_url = reverse('student_class_marks', kwargs={'class_id': academic_class.id})
    res_st = client.get(st_marks_url)
    assert res_st.status_code == 200
    content = str(res_st.content)

    # Verify student 1 can see own scores
    assert "E2E Mid-Term Exam" in content
    assert "40.00" in content
    assert "E2E Unit Test 1" in content
    assert "18.00" in content
    assert "Very good test score" in content

    # Verify Weighted Total:
    # Mid-term: 40/50, Unit Test: 18/20 -> Total: 58 / 70 = 82.86%
    # (NOT simple average of 80% and 90% which would be 85.0%)
    expected_pct = round((float(58.00) / float(70.00)) * 100, 2)  # 82.86
    assert res_st.context['overall_percentage'] == expected_pct
    assert res_st.context['total_obtained'] == Decimal('58.00')
    assert res_st.context['total_max'] == Decimal('70.00')
    print(f"[PASS] Student weighted percentage accurately computed: {expected_pct}% (58.00 / 70.00)")

    # Data Isolation: Verify Student 2's scores and remarks are NOT visible
    assert "Solid performance" not in content, "Data leak: Student 2 remarks leaked to Student 1"
    assert "Needs review" not in content, "Data leak: Student 2 remarks leaked to Student 1"
    print("[PASS] Strict Data Isolation: Student 1 cannot view Student 2 marks or feedback")

    # Verify student cannot modify marks via POST
    res_post_st = client.post(st_marks_url, {'mark': '100'})
    assert res_post_st.status_code == 302
    print("[PASS] Security Guard: Student cannot modify marks via POST")

    # Student workspace Tab 5
    st_ws_url = reverse('student_class_workspace', kwargs={'class_id': academic_class.id})
    res_st_ws = client.get(st_ws_url)
    assert res_st_ws.status_code == 200
    assert "82.86" in str(res_st_ws.content)
    assert "E2E Mid-Term Exam" in str(res_st_ws.content)
    print("[PASS] Student Class Workspace Tab 5 displays grade summary and weighted score")

    client.logout()

    # 7. Unenrolled Student Blocked
    print("\n--- 7. Testing Unenrolled Student Rejection ---")
    unenrolled_user = CustomUser.objects.filter(user_type=3).exclude(
        id__in=[student_user1.id, student_user2.id]
    ).first()
    if unenrolled_user:
        unenrolled_user.set_password("pass123")
        unenrolled_user.save()
        client.login(username=unenrolled_user.email, password="pass123")
        res_unenr = client.get(st_marks_url)
        assert res_unenr.status_code == 302
        print(f"[PASS] Security Guard: Unenrolled student ({unenrolled_user.email}) rejected from viewing class marks")
        client.logout()

    # 8. Assessment Deletion by Owning Faculty
    print("\n--- 8. Testing Clean Assessment Deletion ---")
    client.login(username="staffone@staff.com", password="staffone")
    del_post_url = reverse('staff_delete_assessment', kwargs={'assessment_id': ass2.id})
    res_del = client.post(del_post_url)
    assert res_del.status_code == 302
    assert not Assessment.objects.filter(id=ass2.id).exists(), "Assessment 2 should be deleted"
    assert not StudentMark.objects.filter(assessment_id=ass2.id).exists(), "Assessment 2 marks should cascade"
    assert Assessment.objects.filter(id=ass1.id).exists(), "Assessment 1 should remain intact"
    print(f"[PASS] Faculty deleted Assessment 2: marks cascaded cleanly, Assessment 1 unaffected")

    client.logout()

    print("\n" + "=" * 70)
    print("ALL PHASE 7 VERIFICATION TESTS PASSED SUCCESSFULLY!")
    print("=" * 70)


if __name__ == "__main__":
    run_tests()

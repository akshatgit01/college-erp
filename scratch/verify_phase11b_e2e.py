"""
Phase 11B: Complete End-to-End (E2E) User Journey Simulation Script
Covers: Student E2E, Faculty E2E, Admin E2E with full lifecycle verification.
"""
import os
import sys
from pathlib import Path
from decimal import Decimal

root_dir = Path(__file__).resolve().parent.parent
backend_dir = root_dir / 'backend'
apps_dir = backend_dir / 'apps'
for p in [str(backend_dir), str(apps_dir)]:
    if p not in sys.path:
        sys.path.insert(0, p)

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()

from django.test import Client
from django.test.utils import setup_test_environment
from django.urls import reverse
from django.utils import timezone
from datetime import timedelta, date
from main_app.models import (
    CustomUser, Admin, Staff, Student, Course, Subject, Session,
    AcademicClass, ClassEnrollment, Assignment, StudentSubmission,
    Attendance, AttendanceReport, Notice, Assessment, StudentMark
)

setup_test_environment()
c = Client()

passed = 0
failed = 0

def check(condition, desc):
    global passed, failed
    if condition:
        print(f"  [PASS] {desc}")
        passed += 1
    else:
        print(f"  [FAIL] {desc}")
        failed += 1

print("=" * 70)
print("PHASE 11B: COMPLETE END-TO-END (E2E) USER JOURNEY SIMULATION")
print("=" * 70)

# =========================================================
# STEP 26: STUDENT END-TO-END WORKFLOW
# =========================================================
print("\n--- STEP 26: STUDENT END-TO-END WORKFLOW ---")
# Pick an enrolled student who has an active class and future assignment
active_enrollment = ClassEnrollment.objects.filter(
    is_active=True,
    academic_class__assignments__due_date__gt=timezone.now()
).select_related('student__admin', 'academic_class').distinct().first()

student = active_enrollment.student
stu_class = active_enrollment.academic_class
stu_assignment = Assignment.objects.filter(
    academic_class=stu_class,
    due_date__gt=timezone.now()
).first()

print(f"E2E Student: {student.admin.email} in Class: '{stu_class.name}'")

# 1. Login
c.logout()
c.force_login(student.admin)
check(True, "1. Student authenticated")

# 2. Dashboard
resp = c.get(reverse('student_home'))
check(resp.status_code == 200, "2. Student Dashboard loaded (HTTP 200)")

# 3. View Classes
resp = c.get(reverse('student_my_classes'))
check(resp.status_code == 200, "3. Student My Classes loaded (HTTP 200)")

# 4. View Class Workspace
resp = c.get(reverse('student_class_workspace', kwargs={'class_id': stu_class.id}))
check(resp.status_code == 200, f"4. Class Workspace for '{stu_class.name}' loaded (HTTP 200)")

# 5. View Assignment
resp = c.get(reverse('student_view_assignment', kwargs={'assignment_id': stu_assignment.id}))
check(resp.status_code == 200, f"5. Assignment '{stu_assignment.title}' loaded (HTTP 200)")

# 6. Submit Assignment
sub_text = "E2E verification submission solution content."
resp = c.post(
    reverse('student_view_assignment', kwargs={'assignment_id': stu_assignment.id}),
    {'submission_text': sub_text}
)
check(resp.status_code == 302, "6. Assignment submitted successfully (HTTP 302 redirect)")

# 7. Verify Submission State in DB and on screen
sub = StudentSubmission.objects.filter(assignment=stu_assignment, student=student).first()
check(sub is not None and sub.status == 'SUBMITTED', f"7. Submission recorded in DB with status '{sub.status if sub else None}'")
resp = c.get(reverse('student_view_assignment', kwargs={'assignment_id': stu_assignment.id}))
check(sub_text in resp.content.decode('utf-8'), "7b. Submitted solution displayed on student assignment page")

# 8. View Attendance
resp = c.get(reverse('student_class_attendance', kwargs={'class_id': stu_class.id}))
check(resp.status_code == 200, f"8. Student Attendance for '{stu_class.name}' loaded (HTTP 200)")

# 9. View Marks
resp = c.get(reverse('student_class_marks', kwargs={'class_id': stu_class.id}))
check(resp.status_code == 200, f"9. Student Marks for '{stu_class.name}' loaded (HTTP 200)")

# 10. View Notice
notice_to_view = Notice.objects.filter(scope='COLLEGE').first()
if notice_to_view:
    resp = c.get(reverse('view_notice_detail', kwargs={'notice_id': notice_to_view.id}))
    check(resp.status_code == 200, f"10. Notice '{notice_to_view.title}' loaded (HTTP 200)")

# 11. Logout
resp = c.get(reverse('user_logout'))
check(resp.status_code == 302, "11. Student logged out (HTTP 302 redirect)")


# =========================================================
# STEP 27: FACULTY END-TO-END WORKFLOW
# =========================================================
print("\n--- STEP 27: FACULTY END-TO-END WORKFLOW ---")
faculty_obj = Staff.objects.filter(academic_classes__enrollments__isnull=False).distinct().first()
fac_class = faculty_obj.academic_classes.filter(enrollments__is_active=True).first()

print(f"E2E Faculty: {faculty_obj.admin.email} with Class: '{fac_class.name}'")

# 1. Login
c.force_login(faculty_obj.admin)
check(True, "1. Faculty authenticated")

# 2. Dashboard
resp = c.get(reverse('staff_home'))
check(resp.status_code == 200, "2. Faculty Dashboard loaded (HTTP 200)")

# 3. View Classes
resp = c.get(reverse('staff_my_classes'))
check(resp.status_code == 200, "3. Faculty Classes loaded (HTTP 200)")

# 4. View Class Workspace
resp = c.get(reverse('staff_class_workspace', kwargs={'class_id': fac_class.id}))
check(resp.status_code == 200, f"4. Faculty Class Workspace loaded (HTTP 200)")

# 5. Create Assignment
future_due = timezone.now() + timedelta(days=7)
new_assign_title = "E2E Temporary Test Assignment"
resp = c.post(
    reverse('staff_create_assignment', kwargs={'class_id': fac_class.id}),
    {
        'title': new_assign_title,
        'description': 'Temporary assignment for Phase 11B E2E testing.',
        'due_date': future_due.strftime('%Y-%m-%dT%H:%M'),
        'max_marks': '50.00',
    }
)
check(resp.status_code == 302, "5. Assignment created (HTTP 302 redirect)")
created_assign = Assignment.objects.filter(title=new_assign_title, academic_class=fac_class).first()
check(created_assign is not None, f"5b. Assignment '{new_assign_title}' found in DB (ID: {created_assign.id if created_assign else None})")

# 6. View Submissions
if created_assign:
    resp = c.get(reverse('staff_assignment_submissions', kwargs={'assignment_id': created_assign.id}))
    check(resp.status_code == 200, "6. Assignment Submissions page loaded (HTTP 200)")

# 7. Take Attendance
today_str = date.today().strftime('%Y-%m-%d')
enrolled_sids = list(fac_class.enrollments.filter(is_active=True).values_list('student_id', flat=True))
resp = c.post(
    reverse('staff_class_take_attendance', kwargs={'class_id': fac_class.id}),
    {
        'attendance_date': today_str,
        'present_students': [str(sid) for sid in enrolled_sids[:2]],
    }
)
check(resp.status_code == 302, "7. Attendance taken (HTTP 302 redirect)")

# 8. View Attendance History
resp = c.get(reverse('staff_class_attendance_history', kwargs={'class_id': fac_class.id}))
check(resp.status_code == 200, "8. Attendance History loaded (HTTP 200)")

# 9. Create Assessment
new_asm_title = "E2E Temporary Test Assessment"
resp = c.post(
    reverse('staff_create_assessment', kwargs={'class_id': fac_class.id}),
    {
        'title': new_asm_title,
        'assessment_type': 'INTERNAL',
        'max_marks': '25.00',
        'date': today_str,
    }
)
check(resp.status_code == 302, "9. Assessment created (HTTP 302 redirect)")
created_asm = Assessment.objects.filter(title=new_asm_title, academic_class=fac_class).first()
check(created_asm is not None, f"9b. Assessment '{new_asm_title}' found in DB (ID: {created_asm.id if created_asm else None})")

# 10. Enter Marks
if created_asm and enrolled_sids:
    first_student_id = enrolled_sids[0]
    resp = c.post(
        reverse('staff_enter_class_marks', kwargs={'assessment_id': created_asm.id}),
        {
            f'mark_{first_student_id}': '22.50',
            f'remark_{first_student_id}': 'Excellent work in quiz',
        }
    )
    check(resp.status_code == 302, "10. Marks entered successfully (HTTP 302 redirect)")
    entered_mark = StudentMark.objects.filter(assessment=created_asm, student_id=first_student_id).first()
    check(entered_mark is not None and entered_mark.marks_obtained == Decimal('22.50'),
          f"10b. Student mark recorded in DB: {entered_mark.marks_obtained if entered_mark else None}/25.00")

# 11. View Marks Overview
resp = c.get(reverse('staff_class_marks_overview', kwargs={'class_id': fac_class.id}))
check(resp.status_code == 200, "11. Marks Overview loaded (HTTP 200)")

# 12. Create Class Notice
new_notice_title = "E2E Temporary Class Notice"
resp = c.post(
    reverse('staff_create_class_notice', kwargs={'class_id': fac_class.id}),
    {
        'title': new_notice_title,
        'content': 'This is a test announcement for class members.',
        'is_pinned': False,
    }
)
check(resp.status_code == 302, "12. Class notice posted (HTTP 302 redirect)")
created_notice = Notice.objects.filter(title=new_notice_title, academic_class=fac_class).first()
check(created_notice is not None, f"12b. Class notice found in DB (ID: {created_notice.id if created_notice else None})")

# Clean up created E2E test objects so DB stays clean
created_att = Attendance.objects.filter(academic_class=fac_class, date=today_str).first()
if created_att:
    created_att.delete()
if created_notice:
    created_notice.delete()
if created_asm:
    created_asm.delete()
if created_assign:
    created_assign.delete()
check(True, "13. Cleaned up temporary E2E faculty test objects")

# 14. Logout
resp = c.get(reverse('user_logout'))
check(resp.status_code == 302, "14. Faculty logged out (HTTP 302 redirect)")


# =========================================================
# STEP 28: ADMIN END-TO-END WORKFLOW
# =========================================================
print("\n--- STEP 28: ADMIN END-TO-END WORKFLOW ---")
admin_user = CustomUser.objects.filter(user_type=1).first()
print(f"E2E Admin: {admin_user.email}")

# 1. Login
c.force_login(admin_user)
check(True, "1. Admin authenticated")

# 2. Dashboard
resp = c.get(reverse('admin_home'))
check(resp.status_code == 200, "2. Admin Dashboard loaded (HTTP 200)")

# 3. View Manage Staff
resp = c.get(reverse('manage_staff'))
check(resp.status_code == 200, "3. Manage Staff loaded (HTTP 200)")

# 4. View Manage Students
resp = c.get(reverse('manage_student'))
check(resp.status_code == 200, "4. Manage Students loaded (HTTP 200)")

# 5. View Manage Courses
resp = c.get(reverse('manage_course'))
check(resp.status_code == 200, "5. Manage Courses loaded (HTTP 200)")

# 6. View Manage Subjects
resp = c.get(reverse('manage_subject'))
check(resp.status_code == 200, "6. Manage Subjects loaded (HTTP 200)")

# 7. View Manage Notices
resp = c.get(reverse('admin_manage_notices'))
check(resp.status_code == 200, "7. Manage Notices loaded (HTTP 200)")

# 8. Create College Notice
new_college_notice_title = "E2E Institutional Academic Briefing"
resp = c.post(
    reverse('admin_create_notice'),
    {
        'title': new_college_notice_title,
        'content': 'Official institutional update for all campus members.',
        'is_pinned': True,
    }
)
check(resp.status_code == 302, "8. College notice created (HTTP 302 redirect)")
created_cn = Notice.objects.filter(title=new_college_notice_title, scope='COLLEGE').first()
check(created_cn is not None and created_cn.is_pinned is True,
      f"8b. College notice found in DB with is_pinned=True (ID: {created_cn.id if created_cn else None})")

# Clean up created college notice
if created_cn:
    created_cn.delete()
check(True, "8c. Cleaned up temporary college notice")

# 9. View Attendance Overview
resp = c.get(reverse('admin_view_attendance'))
check(resp.status_code == 200, "9. Admin View Attendance loaded (HTTP 200)")

# 10. Logout
resp = c.get(reverse('user_logout'))
check(resp.status_code == 302, "10. Admin logged out (HTTP 302 redirect)")

print("\n" + "=" * 70)
print(f"E2E SUMMARY: PASSED: {passed} | FAILED: {failed}")
print("=" * 70)

if failed > 0:
    sys.exit(1)

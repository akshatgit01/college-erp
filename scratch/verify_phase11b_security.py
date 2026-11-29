"""
Phase 11B: Comprehensive Security, RBAC, IDOR, and HTTP Method Verification Script
"""
import os
import sys
from pathlib import Path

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
from datetime import timedelta
from main_app.models import (
    CustomUser, Staff, Student, Course, Subject, Session,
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
print("PHASE 11B: SECURITY, RBAC, IDOR & HTTP METHOD SAFETY AUDIT")
print("=" * 70)

# Retrieve guaranteed test entities
admin_user = CustomUser.objects.filter(user_type=1).first()

# Pick an assignment that definitely exists with an owner faculty and enrolled students
assignment_f1 = Assignment.objects.filter(
    academic_class__enrollments__is_active=True
).select_related('academic_class__staff__admin').distinct().first()
assert assignment_f1 is not None, "At least one assignment must exist"
faculty1_class = assignment_f1.academic_class
faculty1 = faculty1_class.staff

# Find a second faculty who does NOT teach faculty1_class
faculty2 = Staff.objects.exclude(id=faculty1.id).filter(academic_classes__isnull=False).distinct().first()
assert faculty2 is not None, "A second faculty must exist"
faculty2_class = faculty2.academic_classes.first()

# Find students: student1 enrolled in faculty1_class, student2 NOT enrolled in faculty1_class
enrollment1 = ClassEnrollment.objects.filter(academic_class=faculty1_class, is_active=True).select_related('student__admin').first()
student1 = enrollment1.student

student2 = Student.objects.exclude(
    id__in=ClassEnrollment.objects.filter(academic_class=faculty1_class, is_active=True).values_list('student_id', flat=True)
).first()

# Ensure we find a class notice and assessment for faculty1_class or create/find one
notice_f1 = Notice.objects.filter(academic_class=faculty1_class, scope='CLASS').first()
if not notice_f1:
    notice_f1 = Notice.objects.filter(scope='CLASS').select_related('academic_class__staff__admin').first()

assessment_f1 = Assessment.objects.filter(academic_class=faculty1_class).first()
if not assessment_f1:
    assessment_f1 = Assessment.objects.select_related('academic_class__staff__admin').first()

print(f"Test Actors & Entities:")
print(f"  Admin: {admin_user.email}")
print(f"  Faculty 1: {faculty1.admin.email} (Class: '{faculty1_class.name}' [ID: {faculty1_class.id}])")
print(f"  Faculty 2: {faculty2.admin.email} (Class: '{faculty2_class.name}' [ID: {faculty2_class.id}])")
print(f"  Student 1 (Enrolled in Class 1): {student1.admin.email}")
print(f"  Student 2 (NOT Enrolled in Class 1): {student2.admin.email}")
print(f"  Assignment 1: '{assignment_f1.title}' [ID: {assignment_f1.id}]")
print(f"  Class Notice: '{notice_f1.title}' [ID: {notice_f1.id}, Class: {notice_f1.academic_class.name}]")
print(f"  Assessment 1: '{assessment_f1.title}' [ID: {assessment_f1.id}, Class: {assessment_f1.academic_class.name}]")

# ---------------------------------------------------------
# 1. UNAUTHENTICATED ACCESS PROTECTION
# ---------------------------------------------------------
print("\n--- 1. UNAUTHENTICATED ACCESS PROTECTION ---")
c.logout()

protected_urls = [
    ('admin_home', {}, 'Admin Dashboard'),
    ('staff_home', {}, 'Faculty Dashboard'),
    ('student_home', {}, 'Student Dashboard'),
    ('staff_class_workspace', {'class_id': faculty1_class.id}, 'Faculty Class Workspace'),
    ('student_class_workspace', {'class_id': faculty1_class.id}, 'Student Class Workspace'),
]

for url_name, kwargs, desc in protected_urls:
    url = reverse(url_name, kwargs=kwargs)
    resp = c.get(url)
    check(resp.status_code == 302 and ('/login' in resp.url or '/doLogin' in resp.url) or resp.status_code in [302, 401, 403],
          f"Unauthenticated access to {desc} is blocked (HTTP {resp.status_code})")

# ---------------------------------------------------------
# 2. ROLE-BASED ACCESS CONTROL (RBAC)
# ---------------------------------------------------------
print("\n--- 2. ROLE-BASED ACCESS CONTROL (RBAC) ---")

# Student trying to access Admin and Faculty routes
c.force_login(student1.admin)
resp = c.get(reverse('admin_home'))
check(resp.status_code == 302, f"Student accessing Admin Home is redirected (HTTP {resp.status_code})")

resp = c.get(reverse('staff_home'))
check(resp.status_code == 302, f"Student accessing Faculty Home is redirected (HTTP {resp.status_code})")

resp = c.get(reverse('staff_create_class'))
check(resp.status_code == 302, f"Student accessing Staff Create Class is redirected (HTTP {resp.status_code})")

resp = c.get(reverse('staff_class_take_attendance', kwargs={'class_id': faculty1_class.id}))
check(resp.status_code == 302, f"Student accessing Staff Take Attendance is redirected (HTTP {resp.status_code})")

resp = c.get(reverse('staff_create_assessment', kwargs={'class_id': faculty1_class.id}))
check(resp.status_code == 302, f"Student accessing Staff Create Assessment is redirected (HTTP {resp.status_code})")

resp = c.get(reverse('staff_create_class_notice', kwargs={'class_id': faculty1_class.id}))
check(resp.status_code == 302, f"Student accessing Staff Create Notice is redirected (HTTP {resp.status_code})")

# Faculty trying to access Admin and Student routes
c.force_login(faculty1.admin)
resp = c.get(reverse('admin_home'))
check(resp.status_code == 302, f"Faculty accessing Admin Home is redirected (HTTP {resp.status_code})")

resp = c.get(reverse('student_home'))
check(resp.status_code == 302, f"Faculty accessing Student Home is redirected (HTTP {resp.status_code})")

resp = c.get(reverse('student_join_class'))
check(resp.status_code == 302, f"Faculty accessing Student Join Class is redirected (HTTP {resp.status_code})")

# ---------------------------------------------------------
# 3. OBJECT-LEVEL AUTHORIZATION & IDOR ISOLATION
# ---------------------------------------------------------
print("\n--- 3. OBJECT-LEVEL AUTHORIZATION & IDOR ISOLATION ---")

# Test 3A: Student A vs Student B Submission Privacy
sub1 = StudentSubmission.objects.filter(student=student1).first()
if not sub1:
    sub1 = StudentSubmission.objects.first()

if sub1:
    # student2 attempting to download sub1's file
    c.force_login(student2.admin)
    download_url = reverse('student_download_submission_file', kwargs={'submission_id': sub1.id})
    resp = c.get(download_url)
    check(resp.status_code == 302, f"Student 2 blocked from downloading other student's submission (HTTP {resp.status_code})")

# Test 3B: Student accessing class workspace where NOT enrolled
c.force_login(student2.admin)
resp = c.get(reverse('student_class_workspace', kwargs={'class_id': faculty1_class.id}))
check(resp.status_code == 302, f"Student 2 blocked from unauthorized Class 1 workspace (HTTP {resp.status_code})")

resp = c.get(reverse('student_class_marks', kwargs={'class_id': faculty1_class.id}))
check(resp.status_code == 302, f"Student 2 blocked from unauthorized Class 1 marks (HTTP {resp.status_code})")

resp = c.get(reverse('student_class_attendance', kwargs={'class_id': faculty1_class.id}))
check(resp.status_code == 302, f"Student 2 blocked from unauthorized Class 1 attendance (HTTP {resp.status_code})")

# Test 3C: Student attempting to access / submit to an assignment for class where not enrolled
resp = c.get(reverse('student_view_assignment', kwargs={'assignment_id': assignment_f1.id}))
check(resp.status_code == 302, f"Student 2 blocked from viewing assignment in unauthorized class (HTTP {resp.status_code})")

resp = c.post(reverse('student_view_assignment', kwargs={'assignment_id': assignment_f1.id}), {'submission_text': 'Hacked'})
check(resp.status_code == 302, f"Student 2 blocked from submitting to assignment in unauthorized class (HTTP {resp.status_code})")

# Test 3D: Cross-Faculty Class Isolation
c.force_login(faculty2.admin)
resp = c.get(reverse('staff_class_workspace', kwargs={'class_id': faculty1_class.id}))
check(resp.status_code == 302, f"Faculty 2 blocked from Faculty 1 class workspace (HTTP {resp.status_code})")

resp = c.get(reverse('staff_create_assignment', kwargs={'class_id': faculty1_class.id}))
check(resp.status_code == 302, f"Faculty 2 blocked from creating assignment in Faculty 1 class (HTTP {resp.status_code})")

resp = c.get(reverse('staff_class_take_attendance', kwargs={'class_id': faculty1_class.id}))
check(resp.status_code == 302, f"Faculty 2 blocked from taking attendance in Faculty 1 class (HTTP {resp.status_code})")

resp = c.get(reverse('staff_create_assessment', kwargs={'class_id': faculty1_class.id}))
check(resp.status_code == 302, f"Faculty 2 blocked from creating assessment in Faculty 1 class (HTTP {resp.status_code})")

resp = c.get(reverse('staff_class_marks_overview', kwargs={'class_id': faculty1_class.id}))
check(resp.status_code == 302, f"Faculty 2 blocked from viewing marks for Faculty 1 class (HTTP {resp.status_code})")

# Test 3E: Cross-Faculty Assignment / Assessment / Notice Manipulation
resp = c.get(reverse('staff_edit_assignment', kwargs={'assignment_id': assignment_f1.id}))
check(resp.status_code == 302, f"Faculty 2 blocked from editing Faculty 1 assignment (HTTP {resp.status_code})")

resp = c.get(reverse('staff_edit_class_notice', kwargs={'notice_id': notice_f1.id}))
check(resp.status_code == 302, f"Faculty 2 blocked from editing Faculty 1 class notice (HTTP {resp.status_code})")

resp = c.get(reverse('staff_edit_assessment', kwargs={'assessment_id': assessment_f1.id}))
check(resp.status_code == 302, f"Faculty 2 blocked from editing Faculty 1 assessment (HTTP {resp.status_code})")

# ---------------------------------------------------------
# 4. HTTP METHOD SAFETY (DESTRUCTIVE ACTIONS REJECT GET)
# ---------------------------------------------------------
print("\n--- 4. HTTP METHOD SAFETY (GET CANNOT MUTATE STATE) ---")

# Faculty 1 testing their own resources via GET
c.force_login(faculty1.admin)

initial_assign_count = Assignment.objects.filter(id=assignment_f1.id).count()
resp = c.get(reverse('staff_delete_assignment', kwargs={'assignment_id': assignment_f1.id}))
final_assign_count = Assignment.objects.filter(id=assignment_f1.id).count()
check(initial_assign_count == final_assign_count and final_assign_count == 1,
      f"Assignment deletion via GET rejected (Assignment preserved, HTTP {resp.status_code})")

notice_owner = notice_f1.academic_class.staff
c.force_login(notice_owner.admin)
initial_notice_count = Notice.objects.filter(id=notice_f1.id).count()
resp = c.get(reverse('staff_delete_class_notice', kwargs={'notice_id': notice_f1.id}))
final_notice_count = Notice.objects.filter(id=notice_f1.id).count()
check(initial_notice_count == final_notice_count and final_notice_count == 1,
      f"Class notice deletion via GET rejected (Notice preserved, HTTP {resp.status_code})")

assessment_owner = assessment_f1.academic_class.staff
c.force_login(assessment_owner.admin)
initial_assessment_count = Assessment.objects.filter(id=assessment_f1.id).count()
resp = c.get(reverse('staff_delete_assessment', kwargs={'assessment_id': assessment_f1.id}))
final_assessment_count = Assessment.objects.filter(id=assessment_f1.id).count()
check(initial_assessment_count == final_assessment_count and final_assessment_count == 1,
      f"Assessment deletion via GET rejected (Assessment preserved, HTTP {resp.status_code})")

# ---------------------------------------------------------
# 5. NOTICE SCOPE & ATTACHMENT ACCESS CONTROL
# ---------------------------------------------------------
print("\n--- 5. NOTICE SCOPE & ATTACHMENT ACCESS CONTROL ---")

# 5A: College Notice is accessible to both Student 1, Student 2, Faculty 1, Faculty 2, Admin
college_notice = Notice.objects.filter(scope='COLLEGE').first()
check(college_notice is not None, "College notice exists in DB")
if college_notice:
    for user_obj, user_role in [(student1.admin, "Student 1"), (student2.admin, "Student 2"), (faculty1.admin, "Faculty 1"), (admin_user, "Admin")]:
        c.force_login(user_obj)
        resp = c.get(reverse('view_notice_detail', kwargs={'notice_id': college_notice.id}))
        check(resp.status_code == 200, f"College notice accessible to {user_role} (HTTP {resp.status_code})")

# 5B: Class Notice access isolation
target_class = notice_f1.academic_class
target_owner = target_class.staff
enrolled_student = ClassEnrollment.objects.filter(academic_class=target_class, is_active=True).first().student
unenrolled_student = Student.objects.exclude(
    id__in=ClassEnrollment.objects.filter(academic_class=target_class, is_active=True).values_list('student_id', flat=True)
).first()
other_faculty = Staff.objects.exclude(id=target_owner.id).first()

# Enrolled student -> Should have access
c.force_login(enrolled_student.admin)
resp = c.get(reverse('view_notice_detail', kwargs={'notice_id': notice_f1.id}))
check(resp.status_code == 200, f"Class notice accessible to enrolled student ({enrolled_student.admin.email}, HTTP {resp.status_code})")

# Unenrolled student -> Must be blocked
c.force_login(unenrolled_student.admin)
resp = c.get(reverse('view_notice_detail', kwargs={'notice_id': notice_f1.id}))
check(resp.status_code == 302, f"Class notice BLOCKED for unenrolled student ({unenrolled_student.admin.email}, HTTP {resp.status_code})")

# Class owner faculty -> Should have access
c.force_login(target_owner.admin)
resp = c.get(reverse('view_notice_detail', kwargs={'notice_id': notice_f1.id}))
check(resp.status_code == 200, f"Class notice accessible to class owner faculty ({target_owner.admin.email}, HTTP {resp.status_code})")

# Non-owner faculty -> Must be blocked
c.force_login(other_faculty.admin)
resp = c.get(reverse('view_notice_detail', kwargs={'notice_id': notice_f1.id}))
check(resp.status_code == 302, f"Class notice BLOCKED for non-owner faculty ({other_faculty.admin.email}, HTTP {resp.status_code})")

# ---------------------------------------------------------
# 6. ASSIGNMENT DEADLINE INTEGRITY
# ---------------------------------------------------------
print("\n--- 6. ASSIGNMENT DEADLINE INTEGRITY ---")
past_due_assign = Assignment.objects.filter(
    due_date__lt=timezone.now(),
    academic_class__enrollments__is_active=True
).select_related('academic_class').distinct().first()
check(past_due_assign is not None, "Past-due assignment exists in DB")

if past_due_assign:
    # Find enrolled student for this past-due assignment
    pd_enrolled = ClassEnrollment.objects.filter(academic_class=past_due_assign.academic_class, is_active=True).first()
    check(pd_enrolled is not None, "Enrolled student exists for past-due assignment")
    if pd_enrolled:
        c.force_login(pd_enrolled.student.admin)
        resp = c.post(
            reverse('student_view_assignment', kwargs={'assignment_id': past_due_assign.id}),
            {'submission_text': 'Late submission attempt'}
        )
        check(resp.status_code == 302, f"Submission to past-due assignment correctly rejected (HTTP {resp.status_code})")

print("\n" + "=" * 70)
print(f"SECURITY SUMMARY: PASSED: {passed} | FAILED: {failed}")
print("=" * 70)

if failed > 0:
    sys.exit(1)

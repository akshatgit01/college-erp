"""
Phase 11B: Database -> Backend -> Template Data Flow & Calculation Verification Script
"""
import os
import sys
import math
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
from main_app.models import (
    CustomUser, Admin, Staff, Student, Course, Subject, Session,
    AcademicClass, ClassEnrollment, Assignment, StudentSubmission,
    Attendance, AttendanceReport, Notice, Assessment, StudentMark
)

setup_test_environment()
c = Client()

passed = 0
failed = 0
warnings = 0

def check(condition, desc):
    global passed, failed
    if condition:
        print(f"  [PASS] {desc}")
        passed += 1
    else:
        print(f"  [FAIL] {desc}")
        failed += 1

print("=" * 70)
print("PHASE 11B: DATA FLOW & INDEPENDENT CALCULATION AUDIT")
print("=" * 70)

# ---------------------------------------------------------
# 1. DATABASE BASELINE CHECK
# ---------------------------------------------------------
print("\n--- 1. DATABASE BASELINE AUDIT ---")
total_users = CustomUser.objects.count()
total_students = Student.objects.count()
total_staff = Staff.objects.count()
total_classes = AcademicClass.objects.count()
total_enrollments = ClassEnrollment.objects.count()
total_assignments = Assignment.objects.count()
total_submissions = StudentSubmission.objects.count()
total_attendance = Attendance.objects.count()
total_reports = AttendanceReport.objects.count()
college_notices = Notice.objects.filter(scope='COLLEGE').count()
class_notices = Notice.objects.filter(scope='CLASS').count()
total_notices = Notice.objects.count()
total_assessments = Assessment.objects.count()
total_marks = StudentMark.objects.count()

print(f"DB Baseline Counts: Users={total_users}, Students={total_students}, Staff={total_staff}, Classes={total_classes}")
print(f"Enrollments={total_enrollments}, Assignments={total_assignments}, Submissions={total_submissions}")
print(f"Attendance Sessions={total_attendance}, Reports={total_reports}, Notices={total_notices} (College={college_notices}, Class={class_notices})")
print(f"Assessments={total_assessments}, Student Marks={total_marks}")

check(total_students == 90, f"Total students is 90 (got {total_students})")
check(total_staff == 74, f"Total faculty is 74 (got {total_staff})")
check(total_classes == 58, f"Total classes is 58 (got {total_classes})")
check(total_enrollments == 640, f"Total enrollments is 640 (got {total_enrollments})")
check(total_assignments == 144, f"Total assignments is 144 (got {total_assignments})")
check(total_submissions == 1050, f"Total submissions is 1050 (got {total_submissions})")
check(total_attendance == 325, f"Total attendance sessions is 325 (got {total_attendance})")
check(total_reports == 6109, f"Total attendance reports is 6109 (got {total_reports})")
check(college_notices == 28, f"Total college notices is 28 (got {college_notices})")
check(class_notices == 108, f"Total class notices is 108 (got {class_notices})")
check(total_assessments == 176, f"Total assessments is 176 (got {total_assessments})")
check(total_marks == 3286, f"Total student marks is 3286 (got {total_marks})")

# ---------------------------------------------------------
# 2. ADMIN DASHBOARD VERIFICATION
# ---------------------------------------------------------
print("\n--- 2. ADMIN DASHBOARD VERIFICATION ---")
c.logout()
login_ok = c.login(username='admin@admin.com', password='admin')
check(login_ok, "Admin login successful")

resp = c.get(reverse('admin_home'))
check(resp.status_code == 200, f"Admin home returned HTTP 200 (got {resp.status_code})")

# Verify context matches DB counts
ctx = resp.context
check(ctx.get('total_students') == total_students, f"Admin context total_students matches DB ({total_students})")
check(ctx.get('total_staff') == total_staff, f"Admin context total_staff matches DB ({total_staff})")
check(ctx.get('total_active_classes') == total_classes, f"Admin context total_active_classes matches DB ({total_classes})")
check(ctx.get('total_active_enrollments') == ClassEnrollment.objects.filter(is_active=True).count(), f"Admin context total_active_enrollments matches DB active enrollments")
check(ctx.get('total_assignments') == Assignment.objects.filter(is_active=True).count(), f"Admin context total_assignments matches DB active assignments")
check(ctx.get('total_assessments') == total_assessments, f"Admin context total_assessments matches DB ({total_assessments})")

# Verify HTML output contains counts and no raw template code
content_str = resp.content.decode('utf-8')
check(f"{total_students}" in content_str, f"Admin HTML rendered total_students ({total_students})")
check(f"{total_staff}" in content_str, f"Admin HTML rendered total_staff ({total_staff})")
check("{{ " not in content_str and "{% " not in content_str, "Admin HTML has no raw unparsed Django template tags")

# ---------------------------------------------------------
# 3. FACULTY DASHBOARD & WORKSPACES VERIFICATION
# ---------------------------------------------------------
print("\n--- 3. FACULTY DASHBOARD VERIFICATION ---")
faculty_test_cases = [
    ('prof.sharma@college.edu', 'Heavy Faculty'),
    ('prof.iyer@college.edu', 'Moderate Faculty'),
    ('prof.patel@college.edu', 'Faculty 3'),
]

# Find an empty-class faculty
empty_faculty = Staff.objects.filter(academic_classes__isnull=True).first()
if empty_faculty:
    faculty_test_cases.append((empty_faculty.admin.email, 'Empty-load Faculty'))

for email, desc in faculty_test_cases:
    print(f"\nVerifying Faculty: {desc} ({email})")
    c.logout()
    staff = Staff.objects.get(admin__email=email)
    c.force_login(staff.admin)
    check(True, f"Authenticated as {email}")
    
    resp = c.get(reverse('staff_home'))
    check(resp.status_code == 200, f"Faculty home returned HTTP 200")
    ctx = resp.context
    
    # 1. Classes count
    db_classes = AcademicClass.objects.filter(staff=staff)
    db_class_count = db_classes.count()
    ctx_classes_count = ctx.get('faculty_classes_count')
    check(ctx_classes_count == db_class_count, f"Faculty classes count matches DB ({db_class_count} vs {ctx_classes_count})")
    
    # 2. Distinct enrolled students
    db_enrolled_students = ClassEnrollment.objects.filter(academic_class__in=db_classes, is_active=True).values('student').distinct().count()
    ctx_enrolled_students = ctx.get('total_enrolled_students')
    check(ctx_enrolled_students == db_enrolled_students, f"Enrolled students count matches DB ({db_enrolled_students} vs {ctx_enrolled_students})")
    
    # 3. Assignments count
    db_assignments = Assignment.objects.filter(academic_class__in=db_classes, is_active=True)
    db_assignments_count = db_assignments.count()
    ctx_assignments_count = ctx.get('total_assignments_count')
    check(ctx_assignments_count == db_assignments_count, f"Assignments count matches DB ({db_assignments_count} vs {ctx_assignments_count})")
    
    # 4. Pending submissions count
    db_pending = StudentSubmission.objects.filter(assignment__in=db_assignments, status='SUBMITTED').count()
    ctx_pending = ctx.get('pending_submissions_count')
    check(ctx_pending == db_pending, f"Pending submissions count matches DB ({db_pending} vs {ctx_pending})")
    
    # 5. Attendance sessions
    db_attendance = Attendance.objects.filter(academic_class__in=db_classes).count()
    ctx_attendance = ctx.get('total_attendance_sessions')
    check(ctx_attendance == db_attendance, f"Attendance sessions match DB ({db_attendance} vs {ctx_attendance})")
    
    # 6. Assessments count
    db_assessments = Assessment.objects.filter(created_by=staff).count()
    ctx_assessments = ctx.get('total_assessments_count')
    check(ctx_assessments == db_assessments, f"Assessments count matches DB ({db_assessments} vs {ctx_assessments})")
    
    # HTML verification
    content_str = resp.content.decode('utf-8')
    check("{{ " not in content_str and "{% " not in content_str, f"Faculty HTML has no unparsed template tags for {email}")
    
    # Check Class Workspace if faculty has classes
    first_cls = db_classes.first()
    if first_cls:
        ws_resp = c.get(reverse('staff_class_workspace', kwargs={'class_id': first_cls.id}))
        check(ws_resp.status_code == 200, f"Workspace for class {first_cls.name} returned HTTP 200")
        ws_content = ws_resp.content.decode('utf-8')
        check("{{ " not in ws_content and "{% " not in ws_content, f"Workspace HTML clean for {first_cls.name}")

# ---------------------------------------------------------
# 4. STUDENT DASHBOARD & INDEPENDENT CALCULATION AUDIT
# ---------------------------------------------------------
print("\n--- 4. STUDENT DASHBOARD & CALCULATION AUDIT ---")
student_test_cases = [
    ('stu001@student.college.edu', 'High Performer Student (STU001)'),
    ('stu026@student.college.edu', 'At-Risk Student (STU026)'),
    ('stu035@student.college.edu', 'Special Persona Student (STU035)'),
    ('stu050@student.college.edu', 'Average Student (STU050)'),
    ('stu085@student.college.edu', 'Minimal Activity Student (STU085)'),
]

for email, desc in student_test_cases:
    print(f"\nVerifying Student: {desc} ({email})")
    c.logout()
    student = Student.objects.get(admin__email=email)
    c.force_login(student.admin)
    check(True, f"Authenticated as {email}")
    
    resp = c.get(reverse('student_home'))
    check(resp.status_code == 200, f"Student home returned HTTP 200")
    ctx = resp.context
    
    # 1. Enrolled classes
    active_enrollments = ClassEnrollment.objects.filter(student=student, is_active=True)
    db_classes = [e.academic_class for e in active_enrollments]
    db_class_ids = [c_obj.id for c_obj in db_classes]
    ctx_classes_count = ctx.get('enrolled_classes_count')
    check(ctx_classes_count == len(db_classes), f"Enrolled classes count matches DB ({len(db_classes)} vs {ctx_classes_count})")
    
    # 2. Attendance Calculations (Independent Calculation)
    if db_class_ids:
        class_reports = AttendanceReport.objects.filter(student=student, attendance__academic_class_id__in=db_class_ids)
        expected_total_att = class_reports.count()
        expected_present = class_reports.filter(status=True).count()
    else:
        legacy_reports = AttendanceReport.objects.filter(student=student)
        expected_total_att = legacy_reports.count()
        expected_present = legacy_reports.filter(status=True).count()
    
    expected_absent = expected_total_att - expected_present
    if expected_total_att == 0:
        expected_pct_present = 0
        expected_pct_absent = 0
    else:
        expected_pct_present = math.floor((expected_present / expected_total_att) * 100)
        expected_pct_absent = math.ceil(100 - expected_pct_present)
    
    ctx_total_att = ctx.get('total_attendance')
    ctx_present = ctx.get('total_present')
    ctx_absent = ctx.get('total_absent')
    ctx_pct_present = ctx.get('percent_present')
    ctx_pct_absent = ctx.get('percent_absent')
    
    check(ctx_total_att == expected_total_att, f"Total attendance matches ({expected_total_att} vs {ctx_total_att})")
    check(ctx_present == expected_present, f"Total present matches ({expected_present} vs {ctx_present})")
    check(ctx_absent == expected_absent, f"Total absent matches ({expected_absent} vs {ctx_absent})")
    check(ctx_pct_present == expected_pct_present, f"Attendance % matches independent math ({expected_pct_present}% vs {ctx_pct_present}%)")
    check(ctx_pct_absent == expected_pct_absent, f"Absent % matches independent math ({expected_pct_absent}% vs {ctx_pct_absent}%)")
    
    # 3. Marks Calculations (Independent Calculation)
    student_marks_qs = StudentMark.objects.filter(
        student=student,
        assessment__academic_class_id__in=db_class_ids
    ).select_related('assessment')
    
    calc_obtained = Decimal('0.00')
    calc_max = Decimal('0.00')
    calc_graded = 0
    for sm in student_marks_qs:
        if sm.assessment and sm.assessment.max_marks > 0:
            calc_obtained += sm.marks_obtained
            calc_max += sm.assessment.max_marks
            calc_graded += 1
    
    if calc_max > 0:
        expected_marks_pct = round(float((calc_obtained / calc_max) * 100), 1)
    else:
        expected_marks_pct = None
    
    ctx_marks_pct = ctx.get('overall_marks_percentage')
    ctx_graded_count = ctx.get('graded_assessments_count')
    check(ctx_marks_pct == expected_marks_pct, f"Marks % matches independent math ({expected_marks_pct} vs {ctx_marks_pct})")
    check(ctx_graded_count == calc_graded, f"Graded count matches DB ({calc_graded} vs {ctx_graded_count})")
    
    # 4. Assignments Status Calculations
    now = timezone.now()
    assignments_qs = Assignment.objects.filter(academic_class_id__in=db_class_ids, is_active=True)
    subs = {s.assignment_id: s for s in StudentSubmission.objects.filter(assignment__in=assignments_qs, student=student)}
    
    calc_pending = 0
    calc_submitted = 0
    calc_overdue = 0
    for a in assignments_qs:
        sub = subs.get(a.id)
        is_past = now > a.due_date
        if sub:
            if sub.status in ['APPROVED', 'REVIEWED', 'SUBMITTED']:
                calc_submitted += 1
            else: # REVISION_REQUESTED
                if is_past:
                    calc_overdue += 1
                else:
                    calc_pending += 1
        else:
            if is_past:
                calc_overdue += 1
            else:
                calc_pending += 1
                
    ctx_pending_count = ctx.get('pending_assignments_count')
    ctx_submitted_count = ctx.get('submitted_assignments_count')
    ctx_overdue_count = ctx.get('overdue_assignments_count')
    
    check(ctx_pending_count == calc_pending, f"Pending assignments match ({calc_pending} vs {ctx_pending_count})")
    check(ctx_submitted_count == calc_submitted, f"Submitted assignments match ({calc_submitted} vs {ctx_submitted_count})")
    check(ctx_overdue_count == calc_overdue, f"Overdue assignments match ({calc_overdue} vs {ctx_overdue_count})")
    
    # 5. HTML Content Verification
    content_str = resp.content.decode('utf-8')
    check("{{ " not in content_str and "{% " not in content_str, f"Student HTML has no unparsed template tags for {email}")
    check(student.admin.first_name in content_str, f"Student HTML displays student first name ({student.admin.first_name})")

    # Check Student Class Workspace
    if db_classes:
        first_cls = db_classes[0]
        ws_resp = c.get(reverse('student_class_workspace', kwargs={'class_id': first_cls.id}))
        check(ws_resp.status_code == 200, f"Student workspace for {first_cls.name} returned HTTP 200")
        ws_content = ws_resp.content.decode('utf-8')
        check("{{ " not in ws_content and "{% " not in ws_content, f"Student workspace clean HTML for {first_cls.name}")

print("\n" + "=" * 70)
print(f"SUMMARY: PASSED: {passed} | FAILED: {failed}")
print("=" * 70)

if failed > 0:
    sys.exit(1)

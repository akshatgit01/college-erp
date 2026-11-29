"""
Database Relational Integrity, Duplicates, and Constraint Verification Script
Phase 11A — College ERP
"""

import os
import django
import sys
from pathlib import Path
from decimal import Decimal
from django.db import IntegrityError, transaction
from django.conf import settings

root_dir = Path(__file__).resolve().parent.parent
backend_dir = root_dir / 'backend'
apps_dir = backend_dir / 'apps'
for p in [str(backend_dir), str(apps_dir)]:
    if p not in sys.path:
        sys.path.insert(0, p)

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from main_app.models import (
    CustomUser, Admin, Staff, Student, Course, Subject, Session,
    AcademicClass, ClassEnrollment, Assignment, StudentSubmission,
    Attendance, AttendanceReport, Notice, Assessment, StudentMark
)

def run_integrity_audit():
    print("============================================================")
    print("PHASE 11A COMPREHENSIVE DATABASE INTEGRITY AUDIT")
    print("============================================================")
    
    issues = []

    # 1. ORPHAN USERS & PROFILES
    for u in CustomUser.objects.all():
        if u.user_type == '1' and not hasattr(u, 'admin'):
            issues.append(f"Orphan User: Admin {u.email} missing Admin profile")
        elif u.user_type == '2' and not hasattr(u, 'staff'):
            issues.append(f"Orphan User: Staff {u.email} missing Staff profile")
        elif u.user_type == '3' and not hasattr(u, 'student'):
            issues.append(f"Orphan User: Student {u.email} missing Student profile")

    # 2. ORPHAN CLASSES
    for ac in AcademicClass.objects.all():
        if not ac.course:
            issues.append(f"AcademicClass {ac.id} has null course")
        if not ac.staff:
            issues.append(f"AcademicClass {ac.id} has null staff")
        if not ac.session:
            issues.append(f"AcademicClass {ac.id} has null session")

    # 3. ORPHAN ENROLLMENTS
    for enr in ClassEnrollment.objects.all():
        if not enr.academic_class or not enr.student:
            issues.append(f"ClassEnrollment {enr.id} missing class or student")

    # 4. ORPHAN ASSIGNMENTS & SUBMISSIONS
    for asg in Assignment.objects.all():
        if not asg.academic_class:
            issues.append(f"Assignment {asg.id} has null academic_class")
        if not asg.created_by:
            issues.append(f"Assignment {asg.id} has null created_by")

    for sub in StudentSubmission.objects.all():
        if not sub.assignment or not sub.student:
            issues.append(f"Submission {sub.id} missing assignment or student")

    # 5. ORPHAN ATTENDANCE & REPORTS
    for att in Attendance.objects.all():
        if att.academic_class is None and att.subject is None:
            issues.append(f"Attendance {att.id} has neither academic_class nor subject")
    
    for rep in AttendanceReport.objects.all():
        if not rep.attendance or not rep.student:
            issues.append(f"AttendanceReport {rep.id} missing attendance or student")

    # 6. ORPHAN NOTICES
    for n in Notice.objects.all():
        if not n.created_by:
            issues.append(f"Notice {n.id} has null created_by")
        if n.scope == 'CLASS' and not n.academic_class:
            issues.append(f"Class Notice {n.id} has null academic_class")
        if n.scope == 'COLLEGE' and n.academic_class is not None:
            issues.append(f"College Notice {n.id} has academic_class set")

    # 7. ORPHAN ASSESSMENTS & MARKS
    for a in Assessment.objects.all():
        if not a.academic_class or not a.created_by:
            issues.append(f"Assessment {a.id} missing class or created_by")
    
    for m in StudentMark.objects.all():
        if not m.assessment or not m.student:
            issues.append(f"StudentMark {m.id} missing assessment or student")

    # 8. LOGICAL CONSISTENCY CHECKS
    # Consistency A: Submissions must belong to enrolled students
    inconsistent_subs = 0
    for sub in StudentSubmission.objects.select_related('assignment__academic_class', 'student'):
        ac = sub.assignment.academic_class
        if not ClassEnrollment.objects.filter(academic_class=ac, student=sub.student, is_active=True).exists():
            inconsistent_subs += 1
            issues.append(f"Logical Violation: Submission {sub.id} student {sub.student.admin.email} not enrolled in {ac.name}")
    
    # Consistency B: Attendance reports must belong to enrolled students
    inconsistent_atts = 0
    for rep in AttendanceReport.objects.select_related('attendance__academic_class', 'student'):
        if rep.attendance.academic_class:
            ac = rep.attendance.academic_class
            if not ClassEnrollment.objects.filter(academic_class=ac, student=rep.student, is_active=True).exists():
                inconsistent_atts += 1
                issues.append(f"Logical Violation: Attendance report {rep.id} student {rep.student.admin.email} not enrolled in {ac.name}")

    # Consistency C: Student marks must belong to enrolled students
    inconsistent_marks = 0
    for mark in StudentMark.objects.select_related('assessment__academic_class', 'student'):
        ac = mark.assessment.academic_class
        if not ClassEnrollment.objects.filter(academic_class=ac, student=mark.student, is_active=True).exists():
            inconsistent_marks += 1
            issues.append(f"Logical Violation: Student mark {mark.id} student {mark.student.admin.email} not enrolled in {ac.name}")

    # Consistency D: Mark bounds: 0 <= marks_obtained <= max_marks
    out_of_bounds_marks = 0
    for mark in StudentMark.objects.select_related('assessment'):
        if mark.marks_obtained < Decimal('0.00') or mark.marks_obtained > mark.assessment.max_marks:
            out_of_bounds_marks += 1
            issues.append(f"Bounds Violation: Mark {mark.id} value {mark.marks_obtained} out of [0, {mark.assessment.max_marks}]")

    # 9. DUPLICATE CHECKS
    from django.db.models import Count
    dup_emails = CustomUser.objects.values('email').annotate(c=Count('id')).filter(c__gt=1)
    if dup_emails.exists():
        issues.append(f"Duplicate Emails detected: {list(dup_emails)}")

    dup_enrs = ClassEnrollment.objects.values('academic_class', 'student').annotate(c=Count('id')).filter(c__gt=1)
    if dup_enrs.exists():
        issues.append(f"Duplicate Class Enrollments detected: {list(dup_enrs)}")

    dup_subs = StudentSubmission.objects.values('assignment', 'student').annotate(c=Count('id')).filter(c__gt=1)
    if dup_subs.exists():
        issues.append(f"Duplicate Submissions detected: {list(dup_subs)}")

    dup_atts = Attendance.objects.filter(academic_class__isnull=False).values('academic_class', 'date').annotate(c=Count('id')).filter(c__gt=1)
    if dup_atts.exists():
        issues.append(f"Duplicate Attendance Sessions detected: {list(dup_atts)}")

    dup_reps = AttendanceReport.objects.values('attendance', 'student').annotate(c=Count('id')).filter(c__gt=1)
    if dup_reps.exists():
        issues.append(f"Duplicate Attendance Reports detected: {list(dup_reps)}")

    dup_marks = StudentMark.objects.values('assessment', 'student').annotate(c=Count('id')).filter(c__gt=1)
    if dup_marks.exists():
        issues.append(f"Duplicate Student Marks detected: {list(dup_marks)}")

    # 10. ATTACHMENT INTEGRITY CHECKS
    missing_files = []
    for asg in Assignment.objects.exclude(attachment='').exclude(attachment__isnull=True):
        fpath = os.path.join(settings.MEDIA_ROOT, asg.attachment.name)
        if not os.path.exists(fpath):
            missing_files.append(f"Assignment {asg.id}: {asg.attachment.name}")

    for sub in StudentSubmission.objects.exclude(submission_file='').exclude(submission_file__isnull=True):
        fpath = os.path.join(settings.MEDIA_ROOT, sub.submission_file.name)
        if not os.path.exists(fpath):
            missing_files.append(f"Submission {sub.id}: {sub.submission_file.name}")

    for notc in Notice.objects.exclude(attachment='').exclude(attachment__isnull=True):
        fpath = os.path.join(settings.MEDIA_ROOT, notc.attachment.name)
        if not os.path.exists(fpath):
            missing_files.append(f"Notice {notc.id}: {notc.attachment.name}")

    if missing_files:
        issues.append(f"Missing Media Files on disk: {len(missing_files)} references broken!")

    print(f"Total Relational / Consistency / Integrity Issues Found: {len(issues)}")
    if issues:
        for iss in issues[:20]:
            print(f"  - {iss}")
        if len(issues) > 20:
            print(f"  ... and {len(issues) - 20} more.")
    else:
        print("PASS: Zero orphan records, zero duplicate violations, zero logical inconsistencies, zero broken attachment paths!")

    # 11. EXPLICIT DATABASE CONSTRAINT REJECTION TESTS
    print("\n--- DATABASE CONSTRAINT REJECTION TESTS ---")
    
    # Test A: Duplicate ClassEnrollment
    test_enr = ClassEnrollment.objects.first()
    if test_enr:
        try:
            with transaction.atomic():
                ClassEnrollment.objects.create(academic_class=test_enr.academic_class, student=test_enr.student)
            print("FAIL: Duplicate ClassEnrollment was NOT rejected!")
        except IntegrityError:
            print("PASS: Duplicate ClassEnrollment correctly rejected by database constraint (unique_together).")

    # Test B: Duplicate Attendance (class, date)
    test_att = Attendance.objects.filter(academic_class__isnull=False).first()
    if test_att:
        try:
            with transaction.atomic():
                Attendance.objects.create(
                    academic_class=test_att.academic_class,
                    date=test_att.date,
                    session=test_att.session,
                    subject=test_att.subject
                )
            print("FAIL: Duplicate Attendance (class, date) was NOT rejected!")
        except IntegrityError:
            print("PASS: Duplicate Attendance (class, date) correctly rejected by database constraint.")

    # Test C: Duplicate StudentSubmission (assignment, student)
    test_sub = StudentSubmission.objects.first()
    if test_sub:
        try:
            with transaction.atomic():
                StudentSubmission.objects.create(assignment=test_sub.assignment, student=test_sub.student)
            print("FAIL: Duplicate StudentSubmission was NOT rejected!")
        except IntegrityError:
            print("PASS: Duplicate StudentSubmission correctly rejected by database constraint.")

    # Test D: Duplicate StudentMark (assessment, student)
    test_mark = StudentMark.objects.first()
    if test_mark:
        try:
            with transaction.atomic():
                StudentMark.objects.create(assessment=test_mark.assessment, student=test_mark.student, marks_obtained=Decimal('10.00'))
            print("FAIL: Duplicate StudentMark was NOT rejected!")
        except IntegrityError:
            print("PASS: Duplicate StudentMark correctly rejected by database constraint.")

    # Test E: Duplicate CustomUser email
    test_user = CustomUser.objects.first()
    if test_user:
        try:
            with transaction.atomic():
                CustomUser.objects.create_user(email=test_user.email, password='testpassword')
            print("FAIL: Duplicate CustomUser email was NOT rejected!")
        except IntegrityError:
            print("PASS: Duplicate CustomUser email correctly rejected by database constraint (unique=True).")

    return len(issues) == 0

if __name__ == '__main__':
    success = run_integrity_audit()
    sys.exit(0 if success else 1)

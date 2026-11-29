"""
Data Integrity and Cross-Feature Relationship Verification for Phase 10
"""
from django.db.models import Avg, Max, Min, Count
from main_app.models import (
    CustomUser, Admin, Staff, Student, Course, Subject, Session,
    AcademicClass, ClassEnrollment, Assignment, StudentSubmission,
    Attendance, AttendanceReport, Notice, Assessment, StudentMark
)

issues = []
print("--- STARTING PHASE 10 DATA INTEGRITY AUDIT ---")

# 1. Foreign Key and Relationship Validity
for s in Student.objects.all():
    if not s.admin_id or not CustomUser.objects.filter(id=s.admin_id).exists():
        issues.append(f"Orphan Student profile without CustomUser: {s.id}")
for st in Staff.objects.all():
    if not st.admin_id or not CustomUser.objects.filter(id=st.admin_id).exists():
        issues.append(f"Orphan Staff profile without CustomUser: {st.id}")

# 2. Duplicate Enrollments
dup_enrollments = ClassEnrollment.objects.values('academic_class', 'student').annotate(cnt=Count('id')).filter(cnt__gt=1)
if dup_enrollments.exists():
    issues.append(f"Found {dup_enrollments.count()} duplicate enrollments!")

# 3. Duplicate Submissions
dup_submissions = StudentSubmission.objects.values('assignment', 'student').annotate(cnt=Count('id')).filter(cnt__gt=1)
if dup_submissions.exists():
    issues.append(f"Found {dup_submissions.count()} duplicate submissions!")

# 4. Duplicate Marks
dup_marks = StudentMark.objects.values('assessment', 'student').annotate(cnt=Count('id')).filter(cnt__gt=1)
if dup_marks.exists():
    issues.append(f"Found {dup_marks.count()} duplicate marks!")

# 5. Invalid Marks (marks_obtained > max_marks or < 0)
for m in StudentMark.objects.select_related('assessment'):
    if m.marks_obtained > m.assessment.max_marks:
        issues.append(f"Mark ID {m.id} obtained {m.marks_obtained} exceeds max marks {m.assessment.max_marks}!")
    if m.marks_obtained < 0:
        issues.append(f"Mark ID {m.id} has negative marks {m.marks_obtained}!")

# 6. Unenrolled Student Attendance Check
unenrolled_att_reports = 0
for ar in AttendanceReport.objects.select_related('attendance__academic_class', 'student'):
    ac = ar.attendance.academic_class
    if ac:
        enrolled = ClassEnrollment.objects.filter(academic_class=ac, student=ar.student).exists()
        if not enrolled:
            unenrolled_att_reports += 1
            issues.append(f"AttendanceReport ID {ar.id}: student {ar.student.id} attended class {ac.id} but is NOT enrolled!")
            if unenrolled_att_reports > 5:
                issues.append("... additional unenrolled attendance violations truncated.")
                break

# 7. Unenrolled Student Submission Check
unenrolled_subs = 0
for sub in StudentSubmission.objects.select_related('assignment__academic_class', 'student'):
    ac = sub.assignment.academic_class
    if ac:
        enrolled = ClassEnrollment.objects.filter(academic_class=ac, student=sub.student).exists()
        if not enrolled:
            unenrolled_subs += 1
            issues.append(f"Submission ID {sub.id}: student {sub.student.id} submitted for class {ac.id} but is NOT enrolled!")
            if unenrolled_subs > 5:
                issues.append("... additional unenrolled submission violations truncated.")
                break

# 8. Unenrolled Student Marks Check
unenrolled_marks = 0
for mk in StudentMark.objects.select_related('assessment__academic_class', 'student'):
    ac = mk.assessment.academic_class
    if ac:
        enrolled = ClassEnrollment.objects.filter(academic_class=ac, student=mk.student).exists()
        if not enrolled:
            unenrolled_marks += 1
            issues.append(f"Mark ID {mk.id}: student {mk.student.id} marked in class {ac.id} but is NOT enrolled!")
            if unenrolled_marks > 5:
                issues.append("... additional unenrolled marks violations truncated.")
                break

# 9. Class Notices AcademicClass FK Check
for n in Notice.objects.filter(scope='CLASS'):
    if not n.academic_class:
        issues.append(f"Class Notice ID {n.id} has scope 'CLASS' but no academic_class set!")

# 10. Check Student Profiles Attendance Rates
high_perf_user = CustomUser.objects.filter(email='stu001@student.college.edu').first()
if high_perf_user and hasattr(high_perf_user, 'student'):
    total_att = AttendanceReport.objects.filter(student=high_perf_user.student).count()
    pres_att = AttendanceReport.objects.filter(student=high_perf_user.student, status=True).count()
    pct = (pres_att / total_att * 100) if total_att > 0 else 0
    print(f"High Performer (stu001) Attendance: {pres_att}/{total_att} ({pct:.1f}%)")

at_risk_user = CustomUser.objects.filter(email='stu026@student.college.edu').first()
if at_risk_user and hasattr(at_risk_user, 'student'):
    total_att = AttendanceReport.objects.filter(student=at_risk_user.student).count()
    pres_att = AttendanceReport.objects.filter(student=at_risk_user.student, status=True).count()
    pct = (pres_att / total_att * 100) if total_att > 0 else 0
    print(f"At-Risk Student (stu026) Attendance: {pres_att}/{total_att} ({pct:.1f}%)")

empty_user = CustomUser.objects.filter(email='stu035@student.college.edu').first()
if empty_user and hasattr(empty_user, 'student'):
    total_att = AttendanceReport.objects.filter(student=empty_user.student).count()
    print(f"Minimal/Empty Student (stu035) Attendance records: {total_att}")

print("---------------------------------------------")
if not issues:
    print("ALL DATA INTEGRITY AND RELATIONSHIP CHECKS PASSED PERFECTLY!")
    print("Zero issues, zero orphan records, zero duplicate marks/enrollments, zero invalid marks.")
else:
    print(f"FAILED: {len(issues)} issues detected:")
    for iss in issues:
        print(" -", iss)

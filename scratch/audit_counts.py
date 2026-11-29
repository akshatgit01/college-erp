from main_app.models import (
    CustomUser, Admin, Staff, Student, Course, Subject, Session,
    AcademicClass, ClassEnrollment, Assignment, StudentSubmission,
    Attendance, AttendanceReport, Notice, Assessment, StudentMark
)

print('--- CURRENT DATABASE RECORD COUNTS ---')
print(f'CustomUser: {CustomUser.objects.count()}')
print(f'  Admin users (type 1): {CustomUser.objects.filter(user_type=1).count()}')
print(f'  Staff users (type 2): {CustomUser.objects.filter(user_type=2).count()}')
print(f'  Student users (type 3): {CustomUser.objects.filter(user_type=3).count()}')
print(f'Admin profile: {Admin.objects.count()}')
print(f'Staff profile: {Staff.objects.count()}')
print(f'Student profile: {Student.objects.count()}')
print(f'Course: {Course.objects.count()}')
print(f'Subject: {Subject.objects.count()}')
print(f'Session: {Session.objects.count()}')
print(f'AcademicClass: {AcademicClass.objects.count()}')
print(f'ClassEnrollment: {ClassEnrollment.objects.count()}')
print(f'Assignment: {Assignment.objects.count()}')
print(f'StudentSubmission: {StudentSubmission.objects.count()}')
print(f'Attendance: {Attendance.objects.count()}')
print(f'AttendanceReport: {AttendanceReport.objects.count()}')
print(f'Notice: {Notice.objects.count()}')
print(f'  College Notices: {Notice.objects.filter(scope="COLLEGE").count()}')
print(f'  Class Notices: {Notice.objects.filter(scope="CLASS").count()}')
print(f'Assessment: {Assessment.objects.count()}')
print(f'StudentMark: {StudentMark.objects.count()}')

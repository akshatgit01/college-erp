import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import sys
from pathlib import Path
root_dir = Path(__file__).resolve().parent.parent
backend_dir = root_dir / 'backend'
apps_dir = backend_dir / 'apps'
for p in [str(backend_dir), str(apps_dir)]:
    if p not in sys.path:
        sys.path.insert(0, p)

django.setup()

from main_app.models import (
    CustomUser, Admin, Staff, Student, Course, Subject, Session,
    AcademicClass, ClassEnrollment, Assignment, StudentSubmission,
    Attendance, AttendanceReport, Notice, Assessment, StudentMark
)
from django.conf import settings

counts = {
    'CustomUser': CustomUser.objects.count(),
    'Admin (user_type=1)': CustomUser.objects.filter(user_type=1).count(),
    'Faculty/Staff (user_type=2)': CustomUser.objects.filter(user_type=2).count(),
    'Student (user_type=3)': CustomUser.objects.filter(user_type=3).count(),
    'Course': Course.objects.count(),
    'Subject': Subject.objects.count(),
    'Session': Session.objects.count(),
    'AcademicClass': AcademicClass.objects.count(),
    'ClassEnrollment': ClassEnrollment.objects.count(),
    'Assignment': Assignment.objects.count(),
    'StudentSubmission': StudentSubmission.objects.count(),
    'Attendance (Sessions)': Attendance.objects.count(),
    'AttendanceReport': AttendanceReport.objects.count(),
    'Notice (College)': Notice.objects.filter(scope='COLLEGE').count(),
    'Notice (Class)': Notice.objects.filter(scope='CLASS').count(),
    'Assessment': Assessment.objects.count(),
    'StudentMark': StudentMark.objects.count(),
}

print('=== CURRENT DATABASE COUNTS ===')
for k, v in counts.items():
    print(f'{k}: {v}')

media_files = []
for root, dirs, files in os.walk(settings.MEDIA_ROOT):
    for f in files:
        media_files.append(os.path.relpath(os.path.join(root, f), settings.MEDIA_ROOT))
print(f'Media/Attachments on disk: {len(media_files)}')

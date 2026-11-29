"""
Test Rendering and Workflows across Admin, Faculty, and Student Roles
"""
import os
import sys
from pathlib import Path
import django

root_dir = Path(__file__).resolve().parent.parent
backend_dir = root_dir / 'backend'
apps_dir = backend_dir / 'apps'
for p in [str(backend_dir), str(apps_dir)]:
    if p not in sys.path:
        sys.path.insert(0, p)

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.test import Client
from django.test.utils import setup_test_environment
from django.urls import reverse
from main_app.models import CustomUser, AcademicClass

setup_test_environment()
c = Client()

print("--- TESTING ROLES & DASHBOARDS IN ERP ---")

# 1. ADMIN DASHBOARD
c.logout()
login_ok = c.login(username='admin@admin.com', password='admin')
print("Admin login success:", login_ok)
resp = c.get(reverse('admin_home'))
print("Admin home status:", resp.status_code)
if resp.status_code == 200:
    print("  Total students in context:", resp.context.get('total_students'))
    print("  Total staff in context:", resp.context.get('total_staff'))
    print("  Total active classes in context:", resp.context.get('total_active_classes'))
    print("  Total assignments in context:", resp.context.get('total_assignments'))
    print("  Total assessments in context:", resp.context.get('total_assessments'))
    print("  Recent college notices count:", len(resp.context.get('recent_college_notices', [])))

# 2. HEAVY FACULTY DASHBOARD
c.logout()
login_ok = c.login(username='prof.sharma@college.edu', password='Demo@Password123')
print("\nHeavy Faculty (prof.sharma) login success:", login_ok)
resp = c.get(reverse('staff_home'))
print("Faculty home status:", resp.status_code)
if resp.status_code == 200:
    print("  My classes count:", resp.context.get('my_classes_count'))
    print("  Total enrolled students:", resp.context.get('total_enrolled_students'))
    print("  Pending submissions count:", resp.context.get('pending_submissions_count'))
    print("  Total assessments count:", resp.context.get('total_assessments_count'))
    print("  Total attendance sessions:", resp.context.get('total_attendance_sessions'))

# Test Faculty Class Workspace
cls_sharma = AcademicClass.objects.filter(staff__admin__email='prof.sharma@college.edu').first()
if cls_sharma:
    resp = c.get(reverse('staff_class_workspace', kwargs={'class_id': cls_sharma.id}))
    print(f"Faculty class workspace for '{cls_sharma.name}': HTTP {resp.status_code}")

# 3. EMPTY FACULTY DASHBOARD
c.logout()
login_ok = c.login(username='prof.iyer@college.edu', password='Demo@Password123')
print("\nEmpty Faculty (prof.iyer) login success:", login_ok)
resp = c.get(reverse('staff_home'))
print("Empty Faculty home status:", resp.status_code)
if resp.status_code == 200:
    print("  My classes count:", resp.context.get('my_classes_count'))
    print("  Total enrolled students:", resp.context.get('total_enrolled_students'))
    print("  Pending submissions count:", resp.context.get('pending_submissions_count'))

# 4. HIGH PERFORMER STUDENT DASHBOARD
c.logout()
login_ok = c.login(username='stu001@student.college.edu', password='Demo@Password123')
print("\nHigh Performer (stu001) login success:", login_ok)
resp = c.get(reverse('student_home'))
print("Student home status:", resp.status_code)
if resp.status_code == 200:
    print("  Enrolled classes count:", resp.context.get('enrolled_classes_count'))
    print("  Overall attendance %:", resp.context.get('percent_present'))
    print("  Overall marks %:", resp.context.get('overall_marks_percentage'))
    print("  Pending assignments count:", resp.context.get('pending_assignments_count'))
    print("  Graded assessments count:", resp.context.get('graded_assessments_count'))

# Test Student Class Workspace
resp = c.get(reverse('student_class_workspace', kwargs={'class_id': cls_sharma.id}))
print(f"Student class workspace for '{cls_sharma.name}': HTTP {resp.status_code}")

# 5. AT-RISK STUDENT DASHBOARD
c.logout()
login_ok = c.login(username='stu026@student.college.edu', password='Demo@Password123')
print("\nAt-Risk Student (stu026) login success:", login_ok)
resp = c.get(reverse('student_home'))
print("At-Risk Student home status:", resp.status_code)
if resp.status_code == 200:
    print("  Enrolled classes count:", resp.context.get('enrolled_classes_count'))
    print("  Overall attendance %:", resp.context.get('percent_present'))
    print("  Overall marks %:", resp.context.get('overall_marks_percentage'))
    print("  Pending assignments count:", resp.context.get('pending_assignments_count'))
    print("  Graded assessments count:", resp.context.get('graded_assessments_count'))

# 6. EMPTY STUDENT DASHBOARD
c.logout()
login_ok = c.login(username='stu035@student.college.edu', password='Demo@Password123')
print("\nEmpty Student (stu035) login success:", login_ok)
resp = c.get(reverse('student_home'))
print("Empty Student home status:", resp.status_code)
if resp.status_code == 200:
    print("  Enrolled classes count:", resp.context.get('enrolled_classes_count'))
    print("  Overall attendance %:", resp.context.get('percent_present'))
    print("  Overall marks %:", resp.context.get('overall_marks_percentage'))

print("\n--- ALL ROLE AND DASHBOARD TESTS COMPLETED ---")

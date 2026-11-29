import json
import os
import requests

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.templatetags.static import static
from django.urls import reverse

from .forms import *
from .models import *


def _verify_hod(request):
    if not request.user.is_authenticated or request.user.user_type != '1':
        return False
    return True


@login_required
def admin_home(request):
    if not _verify_hod(request):
        return redirect(reverse('login_page'))
    total_staff = Staff.objects.all().count()
    total_students = Student.objects.all().count()
    subjects = Subject.objects.all()
    total_subject = subjects.count()
    total_course = Course.objects.all().count()
    attendance_list = []
    subject_list = []
    for subject in subjects:
        attendance_count = Attendance.objects.filter(subject=subject).count()
        subject_list.append(subject.name[:7])
        attendance_list.append(attendance_count)

    # Total Subjects and students in Each Course
    course_all = Course.objects.all()
    course_name_list = []
    subject_count_list = []
    student_count_list_in_course = []

    for course in course_all:
        subj_cnt = Subject.objects.filter(course_id=course.id).count()
        stud_cnt = Student.objects.filter(course_id=course.id).count()
        course_name_list.append(course.name)
        subject_count_list.append(subj_cnt)
        student_count_list_in_course.append(stud_cnt)

    subject_all = Subject.objects.all()
    student_count_list_in_subject = []
    for subject in subject_all:
        if subject.course:
            student_count = Student.objects.filter(course_id=subject.course.id).count()
        else:
            student_count = 0
        student_count_list_in_subject.append(student_count)

    # For Students Attendance
    student_attendance_present_list = []
    student_attendance_leave_list = []
    student_name_list = []

    students = Student.objects.all()
    for student in students:
        attendance = AttendanceReport.objects.filter(student_id=student.id, status=True).count()
        absent = AttendanceReport.objects.filter(student_id=student.id, status=False).count()
        leave = LeaveReportStudent.objects.filter(student_id=student.id, status=1).count()
        student_attendance_present_list.append(attendance)
        student_attendance_leave_list.append(leave + absent)
        student_name_list.append(student.admin.first_name)

    # Phase 8: Institutional Academic Management Metrics
    total_active_classes = AcademicClass.objects.count()
    total_active_enrollments = ClassEnrollment.objects.filter(is_active=True).count()
    total_assignments = Assignment.objects.filter(is_active=True).count()
    total_assessments = Assessment.objects.count()

    recent_classes = AcademicClass.objects.select_related(
        'course', 'staff__admin', 'session'
    ).order_by('-created_at')[:5]

    recent_college_notices = Notice.objects.filter(
        scope='COLLEGE'
    ).select_related('created_by').order_by('-created_at')[:5]

    context = {
        'page_title': "Administrative Dashboard",
        # Phase 8 Academic Metrics
        'total_active_classes': total_active_classes,
        'total_active_enrollments': total_active_enrollments,
        'total_assignments': total_assignments,
        'total_assessments': total_assessments,
        'recent_classes': recent_classes,
        'recent_college_notices': recent_college_notices,
        # Legacy institutional metrics & charts
        'total_students': total_students,
        'total_staff': total_staff,
        'total_course': total_course,
        'total_subject': total_subject,
        'subject_list': subject_list,
        'attendance_list': attendance_list,
        'student_attendance_present_list': student_attendance_present_list,
        'student_attendance_leave_list': student_attendance_leave_list,
        "student_name_list": student_name_list,
        "student_count_list_in_subject": student_count_list_in_subject,
        "student_count_list_in_course": student_count_list_in_course,
        "course_name_list": course_name_list,
    }
    return render(request, 'hod/home.html', context)


@login_required
def add_staff(request):
    if not _verify_hod(request):
        return redirect(reverse('login_page'))
    form = StaffForm(request.POST or None, request.FILES or None)
    context = {'form': form, 'page_title': 'Add Staff'}
    if request.method == 'POST':
        if form.is_valid():
            first_name = form.cleaned_data.get('first_name')
            last_name = form.cleaned_data.get('last_name')
            address = form.cleaned_data.get('address')
            email = form.cleaned_data.get('email')
            gender = form.cleaned_data.get('gender')
            password = form.cleaned_data.get('password')
            course = form.cleaned_data.get('course')
            passport = request.FILES.get('profile_pic')
            try:
                user = CustomUser.objects.create_user(
                    email=email, password=password, user_type=2,
                    first_name=first_name, last_name=last_name, profile_pic=passport)
                user.gender = gender
                user.address = address
                user.staff.course = course
                user.save()
                messages.success(request, "Staff successfully added!")
                return redirect(reverse('add_staff'))
            except Exception as e:
                messages.error(request, "Could Not Add Staff: " + str(e))
        else:
            messages.error(request, "Please fulfill all requirements")

    return render(request, 'hod/add_staff.html', context)


@login_required
def add_student(request):
    if not _verify_hod(request):
        return redirect(reverse('login_page'))
    student_form = StudentForm(request.POST or None, request.FILES or None)
    context = {'form': student_form, 'page_title': 'Add Student'}
    if request.method == 'POST':
        if student_form.is_valid():
            first_name = student_form.cleaned_data.get('first_name')
            last_name = student_form.cleaned_data.get('last_name')
            address = student_form.cleaned_data.get('address')
            email = student_form.cleaned_data.get('email')
            gender = student_form.cleaned_data.get('gender')
            password = student_form.cleaned_data.get('password')
            course = student_form.cleaned_data.get('course')
            session = student_form.cleaned_data.get('session')
            passport = request.FILES.get('profile_pic')
            try:
                user = CustomUser.objects.create_user(
                    email=email, password=password, user_type=3,
                    first_name=first_name, last_name=last_name, profile_pic=passport)
                user.gender = gender
                user.address = address
                user.student.session = session
                user.student.course = course
                user.save()
                messages.success(request, "Student successfully added!")
                return redirect(reverse('add_student'))
            except Exception as e:
                messages.error(request, "Could Not Add Student: " + str(e))
        else:
            messages.error(request, "Please fulfill all required fields")
    return render(request, 'hod/add_student.html', context)


@login_required
def add_course(request):
    if not _verify_hod(request):
        return redirect(reverse('login_page'))
    form = CourseForm(request.POST or None)
    context = {
        'form': form,
        'page_title': 'Add Course'
    }
    if request.method == 'POST':
        if form.is_valid():
            name = form.cleaned_data.get('name')
            try:
                course = Course(name=name)
                course.save()
                messages.success(request, "Course successfully added!")
                return redirect(reverse('add_course'))
            except Exception as e:
                messages.error(request, "Could Not Add Course: " + str(e))
        else:
            messages.error(request, "Invalid form data")
    return render(request, 'hod/add_course.html', context)


@login_required
def add_subject(request):
    if not _verify_hod(request):
        return redirect(reverse('login_page'))
    form = SubjectForm(request.POST or None)
    context = {
        'form': form,
        'page_title': 'Add Subject'
    }
    if request.method == 'POST':
        if form.is_valid():
            name = form.cleaned_data.get('name')
            course = form.cleaned_data.get('course')
            staff = form.cleaned_data.get('staff')
            try:
                subject = Subject(name=name, staff=staff, course=course)
                subject.save()
                messages.success(request, "Subject successfully added!")
                return redirect(reverse('add_subject'))
            except Exception as e:
                messages.error(request, "Could Not Add Subject: " + str(e))
        else:
            messages.error(request, "Fill Form Properly")

    return render(request, 'hod/add_subject.html', context)


@login_required
def manage_staff(request):
    if not _verify_hod(request):
        return redirect(reverse('login_page'))
    allStaff = CustomUser.objects.filter(user_type=2)
    context = {
        'allStaff': allStaff,
        'page_title': 'Manage Staff'
    }
    return render(request, "hod/manage_staff.html", context)


@login_required
def manage_student(request):
    if not _verify_hod(request):
        return redirect(reverse('login_page'))
    students = CustomUser.objects.filter(user_type=3)
    context = {
        'students': students,
        'page_title': 'Manage Students'
    }
    return render(request, "hod/manage_student.html", context)


@login_required
def manage_course(request):
    if not _verify_hod(request):
        return redirect(reverse('login_page'))
    courses = Course.objects.all()
    context = {
        'courses': courses,
        'page_title': 'Manage Courses'
    }
    return render(request, "hod/manage_course.html", context)


@login_required
def manage_subject(request):
    if not _verify_hod(request):
        return redirect(reverse('login_page'))
    subjects = Subject.objects.all()
    context = {
        'subjects': subjects,
        'page_title': 'Manage Subjects'
    }
    return render(request, "hod/manage_subject.html", context)


@login_required
def edit_staff(request, staff_id):
    if not _verify_hod(request):
        return redirect(reverse('login_page'))
    staff = get_object_or_404(Staff, id=staff_id)
    form = StaffForm(request.POST or None, request.FILES or None, instance=staff)
    context = {
        'form': form,
        'staff_id': staff_id,
        'page_title': 'Edit Staff'
    }
    if request.method == 'POST':
        if form.is_valid():
            first_name = form.cleaned_data.get('first_name')
            last_name = form.cleaned_data.get('last_name')
            address = form.cleaned_data.get('address')
            email = form.cleaned_data.get('email')
            gender = form.cleaned_data.get('gender')
            password = form.cleaned_data.get('password') or None
            course = form.cleaned_data.get('course')
            passport = request.FILES.get('profile_pic') or None
            try:
                user = staff.admin
                user.email = email
                if password:
                    user.set_password(password)
                if passport:
                    user.profile_pic = passport
                user.first_name = first_name
                user.last_name = last_name
                user.gender = gender
                user.address = address
                staff.course = course
                user.save()
                staff.save()
                messages.success(request, "Staff details successfully updated!")
                return redirect(reverse('edit_staff', args=[staff_id]))
            except Exception as e:
                messages.error(request, "Could Not Update: " + str(e))
        else:
            messages.error(request, "Please fill form properly")
    return render(request, "hod/edit_staff.html", context)


@login_required
def edit_student(request, student_id):
    if not _verify_hod(request):
        return redirect(reverse('login_page'))
    student = get_object_or_404(Student, id=student_id)
    form = StudentForm(request.POST or None, request.FILES or None, instance=student)
    context = {
        'form': form,
        'student_id': student_id,
        'page_title': 'Edit Student'
    }
    if request.method == 'POST':
        if form.is_valid():
            first_name = form.cleaned_data.get('first_name')
            last_name = form.cleaned_data.get('last_name')
            address = form.cleaned_data.get('address')
            email = form.cleaned_data.get('email')
            gender = form.cleaned_data.get('gender')
            password = form.cleaned_data.get('password') or None
            course = form.cleaned_data.get('course')
            session = form.cleaned_data.get('session')
            passport = request.FILES.get('profile_pic') or None
            try:
                user = student.admin
                if passport:
                    user.profile_pic = passport
                user.email = email
                if password:
                    user.set_password(password)
                user.first_name = first_name
                user.last_name = last_name
                student.session = session
                user.gender = gender
                user.address = address
                student.course = course
                user.save()
                student.save()
                messages.success(request, "Student details successfully updated!")
                return redirect(reverse('edit_student', args=[student_id]))
            except Exception as e:
                messages.error(request, "Could Not Update: " + str(e))
        else:
            messages.error(request, "Please fill form properly!")
    return render(request, "hod/edit_student.html", context)


@login_required
def edit_course(request, course_id):
    if not _verify_hod(request):
        return redirect(reverse('login_page'))
    instance = get_object_or_404(Course, id=course_id)
    form = CourseForm(request.POST or None, instance=instance)
    context = {
        'form': form,
        'course_id': course_id,
        'page_title': 'Edit Course'
    }
    if request.method == 'POST':
        if form.is_valid():
            name = form.cleaned_data.get('name')
            try:
                instance.name = name
                instance.save()
                messages.success(request, "Course successfully updated!")
                return redirect(reverse('edit_course', args=[course_id]))
            except Exception as e:
                messages.error(request, "Could Not Update: " + str(e))
        else:
            messages.error(request, "Invalid Form Data")

    return render(request, 'hod/edit_course.html', context)


@login_required
def edit_subject(request, subject_id):
    if not _verify_hod(request):
        return redirect(reverse('login_page'))
    instance = get_object_or_404(Subject, id=subject_id)
    form = SubjectForm(request.POST or None, instance=instance)
    context = {
        'form': form,
        'subject_id': subject_id,
        'page_title': 'Edit Subject'
    }
    if request.method == 'POST':
        if form.is_valid():
            name = form.cleaned_data.get('name')
            course = form.cleaned_data.get('course')
            staff = form.cleaned_data.get('staff')
            try:
                instance.name = name
                instance.staff = staff
                instance.course = course
                instance.save()
                messages.success(request, "Subject successfully updated!")
                return redirect(reverse('edit_subject', args=[subject_id]))
            except Exception as e:
                messages.error(request, "Could Not Update: " + str(e))
        else:
            messages.error(request, "Fill Form Properly")
    return render(request, 'hod/edit_subject.html', context)


@login_required
def add_session(request):
    if not _verify_hod(request):
        return redirect(reverse('login_page'))
    form = SessionForm(request.POST or None)
    context = {'form': form, 'page_title': 'Add Session'}
    if request.method == 'POST':
        if form.is_valid():
            try:
                form.save()
                messages.success(request, "Session Created")
                return redirect(reverse('add_session'))
            except Exception as e:
                messages.error(request, 'Could Not Add ' + str(e))
        else:
            messages.error(request, 'Fill Form Properly ')
    return render(request, "hod/add_session.html", context)


@login_required
def manage_session(request):
    if not _verify_hod(request):
        return redirect(reverse('login_page'))
    sessions = Session.objects.all()
    context = {'sessions': sessions, 'page_title': 'Manage Sessions'}
    return render(request, "hod/manage_session.html", context)


@login_required
def edit_session(request, session_id):
    if not _verify_hod(request):
        return redirect(reverse('login_page'))
    instance = get_object_or_404(Session, id=session_id)
    form = SessionForm(request.POST or None, instance=instance)
    context = {'form': form, 'session_id': session_id,
               'page_title': 'Edit Session'}
    if request.method == 'POST':
        if form.is_valid():
            try:
                form.save()
                messages.success(request, "Session Updated")
                return redirect(reverse('edit_session', args=[session_id]))
            except Exception as e:
                messages.error(
                    request, "Session Could Not Be Updated " + str(e))
                return render(request, "hod/edit_session.html", context)
        else:
            messages.error(request, "Invalid Form Submitted")
            return render(request, "hod/edit_session.html", context)

    return render(request, "hod/edit_session.html", context)


@login_required
def check_email_availability(request):
    if not _verify_hod(request):
        return HttpResponse(False, status=403)
    email = request.POST.get("email")
    try:
        user = CustomUser.objects.filter(email=email).exists()
        if user:
            return HttpResponse(True)
        return HttpResponse(False)
    except Exception:
        return HttpResponse(False)


@login_required
def student_feedback_message(request):
    if not _verify_hod(request):
        return redirect(reverse('login_page'))
    if request.method != 'POST':
        feedbacks = FeedbackStudent.objects.all().order_by('-created_at')
        context = {
            'feedbacks': feedbacks,
            'page_title': 'Student Feedback Messages'
        }
        return render(request, 'hod/student_feedback.html', context)
    else:
        feedback_id = request.POST.get('id')
        try:
            feedback = get_object_or_404(FeedbackStudent, id=feedback_id)
            reply = request.POST.get('reply')
            feedback.reply = reply
            feedback.save()
            return HttpResponse(True)
        except Exception:
            return HttpResponse(False, status=500)


@login_required
def staff_feedback_message(request):
    if not _verify_hod(request):
        return redirect(reverse('login_page'))
    if request.method != 'POST':
        feedbacks = FeedbackStaff.objects.all().order_by('-created_at')
        context = {
            'feedbacks': feedbacks,
            'page_title': 'Staff Feedback Messages'
        }
        return render(request, 'hod/staff_feedback.html', context)
    else:
        feedback_id = request.POST.get('id')
        try:
            feedback = get_object_or_404(FeedbackStaff, id=feedback_id)
            reply = request.POST.get('reply')
            feedback.reply = reply
            feedback.save()
            return HttpResponse(True)
        except Exception:
            return HttpResponse(False, status=500)


@login_required
def view_staff_leave(request):
    if not _verify_hod(request):
        return redirect(reverse('login_page'))
    if request.method != 'POST':
        allLeave = LeaveReportStaff.objects.all().order_by('-created_at')
        context = {
            'allLeave': allLeave,
            'page_title': 'Leave Applications From Staff'
        }
        return render(request, "hod/staff_leave.html", context)
    else:
        id = request.POST.get('id')
        status = request.POST.get('status')
        status_val = 1 if status == '1' else -1
        try:
            leave = get_object_or_404(LeaveReportStaff, id=id)
            leave.status = status_val
            leave.save()
            return HttpResponse(True)
        except Exception:
            return HttpResponse(False, status=500)


@login_required
def view_student_leave(request):
    if not _verify_hod(request):
        return redirect(reverse('login_page'))
    if request.method != 'POST':
        allLeave = LeaveReportStudent.objects.all().order_by('-created_at')
        context = {
            'allLeave': allLeave,
            'page_title': 'Leave Applications From Students'
        }
        return render(request, "hod/student_leave.html", context)
    else:
        id = request.POST.get('id')
        status = request.POST.get('status')
        status_val = 1 if status == '1' else -1
        try:
            leave = get_object_or_404(LeaveReportStudent, id=id)
            leave.status = status_val
            leave.save()
            return HttpResponse(True)
        except Exception:
            return HttpResponse(False, status=500)


@login_required
def admin_view_attendance(request):
    if not _verify_hod(request):
        return redirect(reverse('login_page'))
    subjects = Subject.objects.all()
    sessions = Session.objects.all()
    context = {
        'subjects': subjects,
        'sessions': sessions,
        'page_title': 'View Attendance'
    }
    return render(request, "hod/admin_view_attendance.html", context)


@login_required
def get_admin_attendance(request):
    if not _verify_hod(request):
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    subject_id = request.POST.get('subject')
    session_id = request.POST.get('session')
    attendance_date_id = request.POST.get('attendance_date_id')
    try:
        subject = get_object_or_404(Subject, id=subject_id)
        session = get_object_or_404(Session, id=session_id)
        attendance = get_object_or_404(
            Attendance, id=attendance_date_id, session=session, subject=subject)
        attendance_reports = AttendanceReport.objects.filter(attendance=attendance)
        json_data = []
        for report in attendance_reports:
            data = {
                "status": str(report.status),
                "name": str(report.student)
            }
            json_data.append(data)
        return JsonResponse(json_data, safe=False)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)


@login_required
def admin_view_profile(request):
    if not _verify_hod(request):
        return redirect(reverse('login_page'))
    admin = get_object_or_404(Admin, admin=request.user)
    form = AdminForm(request.POST or None, request.FILES or None, instance=admin)
    context = {'form': form, 'page_title': 'View/Edit Profile'}
    if request.method == 'POST':
        try:
            if form.is_valid():
                first_name = form.cleaned_data.get('first_name')
                last_name = form.cleaned_data.get('last_name')
                password = form.cleaned_data.get('password') or None
                passport = request.FILES.get('profile_pic') or None
                custom_user = admin.admin
                if password:
                    custom_user.set_password(password)
                if passport:
                    custom_user.profile_pic = passport
                custom_user.first_name = first_name
                custom_user.last_name = last_name
                custom_user.save()
                messages.success(request, "Profile Updated!")
                return redirect(reverse('admin_view_profile'))
            else:
                messages.error(request, "Invalid Data Provided")
        except Exception as e:
            messages.error(
                request, "Error Occurred While Updating Profile: " + str(e))
    return render(request, "hod/admin_view_profile.html", context)


@login_required
def admin_notify_staff(request):
    if not _verify_hod(request):
        return redirect(reverse('login_page'))
    staff = CustomUser.objects.filter(user_type=2)
    context = {
        'page_title': "Send Notifications To Staff",
        'allStaff': staff
    }
    return render(request, "hod/staff_notification.html", context)


@login_required
def admin_notify_student(request):
    if not _verify_hod(request):
        return redirect(reverse('login_page'))
    student = CustomUser.objects.filter(user_type=3)
    context = {
        'page_title': "Send Notifications To Students",
        'students': student
    }
    return render(request, "hod/student_notification.html", context)


@login_required
def send_student_notification(request):
    if not _verify_hod(request):
        return HttpResponse("False", status=403)
    id_val = request.POST.get('id')
    message = request.POST.get('message')
    student = get_object_or_404(Student, admin_id=id_val)
    fcm_key = os.environ.get('FCM_SERVER_KEY', '')
    if fcm_key and getattr(student.admin, 'fcm_token', None):
        try:
            url = "https://fcm.googleapis.com/fcm/send"
            body = {
                'notification': {
                    'title': "College ERP Notification",
                    'body': message,
                    'click_action': reverse('student_view_notification'),
                    'icon': static('dist/img/AdminLTELogo.png')
                },
                'to': student.admin.fcm_token
            }
            headers = {'Authorization': f'key={fcm_key}', 'Content-Type': 'application/json'}
            requests.post(url, data=json.dumps(body), headers=headers, timeout=5)
        except Exception:
            pass  # Graceful fallback: push failure does not prevent in-app notification

    notification = NotificationStudent(student=student, message=message)
    notification.save()
    return HttpResponse("True")


@login_required
def send_staff_notification(request):
    if not _verify_hod(request):
        return HttpResponse("False", status=403)
    id_val = request.POST.get('id')
    message = request.POST.get('message')
    staff = get_object_or_404(Staff, admin_id=id_val)
    fcm_key = os.environ.get('FCM_SERVER_KEY', '')
    if fcm_key and getattr(staff.admin, 'fcm_token', None):
        try:
            url = "https://fcm.googleapis.com/fcm/send"
            body = {
                'notification': {
                    'title': "College ERP Notification",
                    'body': message,
                    'click_action': reverse('staff_view_notification'),
                    'icon': static('dist/img/AdminLTELogo.png')
                },
                'to': staff.admin.fcm_token
            }
            headers = {'Authorization': f'key={fcm_key}', 'Content-Type': 'application/json'}
            requests.post(url, data=json.dumps(body), headers=headers, timeout=5)
        except Exception:
            pass  # Graceful fallback

    notification = NotificationStaff(staff=staff, message=message)
    notification.save()
    return HttpResponse("True")


# Destructive Operations (Converted to POST Only)
@login_required
def delete_staff(request, staff_id):
    if not _verify_hod(request):
        return redirect(reverse('login_page'))
    if request.method != 'POST':
        messages.error(request, "Method Not Allowed. Deletions must be performed via POST.")
        return redirect(reverse('manage_staff'))
    staff = get_object_or_404(CustomUser, staff__id=staff_id)
    staff.delete()
    messages.success(request, "Staff member deleted successfully!")
    return redirect(reverse('manage_staff'))


@login_required
def delete_student(request, student_id):
    if not _verify_hod(request):
        return redirect(reverse('login_page'))
    if request.method != 'POST':
        messages.error(request, "Method Not Allowed. Deletions must be performed via POST.")
        return redirect(reverse('manage_student'))
    student = get_object_or_404(CustomUser, student__id=student_id)
    student.delete()
    messages.success(request, "Student deleted successfully!")
    return redirect(reverse('manage_student'))


@login_required
def delete_course(request, course_id):
    if not _verify_hod(request):
        return redirect(reverse('login_page'))
    if request.method != 'POST':
        messages.error(request, "Method Not Allowed. Deletions must be performed via POST.")
        return redirect(reverse('manage_course'))
    course = get_object_or_404(Course, id=course_id)
    try:
        course.delete()
        messages.success(request, "Course deleted successfully!")
    except Exception:
        messages.error(
            request, "Cannot delete course: students or subjects are assigned to it. Kindly reassign them first.")
    return redirect(reverse('manage_course'))


@login_required
def delete_subject(request, subject_id):
    if not _verify_hod(request):
        return redirect(reverse('login_page'))
    if request.method != 'POST':
        messages.error(request, "Method Not Allowed. Deletions must be performed via POST.")
        return redirect(reverse('manage_subject'))
    subject = get_object_or_404(Subject, id=subject_id)
    try:
        subject.delete()
        messages.success(request, "Subject deleted successfully!")
    except Exception as e:
        messages.error(request, "Cannot delete subject: " + str(e))
    return redirect(reverse('manage_subject'))


@login_required
def delete_session(request, session_id):
    if not _verify_hod(request):
        return redirect(reverse('login_page'))
    if request.method != 'POST':
        messages.error(request, "Method Not Allowed. Deletions must be performed via POST.")
        return redirect(reverse('manage_session'))
    session = get_object_or_404(Session, id=session_id)
    try:
        session.delete()
        messages.success(request, "Session deleted successfully!")
    except Exception:
        messages.error(
            request, "There are students assigned to this session. Please move them to another session before deleting.")
    return redirect(reverse('manage_session'))


# Phase 6 — College Notices & Announcements (Admin Views)
@login_required
def admin_manage_notices(request):
    if not _verify_hod(request):
        return redirect(reverse('login_page'))
    notices = Notice.objects.filter(scope='COLLEGE').select_related('created_by')
    context = {
        'notices': notices,
        'page_title': 'Manage College Notices & Announcements'
    }
    return render(request, 'notice/admin_manage_notices.html', context)


@login_required
def admin_create_notice(request):
    if not _verify_hod(request):
        return redirect(reverse('login_page'))
    if request.method == 'POST':
        form = CollegeNoticeForm(request.POST, request.FILES)
        if form.is_valid():
            notice = form.save(commit=False)
            notice.scope = 'COLLEGE'
            notice.academic_class = None
            notice.created_by = request.user
            notice.save()
            messages.success(request, "College notice published successfully.")
            return redirect(reverse('admin_manage_notices'))
        else:
            messages.error(request, "Please correct the errors in the form.")
    else:
        form = CollegeNoticeForm()
    context = {
        'form': form,
        'page_title': 'Create College Notice'
    }
    return render(request, 'notice/admin_create_notice.html', context)


@login_required
def admin_edit_notice(request, notice_id):
    if not _verify_hod(request):
        return redirect(reverse('login_page'))
    notice = get_object_or_404(Notice, id=notice_id, scope='COLLEGE')
    if request.method == 'POST':
        form = CollegeNoticeForm(request.POST, request.FILES, instance=notice)
        if form.is_valid():
            form.save()
            messages.success(request, "College notice updated successfully.")
            return redirect(reverse('admin_manage_notices'))
        else:
            messages.error(request, "Please correct the errors in the form.")
    else:
        form = CollegeNoticeForm(instance=notice)
    context = {
        'form': form,
        'notice': notice,
        'page_title': f"Edit Notice — {notice.title}"
    }
    return render(request, 'notice/admin_create_notice.html', context)


@login_required
def admin_delete_notice(request, notice_id):
    if not _verify_hod(request):
        return redirect(reverse('login_page'))
    if request.method != 'POST':
        messages.error(request, "Method Not Allowed. Deletions must be performed via POST.")
        return redirect(reverse('admin_manage_notices'))
    notice = get_object_or_404(Notice, id=notice_id, scope='COLLEGE')
    notice.delete()
    messages.success(request, "College notice deleted successfully.")
    return redirect(reverse('admin_manage_notices'))


import json
import os
from datetime import date
from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Avg
from django.http import HttpResponse, JsonResponse, FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from .forms import *
from .models import *


def _verify_staff(request):
    if not request.user.is_authenticated or request.user.user_type != '2':
        return False
    return True


@login_required
def staff_home(request):
    if not _verify_staff(request):
        return redirect(reverse('login_page'))
    staff = get_object_or_404(Staff, admin=request.user)

    # Phase 8: Faculty Academic Classes (strictly owned by current faculty member)
    faculty_classes = AcademicClass.objects.filter(staff=staff).select_related(
        'course', 'subject', 'session'
    ).order_by('-created_at')
    faculty_classes_count = faculty_classes.count()
    faculty_class_ids = list(faculty_classes.values_list('id', flat=True))

    # Active students enrolled across faculty classes
    active_enrollments = ClassEnrollment.objects.filter(
        academic_class__in=faculty_classes, is_active=True
    )
    total_enrolled_students = active_enrollments.values('student').distinct().count()

    # Per-class summary cards for faculty
    class_cards_data = []
    for cls in faculty_classes:
        enrolled_cnt = ClassEnrollment.objects.filter(academic_class=cls, is_active=True).count()
        assignments_cnt = Assignment.objects.filter(academic_class=cls, is_active=True).count()
        attendance_cnt = Attendance.objects.filter(academic_class=cls).count()
        assessments_cnt = Assessment.objects.filter(academic_class=cls).count()
        class_cards_data.append({
            'class': cls,
            'enrolled_count': enrolled_cnt,
            'assignments_count': assignments_cnt,
            'attendance_count': attendance_cnt,
            'assessments_count': assessments_cnt,
        })

    # Phase 4: Coursework & Submissions Awaiting Review
    faculty_assignments = Assignment.objects.filter(academic_class__in=faculty_classes, is_active=True)
    total_assignments_count = faculty_assignments.count()

    pending_submissions_qs = StudentSubmission.objects.filter(
        assignment__in=faculty_assignments,
        status='SUBMITTED'
    ).select_related('assignment__academic_class', 'student__admin').order_by('-submitted_at')
    pending_submissions_count = pending_submissions_qs.count()
    recent_pending_submissions = pending_submissions_qs[:5]

    # Total submissions received
    total_submissions_count = StudentSubmission.objects.filter(
        assignment__in=faculty_assignments
    ).count()

    # Phase 5: Attendance Sessions conducted by faculty
    faculty_attendance_qs = Attendance.objects.filter(
        academic_class__in=faculty_classes
    ).select_related('academic_class').order_by('-date')
    total_attendance_sessions = faculty_attendance_qs.count()

    recent_attendance_sessions = []
    for att in faculty_attendance_qs[:5]:
        present_cnt = AttendanceReport.objects.filter(attendance=att, status=True).count()
        total_records = AttendanceReport.objects.filter(attendance=att).count()
        recent_attendance_sessions.append({
            'attendance': att,
            'present_count': present_cnt,
            'total_count': total_records,
            'absent_count': total_records - present_cnt,
        })

    # Phase 7: Assessments created by faculty
    faculty_assessments_qs = Assessment.objects.filter(
        created_by=staff
    ).select_related('academic_class').order_by('-date', '-created_at')
    total_assessments_count = faculty_assessments_qs.count()

    recent_assessments = []
    for asm in faculty_assessments_qs[:5]:
        graded_cnt = StudentMark.objects.filter(assessment=asm).count()
        roster_cnt = ClassEnrollment.objects.filter(academic_class=asm.academic_class, is_active=True).count()
        recent_assessments.append({
            'assessment': asm,
            'graded_count': graded_cnt,
            'roster_count': roster_cnt,
        })

    # Phase 6: Class notices created by faculty & College circulars
    faculty_class_notices = Notice.objects.filter(
        scope='CLASS',
        created_by=request.user
    ).select_related('academic_class')[:5]
    college_notices = Notice.objects.filter(scope='COLLEGE').select_related('created_by')[:5]

    # Legacy stats & charts preserved
    total_students = Student.objects.filter(course=staff.course).count()
    total_leave = LeaveReportStaff.objects.filter(staff=staff).count()
    subjects = Subject.objects.filter(staff=staff)
    total_subject = subjects.count()
    total_attendance = Attendance.objects.filter(subject__in=subjects).count()
    attendance_list = []
    subject_list = []
    for subject in subjects:
        attendance_count = Attendance.objects.filter(subject=subject).count()
        subject_list.append(subject.name)
        attendance_list.append(attendance_count)

    context = {
        'page_title': 'Faculty Dashboard - ' + str(staff.admin.first_name) + ' ' + str(staff.admin.last_name[:1]) + ' (' + str(staff.course) + ')',
        'staff': staff,
        # Academic Classes (Phase 3)
        'faculty_classes': faculty_classes[:6],
        'all_faculty_classes': faculty_classes,
        'faculty_classes_count': faculty_classes_count,
        'class_cards_data': class_cards_data[:6],
        'total_enrolled_students': total_enrolled_students,
        # Coursework & Submissions (Phase 4)
        'total_assignments_count': total_assignments_count,
        'total_submissions_count': total_submissions_count,
        'pending_submissions_count': pending_submissions_count,
        'recent_pending_submissions': recent_pending_submissions,
        # Attendance (Phase 5)
        'total_attendance_sessions': total_attendance_sessions,
        'recent_attendance_sessions': recent_attendance_sessions,
        # Marks & Assessments (Phase 7)
        'total_assessments_count': total_assessments_count,
        'recent_assessments': recent_assessments,
        # Notices (Phase 6)
        'faculty_class_notices': faculty_class_notices,
        'college_notices': college_notices,
        # Legacy metrics & charts
        'total_students': total_students,
        'total_attendance': total_attendance,
        'total_leave': total_leave,
        'total_subject': total_subject,
        'subject_list': subject_list,
        'attendance_list': attendance_list,
    }
    return render(request, "staff/home.html", context)


@login_required
def staff_take_attendance(request):
    if not _verify_staff(request):
        return redirect(reverse('login_page'))
    staff = get_object_or_404(Staff, admin=request.user)
    subjects = Subject.objects.filter(staff_id=staff)
    sessions = Session.objects.all()
    context = {
        'subjects': subjects,
        'sessions': sessions,
        'page_title': 'Take Attendance'
    }
    return render(request, 'staff/staff_take_attendance.html', context)


@login_required
def get_students(request):
    if not _verify_staff(request):
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    subject_id = request.POST.get('subject')
    session_id = request.POST.get('session')
    try:
        subject = get_object_or_404(Subject, id=subject_id)
        session = get_object_or_404(Session, id=session_id)
        students = Student.objects.filter(
            course_id=subject.course.id, session=session)
        student_data = []
        for student in students:
            data = {
                "id": student.id,
                "name": student.admin.last_name + " " + student.admin.first_name
            }
            student_data.append(data)
        return JsonResponse(student_data, safe=False)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)


@login_required
def save_attendance(request):
    if not _verify_staff(request):
        return HttpResponse("Unauthorized", status=403)
    student_data = request.POST.get('student_ids')
    date_val = request.POST.get('date')
    subject_id = request.POST.get('subject')
    session_id = request.POST.get('session')
    try:
        students = json.loads(student_data or '[]')
        session = get_object_or_404(Session, id=session_id)
        subject = get_object_or_404(Subject, id=subject_id)
        # Prevent duplicate attendance on the same session, subject and date
        attendance, created = Attendance.objects.get_or_create(
            session=session, subject=subject, date=date_val
        )

        for student_dict in students:
            student = get_object_or_404(Student, id=student_dict.get('id'))
            status_val = bool(int(student_dict.get('status', 0)))
            AttendanceReport.objects.update_or_create(
                student=student,
                attendance=attendance,
                defaults={'status': status_val}
            )
        return HttpResponse("OK")
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)


@login_required
def staff_update_attendance(request):
    if not _verify_staff(request):
        return redirect(reverse('login_page'))
    staff = get_object_or_404(Staff, admin=request.user)
    subjects = Subject.objects.filter(staff_id=staff)
    sessions = Session.objects.all()
    context = {
        'subjects': subjects,
        'sessions': sessions,
        'page_title': 'Update Attendance'
    }
    return render(request, 'staff/staff_update_attendance.html', context)


@login_required
def get_student_attendance(request):
    if not _verify_staff(request):
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    attendance_date_id = request.POST.get('attendance_date_id')
    try:
        attendance_obj = get_object_or_404(Attendance, id=attendance_date_id)
        attendance_data = AttendanceReport.objects.filter(attendance=attendance_obj)
        student_data = []
        for attendance in attendance_data:
            data = {
                "id": attendance.student.admin.id,
                "name": attendance.student.admin.last_name + " " + attendance.student.admin.first_name,
                "status": attendance.status
            }
            student_data.append(data)
        return JsonResponse(student_data, safe=False)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)


@login_required
def update_attendance(request):
    if not _verify_staff(request):
        return HttpResponse("Unauthorized", status=403)
    student_data = request.POST.get('student_ids')
    date_id = request.POST.get('date')
    try:
        students = json.loads(student_data or '[]')
        attendance = get_object_or_404(Attendance, id=date_id)

        for student_dict in students:
            student = get_object_or_404(
                Student, admin_id=student_dict.get('id'))
            status_val = bool(int(student_dict.get('status', 0)))
            AttendanceReport.objects.update_or_create(
                student=student,
                attendance=attendance,
                defaults={'status': status_val}
            )
        return HttpResponse("OK")
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)


@login_required
def staff_apply_leave(request):
    if not _verify_staff(request):
        return redirect(reverse('login_page'))
    form = LeaveReportStaffForm(request.POST or None)
    staff = get_object_or_404(Staff, admin_id=request.user.id)
    context = {
        'form': form,
        'leave_history': LeaveReportStaff.objects.filter(staff=staff).order_by('-created_at'),
        'page_title': 'Apply for Leave'
    }
    if request.method == 'POST':
        if form.is_valid():
            try:
                obj = form.save(commit=False)
                obj.staff = staff
                obj.save()
                messages.success(
                    request, "Application for leave has been submitted for review")
                return redirect(reverse('staff_apply_leave'))
            except Exception:
                messages.error(request, "Could not apply!")
        else:
            messages.error(request, "Form has errors!")
    return render(request, "staff/staff_apply_leave.html", context)


@login_required
def staff_feedback(request):
    if not _verify_staff(request):
        return redirect(reverse('login_page'))
    form = FeedbackStaffForm(request.POST or None)
    staff = get_object_or_404(Staff, admin_id=request.user.id)
    context = {
        'form': form,
        'feedbacks': FeedbackStaff.objects.filter(staff=staff).order_by('-created_at'),
        'page_title': 'Add Feedback'
    }
    if request.method == 'POST':
        if form.is_valid():
            try:
                obj = form.save(commit=False)
                obj.staff = staff
                obj.save()
                messages.success(request, "Feedback submitted for review")
                return redirect(reverse('staff_feedback'))
            except Exception:
                messages.error(request, "Could not Submit!")
        else:
            messages.error(request, "Form has errors!")
    return render(request, "staff/staff_feedback.html", context)


@login_required
def staff_view_profile(request):
    if not _verify_staff(request):
        return redirect(reverse('login_page'))
    staff = get_object_or_404(Staff, admin=request.user)
    form = StaffEditForm(request.POST or None, request.FILES or None, instance=staff)
    context = {'form': form, 'page_title': 'View/Update Profile'}
    if request.method == 'POST':
        try:
            if form.is_valid():
                first_name = form.cleaned_data.get('first_name')
                last_name = form.cleaned_data.get('last_name')
                password = form.cleaned_data.get('password') or None
                address = form.cleaned_data.get('address')
                gender = form.cleaned_data.get('gender')
                passport = request.FILES.get('profile_pic') or None
                admin = staff.admin
                if password:
                    admin.set_password(password)
                if passport:
                    admin.profile_pic = passport
                admin.first_name = first_name
                admin.last_name = last_name
                admin.address = address
                admin.gender = gender
                admin.save()
                staff.save()
                messages.success(request, "Profile Updated!")
                return redirect(reverse('staff_view_profile'))
            else:
                messages.error(request, "Invalid Data Provided")
        except Exception as e:
            messages.error(request, "Error Occured While Updating Profile: " + str(e))

    return render(request, "staff/staff_view_profile.html", context)


@login_required
def staff_fcmtoken(request):
    if not _verify_staff(request):
        return HttpResponse("False", status=403)
    token = request.POST.get('token')
    try:
        staff_user = get_object_or_404(CustomUser, id=request.user.id)
        staff_user.fcm_token = token
        staff_user.save()
        return HttpResponse("True")
    except Exception:
        return HttpResponse("False", status=500)


@login_required
def staff_view_notification(request):
    if not _verify_staff(request):
        return redirect(reverse('login_page'))
    staff = get_object_or_404(Staff, admin=request.user)
    notifications = NotificationStaff.objects.filter(staff=staff).order_by('-created_at')
    context = {
        'notifications': notifications,
        'page_title': "View Notifications"
    }
    return render(request, "staff/staff_view_notification.html", context)


@login_required
def staff_add_result(request):
    if not _verify_staff(request):
        return redirect(reverse('login_page'))
    staff = get_object_or_404(Staff, admin=request.user)
    subjects = Subject.objects.filter(staff=staff)
    sessions = Session.objects.all()
    context = {
        'page_title': 'Result Upload',
        'subjects': subjects,
        'sessions': sessions
    }
    if request.method == 'POST':
        try:
            student_id = request.POST.get('student_list')
            subject_id = request.POST.get('subject')
            test = request.POST.get('test')
            exam = request.POST.get('exam')

            # Validate marks range 0 - 100
            try:
                test_val = float(test)
                exam_val = float(exam)
                if not (0.0 <= test_val <= 100.0 and 0.0 <= exam_val <= 100.0):
                    messages.error(request, "Test and exam scores must be between 0 and 100.")
                    return render(request, "staff/staff_add_result.html", context)
            except (ValueError, TypeError):
                messages.error(request, "Invalid marks entered. Please provide valid numbers.")
                return render(request, "staff/staff_add_result.html", context)

            student = get_object_or_404(Student, id=student_id)
            subject = get_object_or_404(Subject, id=subject_id)

            data, created = StudentResult.objects.get_or_create(
                student=student, subject=subject,
                defaults={'test': test_val, 'exam': exam_val}
            )
            if not created:
                data.test = test_val
                data.exam = exam_val
                data.save()
                messages.success(request, "Scores Updated successfully")
            else:
                messages.success(request, "Scores Saved successfully")
        except Exception as e:
            messages.warning(request, "Error occurred while saving marks: " + str(e))
    return render(request, "staff/staff_add_result.html", context)


@login_required
def fetch_student_result(request):
    if not _verify_staff(request):
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    try:
        subject_id = request.POST.get('subject')
        student_id = request.POST.get('student')
        student = get_object_or_404(Student, id=student_id)
        subject = get_object_or_404(Subject, id=subject_id)
        result = StudentResult.objects.get(student=student, subject=subject)
        result_data = {
            'exam': result.exam,
            'test': result.test
        }
        return JsonResponse(result_data)
    except Exception:
        return JsonResponse({'error': 'Result not found'}, status=404)


# Academic Class Management
@login_required
def staff_create_class(request):
    if not _verify_staff(request):
        return redirect(reverse('login_page'))
    staff = request.user.staff
    if request.method == "POST":
        form = AcademicClassForm(request.POST, staff=staff)
        if form.is_valid():
            try:
                academic_class = form.save(commit=False)
                academic_class.staff = staff
                academic_class.save()
                messages.success(request, f"Academic Class '{academic_class.name}' created successfully! Join Code: {academic_class.join_code}")
                return redirect(reverse('staff_class_workspace', kwargs={'class_id': academic_class.id}))
            except Exception as e:
                messages.error(request, f"Failed to create class: {str(e)}")
        else:
            messages.error(request, "Please correct the errors in the form.")
    else:
        form = AcademicClassForm(staff=staff)
    context = {
        'form': form,
        'page_title': "Create Academic Class"
    }
    return render(request, "class/staff_create_class.html", context)


@login_required
def staff_my_classes(request):
    if not _verify_staff(request):
        return redirect(reverse('login_page'))
    staff = request.user.staff
    classes = AcademicClass.objects.filter(staff=staff).select_related('course', 'subject', 'session').prefetch_related('enrollments').order_by('-created_at')
    context = {
        'classes': classes,
        'page_title': "My Academic Classes"
    }
    return render(request, "class/staff_my_classes.html", context)


@login_required
def staff_class_workspace(request, class_id):
    if not _verify_staff(request):
        return redirect(reverse('login_page'))
    staff = request.user.staff
    academic_class = AcademicClass.objects.filter(id=class_id).select_related('course', 'subject', 'session', 'staff__admin').first()
    if not academic_class:
        messages.error(request, "The requested academic class does not exist.")
        return redirect(reverse('staff_my_classes'))
    if academic_class.staff != staff:
        messages.error(request, "Access denied. You can only manage your own academic classes.")
        return redirect(reverse('staff_my_classes'))

    enrollments = academic_class.enrollments.filter(is_active=True).select_related('student__admin', 'student__course').order_by('student__admin__last_name', 'student__admin__first_name')
    enrolled_count = enrollments.count()

    assignments_qs = academic_class.assignments.filter(is_active=True).prefetch_related('submissions').order_by('-created_at')
    assignments_data = []
    for assign in assignments_qs:
        sub_count = assign.submissions.count()
        rev_count = assign.submissions.filter(status__in=['REVIEWED', 'APPROVED']).count()
        assignments_data.append({
            'assignment': assign,
            'submitted_count': sub_count,
            'pending_count': max(0, enrolled_count - sub_count),
            'reviewed_count': rev_count,
            'is_past_due': assign.is_past_due,
        })

    # Phase 5 — Attendance summary
    today = date.today()
    total_attendance_sessions = Attendance.objects.filter(academic_class=academic_class).count()
    today_attendance = Attendance.objects.filter(academic_class=academic_class, date=today).first()
    today_present = 0
    today_absent = 0
    if today_attendance:
        today_present = AttendanceReport.objects.filter(attendance=today_attendance, status=True).count()
        today_absent = AttendanceReport.objects.filter(attendance=today_attendance, status=False).count()

    if total_attendance_sessions > 0 and enrolled_count > 0:
        total_possible = total_attendance_sessions * enrolled_count
        total_present = AttendanceReport.objects.filter(
            attendance__academic_class=academic_class, status=True
        ).count()
        avg_attendance = round((total_present / total_possible) * 100, 1) if total_possible > 0 else 0
    else:
        avg_attendance = 0

    # Phase 6 — Class Notices
    class_notices = academic_class.notices.all().select_related('created_by')

    # Phase 7 — Assessments & Marks summary
    assessments_qs = academic_class.assessments.all().order_by('-date', '-created_at')
    assessments_data = []
    for ass in assessments_qs:
        entered_marks_count = StudentMark.objects.filter(assessment=ass).count()
        assessments_data.append({
            'assessment': ass,
            'entered_count': entered_marks_count,
            'is_fully_graded': entered_marks_count >= enrolled_count and enrolled_count > 0,
        })

    context = {
        'academic_class': academic_class,
        'enrollments': enrollments,
        'enrolled_count': enrolled_count,
        'assignments_data': assignments_data,
        'assignments_count': len(assignments_data),
        'total_attendance_sessions': total_attendance_sessions,
        'today_present': today_present,
        'today_absent': today_absent,
        'today_attendance_taken': today_attendance is not None,
        'avg_attendance': avg_attendance,
        'class_notices': class_notices,
        'class_notices_count': class_notices.count(),
        'assessments_data': assessments_data,
        'assessments_count': len(assessments_data),
        'page_title': f"{academic_class.name} — Class Workspace"
    }
    return render(request, "class/staff_class_workspace.html", context)


# Phase 5 — Class-Based Attendance Management (Faculty Views)
@login_required
def staff_class_take_attendance(request, class_id):
    if not _verify_staff(request):
        return redirect(reverse('login_page'))
    staff = request.user.staff
    academic_class = get_object_or_404(AcademicClass.objects.select_related('course', 'subject', 'session'), id=class_id)
    if academic_class.staff != staff:
        messages.error(request, "Access denied. You can only take attendance for your own academic classes.")
        return redirect(reverse('staff_my_classes'))

    enrollments = academic_class.enrollments.filter(is_active=True).select_related(
        'student__admin'
    ).order_by('student__admin__last_name', 'student__admin__first_name')

    if request.method == 'POST':
        attendance_date = request.POST.get('attendance_date')
        if not attendance_date:
            messages.error(request, "Please select an attendance date.")
            return redirect(reverse('staff_class_take_attendance', kwargs={'class_id': class_id}))

        # Validate subject/session from academic_class
        if not academic_class.subject:
            messages.error(request, "This class has no subject assigned. Please edit the class to set a subject before taking attendance.")
            return redirect(reverse('staff_class_workspace', kwargs={'class_id': class_id}))

        # Create or get existing attendance session
        attendance_obj, created = Attendance.objects.get_or_create(
            academic_class=academic_class,
            date=attendance_date,
            defaults={
                'session': academic_class.session,
                'subject': academic_class.subject,
            }
        )

        if not created:
            messages.warning(request, f"Attendance for {attendance_date} already exists. Updating records.")

        # Process student attendance
        enrolled_student_ids = set(
            enrollments.values_list('student_id', flat=True)
        )
        present_ids_raw = request.POST.getlist('present_students')
        present_ids = set()
        for sid in present_ids_raw:
            try:
                sid_int = int(sid)
                if sid_int in enrolled_student_ids:
                    present_ids.add(sid_int)
            except (ValueError, TypeError):
                continue

        for student_id in enrolled_student_ids:
            status_val = student_id in present_ids
            AttendanceReport.objects.update_or_create(
                student_id=student_id,
                attendance=attendance_obj,
                defaults={'status': status_val}
            )

        present_count = len(present_ids)
        absent_count = len(enrolled_student_ids) - present_count
        messages.success(
            request,
            f"Attendance saved for {attendance_date}: {present_count} Present, {absent_count} Absent."
        )
        return redirect(reverse('staff_class_attendance_history', kwargs={'class_id': class_id}))

    context = {
        'academic_class': academic_class,
        'enrollments': enrollments,
        'enrolled_count': enrollments.count(),
        'today_date': date.today().isoformat(),
        'page_title': f"Take Attendance — {academic_class.name}"
    }
    return render(request, "attendance/staff_class_take_attendance.html", context)


@login_required
def staff_class_attendance_history(request, class_id):
    if not _verify_staff(request):
        return redirect(reverse('login_page'))
    staff = request.user.staff
    academic_class = get_object_or_404(AcademicClass.objects.select_related('course', 'subject', 'session'), id=class_id)
    if academic_class.staff != staff:
        messages.error(request, "Access denied. You can only view attendance for your own academic classes.")
        return redirect(reverse('staff_my_classes'))

    enrolled_count = academic_class.enrollments.filter(is_active=True).count()
    attendance_sessions = Attendance.objects.filter(academic_class=academic_class).order_by('-date')

    history_data = []
    for att in attendance_sessions:
        present = AttendanceReport.objects.filter(attendance=att, status=True).count()
        absent = AttendanceReport.objects.filter(attendance=att, status=False).count()
        total = present + absent
        history_data.append({
            'attendance': att,
            'present': present,
            'absent': absent,
            'total': total,
        })

    context = {
        'academic_class': academic_class,
        'history_data': history_data,
        'enrolled_count': enrolled_count,
        'total_sessions': len(history_data),
        'page_title': f"Attendance History — {academic_class.name}"
    }
    return render(request, "attendance/staff_class_attendance_history.html", context)


@login_required
def staff_class_edit_attendance(request, class_id, attendance_id):
    if not _verify_staff(request):
        return redirect(reverse('login_page'))
    staff = request.user.staff
    academic_class = get_object_or_404(AcademicClass.objects.select_related('course', 'subject', 'session'), id=class_id)
    if academic_class.staff != staff:
        messages.error(request, "Access denied. You can only edit attendance for your own academic classes.")
        return redirect(reverse('staff_my_classes'))

    attendance_obj = get_object_or_404(Attendance, id=attendance_id, academic_class=academic_class)

    enrollments = academic_class.enrollments.filter(is_active=True).select_related(
        'student__admin'
    ).order_by('student__admin__last_name', 'student__admin__first_name')

    if request.method == 'POST':
        enrolled_student_ids = set(
            enrollments.values_list('student_id', flat=True)
        )
        present_ids_raw = request.POST.getlist('present_students')
        present_ids = set()
        for sid in present_ids_raw:
            try:
                sid_int = int(sid)
                if sid_int in enrolled_student_ids:
                    present_ids.add(sid_int)
            except (ValueError, TypeError):
                continue

        for student_id in enrolled_student_ids:
            status_val = student_id in present_ids
            AttendanceReport.objects.update_or_create(
                student_id=student_id,
                attendance=attendance_obj,
                defaults={'status': status_val}
            )

        present_count = len(present_ids)
        absent_count = len(enrolled_student_ids) - present_count
        messages.success(
            request,
            f"Attendance updated for {attendance_obj.date}: {present_count} Present, {absent_count} Absent."
        )
        return redirect(reverse('staff_class_attendance_history', kwargs={'class_id': class_id}))

    # Build existing attendance data for display
    existing_reports = {
        r.student_id: r.status
        for r in AttendanceReport.objects.filter(attendance=attendance_obj)
    }
    student_attendance = []
    for enr in enrollments:
        student_attendance.append({
            'enrollment': enr,
            'student': enr.student,
            'is_present': existing_reports.get(enr.student_id, False),
        })

    context = {
        'academic_class': academic_class,
        'attendance_obj': attendance_obj,
        'student_attendance': student_attendance,
        'enrolled_count': enrollments.count(),
        'page_title': f"Edit Attendance ({attendance_obj.date}) — {academic_class.name}"
    }
    return render(request, "attendance/staff_class_edit_attendance.html", context)


# Phase 4 — Assignment Management (Faculty Views)
@login_required
def staff_create_assignment(request, class_id):
    if not _verify_staff(request):
        return redirect(reverse('login_page'))
    staff = request.user.staff
    academic_class = get_object_or_404(AcademicClass, id=class_id)
    if academic_class.staff != staff:
        messages.error(request, "Access denied. You can only create assignments for your own academic classes.")
        return redirect(reverse('staff_my_classes'))

    if request.method == 'POST':
        form = AssignmentForm(request.POST, request.FILES)
        if form.is_valid():
            try:
                assignment = form.save(commit=False)
                assignment.academic_class = academic_class
                assignment.created_by = staff
                assignment.save()
                messages.success(request, f"Assignment '{assignment.title}' created and published successfully!")
                return redirect(reverse('staff_class_workspace', kwargs={'class_id': academic_class.id}))
            except Exception as e:
                messages.error(request, f"Failed to create assignment: {str(e)}")
        else:
            messages.error(request, "Please correct the errors in the assignment form.")
    else:
        form = AssignmentForm()

    context = {
        'academic_class': academic_class,
        'form': form,
        'page_title': f"Create Assignment — {academic_class.name}"
    }
    return render(request, "assignment/staff_create_assignment.html", context)


@login_required
def staff_edit_assignment(request, assignment_id):
    if not _verify_staff(request):
        return redirect(reverse('login_page'))
    staff = request.user.staff
    assignment = get_object_or_404(Assignment.objects.select_related('academic_class'), id=assignment_id)
    if assignment.academic_class.staff != staff:
        messages.error(request, "Access denied. You can only edit assignments belonging to your own academic classes.")
        return redirect(reverse('staff_my_classes'))

    if request.method == 'POST':
        form = AssignmentForm(request.POST, request.FILES, instance=assignment)
        if form.is_valid():
            try:
                form.save()
                messages.success(request, f"Assignment '{assignment.title}' updated successfully.")
                return redirect(reverse('staff_class_workspace', kwargs={'class_id': assignment.academic_class.id}))
            except Exception as e:
                messages.error(request, f"Failed to update assignment: {str(e)}")
        else:
            messages.error(request, "Please correct the errors in the form.")
    else:
        form = AssignmentForm(instance=assignment)

    context = {
        'academic_class': assignment.academic_class,
        'assignment': assignment,
        'form': form,
        'page_title': f"Edit Assignment — {assignment.title}"
    }
    return render(request, "assignment/staff_edit_assignment.html", context)


@login_required
def staff_delete_assignment(request, assignment_id):
    if not _verify_staff(request):
        return redirect(reverse('login_page'))
    staff = request.user.staff
    assignment = get_object_or_404(Assignment.objects.select_related('academic_class'), id=assignment_id)
    if assignment.academic_class.staff != staff:
        messages.error(request, "Access denied. You can only delete assignments belonging to your own academic classes.")
        return redirect(reverse('staff_my_classes'))

    if request.method != 'POST':
        messages.error(request, "Invalid request method for assignment deletion. POST required.")
        return redirect(reverse('staff_class_workspace', kwargs={'class_id': assignment.academic_class.id}))

    class_id = assignment.academic_class.id
    title = assignment.title
    try:
        assignment.delete()
        messages.success(request, f"Assignment '{title}' was deleted successfully.")
    except Exception as e:
        messages.error(request, f"Error deleting assignment: {str(e)}")

    return redirect(reverse('staff_class_workspace', kwargs={'class_id': class_id}))


@login_required
def staff_assignment_submissions(request, assignment_id):
    if not _verify_staff(request):
        return redirect(reverse('login_page'))
    staff = request.user.staff
    assignment = get_object_or_404(
        Assignment.objects.select_related('academic_class__course', 'academic_class__session'),
        id=assignment_id
    )
    academic_class = assignment.academic_class
    if academic_class.staff != staff:
        messages.error(request, "Access denied. You can only view submissions for your own academic classes.")
        return redirect(reverse('staff_my_classes'))

    enrollments = academic_class.enrollments.filter(is_active=True).select_related(
        'student__admin', 'student__course'
    ).order_by('student__admin__last_name', 'student__admin__first_name')
    total_enrolled = enrollments.count()

    submissions = assignment.submissions.select_related('student__admin').all()
    submissions_by_student = {sub.student_id: sub for sub in submissions}

    roster = []
    for enr in enrollments:
        student = enr.student
        sub = submissions_by_student.get(student.id)
        if sub:
            status_display = sub.get_status_display()
            status_code = sub.status
        elif assignment.is_past_due:
            status_display = 'Overdue'
            status_code = 'OVERDUE'
        else:
            status_display = 'Pending'
            status_code = 'PENDING'

        roster.append({
            'student': student,
            'submission': sub,
            'has_submitted': (sub is not None),
            'status_display': status_display,
            'status_code': status_code,
        })

    submitted_count = len(submissions_by_student)
    pending_count = max(0, total_enrolled - submitted_count)
    approved_count = sum(1 for s in submissions_by_student.values() if s.status == 'APPROVED')
    reviewed_count = sum(1 for s in submissions_by_student.values() if s.status in ['REVIEWED', 'APPROVED'])

    context = {
        'assignment': assignment,
        'academic_class': academic_class,
        'roster': roster,
        'total_enrolled': total_enrolled,
        'submitted_count': submitted_count,
        'pending_count': pending_count,
        'approved_count': approved_count,
        'reviewed_count': reviewed_count,
        'review_form': SubmissionReviewForm(),
        'page_title': f"Submissions: {assignment.title}"
    }
    return render(request, "assignment/staff_assignment_submissions.html", context)


@login_required
def staff_review_submission(request, submission_id):
    if not _verify_staff(request):
        return redirect(reverse('login_page'))
    staff = request.user.staff
    submission = get_object_or_404(
        StudentSubmission.objects.select_related('assignment__academic_class', 'student__admin'),
        id=submission_id
    )
    if submission.assignment.academic_class.staff != staff:
        messages.error(request, "Access denied. You can only review submissions for your own academic classes.")
        return redirect(reverse('staff_my_classes'))

    if request.method == 'POST':
        form = SubmissionReviewForm(request.POST)
        if form.is_valid():
            submission.status = form.cleaned_data.get('status')
            submission.faculty_feedback = form.cleaned_data.get('faculty_feedback', '')
            submission.reviewed_at = timezone.now()
            submission.save()
            messages.success(request, f"Review and feedback saved for student {submission.student}!")
        else:
            messages.error(request, "Invalid review form data.")
    return redirect(reverse('staff_assignment_submissions', kwargs={'assignment_id': submission.assignment.id}))


@login_required
def staff_download_submission_file(request, submission_id):
    if not _verify_staff(request):
        return redirect(reverse('login_page'))
    staff = request.user.staff
    submission = get_object_or_404(
        StudentSubmission.objects.select_related('assignment__academic_class'),
        id=submission_id
    )
    if submission.assignment.academic_class.staff != staff:
        messages.error(request, "Access denied. You are not authorized to download this file.")
        return redirect(reverse('staff_my_classes'))

    if not submission.submission_file:
        raise Http404("No file attached to this submission.")

    file_path = submission.submission_file.path
    if not os.path.exists(file_path):
        raise Http404("The requested file does not exist on the server.")

    return FileResponse(open(file_path, 'rb'), as_attachment=True, filename=os.path.basename(submission.submission_file.name))


# Phase 6 — Class Notices & Announcements (Faculty Views)
@login_required
def staff_create_class_notice(request, class_id):
    if not _verify_staff(request):
        return redirect(reverse('login_page'))
    staff = request.user.staff
    academic_class = get_object_or_404(
        AcademicClass.objects.select_related('course', 'staff__admin'),
        id=class_id
    )
    if academic_class.staff != staff:
        messages.error(request, "Access denied. You can only post notices for your own academic classes.")
        return redirect(reverse('staff_my_classes'))

    if request.method == 'POST':
        form = ClassNoticeForm(request.POST, request.FILES)
        if form.is_valid():
            notice = form.save(commit=False)
            notice.scope = 'CLASS'
            notice.academic_class = academic_class
            notice.created_by = request.user
            notice.save()
            messages.success(request, f"Notice '{notice.title}' posted successfully.")
            return redirect(reverse('staff_class_workspace', kwargs={'class_id': academic_class.id}))
        else:
            messages.error(request, "Please correct the errors in the form.")
    else:
        form = ClassNoticeForm()

    context = {
        'form': form,
        'academic_class': academic_class,
        'page_title': f"Post Notice — {academic_class.name}"
    }
    return render(request, 'notice/staff_notice_form.html', context)


@login_required
def staff_edit_class_notice(request, notice_id):
    if not _verify_staff(request):
        return redirect(reverse('login_page'))
    staff = request.user.staff
    notice = get_object_or_404(
        Notice.objects.select_related('academic_class__staff__admin'),
        id=notice_id,
        scope='CLASS'
    )
    academic_class = notice.academic_class
    if not academic_class or academic_class.staff != staff:
        messages.error(request, "Access denied. You can only edit notices for your own academic classes.")
        return redirect(reverse('staff_my_classes'))

    if request.method == 'POST':
        form = ClassNoticeForm(request.POST, request.FILES, instance=notice)
        if form.is_valid():
            form.save()
            messages.success(request, f"Notice '{notice.title}' updated successfully.")
            return redirect(reverse('staff_class_workspace', kwargs={'class_id': academic_class.id}))
        else:
            messages.error(request, "Please correct the errors in the form.")
    else:
        form = ClassNoticeForm(instance=notice)

    context = {
        'form': form,
        'notice': notice,
        'academic_class': academic_class,
        'page_title': f"Edit Notice — {notice.title}"
    }
    return render(request, 'notice/staff_notice_form.html', context)


@login_required
def staff_delete_class_notice(request, notice_id):
    if not _verify_staff(request):
        return redirect(reverse('login_page'))
    if request.method != 'POST':
        messages.error(request, "Method Not Allowed. Deletions must be performed via POST.")
        return redirect(reverse('staff_my_classes'))
    staff = request.user.staff
    notice = get_object_or_404(
        Notice.objects.select_related('academic_class__staff__admin'),
        id=notice_id,
        scope='CLASS'
    )
    academic_class = notice.academic_class
    if not academic_class or academic_class.staff != staff:
        messages.error(request, "Access denied. You can only delete notices for your own academic classes.")
        return redirect(reverse('staff_my_classes'))

    class_id = academic_class.id
    notice.delete()
    messages.success(request, "Class notice deleted successfully.")
    return redirect(reverse('staff_class_workspace', kwargs={'class_id': class_id}))


# Phase 7 — Marks & Examination Grading (Faculty Views)
@login_required
def staff_class_marks_overview(request, class_id):
    if not _verify_staff(request):
        return redirect(reverse('login_page'))
    staff = request.user.staff
    academic_class = get_object_or_404(
        AcademicClass.objects.select_related('course', 'subject', 'session', 'staff__admin'),
        id=class_id
    )
    if academic_class.staff != staff:
        messages.error(request, "Access denied. You can only view marks for your own academic classes.")
        return redirect(reverse('staff_my_classes'))

    enrolled_count = ClassEnrollment.objects.filter(academic_class=academic_class, is_active=True).count()
    assessments = academic_class.assessments.all().order_by('-date', '-created_at')
    assessments_data = []

    for ass in assessments:
        marks_qs = StudentMark.objects.filter(assessment=ass)
        marks_count = marks_qs.count()
        avg_val = marks_qs.aggregate(avg=Avg('marks_obtained'))['avg']
        avg_pct = round((float(avg_val) / float(ass.max_marks)) * 100, 1) if avg_val is not None and ass.max_marks > 0 else None
        assessments_data.append({
            'assessment': ass,
            'marks_count': marks_count,
            'avg_marks': round(float(avg_val), 2) if avg_val is not None else None,
            'avg_pct': avg_pct,
            'is_fully_graded': marks_count >= enrolled_count and enrolled_count > 0,
        })

    context = {
        'academic_class': academic_class,
        'assessments_data': assessments_data,
        'assessments_count': len(assessments_data),
        'enrolled_count': enrolled_count,
        'page_title': f"{academic_class.name} — Marks & Assessments"
    }
    return render(request, 'marks/staff_class_marks.html', context)


@login_required
def staff_create_assessment(request, class_id):
    if not _verify_staff(request):
        return redirect(reverse('login_page'))
    staff = request.user.staff
    academic_class = get_object_or_404(
        AcademicClass.objects.select_related('course', 'subject', 'session', 'staff__admin'),
        id=class_id
    )
    if academic_class.staff != staff:
        messages.error(request, "Access denied. You can only create assessments for your own academic classes.")
        return redirect(reverse('staff_my_classes'))

    if request.method == 'POST':
        form = AssessmentForm(request.POST)
        if form.is_valid():
            assessment = form.save(commit=False)
            assessment.academic_class = academic_class
            assessment.created_by = staff
            assessment.save()
            messages.success(request, f"Assessment '{assessment.title}' created successfully.")
            return redirect(reverse('staff_enter_class_marks', kwargs={'assessment_id': assessment.id}))
        else:
            messages.error(request, "Please correct the errors in the form.")
    else:
        form = AssessmentForm(initial={'date': date.today()})

    context = {
        'form': form,
        'academic_class': academic_class,
        'is_edit': False,
        'page_title': f"Create Assessment — {academic_class.name}"
    }
    return render(request, 'marks/staff_assessment_form.html', context)


@login_required
def staff_edit_assessment(request, assessment_id):
    if not _verify_staff(request):
        return redirect(reverse('login_page'))
    staff = request.user.staff
    assessment = get_object_or_404(
        Assessment.objects.select_related('academic_class__staff__admin', 'academic_class__course'),
        id=assessment_id
    )
    academic_class = assessment.academic_class
    if academic_class.staff != staff:
        messages.error(request, "Access denied. You can only edit assessments for your own academic classes.")
        return redirect(reverse('staff_my_classes'))

    if request.method == 'POST':
        form = AssessmentForm(request.POST, instance=assessment)
        if form.is_valid():
            new_max = form.cleaned_data.get('max_marks')
            highest_mark = StudentMark.objects.filter(assessment=assessment).order_by('-marks_obtained').first()
            if highest_mark and new_max < highest_mark.marks_obtained:
                messages.error(request, f"Cannot set maximum marks ({new_max}) lower than existing awarded mark ({highest_mark.marks_obtained}).")
            else:
                form.save()
                messages.success(request, f"Assessment '{assessment.title}' updated successfully.")
                return redirect(reverse('staff_class_marks_overview', kwargs={'class_id': academic_class.id}))
        else:
            messages.error(request, "Please correct the errors in the form.")
    else:
        form = AssessmentForm(instance=assessment)

    context = {
        'form': form,
        'assessment': assessment,
        'academic_class': academic_class,
        'is_edit': True,
        'page_title': f"Edit Assessment — {assessment.title}"
    }
    return render(request, 'marks/staff_assessment_form.html', context)


@login_required
def staff_delete_assessment(request, assessment_id):
    if not _verify_staff(request):
        return redirect(reverse('login_page'))
    if request.method != 'POST':
        messages.error(request, "Method Not Allowed. Deletions must be performed via POST.")
        return redirect(reverse('staff_my_classes'))
    staff = request.user.staff
    assessment = get_object_or_404(
        Assessment.objects.select_related('academic_class__staff__admin'),
        id=assessment_id
    )
    academic_class = assessment.academic_class
    if academic_class.staff != staff:
        messages.error(request, "Access denied. You can only delete assessments for your own academic classes.")
        return redirect(reverse('staff_my_classes'))

    class_id = academic_class.id
    title = assessment.title
    assessment.delete()
    messages.success(request, f"Assessment '{title}' and all associated student marks have been deleted.")
    return redirect(reverse('staff_class_marks_overview', kwargs={'class_id': class_id}))


@login_required
def staff_enter_class_marks(request, assessment_id):
    if not _verify_staff(request):
        return redirect(reverse('login_page'))
    staff = request.user.staff
    assessment = get_object_or_404(
        Assessment.objects.select_related('academic_class__staff__admin', 'academic_class__course'),
        id=assessment_id
    )
    academic_class = assessment.academic_class
    if academic_class.staff != staff:
        messages.error(request, "Access denied. You can only manage marks for your own academic classes.")
        return redirect(reverse('staff_my_classes'))

    enrollments = ClassEnrollment.objects.filter(
        academic_class=academic_class,
        is_active=True
    ).select_related('student__admin', 'student__course').order_by('student__admin__last_name', 'student__admin__first_name')
    enrolled_students = [e.student for e in enrollments]
    enrolled_student_ids = {s.id for s in enrolled_students}

    if request.method == 'POST':
        errors = []
        updates = []
        deletions = []

        # Validate enrolled students
        for student in enrolled_students:
            mark_key = f"mark_{student.id}"
            remark_key = f"remark_{student.id}"
            raw_mark = request.POST.get(mark_key, '').strip()
            remark_val = request.POST.get(remark_key, '').strip()

            if raw_mark != '':
                try:
                    mark_val = Decimal(raw_mark)
                except (InvalidOperation, ValueError):
                    errors.append(f"Invalid numeric marks value '{raw_mark}' for student {student.admin.first_name} {student.admin.last_name}.")
                    continue

                if mark_val < Decimal('0'):
                    errors.append(f"Marks for {student.admin.first_name} {student.admin.last_name} cannot be negative ({mark_val}).")
                elif mark_val > assessment.max_marks:
                    errors.append(f"Marks for {student.admin.first_name} {student.admin.last_name} ({mark_val}) cannot exceed maximum marks ({assessment.max_marks}).")
                else:
                    updates.append((student, mark_val, remark_val))
            else:
                deletions.append(student)

        # Reject any submitted student IDs who are not enrolled in this academic class
        for key in request.POST:
            if key.startswith('mark_'):
                try:
                    sid = int(key.split('_')[1])
                    if sid not in enrolled_student_ids:
                        errors.append(f"Security Alert: Student with ID {sid} is not enrolled in this class.")
                        break
                except (IndexError, ValueError):
                    pass

        if errors:
            for err in errors:
                messages.error(request, err)
        else:
            with transaction.atomic():
                for student, mark_val, remark_val in updates:
                    StudentMark.objects.update_or_create(
                        assessment=assessment,
                        student=student,
                        defaults={
                            'marks_obtained': mark_val,
                            'remarks': remark_val
                        }
                    )
                for student in deletions:
                    StudentMark.objects.filter(assessment=assessment, student=student).delete()
            messages.success(request, f"Marks for '{assessment.title}' saved successfully.")
            return redirect(reverse('staff_enter_class_marks', kwargs={'assessment_id': assessment.id}))

    existing_marks = {m.student_id: m for m in StudentMark.objects.filter(assessment=assessment)}
    student_rows = []
    for student in enrolled_students:
        m = existing_marks.get(student.id)
        student_rows.append({
            'student': student,
            'mark': m.marks_obtained if m else '',
            'percentage': m.percentage if m else None,
            'remarks': m.remarks if m else '',
            'is_graded': m is not None,
        })

    context = {
        'assessment': assessment,
        'academic_class': academic_class,
        'student_rows': student_rows,
        'enrolled_count': len(enrolled_students),
        'graded_count': len(existing_marks),
        'page_title': f"Gradebook — {assessment.title}"
    }
    return render(request, 'marks/staff_enter_marks.html', context)




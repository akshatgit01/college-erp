import os
import math
from datetime import datetime
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse, FileResponse, Http404
from django.shortcuts import (HttpResponseRedirect, get_object_or_404,
                              redirect, render)
from django.urls import reverse
from django.utils import timezone

from .forms import *
from .models import *


def _verify_student(request):
    if not request.user.is_authenticated or request.user.user_type != '3':
        return False
    return True


@login_required
def student_home(request):
    if not _verify_student(request):
        return redirect(reverse('login_page'))
    student = get_object_or_404(Student, admin=request.user)
    total_subject = Subject.objects.filter(course=student.course).count()

    # Phase 8: Unified Academic Dashboard - Active Enrolled Academic Classes
    active_enrollments = ClassEnrollment.objects.filter(
        student=student, is_active=True
    ).select_related(
        'academic_class__course',
        'academic_class__subject',
        'academic_class__staff__admin',
        'academic_class__session'
    ).order_by('-enrolled_at')

    enrolled_classes = [e.academic_class for e in active_enrollments]
    enrolled_class_ids = [c.id for c in enrolled_classes]
    enrolled_classes_count = len(enrolled_classes)

    # Phase 5: Overall student attendance calculated from active enrolled academic classes
    if enrolled_class_ids:
        class_reports = AttendanceReport.objects.filter(
            student=student,
            attendance__academic_class_id__in=enrolled_class_ids
        )
        total_attendance = class_reports.count()
        total_present = class_reports.filter(status=True).count()
    else:
        # Fallback to legacy attendance if student is not enrolled in any academic class
        legacy_reports = AttendanceReport.objects.filter(student=student)
        total_attendance = legacy_reports.count()
        total_present = legacy_reports.filter(status=True).count()

    total_absent = total_attendance - total_present
    if total_attendance == 0:
        percent_absent = percent_present = 0
    else:
        percent_present = math.floor((total_present / total_attendance) * 100)
        percent_absent = math.ceil(100 - percent_present)

    # Legacy subjects & charts data preserved
    subject_name = []
    data_present = []
    data_absent = []
    subjects = Subject.objects.filter(course=student.course)
    for subject in subjects:
        attendance = Attendance.objects.filter(subject=subject)
        present_count = AttendanceReport.objects.filter(
            attendance__in=attendance, status=True, student=student).count()
        absent_count = AttendanceReport.objects.filter(
            attendance__in=attendance, status=False, student=student).count()
        subject_name.append(subject.name)
        data_present.append(present_count)
        data_absent.append(absent_count)

    # Phase 4: Coursework & Assignment Summary across enrolled classes
    now = timezone.now()
    assignments_qs = Assignment.objects.filter(
        academic_class_id__in=enrolled_class_ids,
        is_active=True
    ).select_related('academic_class', 'created_by__admin').order_by('due_date')

    student_submissions = {
        s.assignment_id: s
        for s in StudentSubmission.objects.filter(
            assignment__in=assignments_qs,
            student=student
        )
    }

    pending_assignments = []
    submitted_assignments = []
    overdue_assignments = []
    recent_assignments_list = []

    for assignment in assignments_qs:
        sub = student_submissions.get(assignment.id)
        is_past_due = now > assignment.due_date

        if sub:
            if sub.status in ['APPROVED', 'REVIEWED', 'SUBMITTED']:
                status_label = sub.get_status_display()
                status_code = sub.status
                submitted_assignments.append(assignment)
            else:  # REVISION_REQUESTED
                status_label = 'Needs Revision'
                status_code = 'REVISION_REQUESTED'
                if is_past_due:
                    overdue_assignments.append(assignment)
                else:
                    pending_assignments.append(assignment)
        else:
            if is_past_due:
                status_label = 'Overdue'
                status_code = 'OVERDUE'
                overdue_assignments.append(assignment)
            else:
                status_label = 'Pending'
                status_code = 'PENDING'
                pending_assignments.append(assignment)

        recent_assignments_list.append({
            'assignment': assignment,
            'submission': sub,
            'status_label': status_label,
            'status_code': status_code,
            'is_past_due': is_past_due,
        })

    pending_assignments_count = len(pending_assignments)
    submitted_assignments_count = len(submitted_assignments)
    overdue_assignments_count = len(overdue_assignments)
    total_assignments_count = assignments_qs.count()

    # Phase 7: Marks & Examination Grading Summary across enrolled classes
    student_marks_qs = StudentMark.objects.filter(
        student=student,
        assessment__academic_class_id__in=enrolled_class_ids
    ).select_related(
        'assessment__academic_class',
        'assessment__created_by__admin'
    ).order_by('-assessment__date', '-created_at')

    total_marks_obtained = Decimal('0.00')
    total_marks_max = Decimal('0.00')
    graded_assessments_count = 0
    recent_marks_list = []

    for sm in student_marks_qs:
        if sm.assessment and sm.assessment.max_marks > 0:
            total_marks_obtained += sm.marks_obtained
            total_marks_max += sm.assessment.max_marks
            graded_assessments_count += 1
            pct = round((float(sm.marks_obtained) / float(sm.assessment.max_marks)) * 100, 1)
            recent_marks_list.append({
                'mark': sm,
                'assessment': sm.assessment,
                'percentage': pct,
            })

    if total_marks_max > 0:
        overall_marks_percentage = round(float((total_marks_obtained / total_marks_max) * 100), 1)
    else:
        overall_marks_percentage = None

    # Phase 6: Notices & Announcements
    college_notices = Notice.objects.filter(scope='COLLEGE').select_related('created_by')[:5]
    class_notices = Notice.objects.filter(
        scope='CLASS',
        academic_class_id__in=enrolled_class_ids
    ).select_related('academic_class', 'created_by')[:5] if enrolled_class_ids else []

    # Phase 5: Per-class detailed summaries for dashboard cards
    class_attendance_summary = []
    class_cards_data = []
    for cls in enrolled_classes:
        cls_total = AttendanceReport.objects.filter(
            attendance__academic_class=cls, student=student
        ).count()
        cls_present = AttendanceReport.objects.filter(
            attendance__academic_class=cls, student=student, status=True
        ).count()
        cls_percent = round((cls_present / cls_total) * 100, 1) if cls_total > 0 else 0

        class_attendance_summary.append({
            'class': cls,
            'total': cls_total,
            'present': cls_present,
            'absent': cls_total - cls_present,
            'percent': cls_percent,
        })

        # Pending coursework for this specific class
        cls_assignments = [a for a in assignments_qs if a.academic_class_id == cls.id]
        cls_pending = sum(
            1 for a in cls_assignments
            if (not student_submissions.get(a.id) or student_submissions[a.id].status == 'REVISION_REQUESTED')
            and now <= a.due_date
        )

        # Marks for this specific class
        cls_marks = [sm for sm in student_marks_qs if sm.assessment.academic_class_id == cls.id]
        cls_obtained = sum(sm.marks_obtained for sm in cls_marks)
        cls_max = sum(sm.assessment.max_marks for sm in cls_marks)
        cls_grade_pct = round(float((cls_obtained / cls_max) * 100), 1) if cls_max > 0 else None

        has_notices = Notice.objects.filter(scope='CLASS', academic_class=cls).exists()

        class_cards_data.append({
            'class': cls,
            'attendance_total': cls_total,
            'attendance_present': cls_present,
            'attendance_percent': round((cls_present / cls_total) * 100, 1) if cls_total > 0 else None,
            'pending_assignments_count': cls_pending,
            'total_assignments_count': len(cls_assignments),
            'marks_percentage': cls_grade_pct,
            'graded_count': len(cls_marks),
            'has_notices': has_notices,
        })

    notifications = NotificationStudent.objects.filter(student=student).order_by('-created_at')[:5]

    context = {
        'page_title': 'Student Homepage',
        'student': student,
        # Attendance summaries
        'total_attendance': total_attendance,
        'total_present': total_present,
        'total_absent': total_absent,
        'percent_present': percent_present,
        'percent_absent': percent_absent,
        'class_attendance_summary': class_attendance_summary,
        # Academic Classes
        'enrolled_classes': enrolled_classes[:6],
        'all_enrolled_classes': enrolled_classes,
        'enrolled_classes_count': enrolled_classes_count,
        'class_cards_data': class_cards_data[:6],
        # Assignments / Coursework
        'total_assignments_count': total_assignments_count,
        'pending_assignments_count': pending_assignments_count,
        'submitted_assignments_count': submitted_assignments_count,
        'overdue_assignments_count': overdue_assignments_count,
        'recent_assignments': recent_assignments_list[:6],
        # Marks & Gradebook
        'overall_marks_percentage': overall_marks_percentage,
        'total_marks_obtained': total_marks_obtained,
        'total_marks_max': total_marks_max,
        'graded_assessments_count': graded_assessments_count,
        'recent_marks': recent_marks_list[:5],
        # Notices & Notifications
        'college_notices': college_notices,
        'class_notices': class_notices,
        'notifications': notifications,
        # Legacy chart datasets
        'total_subject': total_subject,
        'subjects': subjects,
        'data_present': data_present,
        'data_absent': data_absent,
        'data_name': subject_name,
    }
    return render(request, 'student/home.html', context)



@login_required
def student_view_attendance(request):
    if not _verify_student(request):
        return redirect(reverse('login_page'))
    student = get_object_or_404(Student, admin=request.user)
    if request.method != 'POST':
        # Students created via self-signup may not have a course assigned yet.
        subjects = Subject.objects.filter(course=student.course) if student.course_id else Subject.objects.none()
        context = {
            'subjects': subjects,
            'no_course': not student.course_id,
            'page_title': 'View Attendance'
        }
        return render(request, 'student/student_view_attendance.html', context)
    else:
        subject_id = request.POST.get('subject')
        start = request.POST.get('start_date')
        end = request.POST.get('end_date')
        try:
            subject = get_object_or_404(Subject, id=subject_id)
            start_date = datetime.strptime(start, "%Y-%m-%d")
            end_date = datetime.strptime(end, "%Y-%m-%d")
            if start_date > end_date:
                return JsonResponse({"error": "Start date cannot be after end date."}, status=400)
            attendance = Attendance.objects.filter(
                date__range=(start_date, end_date), subject=subject)
            attendance_reports = AttendanceReport.objects.filter(
                attendance__in=attendance, student=student)
            json_data = []
            for report in attendance_reports:
                data = {
                    "date": str(report.attendance.date),
                    "status": report.status
                }
                json_data.append(data)
            return JsonResponse(json_data, safe=False)
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)


@login_required
def student_apply_leave(request):
    if not _verify_student(request):
        return redirect(reverse('login_page'))
    form = LeaveReportStudentForm(request.POST or None)
    student = get_object_or_404(Student, admin_id=request.user.id)
    context = {
        'form': form,
        'leave_history': LeaveReportStudent.objects.filter(student=student).order_by('-created_at'),
        'page_title': 'Apply for leave'
    }
    if request.method == 'POST':
        if form.is_valid():
            try:
                obj = form.save(commit=False)
                obj.student = student
                obj.save()
                messages.success(
                    request, "Application for leave has been submitted for review")
                return redirect(reverse('student_apply_leave'))
            except Exception:
                messages.error(request, "Could not submit")
        else:
            messages.error(request, "Form has errors!")
    return render(request, "student/student_apply_leave.html", context)


@login_required
def student_feedback(request):
    if not _verify_student(request):
        return redirect(reverse('login_page'))
    form = FeedbackStudentForm(request.POST or None)
    student = get_object_or_404(Student, admin_id=request.user.id)
    context = {
        'form': form,
        'feedbacks': FeedbackStudent.objects.filter(student=student).order_by('-created_at'),
        'page_title': 'Student Feedback'
    }
    if request.method == 'POST':
        if form.is_valid():
            try:
                obj = form.save(commit=False)
                obj.student = student
                obj.save()
                messages.success(
                    request, "Feedback submitted for review")
                return redirect(reverse('student_feedback'))
            except Exception:
                messages.error(request, "Could not Submit!")
        else:
            messages.error(request, "Form has errors!")
    return render(request, "student/student_feedback.html", context)


@login_required
def student_view_profile(request):
    if not _verify_student(request):
        return redirect(reverse('login_page'))
    student = get_object_or_404(Student, admin=request.user)
    form = StudentEditForm(request.POST or None, request.FILES or None,
                           instance=student)
    context = {'form': form,
               'page_title': 'View/Edit Profile'
               }
    if request.method == 'POST':
        try:
            if form.is_valid():
                first_name = form.cleaned_data.get('first_name')
                last_name = form.cleaned_data.get('last_name')
                password = form.cleaned_data.get('password') or None
                address = form.cleaned_data.get('address')
                gender = form.cleaned_data.get('gender')
                passport = request.FILES.get('profile_pic') or None
                admin = student.admin
                if password:
                    admin.set_password(password)
                if passport:
                    admin.profile_pic = passport
                admin.first_name = first_name
                admin.last_name = last_name
                admin.address = address
                admin.gender = gender
                admin.save()
                student.save()
                messages.success(request, "Profile Updated!")
                return redirect(reverse('student_view_profile'))
            else:
                messages.error(request, "Invalid Data Provided")
        except Exception as e:
            messages.error(request, "Error Occured While Updating Profile: " + str(e))

    return render(request, "student/student_view_profile.html", context)


@login_required
def student_fcmtoken(request):
    if not _verify_student(request):
        return HttpResponse("False", status=403)
    token = request.POST.get('token')
    student_user = get_object_or_404(CustomUser, id=request.user.id)
    try:
        student_user.fcm_token = token
        student_user.save()
        return HttpResponse("True")
    except Exception:
        return HttpResponse("False", status=500)


@login_required
def student_view_notification(request):
    if not _verify_student(request):
        return redirect(reverse('login_page'))
    student = get_object_or_404(Student, admin=request.user)
    notifications = NotificationStudent.objects.filter(student=student).order_by('-created_at')
    context = {
        'notifications': notifications,
        'page_title': "View Notifications"
    }
    return render(request, "student/student_view_notification.html", context)


@login_required
def student_view_result(request):
    if not _verify_student(request):
        return redirect(reverse('login_page'))
    student = get_object_or_404(Student, admin=request.user)
    results = StudentResult.objects.filter(student=student)
    context = {
        'results': results,
        'page_title': "View Results"
    }
    return render(request, "student/student_view_result.html", context)


# Academic Class Management
@login_required
def student_join_class(request):
    if not _verify_student(request):
        return redirect(reverse('login_page'))
    student = get_object_or_404(Student, admin=request.user)
    if request.method == "POST":
        form = JoinClassForm(request.POST)
        if form.is_valid():
            join_code = form.cleaned_data.get('join_code')
            academic_class = AcademicClass.objects.filter(join_code=join_code).select_related('course', 'staff__admin').first()
            if not academic_class:
                messages.error(request, f"No academic class found with join code '{join_code}'. Please check with your faculty.")
            else:
                enrollment, created = ClassEnrollment.objects.get_or_create(
                    academic_class=academic_class,
                    student=student,
                    defaults={'is_active': True}
                )
                if not created:
                    if not enrollment.is_active:
                        enrollment.is_active = True
                        enrollment.save()
                        messages.success(request, f"Your enrollment in '{academic_class.name}' has been reactivated!")
                        return redirect(reverse('student_class_workspace', kwargs={'class_id': academic_class.id}))
                    else:
                        messages.info(request, f"You are already enrolled in '{academic_class.name}'.")
                        return redirect(reverse('student_class_workspace', kwargs={'class_id': academic_class.id}))
                else:
                    messages.success(request, f"Successfully joined '{academic_class.name}'!")
                    return redirect(reverse('student_class_workspace', kwargs={'class_id': academic_class.id}))
        else:
            messages.error(request, "Please enter a valid join code.")
    else:
        form = JoinClassForm()
    context = {
        'form': form,
        'page_title': "Join Academic Class"
    }
    return render(request, "class/student_join_class.html", context)


@login_required
def student_my_classes(request):
    if not _verify_student(request):
        return redirect(reverse('login_page'))
    student = get_object_or_404(Student, admin=request.user)
    enrollments = ClassEnrollment.objects.filter(
        student=student,
        is_active=True
    ).select_related('academic_class__course', 'academic_class__staff__admin', 'academic_class__session').order_by('-enrolled_at')
    context = {
        'enrollments': enrollments,
        'page_title': "My Academic Classes"
    }
    return render(request, "class/student_my_classes.html", context)


@login_required
def student_class_workspace(request, class_id):
    if not _verify_student(request):
        return redirect(reverse('login_page'))
    student = get_object_or_404(Student, admin=request.user)
    academic_class = AcademicClass.objects.filter(id=class_id).select_related('course', 'subject', 'session', 'staff__admin').first()
    if not academic_class:
        messages.error(request, "The requested academic class does not exist.")
        return redirect(reverse('student_my_classes'))

    enrollment = ClassEnrollment.objects.filter(academic_class=academic_class, student=student, is_active=True).first()
    if not enrollment:
        messages.error(request, "Access denied. You must join this class with a valid code before accessing its workspace.")
        return redirect(reverse('student_my_classes'))

    classmates_count = ClassEnrollment.objects.filter(academic_class=academic_class, is_active=True).count()

    # Load assignments for this class and map student's submission status
    assignments_qs = academic_class.assignments.filter(is_active=True).select_related('created_by__admin').order_by('-created_at')
    submissions = {
        sub.assignment_id: sub
        for sub in StudentSubmission.objects.filter(assignment__academic_class=academic_class, student=student)
    }

    assignments_data = []
    for assign in assignments_qs:
        user_sub = submissions.get(assign.id)
        if user_sub:
            status_display = user_sub.get_status_display()
            status_code = user_sub.status
        elif assign.is_past_due:
            status_display = 'Overdue'
            status_code = 'OVERDUE'
        else:
            status_display = 'Not Submitted'
            status_code = 'NOT_SUBMITTED'

        assignments_data.append({
            'assignment': assign,
            'submission': user_sub,
            'status_display': status_display,
            'status_code': status_code,
            'is_past_due': assign.is_past_due,
        })

    # Phase 5 — Attendance summary for this class
    att_total = AttendanceReport.objects.filter(
        attendance__academic_class=academic_class, student=student
    ).count()
    att_present = AttendanceReport.objects.filter(
        attendance__academic_class=academic_class, student=student, status=True
    ).count()
    att_absent = att_total - att_present
    att_percent = round((att_present / att_total) * 100, 1) if att_total > 0 else 0

    # Phase 6 — Class Notices
    class_notices = academic_class.notices.all().select_related('created_by')

    # Phase 7 — Student Marks summary for this class
    assessments_qs = academic_class.assessments.all().order_by('-date', '-created_at')
    student_marks_map = {
        m.assessment_id: m
        for m in StudentMark.objects.filter(assessment__academic_class=academic_class, student=student)
    }
    class_marks_data = []
    total_obtained = Decimal('0.00')
    total_max = Decimal('0.00')
    graded_assessments_count = 0

    for ass in assessments_qs:
        m = student_marks_map.get(ass.id)
        if m is not None:
            class_marks_data.append({
                'assessment': ass,
                'mark': m,
                'marks_obtained': m.marks_obtained,
                'max_marks': ass.max_marks,
                'percentage': m.percentage,
                'remarks': m.remarks,
                'is_graded': True,
            })
            total_obtained += m.marks_obtained
            total_max += ass.max_marks
            graded_assessments_count += 1
        else:
            class_marks_data.append({
                'assessment': ass,
                'mark': None,
                'marks_obtained': None,
                'max_marks': ass.max_marks,
                'percentage': None,
                'remarks': '',
                'is_graded': False,
            })

    overall_marks_percentage = round((float(total_obtained) / float(total_max)) * 100, 2) if total_max > 0 else None

    context = {
        'academic_class': academic_class,
        'enrollment': enrollment,
        'classmates_count': classmates_count,
        'assignments_data': assignments_data,
        'assignments_count': len(assignments_data),
        'att_total': att_total,
        'att_present': att_present,
        'att_absent': att_absent,
        'att_percent': att_percent,
        'class_notices': class_notices,
        'class_notices_count': class_notices.count(),
        'class_marks_data': class_marks_data,
        'class_marks_count': len(class_marks_data),
        'graded_marks_count': graded_assessments_count,
        'total_obtained': total_obtained,
        'total_max': total_max,
        'overall_marks_percentage': overall_marks_percentage,
        'page_title': f"{academic_class.name} — Class Workspace"
    }
    return render(request, "class/student_class_workspace.html", context)


# Phase 5 — Class-Based Attendance Management (Student Views)
@login_required
def student_class_attendance(request, class_id):
    if not _verify_student(request):
        return redirect(reverse('login_page'))
    student = get_object_or_404(Student, admin=request.user)
    academic_class = get_object_or_404(
        AcademicClass.objects.select_related('course', 'subject', 'session', 'staff__admin'),
        id=class_id
    )
    enrollment = ClassEnrollment.objects.filter(
        academic_class=academic_class, student=student, is_active=True
    ).first()
    if not enrollment:
        messages.error(request, "Access denied. You are not enrolled in this class.")
        return redirect(reverse('student_my_classes'))

    # Attendance summary
    reports = AttendanceReport.objects.filter(
        attendance__academic_class=academic_class, student=student
    ).select_related('attendance').order_by('-attendance__date')

    att_total = reports.count()
    att_present = reports.filter(status=True).count()
    att_absent = att_total - att_present
    att_percent = round((att_present / att_total) * 100, 1) if att_total > 0 else 0

    # Attendance history
    history = []
    for report in reports:
        history.append({
            'date': report.attendance.date,
            'status': report.status,
        })

    context = {
        'academic_class': academic_class,
        'att_total': att_total,
        'att_present': att_present,
        'att_absent': att_absent,
        'att_percent': att_percent,
        'history': history,
        'page_title': f"Attendance — {academic_class.name}"
    }
    return render(request, "attendance/student_class_attendance.html", context)


# Phase 4 — Assignment Management (Student Views)
@login_required
def student_view_assignment(request, assignment_id):
    if not _verify_student(request):
        return redirect(reverse('login_page'))
    student = get_object_or_404(Student, admin=request.user)
    assignment = get_object_or_404(
        Assignment.objects.select_related('academic_class__course', 'academic_class__staff__admin', 'created_by__admin'),
        id=assignment_id
    )
    academic_class = assignment.academic_class

    # Enforce enrollment check
    enrollment = ClassEnrollment.objects.filter(academic_class=academic_class, student=student, is_active=True).first()
    if not enrollment:
        messages.error(request, "Access denied. You are not enrolled in the class for this assignment.")
        return redirect(reverse('student_my_classes'))

    existing_submission = StudentSubmission.objects.filter(assignment=assignment, student=student).first()
    is_past_due = assignment.is_past_due

    if request.method == 'POST':
        # Backend deadline enforcement:
        if is_past_due:
            messages.error(request, "The submission deadline for this assignment has passed. Submissions are closed.")
            return redirect(reverse('student_view_assignment', kwargs={'assignment_id': assignment.id}))

        form = StudentSubmissionForm(
            request.POST,
            request.FILES,
            has_existing_file=bool(existing_submission and existing_submission.submission_file)
        )
        if form.is_valid():
            try:
                sub_text = form.cleaned_data.get('submission_text', '')
                new_file = form.cleaned_data.get('submission_file')

                if existing_submission:
                    # Update / resubmission workflow before deadline
                    existing_submission.submission_text = sub_text
                    if new_file:
                        existing_submission.submission_file = new_file
                    existing_submission.status = 'SUBMITTED'
                    existing_submission.save()
                    messages.success(request, "Your assignment submission has been updated successfully!")
                else:
                    # First submission
                    StudentSubmission.objects.create(
                        assignment=assignment,
                        student=student,
                        submission_text=sub_text,
                        submission_file=new_file,
                        status='SUBMITTED'
                    )
                    messages.success(request, "Assignment submitted successfully!")

                return redirect(reverse('student_view_assignment', kwargs={'assignment_id': assignment.id}))
            except Exception as e:
                messages.error(request, f"Error submitting assignment: {str(e)}")
        else:
            messages.error(request, "Please correct the submission errors.")
    else:
        initial_data = {}
        if existing_submission:
            initial_data['submission_text'] = existing_submission.submission_text
        form = StudentSubmissionForm(
            initial=initial_data,
            has_existing_file=bool(existing_submission and existing_submission.submission_file)
        )

    context = {
        'assignment': assignment,
        'academic_class': academic_class,
        'submission': existing_submission,
        'form': form,
        'is_past_due': is_past_due,
        'page_title': f"Assignment: {assignment.title}"
    }
    return render(request, "assignment/student_view_assignment.html", context)


@login_required
def student_download_submission_file(request, submission_id):
    if not _verify_student(request):
        return redirect(reverse('login_page'))
    student = get_object_or_404(Student, admin=request.user)
    submission = get_object_or_404(StudentSubmission, id=submission_id)
    if submission.student != student:
        messages.error(request, "Access denied. You cannot access another student's submission file.")
        return redirect(reverse('student_my_classes'))

    if not submission.submission_file:
        raise Http404("No file attached to this submission.")

    file_path = submission.submission_file.path
    if not os.path.exists(file_path):
        raise Http404("The requested file does not exist on the server.")

    return FileResponse(open(file_path, 'rb'), as_attachment=True, filename=os.path.basename(submission.submission_file.name))


@login_required
def download_assignment_resource(request, assignment_id):
    assignment = get_object_or_404(Assignment.objects.select_related('academic_class'), id=assignment_id)
    academic_class = assignment.academic_class

    # Check permission: user must be either staff owner of the class or an enrolled student
    is_staff_owner = (
        request.user.user_type == '2' and
        hasattr(request.user, 'staff') and
        academic_class.staff == request.user.staff
    )
    is_enrolled_student = (
        request.user.user_type == '3' and
        hasattr(request.user, 'student') and
        ClassEnrollment.objects.filter(academic_class=academic_class, student=request.user.student, is_active=True).exists()
    )

    if not (is_staff_owner or is_enrolled_student):
        messages.error(request, "Access denied. You do not have permission to access this resource.")
        if request.user.user_type == '2':
            return redirect(reverse('staff_my_classes'))
        return redirect(reverse('student_my_classes'))

    if not assignment.attachment:
        raise Http404("No resource attachment found for this assignment.")

    file_path = assignment.attachment.path
    if not os.path.exists(file_path):
        raise Http404("The requested file does not exist on the server.")

    return FileResponse(open(file_path, 'rb'), as_attachment=True, filename=os.path.basename(assignment.attachment.name))


# Phase 7 — Marks & Examination Grading (Student Read-Only View)
@login_required
def student_class_marks(request, class_id):
    if not _verify_student(request):
        return redirect(reverse('login_page'))
    student = get_object_or_404(Student, admin=request.user)
    academic_class = get_object_or_404(
        AcademicClass.objects.select_related('course', 'subject', 'session', 'staff__admin'),
        id=class_id
    )
    enrollment = ClassEnrollment.objects.filter(
        academic_class=academic_class,
        student=student,
        is_active=True
    ).first()
    if not enrollment:
        messages.error(request, "Access denied. You are not enrolled in this academic class.")
        return redirect(reverse('student_my_classes'))

    if request.method != 'GET':
        messages.error(request, "Method Not Allowed. Marks view is strictly read-only.")
        return HttpResponseRedirect(reverse('student_class_marks', kwargs={'class_id': class_id}))

    assessments = academic_class.assessments.all().order_by('-date', '-created_at')
    student_marks_map = {
        m.assessment_id: m
        for m in StudentMark.objects.filter(assessment__academic_class=academic_class, student=student)
    }

    marks_data = []
    total_obtained = Decimal('0.00')
    total_max = Decimal('0.00')
    graded_count = 0

    for ass in assessments:
        m = student_marks_map.get(ass.id)
        if m is not None:
            marks_data.append({
                'assessment': ass,
                'mark': m,
                'marks_obtained': m.marks_obtained,
                'max_marks': ass.max_marks,
                'percentage': m.percentage,
                'remarks': m.remarks,
                'is_graded': True,
            })
            total_obtained += m.marks_obtained
            total_max += ass.max_marks
            graded_count += 1
        else:
            marks_data.append({
                'assessment': ass,
                'mark': None,
                'marks_obtained': None,
                'max_marks': ass.max_marks,
                'percentage': None,
                'remarks': '',
                'is_graded': False,
            })

    overall_percentage = round((float(total_obtained) / float(total_max)) * 100, 2) if total_max > 0 else None

    context = {
        'academic_class': academic_class,
        'enrollment': enrollment,
        'marks_data': marks_data,
        'total_assessments': assessments.count(),
        'graded_count': graded_count,
        'total_obtained': total_obtained,
        'total_max': total_max,
        'overall_percentage': overall_percentage,
        'page_title': f"{academic_class.name} — My Marks"
    }
    return render(request, 'marks/student_class_marks.html', context)



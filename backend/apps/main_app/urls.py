"""college_management_system URL Configuration

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/3.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.urls import path

from main_app.EditResultView import EditResultView

from . import hod_views, staff_views, student_views, views

urlpatterns = [
    path("", views.landing, name='landing'),
    path("login/", views.login_page, name='login_page'),
    path("get_attendance", views.get_attendance, name='get_attendance'),
    path("firebase-messaging-sw.js", views.showFirebaseJS, name='showFirebaseJS'),
    path("signup/", views.signup, name='signup'),
    path("doLogin/", views.doLogin, name='user_login'),
    path("logout_user/", views.logout_user, name='user_logout'),
    path("admin/home/", hod_views.admin_home, name='admin_home'),
    path("staff/add", hod_views.add_staff, name='add_staff'),
    path("course/add", hod_views.add_course, name='add_course'),
    path("send_student_notification/", hod_views.send_student_notification,
         name='send_student_notification'),
    path("send_staff_notification/", hod_views.send_staff_notification,
         name='send_staff_notification'),
    path("add_session/", hod_views.add_session, name='add_session'),
    path("admin_notify_student", hod_views.admin_notify_student,
         name='admin_notify_student'),
    path("admin_notify_staff", hod_views.admin_notify_staff,
         name='admin_notify_staff'),
    path("admin_view_profile", hod_views.admin_view_profile,
         name='admin_view_profile'),
    path("check_email_availability", hod_views.check_email_availability,
         name="check_email_availability"),
    path("session/manage/", hod_views.manage_session, name='manage_session'),
    path("session/edit/<int:session_id>",
         hod_views.edit_session, name='edit_session'),
    path("student/view/feedback/", hod_views.student_feedback_message,
         name="student_feedback_message",),
    path("staff/view/feedback/", hod_views.staff_feedback_message,
         name="staff_feedback_message",),
    path("student/view/leave/", hod_views.view_student_leave,
         name="view_student_leave",),
    path("staff/view/leave/", hod_views.view_staff_leave, name="view_staff_leave",),
    path("attendance/view/", hod_views.admin_view_attendance,
         name="admin_view_attendance",),
    path("attendance/fetch/", hod_views.get_admin_attendance,
         name='get_admin_attendance'),
    path("student/add/", hod_views.add_student, name='add_student'),
    path("subject/add/", hod_views.add_subject, name='add_subject'),
    path("staff/manage/", hod_views.manage_staff, name='manage_staff'),
    path("student/manage/", hod_views.manage_student, name='manage_student'),
    path("course/manage/", hod_views.manage_course, name='manage_course'),
    path("subject/manage/", hod_views.manage_subject, name='manage_subject'),
    path("staff/edit/<int:staff_id>", hod_views.edit_staff, name='edit_staff'),
    path("staff/delete/<int:staff_id>",
         hod_views.delete_staff, name='delete_staff'),

    path("course/delete/<int:course_id>",
         hod_views.delete_course, name='delete_course'),

    path("subject/delete/<int:subject_id>",
         hod_views.delete_subject, name='delete_subject'),

    path("session/delete/<int:session_id>",
         hod_views.delete_session, name='delete_session'),

    path("student/delete/<int:student_id>",
         hod_views.delete_student, name='delete_student'),
    path("student/edit/<int:student_id>",
         hod_views.edit_student, name='edit_student'),
    path("course/edit/<int:course_id>",
         hod_views.edit_course, name='edit_course'),
    path("subject/edit/<int:subject_id>",
         hod_views.edit_subject, name='edit_subject'),

    # Phase 6 — College Notices & Announcements (Admin)
    path("notice/manage/", hod_views.admin_manage_notices, name='admin_manage_notices'),
    path("notice/create/", hod_views.admin_create_notice, name='admin_create_notice'),
    path("notice/<int:notice_id>/edit/", hod_views.admin_edit_notice, name='admin_edit_notice'),
    path("notice/<int:notice_id>/delete/", hod_views.admin_delete_notice, name='admin_delete_notice'),


    # Staff
    path("staff/home/", staff_views.staff_home, name='staff_home'),
    path("staff/apply/leave/", staff_views.staff_apply_leave,
         name='staff_apply_leave'),
    path("staff/feedback/", staff_views.staff_feedback, name='staff_feedback'),
    path("staff/view/profile/", staff_views.staff_view_profile,
         name='staff_view_profile'),
    path("staff/attendance/take/", staff_views.staff_take_attendance,
         name='staff_take_attendance'),
    path("staff/attendance/update/", staff_views.staff_update_attendance,
         name='staff_update_attendance'),
    path("staff/get_students/", staff_views.get_students, name='get_students'),
     path("staff/class/create/", staff_views.staff_create_class, name='staff_create_class'),
     path("staff/classes/", staff_views.staff_my_classes, name='staff_my_classes'),
     path("staff/class/<int:class_id>/", staff_views.staff_class_workspace, name='staff_class_workspace'),
     path("staff/class/<int:class_id>/assignment/create/", staff_views.staff_create_assignment, name='staff_create_assignment'),
     path("staff/assignment/<int:assignment_id>/edit/", staff_views.staff_edit_assignment, name='staff_edit_assignment'),
     path("staff/assignment/<int:assignment_id>/delete/", staff_views.staff_delete_assignment, name='staff_delete_assignment'),
     path("staff/assignment/<int:assignment_id>/submissions/", staff_views.staff_assignment_submissions, name='staff_assignment_submissions'),
     path("staff/submission/<int:submission_id>/review/", staff_views.staff_review_submission, name='staff_review_submission'),
     path("staff/submission/<int:submission_id>/download/", staff_views.staff_download_submission_file, name='staff_download_submission_file'),

     # Phase 5 — Class-Based Attendance
     path("staff/class/<int:class_id>/attendance/take/", staff_views.staff_class_take_attendance, name='staff_class_take_attendance'),
     path("staff/class/<int:class_id>/attendance/history/", staff_views.staff_class_attendance_history, name='staff_class_attendance_history'),
     path("staff/class/<int:class_id>/attendance/<int:attendance_id>/edit/", staff_views.staff_class_edit_attendance, name='staff_class_edit_attendance'),

     # Phase 6 — Class Notices (Faculty)
     path("staff/class/<int:class_id>/notice/create/", staff_views.staff_create_class_notice, name='staff_create_class_notice'),
     path("staff/notice/<int:notice_id>/edit/", staff_views.staff_edit_class_notice, name='staff_edit_class_notice'),
     path("staff/notice/<int:notice_id>/delete/", staff_views.staff_delete_class_notice, name='staff_delete_class_notice'),

     path("staff/attendance/fetch/", staff_views.get_student_attendance,
          name='get_student_attendance'),
     path("staff/attendance/save/",
          staff_views.save_attendance, name='save_attendance'),
     path("staff/attendance/update_save/",
          staff_views.update_attendance, name='update_attendance'),
     path("staff/fcmtoken/", staff_views.staff_fcmtoken, name='staff_fcmtoken'),
     path("staff/view/notification/", staff_views.staff_view_notification,
          name="staff_view_notification"),
     path("staff/result/add/", staff_views.staff_add_result, name='staff_add_result'),
     path("staff/result/edit/", EditResultView.as_view(),
          name='edit_student_result'),
     path('staff/result/fetch/', staff_views.fetch_student_result,
          name='fetch_student_result'),



    # Student
    path("student/home/", student_views.student_home, name='student_home'),
    path("student/view/attendance/", student_views.student_view_attendance,
         name='student_view_attendance'),
    path("student/apply/leave/", student_views.student_apply_leave,
         name='student_apply_leave'),
    path("student/feedback/", student_views.student_feedback,
         name='student_feedback'),
    path("student/view/profile/", student_views.student_view_profile,
         name='student_view_profile'),
    path("student/fcmtoken/", student_views.student_fcmtoken,
         name='student_fcmtoken'),

    path("student/class/join/", student_views.student_join_class, name='student_join_class'),
    path("student/classes/", student_views.student_my_classes, name='student_my_classes'),
    path("student/class/<int:class_id>/", student_views.student_class_workspace, name='student_class_workspace'),
    path("student/assignment/<int:assignment_id>/", student_views.student_view_assignment, name='student_view_assignment'),
    path("student/submission/<int:submission_id>/download/", student_views.student_download_submission_file, name='student_download_submission_file'),
    path("assignment/<int:assignment_id>/resource/download/", student_views.download_assignment_resource, name='download_assignment_resource'),

    # Phase 5 — Student Class Attendance
    path("student/class/<int:class_id>/attendance/", student_views.student_class_attendance, name='student_class_attendance'),

    path("student/view/notification/", student_views.student_view_notification,
         name="student_view_notification"),
    path('student/view/result/', student_views.student_view_result,
         name='student_view_result'),

    # Phase 6 — Shared Notice Detail & Secure Download
    path("notice/<int:notice_id>/", views.view_notice_detail, name='view_notice_detail'),
    path("notice/<int:notice_id>/download/", views.download_notice_attachment, name='download_notice_attachment'),

    # Phase 7 — Marks & Examination Grading (Faculty)
    path("staff/class/<int:class_id>/marks/", staff_views.staff_class_marks_overview, name='staff_class_marks_overview'),
    path("staff/class/<int:class_id>/assessment/create/", staff_views.staff_create_assessment, name='staff_create_assessment'),
    path("staff/assessment/<int:assessment_id>/edit/", staff_views.staff_edit_assessment, name='staff_edit_assessment'),
    path("staff/assessment/<int:assessment_id>/delete/", staff_views.staff_delete_assessment, name='staff_delete_assessment'),
    path("staff/assessment/<int:assessment_id>/marks/", staff_views.staff_enter_class_marks, name='staff_enter_class_marks'),

    # Phase 7 — Marks & Examination Grading (Student Read-Only)
    path("student/class/<int:class_id>/marks/", student_views.student_class_marks, name='student_class_marks'),
]


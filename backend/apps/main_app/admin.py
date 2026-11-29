from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import *
# Register your models here.


class UserModel(UserAdmin):
    ordering = ('email',)


admin.site.register(CustomUser, UserModel)
admin.site.register(Staff)
admin.site.register(Student)
admin.site.register(Course)
admin.site.register(Subject)
admin.site.register(Session)
admin.site.register(AcademicClass)
admin.site.register(ClassEnrollment)


class AssignmentAdmin(admin.ModelAdmin):
    list_display = ('title', 'academic_class', 'created_by', 'due_date', 'is_active', 'created_at')
    list_filter = ('academic_class', 'is_active', 'created_at')
    search_fields = ('title', 'description', 'academic_class__name')


class StudentSubmissionAdmin(admin.ModelAdmin):
    list_display = ('assignment', 'student', 'status', 'submitted_at', 'updated_at', 'reviewed_at')
    list_filter = ('status', 'submitted_at', 'assignment__academic_class')
    search_fields = ('assignment__title', 'student__admin__first_name', 'student__admin__last_name', 'student__admin__email')


admin.site.register(Assignment, AssignmentAdmin)
admin.site.register(StudentSubmission, StudentSubmissionAdmin)


class AttendanceAdmin(admin.ModelAdmin):
    list_display = ('subject', 'academic_class', 'date', 'session', 'created_at')
    list_filter = ('academic_class', 'subject', 'session', 'date')
    search_fields = ('subject__name', 'academic_class__name')


class AttendanceReportAdmin(admin.ModelAdmin):
    list_display = ('student', 'attendance', 'status', 'created_at')
    list_filter = ('status', 'attendance__academic_class', 'attendance__subject', 'attendance__date')
    search_fields = ('student__admin__first_name', 'student__admin__last_name', 'student__admin__email')


admin.site.register(Attendance, AttendanceAdmin)
admin.site.register(AttendanceReport, AttendanceReportAdmin)


class NoticeAdmin(admin.ModelAdmin):
    list_display = ('title', 'scope', 'academic_class', 'created_by', 'is_pinned', 'created_at')
    list_filter = ('scope', 'is_pinned', 'created_at', 'academic_class')
    search_fields = ('title', 'content', 'academic_class__name', 'created_by__email')


admin.site.register(Notice, NoticeAdmin)


class AssessmentAdmin(admin.ModelAdmin):
    list_display = ('title', 'assessment_type', 'academic_class', 'max_marks', 'date', 'created_by', 'created_at')
    list_filter = ('assessment_type', 'academic_class', 'date', 'created_at')
    search_fields = ('title', 'academic_class__name', 'created_by__admin__first_name', 'created_by__admin__last_name')


class StudentMarkAdmin(admin.ModelAdmin):
    list_display = ('student', 'assessment', 'marks_obtained', 'created_at', 'updated_at')
    list_filter = ('assessment__academic_class', 'assessment__assessment_type', 'assessment')
    search_fields = ('student__admin__first_name', 'student__admin__last_name', 'student__admin__email', 'assessment__title')


admin.site.register(Assessment, AssessmentAdmin)
admin.site.register(StudentMark, StudentMarkAdmin)
admin.site.register(StudentResult)

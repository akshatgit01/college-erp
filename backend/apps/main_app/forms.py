import os
from django import forms
from django.forms.widgets import DateInput
from django.db.models import Q
from django.utils import timezone

from .models import *


class FormSettings(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super(FormSettings, self).__init__(*args, **kwargs)
        # Here make some changes such as:
        for field in self.visible_fields():
            field.field.widget.attrs['class'] = 'form-control'


class CustomUserForm(FormSettings):
    email = forms.EmailField(required=True)
    gender = forms.ChoiceField(choices=[('M', 'Male'), ('F', 'Female')])
    first_name = forms.CharField(required=True)
    last_name = forms.CharField(required=True)
    address = forms.CharField(widget=forms.Textarea)
    password = forms.CharField(widget=forms.PasswordInput)
    widget = {
        'password': forms.PasswordInput(),
    }
    profile_pic = forms.ImageField()

    def __init__(self, *args, **kwargs):
        super(CustomUserForm, self).__init__(*args, **kwargs)

        if kwargs.get('instance'):
            instance = kwargs.get('instance').admin.__dict__
            self.fields['password'].required = False
            for field in CustomUserForm.Meta.fields:
                self.fields[field].initial = instance.get(field)
            if self.instance.pk is not None:
                self.fields['password'].widget.attrs['placeholder'] = "Fill this only if you wish to update password"

    def clean_email(self, *args, **kwargs):
        formEmail = self.cleaned_data['email'].lower()
        if self.instance.pk is None:  # Insert
            if CustomUser.objects.filter(email=formEmail).exists():
                raise forms.ValidationError(
                    "The given email is already registered")
        else:  # Update
            dbEmail = self.Meta.model.objects.get(
                id=self.instance.pk).admin.email.lower()
            if dbEmail != formEmail:  # There has been changes
                if CustomUser.objects.filter(email=formEmail).exists():
                    raise forms.ValidationError("The given email is already registered")

        return formEmail

    class Meta:
        model = CustomUser
        fields = ['first_name', 'last_name', 'email', 'gender',  'password','profile_pic', 'address' ]


class StudentForm(CustomUserForm):
    def __init__(self, *args, **kwargs):
        super(StudentForm, self).__init__(*args, **kwargs)

    class Meta(CustomUserForm.Meta):
        model = Student
        fields = CustomUserForm.Meta.fields + \
            ['course', 'session']


class AdminForm(CustomUserForm):
    def __init__(self, *args, **kwargs):
        super(AdminForm, self).__init__(*args, **kwargs)

    class Meta(CustomUserForm.Meta):
        model = Admin
        fields = CustomUserForm.Meta.fields


class StaffForm(CustomUserForm):
    def __init__(self, *args, **kwargs):
        super(StaffForm, self).__init__(*args, **kwargs)

    class Meta(CustomUserForm.Meta):
        model = Staff
        fields = CustomUserForm.Meta.fields + \
            ['course' ]


class CourseForm(FormSettings):
    def __init__(self, *args, **kwargs):
        super(CourseForm, self).__init__(*args, **kwargs)

    class Meta:
        fields = ['name']
        model = Course


class SubjectForm(FormSettings):

    def __init__(self, *args, **kwargs):
        super(SubjectForm, self).__init__(*args, **kwargs)

    class Meta:
        model = Subject
        fields = ['name', 'staff', 'course']


class SessionForm(FormSettings):
    def __init__(self, *args, **kwargs):
        super(SessionForm, self).__init__(*args, **kwargs)

    class Meta:
        model = Session
        fields = '__all__'
        widgets = {
            'start_year': DateInput(attrs={'type': 'date'}),
            'end_year': DateInput(attrs={'type': 'date'}),
        }


class LeaveReportStaffForm(FormSettings):
    def __init__(self, *args, **kwargs):
        super(LeaveReportStaffForm, self).__init__(*args, **kwargs)

    class Meta:
        model = LeaveReportStaff
        fields = ['date', 'message']
        widgets = {
            'date': DateInput(attrs={'type': 'date'}),
        }


class FeedbackStaffForm(FormSettings):

    def __init__(self, *args, **kwargs):
        super(FeedbackStaffForm, self).__init__(*args, **kwargs)

    class Meta:
        model = FeedbackStaff
        fields = ['feedback']


class LeaveReportStudentForm(FormSettings):
    def __init__(self, *args, **kwargs):
        super(LeaveReportStudentForm, self).__init__(*args, **kwargs)

    class Meta:
        model = LeaveReportStudent
        fields = ['date', 'message']
        widgets = {
            'date': DateInput(attrs={'type': 'date'}),
        }


class FeedbackStudentForm(FormSettings):

    def __init__(self, *args, **kwargs):
        super(FeedbackStudentForm, self).__init__(*args, **kwargs)

    class Meta:
        model = FeedbackStudent
        fields = ['feedback']


class StudentEditForm(CustomUserForm):
    def __init__(self, *args, **kwargs):
        super(StudentEditForm, self).__init__(*args, **kwargs)

    class Meta(CustomUserForm.Meta):
        model = Student
        fields = CustomUserForm.Meta.fields 


class StaffEditForm(CustomUserForm):
    def __init__(self, *args, **kwargs):
        super(StaffEditForm, self).__init__(*args, **kwargs)

    class Meta(CustomUserForm.Meta):
        model = Staff
        fields = CustomUserForm.Meta.fields


class EditResultForm(FormSettings):
    session_year = forms.ModelChoiceField(
        label="Session Year", queryset=Session.objects.none(), required=True)

    def __init__(self, *args, **kwargs):
        super(EditResultForm, self).__init__(*args, **kwargs)
        self.fields['session_year'].queryset = Session.objects.all()

    class Meta:
        model = StudentResult
        fields = ['session_year', 'subject', 'student', 'test', 'exam']


class AcademicClassForm(FormSettings):
    course = forms.ModelChoiceField(queryset=Course.objects.none(), required=True, empty_label="Select Course")
    subject = forms.ModelChoiceField(queryset=Subject.objects.none(), required=False, empty_label="Select Subject (Optional)")
    session = forms.ModelChoiceField(queryset=Session.objects.none(), required=True, empty_label="Select Academic Session")

    def __init__(self, *args, **kwargs):
        staff = kwargs.pop('staff', None)
        super(AcademicClassForm, self).__init__(*args, **kwargs)
        self.fields['course'].queryset = Course.objects.all()
        if staff:
            self.fields['subject'].queryset = Subject.objects.filter(Q(staff=staff) | Q(course=staff.course))
        else:
            self.fields['subject'].queryset = Subject.objects.all()
        self.fields['session'].queryset = Session.objects.all()
        self.fields['name'].widget.attrs.update({'placeholder': 'e.g. Data Structures & Algorithms'})
        self.fields['semester'].widget.attrs.update({'placeholder': 'e.g. Semester 5 or 3rd Year'})
        self.fields['section'].widget.attrs.update({'placeholder': 'e.g. Section A'})
        self.fields['description'].widget.attrs.update({'rows': 3, 'placeholder': 'Optional class overview, room, or syllabus notes'})

    class Meta:
        model = AcademicClass
        fields = ['name', 'course', 'subject', 'session', 'semester', 'section', 'description']


class JoinClassForm(forms.Form):
    join_code = forms.CharField(
        max_length=20,
        required=True,
        label="Class Join Code",
        widget=forms.TextInput(attrs={
            'class': 'form-control form-control-lg text-uppercase font-weight-bold text-center',
            'placeholder': 'e.g. K7X9-M2W4',
            'autocomplete': 'off',
            'maxlength': '20'
        })
    )

    def clean_join_code(self):
        code = self.cleaned_data.get('join_code', '').strip().upper()
        if not code:
            raise forms.ValidationError("Please enter a valid class join code.")
        return code


# Phase 4 — Assignment Management File Validation & Forms
ALLOWED_ASSIGNMENT_EXTENSIONS = {
    '.pdf', '.doc', '.docx', '.txt', '.zip', '.rar', '.tar', '.gz',
    '.py', '.java', '.cpp', '.c', '.html', '.css', '.js',
    '.png', '.jpg', '.jpeg'
}

PROHIBITED_EXTENSIONS = {
    '.exe', '.bat', '.cmd', '.sh', '.php', '.vbs', '.ps1', '.msi', '.jar', '.com', '.pif', '.scr'
}

MAX_ASSIGNMENT_FILE_SIZE = 10 * 1024 * 1024  # 10 MB


def validate_assignment_file(uploaded_file):
    if not uploaded_file:
        return uploaded_file
    if uploaded_file.size > MAX_ASSIGNMENT_FILE_SIZE:
        raise forms.ValidationError("File size exceeds 10MB limit. Please upload a smaller file.")

    filename = uploaded_file.name
    _, ext = os.path.splitext(filename)
    ext = ext.lower()

    if ext in PROHIBITED_EXTENSIONS:
        raise forms.ValidationError(f"File type '{ext}' is prohibited for security reasons.")

    if ext not in ALLOWED_ASSIGNMENT_EXTENSIONS:
        allowed_list = ", ".join(sorted(ALLOWED_ASSIGNMENT_EXTENSIONS))
        raise forms.ValidationError(f"Unsupported file format '{ext}'. Allowed types: {allowed_list}")

    return uploaded_file


class AssignmentForm(FormSettings):
    due_date = forms.DateTimeField(
        widget=forms.DateTimeInput(
            attrs={
                'type': 'datetime-local',
                'class': 'form-control',
            },
            format='%Y-%m-%dT%H:%M'
        ),
        input_formats=['%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M'],
        label="Due Date & Time"
    )

    def __init__(self, *args, **kwargs):
        super(AssignmentForm, self).__init__(*args, **kwargs)
        self.fields['title'].widget.attrs.update({'placeholder': 'e.g. Binary Search Tree Implementation'})
        self.fields['description'].widget.attrs.update({
            'rows': 4,
            'placeholder': 'Detailed instructions, problem statements, requirements, and deliverables...'
        })
        self.fields['attachment'].required = False
        self.fields['attachment'].widget.attrs.update({'class': 'form-control-file'})
        if self.instance and self.instance.pk and self.instance.due_date:
            self.initial['due_date'] = self.instance.due_date.strftime('%Y-%m-%dT%H:%M')

    def clean_due_date(self):
        due_date = self.cleaned_data.get('due_date')
        if due_date:
            if timezone.is_naive(due_date):
                due_date = timezone.make_aware(due_date, timezone.get_current_timezone())
            if not self.instance.pk and due_date <= timezone.now():
                raise forms.ValidationError("Due date must be in the future.")
        return due_date

    def clean_attachment(self):
        attachment = self.cleaned_data.get('attachment')
        if attachment:
            validate_assignment_file(attachment)
        return attachment

    class Meta:
        model = Assignment
        fields = ['title', 'description', 'due_date', 'attachment']


class StudentSubmissionForm(forms.Form):
    submission_text = forms.CharField(
        required=False,
        label="Written Response / Explanation",
        widget=forms.Textarea(attrs={
            'rows': 4,
            'class': 'form-control',
            'placeholder': 'Type your explanation, report summary, answers, or code here...'
        })
    )
    submission_file = forms.FileField(
        required=False,
        label="Attach File / Document",
        widget=forms.FileInput(attrs={'class': 'form-control-file'})
    )

    def __init__(self, *args, has_existing_file=False, **kwargs):
        super(StudentSubmissionForm, self).__init__(*args, **kwargs)
        self.has_existing_file = has_existing_file

    def clean(self):
        cleaned_data = super().clean()
        text = cleaned_data.get('submission_text', '').strip()
        uploaded_file = cleaned_data.get('submission_file')

        if not text and not uploaded_file and not self.has_existing_file:
            raise forms.ValidationError("Please provide either a written response or upload a submission file.")

        if uploaded_file:
            validate_assignment_file(uploaded_file)

        return cleaned_data


class SubmissionReviewForm(forms.Form):
    status = forms.ChoiceField(
        choices=StudentSubmission.STATUS_CHOICES,
        widget=forms.Select(attrs={'class': 'form-control font-weight-bold'}),
        label="Review Decision"
    )
    faculty_feedback = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'rows': 3,
            'class': 'form-control',
            'placeholder': 'Add constructive feedback, strengths, remarks, or notes for the student...'
        }),
        label="Faculty Feedback / Remarks"
    )


# Phase 6 — Class Notices & Announcements File Validation & Forms
ALLOWED_NOTICE_EXTENSIONS = {
    '.pdf', '.doc', '.docx', '.txt', '.ppt', '.pptx', '.xls', '.xlsx',
    '.zip', '.rar', '.png', '.jpg', '.jpeg'
}

PROHIBITED_NOTICE_EXTENSIONS = {
    '.exe', '.bat', '.cmd', '.sh', '.php', '.vbs', '.ps1', '.msi', '.jar', '.com', '.pif', '.scr'
}

MAX_NOTICE_FILE_SIZE = 10 * 1024 * 1024  # 10 MB


def validate_notice_file(uploaded_file):
    if not uploaded_file:
        return uploaded_file
    if uploaded_file.size > MAX_NOTICE_FILE_SIZE:
        raise forms.ValidationError("File size exceeds 10MB limit. Please upload a smaller file.")

    filename = uploaded_file.name
    _, ext = os.path.splitext(filename)
    ext = ext.lower()

    if ext in PROHIBITED_NOTICE_EXTENSIONS:
        raise forms.ValidationError(f"File type '{ext}' is prohibited for security reasons.")

    if ext not in ALLOWED_NOTICE_EXTENSIONS:
        allowed_list = ", ".join(sorted(ALLOWED_NOTICE_EXTENSIONS))
        raise forms.ValidationError(f"Unsupported file format '{ext}'. Allowed types: {allowed_list}")

    return uploaded_file


class CollegeNoticeForm(FormSettings):
    is_pinned = forms.BooleanField(
        required=False,
        label="Pin to top of college notices",
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )

    def __init__(self, *args, **kwargs):
        super(CollegeNoticeForm, self).__init__(*args, **kwargs)
        self.fields['title'].widget.attrs.update({'placeholder': 'e.g. Mid-Term Examination Schedule Announced'})
        self.fields['content'].widget.attrs.update({
            'rows': 5,
            'placeholder': 'Enter announcement details, instructions, or official memo text...'
        })
        self.fields['attachment'].required = False
        self.fields['attachment'].widget.attrs.update({'class': 'form-control-file'})
        self.fields['is_pinned'].widget.attrs['class'] = 'form-check-input'

    def clean_attachment(self):
        attachment = self.cleaned_data.get('attachment')
        if attachment:
            validate_notice_file(attachment)
        return attachment

    class Meta:
        model = Notice
        fields = ['title', 'content', 'attachment', 'is_pinned']


class ClassNoticeForm(FormSettings):
    is_pinned = forms.BooleanField(
        required=False,
        label="Pin to top of class notices",
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )

    def __init__(self, *args, **kwargs):
        super(ClassNoticeForm, self).__init__(*args, **kwargs)
        self.fields['title'].widget.attrs.update({'placeholder': 'e.g. Lecture 4 Slides & Supplementary Reading'})
        self.fields['content'].widget.attrs.update({
            'rows': 5,
            'placeholder': 'Write your announcement, lecture update, or note to enrolled students...'
        })
        self.fields['attachment'].required = False
        self.fields['attachment'].widget.attrs.update({'class': 'form-control-file'})
        self.fields['is_pinned'].widget.attrs['class'] = 'form-check-input'

    def clean_attachment(self):
        attachment = self.cleaned_data.get('attachment')
        if attachment:
            validate_notice_file(attachment)
        return attachment

    class Meta:
        model = Notice
        fields = ['title', 'content', 'attachment', 'is_pinned']


# Phase 7 — Marks & Examination Grading Forms
class AssessmentForm(FormSettings):
    def __init__(self, *args, **kwargs):
        super(AssessmentForm, self).__init__(*args, **kwargs)
        self.fields['title'].widget.attrs.update({
            'placeholder': 'e.g. Mid-Term Examination, Quiz 1, Lab Practical'
        })
        self.fields['max_marks'].widget.attrs.update({
            'placeholder': 'e.g. 50 or 100',
            'min': '0.01',
            'step': '0.01'
        })
        self.fields['date'].widget = DateInput(attrs={'type': 'date', 'class': 'form-control'})

    def clean_max_marks(self):
        max_marks = self.cleaned_data.get('max_marks')
        if max_marks is None or max_marks <= 0:
            raise forms.ValidationError("Maximum marks must be greater than 0.")
        if max_marks > 10000:
            raise forms.ValidationError("Maximum marks cannot exceed 10,000.")
        return max_marks

    class Meta:
        model = Assessment
        fields = ['title', 'assessment_type', 'max_marks', 'date']




from django.contrib.auth.hashers import make_password
from django.contrib.auth.models import UserManager
from django.dispatch import receiver
from django.db.models.signals import post_save
from django.db import models
from django.contrib.auth.models import AbstractUser
from datetime import datetime, timedelta
from django.utils import timezone
import secrets
import string

def expiry():
    """Retained for historical migration serialization in 0001_initial."""
    return datetime.today() + timedelta(days=14)





class CustomUserManager(UserManager):
    def _create_user(self, email, password, **extra_fields):
        email = self.normalize_email(email)
        user = CustomUser(email=email, **extra_fields)
        user.password = make_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)

        assert extra_fields["is_staff"]
        assert extra_fields["is_superuser"]
        return self._create_user(email, password, **extra_fields)


class Session(models.Model):
    start_year = models.DateField()
    end_year = models.DateField()

    def __str__(self):
        return "From " + str(self.start_year) + " to " + str(self.end_year)


class CustomUser(AbstractUser):
    USER_TYPE = ((1, "HOD"), (2, "Staff"), (3, "Student"))
    GENDER = [("M", "Male"), ("F", "Female")]
    
    
    username = None  # Removed username, using email instead
    email = models.EmailField(unique=True)
    user_type = models.CharField(default=1, choices=USER_TYPE, max_length=1)
    gender = models.CharField(max_length=1, choices=GENDER)
    profile_pic = models.ImageField()
    address = models.TextField()
    fcm_token = models.TextField(default="")  # For firebase notifications
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []
    objects = CustomUserManager()

    @property
    def profile_pic_url(self):
        if not self.profile_pic:
            return ""
        val = str(self.profile_pic)
        if val.startswith('/media/'):
            return val
        if val.startswith('media/'):
            return '/' + val
        return '/media/' + val

    def __str__(self):
        full_name = f"{self.first_name} {self.last_name}".strip()
        return full_name if full_name else self.email


class Admin(models.Model):
    admin = models.OneToOneField(CustomUser, on_delete=models.CASCADE)



class Course(models.Model):
    name = models.CharField(max_length=120)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name


class Student(models.Model):
    admin = models.OneToOneField(CustomUser, on_delete=models.CASCADE)
    course = models.ForeignKey(Course, on_delete=models.DO_NOTHING, null=True, blank=False)
    session = models.ForeignKey(Session, on_delete=models.DO_NOTHING, null=True)

    def __str__(self):
        return self.admin.last_name + ", " + self.admin.first_name


class Staff(models.Model):
    course = models.ForeignKey(Course, on_delete=models.DO_NOTHING, null=True, blank=False)
    admin = models.OneToOneField(CustomUser, on_delete=models.CASCADE)

    def __str__(self):
        return self.admin.first_name + " " +  self.admin.last_name


class Subject(models.Model):
    name = models.CharField(max_length=120)
    staff = models.ForeignKey(Staff,on_delete=models.CASCADE,)
    course = models.ForeignKey(Course, on_delete=models.CASCADE)
    updated_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class AcademicClass(models.Model):
    name = models.CharField(max_length=120)
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='academic_classes')
    subject = models.ForeignKey(Subject, on_delete=models.SET_NULL, null=True, blank=True, related_name='academic_classes')
    session = models.ForeignKey(Session, on_delete=models.CASCADE, related_name='academic_classes')
    semester = models.CharField(max_length=50, blank=True, default='')
    section = models.CharField(max_length=50, blank=True, default='')
    staff = models.ForeignKey(Staff, on_delete=models.CASCADE, related_name='academic_classes')
    join_code = models.CharField(max_length=20, unique=True, db_index=True)
    description = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        sec_str = f" ({self.section})" if self.section else ""
        return f"{self.name}{sec_str} - {self.course.name}"

    def save(self, *args, **kwargs):
        if not self.join_code:
            self.join_code = self.generate_unique_code()
        super().save(*args, **kwargs)

    @classmethod
    def generate_unique_code(cls):
        clean_chars = ''.join(c for c in (string.ascii_uppercase + string.digits) if c not in '0O1I')
        for _ in range(100):
            p1 = ''.join(secrets.choice(clean_chars) for _ in range(4))
            p2 = ''.join(secrets.choice(clean_chars) for _ in range(4))
            code = f"{p1}-{p2}"
            if not cls.objects.filter(join_code=code).exists():
                return code
        return secrets.token_hex(4).upper()


class ClassEnrollment(models.Model):
    academic_class = models.ForeignKey(AcademicClass, on_delete=models.CASCADE, related_name='enrollments')
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='class_enrollments')
    enrolled_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ('academic_class', 'student')

    def __str__(self):
        return f"{self.student} enrolled in {self.academic_class.name}"


class Assignment(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(help_text="Instructions and details for the assignment")
    academic_class = models.ForeignKey(AcademicClass, on_delete=models.CASCADE, related_name='assignments')
    created_by = models.ForeignKey(Staff, on_delete=models.CASCADE, related_name='created_assignments')
    due_date = models.DateTimeField(help_text="Submission deadline")
    attachment = models.FileField(upload_to='assignments/resources/', null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} - {self.academic_class.name}"

    @property
    def is_past_due(self):
        return timezone.now() > self.due_date


class StudentSubmission(models.Model):
    STATUS_CHOICES = (
        ('SUBMITTED', 'Submitted'),
        ('REVIEWED', 'Reviewed'),
        ('APPROVED', 'Approved'),
        ('REVISION_REQUESTED', 'Returned/Needs Revision'),
    )

    assignment = models.ForeignKey(Assignment, on_delete=models.CASCADE, related_name='submissions')
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='assignment_submissions')
    submission_file = models.FileField(upload_to='assignments/submissions/', null=True, blank=True)
    submission_text = models.TextField(blank=True, default='')
    submitted_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default='SUBMITTED')
    faculty_feedback = models.TextField(blank=True, default='')
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ('assignment', 'student')
        ordering = ['-updated_at']

    def __str__(self):
        return f"{self.student} - {self.assignment.title} ({self.status})"


class Attendance(models.Model):
    session = models.ForeignKey(Session, on_delete=models.DO_NOTHING)
    subject = models.ForeignKey(Subject, on_delete=models.DO_NOTHING)
    academic_class = models.ForeignKey(
        AcademicClass, on_delete=models.CASCADE, null=True, blank=True,
        related_name='attendance_sessions',
        help_text="Links this attendance to a specific academic class (Phase 5)."
    )
    date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date']
        constraints = [
            models.UniqueConstraint(
                fields=['academic_class', 'date'],
                condition=models.Q(academic_class__isnull=False),
                name='unique_class_date_attendance'
            )
        ]

    def __str__(self):
        cls_name = self.academic_class.name if self.academic_class else self.subject.name
        return f"{cls_name} - {self.date}"


class AttendanceReport(models.Model):
    student = models.ForeignKey(Student, on_delete=models.DO_NOTHING)
    attendance = models.ForeignKey(Attendance, on_delete=models.CASCADE)
    status = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('attendance', 'student')


class LeaveReportStudent(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    date = models.CharField(max_length=60)
    message = models.TextField()
    status = models.SmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class LeaveReportStaff(models.Model):
    staff = models.ForeignKey(Staff, on_delete=models.CASCADE)
    date = models.CharField(max_length=60)
    message = models.TextField()
    status = models.SmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class FeedbackStudent(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    feedback = models.TextField()
    reply = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class FeedbackStaff(models.Model):
    staff = models.ForeignKey(Staff, on_delete=models.CASCADE)
    feedback = models.TextField()
    reply = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class NotificationStaff(models.Model):
    staff = models.ForeignKey(Staff, on_delete=models.CASCADE)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class NotificationStudent(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class StudentResult(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    test = models.FloatField(default=0)
    exam = models.FloatField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class Notice(models.Model):
    SCOPE_CHOICES = (
        ('COLLEGE', 'College-Wide Notice'),
        ('CLASS', 'Class Notice'),
    )

    title = models.CharField(max_length=200)
    content = models.TextField()
    scope = models.CharField(max_length=20, choices=SCOPE_CHOICES, default='COLLEGE', db_index=True)
    academic_class = models.ForeignKey(
        AcademicClass, on_delete=models.CASCADE, null=True, blank=True,
        related_name='notices',
        help_text="Associated academic class for class-specific notices."
    )
    created_by = models.ForeignKey(
        CustomUser, on_delete=models.CASCADE,
        related_name='created_notices',
        help_text="User who created the notice."
    )
    attachment = models.FileField(
        upload_to='notices/attachments/', null=True, blank=True,
        help_text="Optional document or file attachment."
    )
    is_pinned = models.BooleanField(default=False, help_text="Pin notice to top")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-is_pinned', '-created_at', '-id']

    def __str__(self):
        if self.scope == 'CLASS' and self.academic_class:
            return f"[{self.academic_class.name}] {self.title}"
        return f"[College] {self.title}"


class Assessment(models.Model):
    ASSESSMENT_TYPES = (
        ('INTERNAL', 'Internal Assessment'),
        ('MID_TERM', 'Mid-Term Exam'),
        ('UNIT_TEST', 'Unit Test'),
        ('ASSIGNMENT', 'Assignment/Test'),
        ('PRACTICAL', 'Practical Lab'),
        ('END_TERM', 'End-Term Exam'),
        ('OTHER', 'Other Assessment'),
    )

    academic_class = models.ForeignKey(
        AcademicClass, on_delete=models.CASCADE,
        related_name='assessments',
        help_text="Academic class this assessment belongs to."
    )
    title = models.CharField(max_length=150)
    assessment_type = models.CharField(max_length=30, choices=ASSESSMENT_TYPES, default='INTERNAL')
    max_marks = models.DecimalField(max_digits=6, decimal_places=2, help_text="Maximum marks for this assessment (> 0).")
    date = models.DateField(default=timezone.now)
    created_by = models.ForeignKey(
        Staff, on_delete=models.CASCADE,
        related_name='created_assessments',
        help_text="Faculty member who created the assessment."
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date', '-created_at', '-id']

    def __str__(self):
        return f"{self.title} ({self.get_assessment_type_display()}) - {self.academic_class.name}"


class StudentMark(models.Model):
    assessment = models.ForeignKey(
        Assessment, on_delete=models.CASCADE,
        related_name='marks',
        help_text="Assessment this mark belongs to."
    )
    student = models.ForeignKey(
        Student, on_delete=models.CASCADE,
        related_name='class_marks',
        help_text="Student receiving this mark."
    )
    marks_obtained = models.DecimalField(max_digits=6, decimal_places=2, help_text="Marks obtained by the student.")
    remarks = models.CharField(max_length=255, blank=True, default='', help_text="Optional feedback or remarks.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('assessment', 'student')
        ordering = ['student__admin__last_name', 'student__admin__first_name', 'id']

    def __str__(self):
        return f"{self.student} - {self.assessment.title}: {self.marks_obtained}/{self.assessment.max_marks}"

    @property
    def percentage(self):
        if self.assessment and self.assessment.max_marks > 0:
            return round((float(self.marks_obtained) / float(self.assessment.max_marks)) * 100, 2)
        return 0.0


@receiver(post_save, sender=CustomUser)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        if instance.user_type == 1:
            Admin.objects.create(admin=instance)
        if instance.user_type == 2:
            Staff.objects.create(admin=instance)
        if instance.user_type == 3:
            Student.objects.create(admin=instance)


@receiver(post_save, sender=CustomUser)
def save_user_profile(sender, instance, **kwargs):
    if instance.user_type == 1 and hasattr(instance, 'admin'):
        instance.admin.save()
    elif instance.user_type == 2 and hasattr(instance, 'staff'):
        instance.staff.save()
    elif instance.user_type == 3 and hasattr(instance, 'student'):
        instance.student.save()

# todos

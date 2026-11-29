import os
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse, FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render, reverse

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from .models import Attendance, Session, Subject, Notice, ClassEnrollment, CustomUser, Course

# Create your views here.


def landing(request):
    """Public hero/landing page. Header links adapt to the visitor's role."""
    user = request.user
    nav = None
    if user.is_authenticated:
        user_type = str(user.user_type)
        if user_type == '1':
            nav = {
                'dashboard': reverse('admin_home'),
                'profile': reverse('admin_view_profile'),
                'notices': reverse('admin_manage_notices'),
                'classes': reverse('manage_course'),
                'classes_label': 'Courses',
            }
        elif user_type == '2':
            nav = {
                'dashboard': reverse('staff_home'),
                'profile': reverse('staff_view_profile'),
                'notices': reverse('staff_view_notification'),
                'classes': reverse('staff_my_classes'),
                'classes_label': 'My Classes',
            }
        else:
            nav = {
                'dashboard': reverse('student_home'),
                'profile': reverse('student_view_profile'),
                'notices': reverse('student_view_notification'),
                'classes': reverse('student_my_classes'),
                'classes_label': 'My Classes',
            }
    stats = {
        'students': CustomUser.objects.filter(user_type='3').count(),
        'staff': CustomUser.objects.filter(user_type='2').count(),
        'courses': Course.objects.count(),
    }
    return render(request, 'landing.html', {'nav': nav, 'stats': stats})


def login_page(request):
    if request.user.is_authenticated:
        if request.user.user_type == '1':
            return redirect(reverse("admin_home"))
        elif request.user.user_type == '2':
            return redirect(reverse("staff_home"))
        else:
            return redirect(reverse("student_home"))
    return render(request, 'auth/login.html')


def signup(request):
    """Self-registration for Student and Staff accounts (admins are created separately)."""
    if request.user.is_authenticated:
        return redirect(reverse("login_page"))

    if request.method != 'POST':
        return render(request, 'auth/signup.html', {'form_data': {}})

    data = {
        'first_name': request.POST.get('first_name', '').strip(),
        'last_name': request.POST.get('last_name', '').strip(),
        'email': request.POST.get('email', '').strip().lower(),
        'gender': request.POST.get('gender', ''),
        'user_type': request.POST.get('user_type', ''),
        'address': request.POST.get('address', '').strip(),
    }
    password = request.POST.get('password', '')
    confirm = request.POST.get('confirm_password', '')

    error = None
    if not (data['first_name'] and data['last_name'] and data['email']):
        error = 'Name and email are required.'
    elif data['gender'] not in ('M', 'F'):
        error = 'Please select a valid gender.'
    elif data['user_type'] not in ('2', '3'):
        error = 'Please select a valid account type.'
    elif password != confirm:
        error = 'Passwords do not match.'
    elif CustomUser.objects.filter(email__iexact=data['email']).exists():
        error = 'An account with this email already exists.'
    else:
        try:
            validate_password(password)
        except ValidationError as exc:
            error = ' '.join(exc.messages)

    if error:
        messages.error(request, error)
        return render(request, 'auth/signup.html', {'form_data': data})

    CustomUser.objects.create_user(
        email=data['email'],
        password=password,
        first_name=data['first_name'],
        last_name=data['last_name'],
        gender=data['gender'],
        address=data['address'],
        user_type=int(data['user_type']),
    )
    messages.success(request, 'Account created. You can now sign in.')
    return redirect(reverse('login_page'))


def doLogin(request, **kwargs):
    if request.method != 'POST':
        return HttpResponse("<h4>Denied</h4>")
    else:
        # reCAPTCHA is optional in local development. Configure RECAPTCHA_SECRET_KEY
        # when deploying or when CAPTCHA verification is required.
        captcha_token = request.POST.get('g-recaptcha-response')
        captcha_key = os.environ.get('RECAPTCHA_SECRET_KEY', '')
        if captcha_key:
            try:
                captcha_server = request.post(
                    'https://www.google.com/recaptcha/api/siteverify',
                    data={'secret': captcha_key, 'response': captcha_token},
                    timeout=10,
                )
                response = captcha_server.json()
                if not response.get('success'):
                    messages.error(request, 'Invalid Captcha. Try Again')
                    return redirect(reverse('login_page'))
            except request.RequestException:
                messages.error(request, 'Captcha could not be verified. Try Again')
                return redirect(reverse('login_page'))

        user = authenticate(
            request,
            username=request.POST.get('email'),
            password=request.POST.get('password'),
        )
        if user != None:
            login(request, user)
            
            # Handle "Remember Me" functionality
            remember_me = request.POST.get('remember')
            if remember_me:
                # Set session to expire when browser closes = False
                # Session will last for 30 days
                request.session.set_expiry(30 * 24 * 60 * 60)  # 30 days in seconds
            else:
                # Set session to expire when browser closes
                request.session.set_expiry(0)
            
            if user.user_type == '1':
                return redirect(reverse("admin_home"))
            elif user.user_type == '2':
                return redirect(reverse("staff_home"))
            else:
                return redirect(reverse("student_home"))
        else:
            messages.error(request, "Invalid details")
            return redirect(reverse('login_page'))



def logout_user(request):
    if request.user != None:
        logout(request)
    return redirect("/")


def get_attendance(request):
    subject_id = request.POST.get('subject')
    session_id = request.POST.get('session')
    try:
        subject = get_object_or_404(Subject, id=subject_id)
        session = get_object_or_404(Session, id=session_id)
        attendance = Attendance.objects.filter(subject=subject, session=session)
        attendance_list = []
        for attd in attendance:
            data = {
                    "id": attd.id,
                    "attendance_date": str(attd.date),
                    "session": attd.session.id
                    }
            attendance_list.append(data)
        return JsonResponse(attendance_list, safe=False)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)


def showFirebaseJS(request):
    data = """
    // Give the service worker access to Firebase Messaging.
// Note that you can only use Firebase Messaging here, other Firebase libraries
// are not available in the service worker.
importScripts('https://www.gstatic.com/firebasejs/7.22.1/firebase-app.js');
importScripts('https://www.gstatic.com/firebasejs/7.22.1/firebase-messaging.js');

// Initialize the Firebase app in the service worker by passing in
// your app's Firebase config object.
// https://firebase.google.com/docs/web/setup#config-object
firebase.initializeApp({
    apiKey: "AIzaSyBarDWWHTfTMSrtc5Lj3Cdw5dEvjAkFwtM",
    authDomain: "sms-with-django.firebaseapp.com",
    databaseURL: "https://sms-with-django.firebaseio.com",
    projectId: "sms-with-django",
    storageBucket: "sms-with-django.appspot.com",
    messagingSenderId: "945324593139",
    appId: "1:945324593139:web:03fa99a8854bbd38420c86",
    measurementId: "G-2F2RXTL9GT"
});

// Retrieve an instance of Firebase Messaging so that it can handle background
// messages.
const messaging = firebase.messaging();
messaging.setBackgroundMessageHandler(function (payload) {
    const notification = JSON.parse(payload);
    const notificationOption = {
        body: notification.body,
        icon: notification.icon
    }
    return self.registration.showNotification(payload.notification.title, notificationOption);
});
    """
    return HttpResponse(data, content_type='application/javascript')


def _can_access_notice(user, notice):
    """
    Checks if a user is authorized to view or download from a notice.
    - Admin (user_type == '1'): Can view any notice.
    - Staff (user_type == '2'):
        * If scope == 'COLLEGE': True
        * If scope == 'CLASS': Must own the academic_class (notice.academic_class.staff == user.staff)
    - Student (user_type == '3'):
        * If scope == 'COLLEGE': True
        * If scope == 'CLASS': Must be actively enrolled in the academic_class
    """
    if not user.is_authenticated:
        return False

    if user.user_type == '1':
        return True

    if notice.scope == 'COLLEGE':
        return True

    if notice.scope == 'CLASS' and notice.academic_class:
        if user.user_type == '2' and hasattr(user, 'staff'):
            return notice.academic_class.staff == user.staff
        if user.user_type == '3' and hasattr(user, 'student'):
            return ClassEnrollment.objects.filter(
                academic_class=notice.academic_class,
                student=user.student,
                is_active=True
            ).exists()

    return False


@login_required
def view_notice_detail(request, notice_id):
    notice = get_object_or_404(
        Notice.objects.select_related('academic_class__course', 'academic_class__staff__admin', 'created_by'),
        id=notice_id
    )
    if not _can_access_notice(request.user, notice):
        messages.error(request, "Access denied. You do not have permission to view this announcement.")
        if request.user.user_type == '2':
            return redirect(reverse('staff_my_classes'))
        return redirect(reverse('student_my_classes'))

    context = {
        'notice': notice,
        'page_title': notice.title
    }
    return render(request, 'notice/notice_detail.html', context)


@login_required
def download_notice_attachment(request, notice_id):
    notice = get_object_or_404(
        Notice.objects.select_related('academic_class__staff__admin'),
        id=notice_id
    )
    if not _can_access_notice(request.user, notice):
        messages.error(request, "Access denied. You do not have permission to download this file.")
        if request.user.user_type == '2':
            return redirect(reverse('staff_my_classes'))
        return redirect(reverse('student_my_classes'))

    if not notice.attachment:
        raise Http404("No attachment associated with this notice.")

    file_path = notice.attachment.path
    if not os.path.exists(file_path):
        raise Http404("The requested file was not found on the server.")

    return FileResponse(open(file_path, 'rb'), as_attachment=True, filename=os.path.basename(notice.attachment.name))



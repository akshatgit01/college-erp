from datetime import timedelta

from django.urls import reverse
from django.utils import timezone


def dashboard_nav(request):
    """Role-aware links for the dashboard top bar plus a recent-notification count.

    There is no read/unread flag on notifications, so the badge shows notifications
    received in the last 7 days.
    """
    user = getattr(request, 'user', None)
    if not user or not user.is_authenticated:
        return {}

    # Imported lazily to avoid app-loading issues.
    from .models import NotificationStaff, NotificationStudent

    user_type = str(user.user_type)
    since = timezone.now() - timedelta(days=7)
    count = 0
    if user_type == '1':
        nav = {'home': reverse('admin_home'), 'notifications': reverse('admin_manage_notices'), 'profile': reverse('admin_view_profile')}
    elif user_type == '2':
        nav = {'home': reverse('staff_home'), 'notifications': reverse('staff_view_notification'), 'profile': reverse('staff_view_profile')}
        count = NotificationStaff.objects.filter(staff__admin=user, created_at__gte=since).count()
    else:
        nav = {'home': reverse('student_home'), 'notifications': reverse('student_view_notification'), 'profile': reverse('student_view_profile')}
        count = NotificationStudent.objects.filter(student__admin=user, created_at__gte=since).count()

    return {'dash_nav': nav, 'recent_notification_count': count}

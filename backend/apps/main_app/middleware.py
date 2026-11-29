from django.utils.deprecation import MiddlewareMixin
from django.urls import reverse
from django.shortcuts import redirect
from django.db.utils import OperationalError, ProgrammingError


class LoginCheckMiddleWare(MiddlewareMixin):
    def process_view(self, request, view_func, view_args, view_kwargs):
        modulename = view_func.__module__

        auth_allowed_paths = {
            reverse('login_page'),
            reverse('landing'),
            reverse('user_login'),
            reverse('signup'),
        }

        try:
            user = request.user  # Who is the current user?
        except (OperationalError, ProgrammingError):
            # Let auth pages load even when DB tables are not initialized yet.
            if (
                request.path in auth_allowed_paths
                or modulename.startswith('django.contrib.auth')
                or request.path.startswith('/admin/')
            ):
                return None
            return redirect(reverse('login_page'))

        if user.is_authenticated:
            if user.user_type == '1':  # HOD / Admin
                if modulename.endswith(('student_views', 'staff_views', 'EditResultView')):
                    return redirect(reverse('admin_home'))
            elif user.user_type == '2':  # Staff
                if modulename.endswith(('student_views', 'hod_views')):
                    return redirect(reverse('staff_home'))
            elif user.user_type == '3':  # Student
                if modulename.endswith(('hod_views', 'staff_views', 'EditResultView')):
                    return redirect(reverse('student_home'))
            else:
                return redirect(reverse('login_page'))
        else:
            if request.path in (reverse('login_page'), reverse('landing'), reverse('user_login'), reverse('signup')) or modulename == 'django.contrib.auth.views':
                pass
            else:
                return redirect(reverse('login_page'))

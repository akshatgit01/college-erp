from django.shortcuts import get_object_or_404, render, redirect
from django.views import View
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.urls import reverse

from .models import Subject, Staff, Student, StudentResult
from .forms import EditResultForm


@method_decorator(login_required, name='dispatch')
class EditResultView(View):
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated or request.user.user_type != '2':
            return redirect(reverse('login_page'))
        return super().dispatch(request, *args, **kwargs)

    def get(self, request, *args, **kwargs):
        staff = get_object_or_404(Staff, admin=request.user)
        result_form = EditResultForm()
        result_form.fields['subject'].queryset = Subject.objects.filter(staff=staff)
        context = {
            'form': result_form,
            'page_title': "Edit Student's Result"
        }
        return render(request, "staff/edit_student_result.html", context)

    def post(self, request, *args, **kwargs):
        staff = get_object_or_404(Staff, admin=request.user)
        form = EditResultForm(request.POST)
        form.fields['subject'].queryset = Subject.objects.filter(staff=staff)
        context = {'form': form, 'page_title': "Edit Student's Result"}
        if form.is_valid():
            try:
                student = form.cleaned_data.get('student')
                subject = form.cleaned_data.get('subject')
                test = form.cleaned_data.get('test')
                exam = form.cleaned_data.get('exam')

                # Validate marks 0 to 100
                test_val = float(test)
                exam_val = float(exam)
                if not (0.0 <= test_val <= 100.0 and 0.0 <= exam_val <= 100.0):
                    messages.error(request, "Test and exam scores must be between 0 and 100.")
                    return render(request, "staff/edit_student_result.html", context)

                result, created = StudentResult.objects.get_or_create(
                    student=student, subject=subject,
                    defaults={'test': test_val, 'exam': exam_val}
                )
                if not created:
                    result.exam = exam_val
                    result.test = test_val
                    result.save()
                messages.success(request, "Result Updated successfully")
                return redirect(reverse('edit_student_result'))
            except (ValueError, TypeError):
                messages.error(request, "Invalid numeric value for marks.")
            except Exception as e:
                messages.warning(request, "Result could not be updated: " + str(e))
        else:
            messages.warning(request, "Please correct the errors below.")
        return render(request, "staff/edit_student_result.html", context)

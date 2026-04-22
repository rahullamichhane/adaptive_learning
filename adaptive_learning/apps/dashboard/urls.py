from django.urls import path
from . import views
from . import curriculum_views

app_name = 'dashboard'

urlpatterns = [
    path('redirect/', views.redirect_dashboard, name='redirect'),
    path('supervisor/', views.supervisor_dashboard, name='supervisor'),
    path('teacher/', views.teacher_dashboard, name='teacher'),
    path('student/', views.student_dashboard, name='student'),
    path('teacher/<int:teacher_id>/', views.teacher_detail, name='teacher_detail'),
    path('student/<int:student_id>/', views.student_detail, name='student_detail'),
    # Curriculum management
    path('add-subject/', curriculum_views.add_subject, name='add_subject'),
    path('toggle-subject/<int:subject_id>/', curriculum_views.toggle_subject, name='toggle_subject'),
    path('add-grade/', curriculum_views.add_grade, name='add_grade'),
    path('toggle-grade/<int:grade_id>/', curriculum_views.toggle_grade, name='toggle_grade'),
]
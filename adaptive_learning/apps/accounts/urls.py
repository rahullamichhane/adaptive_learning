from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

app_name = 'accounts'

urlpatterns = [
    path('', views.home, name='home'),
    path('register/', views.register, name='register'),
    path('register/student/', views.student_register, name='student_register'),
    path('register/teacher/', views.teacher_register, name='teacher_register'),
    path('register/supervisor/', views.supervisor_register, name='supervisor_register'),
    path('profile/', views.profile, name='profile'),
    path('login/', views.custom_login, name='login'),
    path('login/student/', views.student_login, name='student_login'),
    path('login/teacher/', views.teacher_login, name='teacher_login'),
    path('login/supervisor/', views.supervisor_login, name='supervisor_login'),
    path('logout/', views.custom_logout, name='logout'),
    path('manage-users/', views.manage_users, name='manage_users'),
    path('edit-user/<int:user_id>/', views.edit_user, name='edit_user'),
    path('verify-user/<int:user_id>/', views.verify_user, name='verify_user'),
    path('cancel-verify-user/<int:user_id>/', views.cancel_verify_user, name='cancel_verify_user'),
    path('delete-user/<int:user_id>/', views.delete_user, name='delete_user'),
]

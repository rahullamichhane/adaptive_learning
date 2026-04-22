from django.urls import path
from . import views

app_name = 'learning'

urlpatterns = [
    # Quiz management (Teacher)
    path('quizzes/', views.quiz_list, name='quiz_list'),
    path('quizzes/create/', views.create_quiz, name='create_quiz'),
    path('quizzes/<int:quiz_id>/add-questions/', views.add_questions, name='add_questions'),
    path('quizzes/<int:quiz_id>/edit/', views.edit_quiz, name='edit_quiz'),
    path('quizzes/<int:quiz_id>/delete/', views.delete_quiz, name='delete_quiz'),
    path('quizzes/<int:quiz_id>/', views.quiz_detail, name='quiz_detail'),
    path('quizzes/<int:quiz_id>/attempts/', views.view_quiz_attempts, name='quiz_attempts'),
    
    # Question management
    path('questions/<int:question_id>/delete/', views.delete_question, name='delete_question'),
    
    # Student management (Teacher)
    path('students/', views.my_students, name='my_students'),
    path('students/<int:student_id>/', views.student_detail, name='student_detail'),
    
    # Student quiz taking
    path('available/', views.available_quizzes, name='available_quizzes'),
    path('take/<int:quiz_id>/', views.take_quiz, name='take_quiz'),
    path('result/<int:attempt_id>/', views.quiz_result, name='quiz_result'),
    path('history/', views.my_quiz_history, name='my_quiz_history'),
]
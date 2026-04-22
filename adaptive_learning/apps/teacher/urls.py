from django.urls import path
from . import views

app_name = 'teacher'

urlpatterns = [
    # Dashboard
    path('', views.teacher_dashboard, name='teacher_dashboard'),
    
    # Feature 1: View Students by Class
    path('students/', views.students_by_class, name='students'),
    path('students/<str:class_level>/', views.students_by_class, name='students_by_class'),
    path('students/edit/<int:student_id>/', views.edit_student, name='edit_student'),
    
    # Feature 2: Create Content
    path('create/', views.create_content, name='create_content'),
    path('create/generate/', views.generate_content, name='generate_content'),
    path('api/generate-questions/', views.generate_questions_api, name='generate_questions_api'),
    
    path('api/save-content/', views.save_generated_content, name='save_generated_content'),
    
    # ML Training
    path('train/', views.ml_training, name='ml_training'),
    path('api/train/', views.train_models_api, name='train_models_api'),
    path('api/training-stats/', views.get_training_stats_api, name='training_stats_api'),
    
    # Feature 3: Student Reports and Activity Logs
    path('reports/', views.student_reports, name='reports'),
    path('reports/<int:student_id>/', views.student_reports, name='student_detail'),
    
    # Feature 4: Weak Area Analysis
    path('weak-areas/', views.weak_area_analysis, name='weak_areas'),
    path('weak-areas/<int:student_id>/', views.weak_area_analysis, name='weak_area_detail'),
    
    # Feature 5: Send Reports
    path('send-report/', views.send_report, name='send_report'),
    
    # Feature 6: Question Bank
    path('questions/', views.question_bank, name='question_bank'),
    path('questions/create/', views.create_question, name='create_question'),
    
    # Feature 7: Adaptive Content
    path('adaptive/', views.adaptive_content, name='adaptive_content'),
    path('adaptive/<int:student_id>/', views.adaptive_content, name='adaptive_content_detail'),
    
    # API Views
    path('api/student/<int:student_id>/performance/', views.get_student_performance_api, name='student_performance_api'),
    path('api/class/<str:class_level>/stats/', views.get_class_statistics_api, name='class_stats_api'),
    
    # Chapter & Topic Management
    path('subjects/', views.manage_subjects, name='manage_subjects'),
    path('subjects/delete/<int:subject_id>/', views.delete_subject, name='delete_subject'),
    path('chapters/', views.manage_chapters, name='manage_chapters'),
    path('chapters/delete/<int:chapter_id>/', views.delete_chapter, name='delete_chapter'),
    path('chapters/<int:chapter_id>/topics/', views.manage_topics, name='manage_topics'),
    path('topics/delete/<int:topic_id>/', views.delete_topic, name='delete_topic'),
    
    # Quiz Management
    path('quizzes/', views.manage_quizzes, name='manage_quizzes'),
    path('quizzes/<int:quiz_id>/edit/', views.edit_quiz, name='edit_quiz'),
    path('quizzes/<int:quiz_id>/delete/', views.delete_quiz, name='delete_quiz'),
    path('quizzes/<int:quiz_id>/toggle/', views.toggle_quiz_status, name='toggle_quiz_status'),
    
    # Game Management
    path('games/', views.manage_games, name='manage_games'),
    
    # Quiz Questions Management
    path('quiz/<int:quiz_id>/questions/', views.add_questions, name='add_questions'),
    path('questions/<int:question_id>/edit/', views.edit_question, name='edit_question'),
    path('questions/<int:question_id>/delete/', views.delete_question, name='delete_question'),
    
    # Attendance Management
    path('attendance/', views.manage_attendance, name='manage_attendance'),
    path('attendance/take/', views.take_attendance, name='take_attendance'),
    path('attendance/view/', views.view_attendance, name='view_attendance'),
]

from django.urls import path
from . import views

app_name = 'curriculum'

urlpatterns = [
    # Grade URLs
    path('grades/', views.manage_grades, name='manage_grades'),
    path('grades/add/', views.add_grade, name='add_grade'),
    path('grades/delete/<int:grade_id>/', views.delete_grade, name='delete_grade'),
    
    # Subject URLs
    path('subjects/', views.manage_subjects, name='manage_subjects'),
    path('subjects/add/', views.add_subject, name='add_subject'),
    path('subjects/delete/<int:subject_id>/', views.delete_subject, name='delete_subject'),
    
    # Chapter URLs
    path('chapters/', views.manage_chapters, name='manage_chapters'),
    path('chapters/add/', views.add_chapter, name='add_chapter'),
    path('chapters/update/<int:chapter_id>/', views.update_chapter, name='update_chapter'),
    path('chapters/delete/<int:chapter_id>/', views.delete_chapter, name='delete_chapter'),
    
    # Topic URLs
    path('chapters/<int:chapter_id>/topics/', views.manage_topics, name='manage_topics'),
    path('chapters/<int:chapter_id>/topics/add/', views.add_topic, name='add_topic'),
    path('topics/delete/<int:topic_id>/', views.delete_topic, name='delete_topic'),
    
    # API URLs
    path('api/grades/', views.get_grades, name='api_grades'),
    path('api/subjects/', views.get_subjects, name='api_subjects'),
    path('api/subjects/<int:subject_id>/chapters/', views.get_chapters_by_subject, name='api_chapters'),
]
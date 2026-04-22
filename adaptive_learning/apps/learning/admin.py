from django.contrib import admin
from .models import Quiz, Question, QuizAttempt, StudentPerformance, TeacherWorkload


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    list_display = ('title', 'subject', 'class_level', 'difficulty_level', 'is_active', 'created_by')
    list_filter = ('subject', 'class_level', 'difficulty_level', 'is_active')
    search_fields = ('title', 'subject')


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ('quiz', 'text', 'question_type', 'points', 'order')
    list_filter = ('question_type',)
    search_fields = ('text',)


@admin.register(QuizAttempt)
class QuizAttemptAdmin(admin.ModelAdmin):
    list_display = ('student', 'quiz', 'score', 'percentage', 'is_passed', 'started_at')
    list_filter = ('is_passed',)
    search_fields = ('student__username', 'quiz__title')


@admin.register(StudentPerformance)
class StudentPerformanceAdmin(admin.ModelAdmin):
    list_display = ('student', 'date', 'average_quiz_score', 'games_played', 'recommended_difficulty')
    list_filter = ('date',)
    search_fields = ('student__username',)


@admin.register(TeacherWorkload)
class TeacherWorkloadAdmin(admin.ModelAdmin):
    list_display = ('teacher', 'date', 'hours_worked', 'quizzes_created', 'games_created')
    list_filter = ('date',)
    search_fields = ('teacher__username',)

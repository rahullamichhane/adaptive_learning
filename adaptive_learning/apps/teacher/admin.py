from django.contrib import admin
from .models import Exercise, ActivityLog, Report, QuestionBank


@admin.register(Exercise)
class ExerciseAdmin(admin.ModelAdmin):
    list_display = ('title', 'exercise_type', 'class_level', 'difficulty_level', 'created_by', 'created_at')
    list_filter = ('exercise_type', 'class_level', 'difficulty_level')
    search_fields = ('title', 'description')


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ('student', 'activity_type', 'description', 'created_at')
    list_filter = ('activity_type', 'created_at')
    search_fields = ('student__username', 'description')


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ('title', 'report_type', 'recipient', 'sender', 'created_at', 'is_sent')
    list_filter = ('report_type', 'is_sent', 'created_at')
    search_fields = ('title', 'recipient__username')


@admin.register(QuestionBank)
class QuestionBankAdmin(admin.ModelAdmin):
    list_display = ('question_text', 'subject', 'class_level', 'question_type', 'difficulty_level')
    list_filter = ('subject', 'class_level', 'question_type', 'difficulty_level')
    search_fields = ('question_text', 'subject')
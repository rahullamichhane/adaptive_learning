from django.contrib import admin
from .models import LearningAnalytics, StudentProgress, EngagementMetrics


@admin.register(LearningAnalytics)
class LearningAnalyticsAdmin(admin.ModelAdmin):
    list_display = ('student', 'date', 'total_time_spent', 'quizzes_taken', 'average_score', 'current_streak')
    list_filter = ('date',)
    search_fields = ('student__username',)


@admin.register(StudentProgress)
class StudentProgressAdmin(admin.ModelAdmin):
    list_display = ('student', 'subject', 'topic', 'mastery_level', 'is_completed')
    list_filter = ('subject', 'is_completed')
    search_fields = ('student__username', 'subject')


@admin.register(EngagementMetrics)
class EngagementMetricsAdmin(admin.ModelAdmin):
    list_display = ('student', 'date', 'login_count', 'session_duration', 'engagement_score')
    list_filter = ('date',)
    search_fields = ('student__username',)

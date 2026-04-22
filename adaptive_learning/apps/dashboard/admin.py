from django.contrib import admin
from .models import UserProfile, Notification, DailyGoal


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'level', 'total_xp', 'preferred_learning_style')
    search_fields = ('user__username',)


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('user', 'notification_type', 'title', 'is_read', 'created_at')
    list_filter = ('notification_type', 'is_read')
    search_fields = ('user__username', 'title')


@admin.register(DailyGoal)
class DailyGoalAdmin(admin.ModelAdmin):
    list_display = ('student', 'date', 'target_minutes', 'minutes_completed', 'is_completed')
    list_filter = ('date', 'is_completed')
    search_fields = ('student__username',)

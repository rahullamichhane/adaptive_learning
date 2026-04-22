from django.contrib import admin
from .models import Grade, Subject, Chapter, ChapterTopic


@admin.register(Grade)
class GradeAdmin(admin.ModelAdmin):
    list_display = ['name', 'level', 'is_active', 'created_at']
    list_filter = ['is_active']
    search_fields = ['name', 'level']
    ordering = ['level']


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ['name', 'icon', 'color', 'is_active', 'created_at']
    list_filter = ['is_active']
    search_fields = ['name', 'description']
    ordering = ['name']


@admin.register(Chapter)
class ChapterAdmin(admin.ModelAdmin):
    list_display = ['name', 'subject', 'grade', 'order', 'is_active', 'created_at']
    list_filter = ['subject', 'grade', 'is_active']
    search_fields = ['name', 'subject__name']
    ordering = ['grade', 'order']
    raw_id_fields = ['created_by']


@admin.register(ChapterTopic)
class ChapterTopicAdmin(admin.ModelAdmin):
    list_display = ['name', 'chapter', 'order', 'is_active', 'created_at']
    list_filter = ['chapter__subject', 'is_active']
    search_fields = ['name', 'chapter__name']
    ordering = ['chapter', 'order']
    raw_id_fields = ['chapter']
    
    def has_add_permission(self, request):
        return False
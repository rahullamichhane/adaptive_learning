from django.contrib import admin
from .models import Game, GameSession


@admin.register(Game)
class GameAdmin(admin.ModelAdmin):
    list_display = ('title', 'game_type', 'difficulty_level', 'class_level', 'is_active', 'created_by')
    list_filter = ('game_type', 'difficulty_level', 'is_active')
    search_fields = ('title',)


@admin.register(GameSession)
class GameSessionAdmin(admin.ModelAdmin):
    list_display = ('student', 'game', 'score', 'total_questions', 'percentage', 'created_at')
    list_filter = ('game__game_type',)
    search_fields = ('student__username', 'game__title')

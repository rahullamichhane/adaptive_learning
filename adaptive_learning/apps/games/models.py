from django.db import models
from django.conf import settings
from django.utils import timezone


class Game(models.Model):
    GAME_TYPE_CHOICES = [
        ('math', 'Math'),
        ('grammar', 'Grammar'),
        ('reading', 'Reading'),
        ('science', 'Science'),
    ]

    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    game_type = models.CharField(max_length=50, choices=GAME_TYPE_CHOICES)
    subject_obj = models.ForeignKey('learning.Subject', on_delete=models.SET_NULL, null=True, blank=True, related_name='games', verbose_name='Subject (New)')
    chapter_name = models.CharField(max_length=200, blank=True)  # Free-handed chapter name
    topic_name = models.CharField(max_length=200, blank=True)  # Free-handed topic name
    difficulty_level = models.IntegerField(default=1)
    class_level = models.CharField(max_length=50, blank=True)
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_games'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} ({self.game_type})"


class GameSession(models.Model):
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='game_sessions'
    )
    game = models.ForeignKey(Game, on_delete=models.CASCADE, related_name='sessions')
    score = models.FloatField(default=0.0)
    total_questions = models.IntegerField(default=0)
    percentage = models.FloatField(default=0.0)
    game_state = models.JSONField(default=dict)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.student.username} - {self.game.title} ({self.score}/{self.total_questions})"

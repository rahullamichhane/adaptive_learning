from django.db import models
from django.conf import settings


class LearningAnalytics(models.Model):
    """Track overall learning analytics for students"""
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='learning_analytics'
    )
    date = models.DateField(auto_now_add=True)
    
    # Time-based metrics
    total_time_spent = models.IntegerField(default=0)  # minutes
    daily_goal_minutes = models.IntegerField(default=30)
    goal_completed = models.BooleanField(default=False)
    
    # Performance metrics
    quizzes_taken = models.IntegerField(default=0)
    quizzes_passed = models.IntegerField(default=0)
    average_score = models.FloatField(default=0.0)
    
    # Streak tracking
    current_streak = models.IntegerField(default=0)
    longest_streak = models.IntegerField(default=0)
    
    # Subject breakdown
    subject_performance = models.JSONField(default=dict)  # {subject: score}
    
    class Meta:
        unique_together = ['student', 'date']
        ordering = ['-date']
    
    def __str__(self):
        return f"{self.student.username} - {self.date}"


class StudentProgress(models.Model):
    """Track student progress across different subjects"""
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='progress_records'
    )
    subject = models.CharField(max_length=100)
    topic = models.CharField(max_length=200, blank=True)
    
    # Progress metrics
    mastery_level = models.FloatField(default=0.0)  # 0-100%
    time_spent = models.IntegerField(default=0)  # minutes
    attempts = models.IntegerField(default=0)
    
    # Status
    is_completed = models.BooleanField(default=False)
    last_accessed = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['student', 'subject', 'topic']
        ordering = ['-last_accessed']
    
    def __str__(self):
        return f"{self.student.username} - {self.subject}"


class EngagementMetrics(models.Model):
    """Track user engagement patterns"""
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='engagement_metrics'
    )
    date = models.DateField(auto_now_add=True)
    
    # Login patterns
    login_count = models.IntegerField(default=0)
    session_duration = models.IntegerField(default=0)  # minutes
    
    # Activity patterns
    games_played = models.IntegerField(default=0)
    quizzes_attempted = models.IntegerField(default=0)
    lessons_completed = models.IntegerField(default=0)
    
    # Engagement score (calculated)
    engagement_score = models.FloatField(default=0.0)
    
    class Meta:
        unique_together = ['student', 'date']
        ordering = ['-date']
    
    def calculate_engagement_score(self):
        """Calculate overall engagement score"""
        score = 0
        if self.login_count > 0:
            score += 20
        if self.session_duration > 15:
            score += 20
        if self.games_played > 0:
            score += 20
        if self.quizzes_attempted > 0:
            score += 20
        if self.lessons_completed > 0:
            score += 20
        self.engagement_score = score
        return score

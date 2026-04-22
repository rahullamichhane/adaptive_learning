from django.db import models
from django.conf import settings


class UserProfile(models.Model):
    """Extended user profile for additional user data"""
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='profile'
    )
    
    # Personal info
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    bio = models.TextField(blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    
    # Learning preferences
    preferred_learning_style = models.CharField(
        max_length=50,
        choices=[
            ('visual', 'Visual'),
            ('auditory', 'Auditory'),
            ('kinesthetic', 'Kinesthetic'),
            ('reading', 'Reading/Writing'),
        ],
        default='visual'
    )
    
    # Progress
    total_xp = models.IntegerField(default=0)
    level = models.IntegerField(default=1)
    badges = models.JSONField(default=list)
    
    # Settings
    notifications_enabled = models.BooleanField(default=True)
    language = models.CharField(max_length=10, default='en')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.user.username}'s profile"
    
    def add_xp(self, amount):
        """Add XP and level up if needed"""
        self.total_xp += amount
        # Level up every 1000 XP
        self.level = self.total_xp // 1000 + 1
        self.save()


class Notification(models.Model):
    """User notifications"""
    NOTIFICATION_TYPES = [
        ('achievement', 'Achievement'),
        ('reminder', 'Reminder'),
        ('message', 'Message'),
        ('update', 'Update'),
        ('reward', 'Reward'),
    ]
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notifications'
    )
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES)
    title = models.CharField(max_length=200)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    link = models.CharField(max_length=200, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.title}"


class DailyGoal(models.Model):
    """Daily learning goals for students"""
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='daily_goals'
    )
    date = models.DateField()
    
    # Goal settings
    target_minutes = models.IntegerField(default=30)
    target_quizzes = models.IntegerField(default=3)
    target_games = models.IntegerField(default=2)
    
    # Progress
    minutes_completed = models.IntegerField(default=0)
    quizzes_completed = models.IntegerField(default=0)
    games_completed = models.IntegerField(default=0)
    
    is_completed = models.BooleanField(default=False)
    
    class Meta:
        unique_together = ['student', 'date']
        ordering = ['-date']
    
    def check_completion(self):
        """Check if all goals are met"""
        if (self.minutes_completed >= self.target_minutes and
            self.quizzes_completed >= self.target_quizzes and
            self.games_completed >= self.target_games):
            self.is_completed = True
            self.save()
            return True
        return False

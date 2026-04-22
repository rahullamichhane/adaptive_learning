from django.db import models
from django.conf import settings
from django.utils import timezone
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler


class Quiz(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    subject = models.CharField(max_length=100, blank=True)  # Keep as CharField for backward compatibility
    subject_obj = models.ForeignKey('curriculum.Subject', on_delete=models.SET_NULL, null=True, blank=True, related_name='quizzes', verbose_name='Subject (New)')
    chapter_name = models.CharField(max_length=200, blank=True, default='')  # Free-handed chapter name
    topic_name = models.CharField(max_length=200, blank=True, default='')  # Free-handed topic name
    class_level = models.CharField(max_length=50, blank=True)
    difficulty_level = models.IntegerField(default=1)
    time_limit = models.IntegerField(default=30)  # minutes
    passing_score = models.FloatField(default=60.0)  # percentage
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_quizzes'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title


class Question(models.Model):
    QUESTION_TYPE_CHOICES = [
        ('multiple_choice', 'Multiple Choice'),
        ('true_false', 'True/False'),
        ('short_answer', 'Short Answer'),
        ('fill_blank', 'Fill in the Blank'),
        ('matching', 'Matching'),
        ('ordering', 'Ordering/Sequencing'),
        ('essay', 'Essay'),
        ('numerical', 'Numerical Answer'),
    ]

    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name='questions')
    chapter = models.ForeignKey('curriculum.Chapter', on_delete=models.SET_NULL, null=True, blank=True, related_name='quiz_questions')
    topic = models.ForeignKey('curriculum.Chapter', on_delete=models.SET_NULL, null=True, blank=True, related_name='quiz_questions_by_topic')
    text = models.TextField()
    question_type = models.CharField(max_length=20, choices=QUESTION_TYPE_CHOICES, default='multiple_choice')
    options = models.JSONField(default=list)  # list of answer options
    correct_answer = models.CharField(max_length=500)
    explanation = models.TextField(blank=True)
    hint = models.TextField(blank=True)  # Hint for the question
    points = models.IntegerField(default=1)
    order = models.IntegerField(default=0)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"{self.quiz.title} - Q{self.order}"


class QuizAttempt(models.Model):
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='quiz_attempts'
    )
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name='attempts')
    answers = models.JSONField(default=dict)  # {question_id: answer}
    score = models.FloatField(default=0.0)
    percentage = models.FloatField(default=0.0)
    is_passed = models.BooleanField(default=False)
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.student.username} - {self.quiz.title} ({self.percentage:.1f}%)"

class StudentPerformance(models.Model):
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='performance_records')
    date = models.DateField(auto_now_add=True)
    
    # Academic metrics
    average_quiz_score = models.FloatField(default=0.0)
    games_played = models.IntegerField(default=0)
    total_learning_time = models.IntegerField(default=0)  # in minutes
    questions_answered = models.IntegerField(default=0)
    correct_answers = models.IntegerField(default=0)
    
    # Behavior metrics
    engagement_score = models.FloatField(default=0.0)
    consistency_score = models.FloatField(default=0.0)
    
    # Machine learning predictions
    predicted_performance = models.FloatField(null=True, blank=True)
    recommended_difficulty = models.IntegerField(default=1)
    weak_area_predictions = models.JSONField(default=list)
    
    class Meta:
        unique_together = ['student', 'date']
        ordering = ['-date']
    
    def calculate_metrics(self):
        """Calculate performance metrics using ML"""
        # NOTE: Training the model on every call can be very inefficient for a production system.
        # Consider training models offline (e.g., via a Celery task) and loading them for inference,
        # or using a more sophisticated online learning approach if real-time adaptation is critical.
        
        # Get historical data
        historical = StudentPerformance.objects.filter(student=self.student).order_by('-date')[:30]
        
        if len(historical) >= 10:
            # Prepare features for ML model
            features = []
            targets = []
            for record in historical:
                features.append([
                    record.average_quiz_score,
                    record.games_played,
                    record.total_learning_time,
                    record.questions_answered,
                    record.correct_answers,
                    record.engagement_score,
                ])
                targets.append(record.average_quiz_score)
            
            # Train simple model for prediction
            X = np.array(features)
            y = np.array(targets)
            
            # Use Random Forest for prediction
            model = RandomForestRegressor(n_estimators=100, random_state=42)
            model.fit(X, y)
            
            # Predict next performance
            current_features = np.array([[
                self.average_quiz_score,
                self.games_played,
                self.total_learning_time,
                self.questions_answered,
                self.correct_answers,
                self.engagement_score,
            ]])
            
            self.predicted_performance = model.predict(current_features)[0]
            
            # Determine weak areas based on performance
            if self.average_quiz_score < 60:
                self.recommended_difficulty = 1
            elif self.average_quiz_score < 75:
                self.recommended_difficulty = 2
            else:
                self.recommended_difficulty = 3
            
            self.save()

class TeacherWorkload(models.Model):
    teacher = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    date = models.DateField(default=timezone.now)
    
    # Workload metrics
    hours_worked = models.FloatField(default=0.0)
    quizzes_created = models.IntegerField(default=0)
    games_created = models.IntegerField(default=0)
    students_mentored = models.IntegerField(default=0)
    reports_generated = models.IntegerField(default=0)
    
    # Efficiency metrics
    student_engagement_avg = models.FloatField(default=0.0)
    content_quality_score = models.FloatField(default=0.0)
    
    class Meta:
        unique_together = ['teacher', 'date']
    
    def calculate_workload_metrics(self):
        """Calculate if teacher is overworked or underutilized"""
        if self.hours_worked > 40:
            status = "overloaded"
        elif self.hours_worked < 20:
            status = "underutilized"
        else:
            status = "optimal"
        
        return {
            'status': status,
            'productivity': self.quizzes_created + self.games_created,
            'impact': self.student_engagement_avg
        }


class Subject(models.Model):
    """Subjects available in the system"""
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=50, default="📚")
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.name
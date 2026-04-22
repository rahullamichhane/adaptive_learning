from django.db import models
from django.conf import settings
from django.utils import timezone


class Exercise(models.Model):
    """Grammar and Math exercises created by teachers"""
    EXERCISE_TYPE_CHOICES = [
        ('grammar', 'Grammar'),
        ('math', 'Math'),
        ('vocabulary', 'Vocabulary'),
        ('spelling', 'Spelling'),
    ]

    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    exercise_type = models.CharField(max_length=50, choices=EXERCISE_TYPE_CHOICES)
    subject = models.CharField(max_length=100, blank=True)
    subject_obj = models.ForeignKey('learning.Subject', on_delete=models.SET_NULL, null=True, blank=True, related_name='exercises', verbose_name='Subject (New)')
    chapter_name = models.CharField(max_length=200, blank=True)  # Free-handed chapter name
    topic_name = models.CharField(max_length=200, blank=True)  # Free-handed topic name
    class_level = models.CharField(max_length=50, blank=True)
    difficulty_level = models.IntegerField(default=1)
    content = models.JSONField(default=dict)  # Exercise content (questions, answers)
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_exercises'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.title} ({self.exercise_type})"


class ExerciseAttempt(models.Model):
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='exercise_attempts'
    )
    exercise = models.ForeignKey(Exercise, on_delete=models.CASCADE, related_name='attempts')
    answers = models.JSONField(default=dict)
    score = models.FloatField(default=0.0)
    percentage = models.FloatField(default=0.0)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.student.username} - {self.exercise.title} ({self.percentage:.1f}%)"


class ActivityLog(models.Model):
    """Track all student activities"""
    ACTIVITY_TYPE_CHOICES = [
        ('login', 'Login'),
        ('logout', 'Logout'),
        ('quiz_start', 'Quiz Started'),
        ('quiz_complete', 'Quiz Completed'),
        ('game_start', 'Game Started'),
        ('game_complete', 'Game Completed'),
        ('exercise_start', 'Exercise Started'),
        ('exercise_complete', 'Exercise Completed'),
        ('content_view', 'Content Viewed'),
        ('report_received', 'Report Received'),
    ]

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='activity_logs'
    )
    activity_type = models.CharField(max_length=50, choices=ACTIVITY_TYPE_CHOICES)
    description = models.TextField(blank=True)
    metadata = models.JSONField(default=dict)  # Additional activity data
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.student.username} - {self.activity_type}"


class Report(models.Model):
    """Reports sent to students and supervisors"""
    REPORT_TYPE_CHOICES = [
        ('progress', 'Progress Report'),
        ('performance', 'Performance Report'),
        ('weak_areas', 'Weak Areas Report'),
        ('activity', 'Activity Report'),
        ('summary', 'Summary Report'),
    ]

    title = models.CharField(max_length=200)
    report_type = models.CharField(max_length=50, choices=REPORT_TYPE_CHOICES)
    content = models.JSONField(default=dict)  # Report data
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='received_reports'
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='sent_reports'
    )
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='about_reports',
        null=True,
        blank=True
    )
    is_sent = models.BooleanField(default=False)
    sent_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} - {self.recipient.username}"


class QuestionBank(models.Model):
    """Question bank for teachers to create and manage questions"""
    QUESTION_TYPE_CHOICES = [
        ('multiple_choice', 'Multiple Choice'),
        ('true_false', 'True/False'),
        ('short_answer', 'Short Answer'),
        ('fill_blank', 'Fill in the Blank'),
    ]

    DIFFICULTY_CHOICES = [
        (1, 'Easy'),
        (2, 'Medium'),
        (3, 'Hard'),
    ]

    question_text = models.TextField()
    question_type = models.CharField(max_length=50, choices=QUESTION_TYPE_CHOICES)
    subject = models.CharField(max_length=100)
    class_level = models.CharField(max_length=50)
    difficulty_level = models.IntegerField(choices=DIFFICULTY_CHOICES, default=1)
    options = models.JSONField(default=list)  # For multiple choice
    correct_answer = models.CharField(max_length=500)
    explanation = models.TextField(blank=True)
    tags = models.JSONField(default=list)  # For categorization
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_questions'
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.question_text[:50]}... ({self.subject})"


class TeacherClass(models.Model):
    """Association between teachers and classes they teach"""
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='teacher_classes'
    )
    class_level = models.CharField(max_length=50)
    subject = models.CharField(max_length=100)
    students = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name='enrolled_classes',
        blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['teacher', 'class_level', 'subject']

    def __str__(self):
        return f"{self.teacher.username} - {self.class_level} - {self.subject}"

    def get_student_count(self):
        return self.students.count()


class Attendance(models.Model):
    """Track student attendance"""
    STATUS_CHOICES = [
        ('present', 'Present'),
        ('absent', 'Absent'),
        ('late', 'Late'),
        ('excused', 'Excused'),
    ]

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='attendance_records'
    )
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='attendance_taken'
    )
    class_level = models.CharField(max_length=50)
    date = models.DateField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='present')
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date', 'student__username']
        unique_together = ['student', 'date', 'class_level']

    def __str__(self):
        return f"{self.student.username} - {self.date} - {self.status}"
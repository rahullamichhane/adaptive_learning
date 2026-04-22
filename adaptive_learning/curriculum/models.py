from django.db import models
from django.conf import settings


class Grade(models.Model):
    """Grade levels available in the system"""
    name = models.CharField(max_length=50, unique=True)  # e.g., "Grade 1", "Class 1", "1st Grade"
    level = models.IntegerField(unique=True)  # Numeric level 1-12
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['level']

    def __str__(self):
        return self.name


class Subject(models.Model):
    """Subjects available in the system"""
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=50, default="📚")
    color = models.CharField(max_length=20, default="#007bff")  # Hex color for UI
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class Chapter(models.Model):
    """Chapters for each subject and grade"""
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='chapters')
    grade = models.ForeignKey(Grade, on_delete=models.CASCADE, related_name='chapters')
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    order = models.IntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='curriculum_chapters'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['subject', 'grade', 'name']
        ordering = ['grade__level', 'order']

    def __str__(self):
        return f"{self.subject.name} - {self.grade.name} - {self.name}"


class ChapterTopic(models.Model):
    """Topics within each chapter"""
    chapter = models.ForeignKey(Chapter, on_delete=models.CASCADE, related_name='topics')
    name = models.CharField(max_length=200)
    content = models.TextField(blank=True)
    order = models.IntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"{self.chapter.name} - {self.name}"
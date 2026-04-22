from django.contrib.auth.models import AbstractUser, Group, Permission
from django.db import models
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator

class User(AbstractUser):
    ROLE_CHOICES = [
        ('supervisor', 'Supervisor'),
        ('teacher', 'Teacher'),
        ('student', 'Student'),
    ]
    
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    is_active = models.BooleanField(default=True)
    is_verified = models.BooleanField(default=False)
    created_by = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Student specific fields
    date_of_birth = models.DateField(null=True, blank=True)
    learning_difficulties = models.JSONField(default=list, blank=True)
    
    groups = models.ManyToManyField(Group, related_name='custom_user_groups', blank=True)
    user_permissions = models.ManyToManyField(Permission, related_name='custom_user_permissions', blank=True)
    
    def __str__(self):
        return f"{self.username} - {self.role}"
    
    def get_full_name(self):
        return f"{self.first_name} {self.last_name}".strip() or self.username

class TeacherProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='teacher_profile')
    subject_specialization = models.ForeignKey('curriculum.Subject', on_delete=models.SET_NULL, null=True, blank=True, related_name='specialized_teachers')
    qualification = models.CharField(max_length=200, blank=True)
    subjects = models.ManyToManyField('curriculum.Subject', blank=True, related_name='all_teachers', help_text='Select all subjects you teach')
    grades = models.ManyToManyField('curriculum.Grade', blank=True, related_name='teachers', help_text='Select all grades you teach')
    workload_hours = models.IntegerField(default=0)
    max_workload_hours = models.IntegerField(default=40)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.user.username} - Teacher Profile"

class StudentProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='student_profile')
    class_level = models.CharField(max_length=50) # Renamed from class_name for consistency with previous usage
    guardian_name = models.CharField(max_length=200)
    guardian_contact = models.CharField(max_length=20)
    enrollment_date = models.DateField(default=timezone.now)
    
    # Learning metrics
    performance_score = models.FloatField(default=0.0)
    weak_areas = models.JSONField(default=list)
    strong_areas = models.JSONField(default=list)
    
    def __str__(self):
        return f"{self.user.username} - Student Profile"
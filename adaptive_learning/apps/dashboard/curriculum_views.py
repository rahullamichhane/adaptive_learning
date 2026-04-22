# Curriculum Management Views
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages

from curriculum.models import Subject, Grade


def is_supervisor(user):
    return user.is_authenticated and user.role == 'supervisor'


@login_required
@user_passes_test(is_supervisor)
def add_subject(request):
    """Add a new subject to the curriculum"""
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        icon = request.POST.get('icon', '📚').strip()
        color = request.POST.get('color', '#007bff').strip()
        
        if name:
            Subject.objects.create(name=name, icon=icon, color=color)
            messages.success(request, f'Subject "{name}" added successfully!')
        else:
            messages.error(request, 'Subject name is required.')
    
    return redirect('dashboard:supervisor')


@login_required
@user_passes_test(is_supervisor)
def toggle_subject(request, subject_id):
    """Toggle subject active status"""
    subject = get_object_or_404(Subject, id=subject_id)
    subject.is_active = not subject.is_active
    subject.save()
    
    status = 'activated' if subject.is_active else 'deactivated'
    messages.success(request, f'Subject "{subject.name}" {status}!')
    
    return redirect('dashboard:supervisor')


@login_required
@user_passes_test(is_supervisor)
def add_grade(request):
    """Add a new grade to the curriculum"""
    if request.POST:
        name = request.POST.get('name', '').strip()
        level = request.POST.get('level', '').strip()
        description = request.POST.get('description', '').strip()
        
        if name and level:
            try:
                level = int(level)
                Grade.objects.create(name=name, level=level, description=description)
                messages.success(request, f'Grade "{name}" added successfully!')
            except ValueError:
                messages.error(request, 'Invalid level. Must be a number.')
        else:
            messages.error(request, 'Grade name and level are required.')
    
    return redirect('dashboard:supervisor')


@login_required
@user_passes_test(is_supervisor)
def toggle_grade(request, grade_id):
    """Toggle grade active status"""
    grade = get_object_or_404(Grade, id=grade_id)
    grade.is_active = not grade.is_active
    grade.save()
    
    status = 'activated' if grade.is_active else 'deactivated'
    messages.success(request, f'Grade "{grade.name}" {status}!')
    
    return redirect('dashboard:supervisor')
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.http import JsonResponse
from django.db.models import Count, Avg, Sum, Q
from django.utils import timezone
from datetime import timedelta
import json
import pandas as pd
import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend
import matplotlib.pyplot as plt
import io
import base64
from decimal import Decimal

from apps.accounts.models import User, TeacherProfile, StudentProfile
from apps.learning.models import Quiz, QuizAttempt, StudentPerformance, TeacherWorkload
from apps.games.models import Game, GameSession
from curriculum.models import Subject, Grade

def is_supervisor(user):
    return user.is_authenticated and user.role == 'supervisor'

def is_teacher(user):
    return user.is_authenticated and user.role == 'teacher'

def is_student(user):
    return user.is_authenticated and user.role == 'student'

@login_required
def redirect_dashboard(request):
    if request.user.role == 'supervisor':
        return redirect('dashboard:supervisor')
    elif request.user.role == 'teacher':
        return redirect('dashboard:teacher')
    elif request.user.role == 'student':
        return redirect('dashboard:student')
    return redirect('home')

@login_required
@user_passes_test(is_supervisor)
def supervisor_dashboard(request):
    """Supervisor dashboard with comprehensive analytics"""
    from django.core.paginator import Paginator
    
    # Get date range (last 30 days)
    end_date = timezone.now().date()
    start_date = end_date - timedelta(days=30)
    
    # Get filter parameters
    class_filter = request.GET.get('class_level', '')
    subject_filter = request.GET.get('subject', '')
    search_query = request.GET.get('search', '')
    user_type = request.GET.get('type', 'all')  # all, teachers, students, supervisors
    
    # Get pagination parameters
    teacher_page = request.GET.get('teacher_page', 1)
    student_page = request.GET.get('student_page', 1)
    supervisor_page = request.GET.get('supervisor_page', 1)
    
    # Define class choices
    class_choices = ['Class 1', 'Class 2', 'Class 3', 'Class 4', 'Class 5', 'Class 6', 
                     'Class 7', 'Class 8', 'Class 9', 'Class 10', 'Class 11', 'Class 12',
                     'Grade 1', 'Grade 2', 'Grade 3', 'Grade 4', 'Grade 5', 'Grade 6',
                     'Grade 7', 'Grade 8', 'Grade 9', 'Grade 10', 'Grade 11', 'Grade 12']
    
    # Teacher workload analysis - only verified teachers in main list
    teachers = User.objects.filter(role='teacher', is_verified=True)
    
    # Apply search filter
    if search_query:
        teachers = teachers.filter(
            Q(username__icontains=search_query) |
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(email__icontains=search_query)
        )
    
    # Apply subject filter
    if subject_filter:
        teachers = teachers.filter(teacher_profile__subject_specialization=subject_filter)
    
    teacher_data = []
    for teacher in teachers:
        workload = TeacherWorkload.objects.filter(
            teacher=teacher,
            date__gte=start_date
        ).aggregate(
            total_hours=Sum('hours_worked'),
            avg_engagement=Avg('student_engagement_avg'),
            total_quizzes=Sum('quizzes_created')
        )
        
        # Get teacher profile info
        teacher_profile = teacher.teacher_profile if hasattr(teacher, 'teacher_profile') else None
        
        # Calculate workload based on created content
        quizzes_count = Quiz.objects.filter(created_by=teacher).count()
        games_count = Game.objects.filter(created_by=teacher).count()
        
        # Estimate hours: 1 hour per quiz, 0.5 hour per game
        calculated_hours = (quizzes_count * 1) + (games_count * 0.5)
        
        # Get max workload from profile as default
        max_workload = teacher_profile.max_workload_hours if teacher_profile else 40
        
        # Use TeacherWorkload if available, otherwise use calculated hours or max workload
        workload_hours = workload['total_hours'] or calculated_hours or max_workload
        
        teacher_data.append({
            'id': teacher.id,
            'name': teacher.get_full_name(),
            'username': teacher.username,
            'subject': teacher_profile.subject_specialization if teacher_profile else 'N/A',
            'subjects': list(teacher_profile.subjects.values_list('name', flat=True)) if teacher_profile and teacher_profile.subjects.exists() else [],
            'classes': list(teacher_profile.grades.values_list('name', flat=True)) if teacher_profile and teacher_profile.grades.exists() else [],
            'workload_hours': workload_hours,
            'engagement': workload['avg_engagement'] or 0,
            'quizzes_created': quizzes_count,
            'is_active': teacher.is_active,
            'is_verified': teacher.is_verified,
        })
    
    # Paginate teachers - 4 per page
    paginator_teachers = Paginator(teacher_data, 4)
    try:
        teacher_page = int(teacher_page)
        teachers_paginated = paginator_teachers.page(teacher_page)
    except Exception:
        teachers_paginated = paginator_teachers.page(1)
    
    # Student activity analysis - only verified students in main list
    students = User.objects.filter(role='student', is_verified=True)
    
    # Apply search filter
    if search_query:
        students = students.filter(
            Q(username__icontains=search_query) |
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(email__icontains=search_query)
        )
    
    # Apply class filter - handle both Class and Grade format
    if class_filter:
        # Extract the number from "Class X" or "Grade X"
        class_num = class_filter.replace('Class ', '').replace('Grade ', '')
        
        # Filter by exact match or by number
        students = students.filter(
            Q(student_profile__class_level=class_filter) |
            Q(student_profile__class_level__contains=class_num)
        )
    
    student_data = []
    for student in students:
        attempts = QuizAttempt.objects.filter(
            student=student,
            completed_at__gte=start_date
        )
        
        performance = StudentPerformance.objects.filter(
            student=student,
            date__gte=start_date
        ).aggregate(
            avg_score=Avg('average_quiz_score'),
            total_time=Sum('total_learning_time')
        )
        
        student_profile = student.student_profile if hasattr(student, 'student_profile') else None
        
        student_data.append({
            'id': student.id,
            'name': student.get_full_name(),
            'username': student.username,
            'class': student_profile.class_level if student_profile else 'N/A',
            'avg_score': performance['avg_score'] or 0,
            'learning_time': performance['total_time'] or 0,
            'attempts_count': attempts.count(),
            'is_active': student.is_active,
            'is_verified': student.is_verified,
        })
    
    # Paginate students - 8 per page
    paginator_students = Paginator(student_data, 8)
    try:
        student_page = int(student_page)
        students_paginated = paginator_students.page(student_page)
    except Exception:
        students_paginated = paginator_students.page(1)
    
    # Get unique classes and subjects for dropdowns
    all_students = User.objects.filter(role='student', student_profile__isnull=False)
    student_classes = all_students.values_list('student_profile__class_level', flat=True).distinct()
    student_classes = sorted([c for c in student_classes if c])
    
    all_teachers = User.objects.filter(role='teacher', teacher_profile__isnull=False)
    teacher_subjects = all_teachers.values_list('teacher_profile__subject_specialization', flat=True).distinct()
    teacher_subjects = sorted([s for s in teacher_subjects if s])
    
    # Generate bar chart for performance distribution
    performance_scores = [s['avg_score'] for s in student_data if s['avg_score'] > 0]
    
    # Create bar chart
    plt.figure(figsize=(10, 6))
    plt.hist(performance_scores, bins=10, edgecolor='black', alpha=0.7)
    plt.title('Student Performance Distribution')
    plt.xlabel('Average Score (%)')
    plt.ylabel('Number of Students')
    plt.grid(True, alpha=0.3)
    
    # Convert plot to base64
    buffer = io.BytesIO()
    plt.savefig(buffer, format='png', bbox_inches='tight')
    buffer.seek(0)
    performance_chart = base64.b64encode(buffer.getvalue()).decode()
    plt.close()
    
    # Calculate averages
    avg_teacher_workload = sum(t['workload_hours'] for t in teacher_data) / len(teacher_data) if teacher_data else 0
    avg_student_score = sum(s['avg_score'] for s in student_data) / len(student_data) if student_data else 0
    
    # Get supervisors data
    supervisors = User.objects.filter(role='supervisor')
    if search_query:
        supervisors = supervisors.filter(
            Q(username__icontains=search_query) |
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(email__icontains=search_query)
        )
    
    supervisor_data = []
    for sup in supervisors:
        supervisor_data.append({
            'id': sup.id,
            'name': sup.get_full_name(),
            'username': sup.username,
            'email': sup.email,
            'is_active': sup.is_active,
            'is_superuser': sup.is_superuser,
            'date_joined': sup.date_joined,
        })
    
    # Paginate supervisors - 10 per page
    paginator_supervisors = Paginator(supervisor_data, 10)
    try:
        supervisor_page = int(supervisor_page)
        supervisors_paginated = paginator_supervisors.page(supervisor_page)
    except Exception:
        supervisors_paginated = paginator_supervisors.page(1)
    
    # Get teacher reports sent to supervisor
    from apps.teacher.models import Report
    teacher_reports = Report.objects.filter(
        recipient=request.user,
        is_sent=True
    ).order_by('-created_at')[:10]
    
    # Get unverified users for notifications
    unverified_teachers = User.objects.filter(role='teacher', is_verified=False)
    unverified_students = User.objects.filter(role='student', is_verified=False)
    pending_verifications = list(unverified_teachers) + list(unverified_students)
    pending_count = len(pending_verifications)
    
    context = {
        'teacher_data': teachers_paginated,
        'student_data': students_paginated,
        'supervisor_data': supervisors_paginated,
        'performance_chart': performance_chart,
        'total_teachers': User.objects.filter(role='teacher').count(),
        'total_students': User.objects.filter(role='student').count(),
        'total_supervisors': User.objects.filter(role='supervisor').count(),
        'active_teachers': sum(1 for t in teacher_data if t['is_active']),
        'active_students': sum(1 for s in student_data if s['is_active']),
        'avg_teacher_workload': avg_teacher_workload,
        'avg_student_score': avg_student_score,
        'class_filter': class_filter,
        'subject_filter': subject_filter,
        'student_classes': student_classes,
        'teacher_subjects': teacher_subjects,
        'class_choices': class_choices,
        'teacher_reports': teacher_reports,
        'search_query': search_query,
        'user_type': user_type,
        # Verification notifications
        'pending_verifications': pending_verifications,
        'pending_count': pending_count,
        # Curriculum
        'subjects': Subject.objects.all().order_by('name'),
        'grades': Grade.objects.all().order_by('level'),
    }
    
    return render(request, 'dashboard/supervisor.html', context)


@login_required
@user_passes_test(is_supervisor)
def teacher_detail(request, teacher_id):
    """Detailed view of a specific teacher"""
    teacher = get_object_or_404(User, id=teacher_id, role='teacher')
    teacher_profile = teacher.teacher_profile if hasattr(teacher, 'teacher_profile') else None
    
    # Get teacher's classes (grades)
    classes = list(teacher_profile.grades.values_list('name', flat=True)) if teacher_profile and teacher_profile.grades.exists() else []
    
    # Get teacher's subjects
    subjects = list(teacher_profile.subjects.values_list('name', flat=True)) if teacher_profile and teacher_profile.subjects.exists() else []
    
    # Get quizzes created by teacher
    quizzes = Quiz.objects.filter(created_by=teacher).order_by('-created_at')[:10]
    
    # Get games created by teacher
    games = Game.objects.filter(created_by=teacher).order_by('-created_at')[:10]
    
    # Get reports sent by teacher
    from apps.teacher.models import Report
    reports_sent = Report.objects.filter(sender=teacher).order_by('-created_at')[:10]
    
    # Get workload data (last 30 days)
    end_date = timezone.now().date()
    start_date = end_date - timedelta(days=30)
    workload = TeacherWorkload.objects.filter(
        teacher=teacher,
        date__gte=start_date
    ).aggregate(
        total_hours=Sum('hours_worked'),
        total_quizzes=Sum('quizzes_created'),
        total_games=Sum('games_created'),
        avg_engagement=Avg('student_engagement_avg')
    )
    
    # Calculate workload based on created content if TeacherWorkload is empty
    quizzes_count = Quiz.objects.filter(created_by=teacher).count()
    games_count = Game.objects.filter(created_by=teacher).count()
    calculated_hours = (quizzes_count * 1) + (games_count * 0.5)
    
    # Get max workload from profile as default
    max_workload = teacher_profile.max_workload_hours if teacher_profile else 40
    
    workload['total_hours'] = workload['total_hours'] or calculated_hours or max_workload
    workload['total_quizzes'] = workload['total_quizzes'] or quizzes_count or 0
    workload['total_games'] = workload['total_games'] or games_count or 0
    
    context = {
        'teacher': teacher,
        'teacher_profile': teacher_profile,
        'classes': classes,
        'subjects': subjects,
        'quizzes': quizzes,
        'games': games,
        'reports_sent': reports_sent,
        'workload': workload,
    }
    
    return render(request, 'dashboard/teacher_detail.html', context)


@login_required
@user_passes_test(is_supervisor)
def student_detail(request, student_id):
    """Detailed view of a specific student"""
    student = get_object_or_404(User, id=student_id, role='student')
    student_profile = student.student_profile if hasattr(student, 'student_profile') else None
    
    # Get quiz attempts
    quiz_attempts = QuizAttempt.objects.filter(
        student=student
    ).select_related('quiz').order_by('-started_at')[:20]
    
    # Get game sessions
    game_sessions = GameSession.objects.filter(
        student=student
    ).select_related('game').order_by('-created_at')[:20]
    
    # Get performance records
    performances = StudentPerformance.objects.filter(
        student=student
    ).order_by('-date')[:10]
    
    # Get reports about this student
    from apps.teacher.models import Report
    reports = Report.objects.filter(student=student).order_by('-created_at')[:10]
    
    # Calculate overall stats
    if quiz_attempts.exists():
        avg_score = quiz_attempts.aggregate(Avg('percentage'))['percentage__avg']
        total_attempts = quiz_attempts.count()
        passed_attempts = quiz_attempts.filter(is_passed=True).count()
    else:
        avg_score = 0
        total_attempts = 0
        passed_attempts = 0
    
    context = {
        'student': student,
        'student_profile': student_profile,
        'quiz_attempts': quiz_attempts,
        'game_sessions': game_sessions,
        'performances': performances,
        'reports': reports,
        'avg_score': avg_score,
        'total_attempts': total_attempts,
        'passed_attempts': passed_attempts,
    }
    
    return render(request, 'dashboard/student_detail.html', context)


@login_required
@user_passes_test(is_teacher)
def teacher_dashboard(request):
    """Teacher dashboard with student monitoring and content creation"""
    
    # Handle case where teacher_profile doesn't exist
    try:
        teacher_profile = request.user.teacher_profile
    except TeacherProfile.DoesNotExist:
        teacher_profile = None
    
    # Import models upfront
    from apps.accounts.models import StudentProfile
    from apps.teacher.models import TeacherClass
    from curriculum.models import Grade
    
    # Get teacher's assigned grades from grades (ManyToMany field)
    if teacher_profile and teacher_profile.grades.exists():
        # Get grades from grades M2M field
        teacher_grades = list(teacher_profile.grades.values_list('name', flat=True))
    else:
        # Fallback: get classes from TeacherClass model
        teacher_class_levels = list(TeacherClass.objects.filter(
            teacher=request.user
        ).values_list('class_level', flat=True).distinct())
        teacher_grades = teacher_class_levels
    
    # Get teacher's students - match with StudentProfile.class_level
    # StudentProfile has format like "Grade 1", "Grade 2", "Class 1", etc.
    if teacher_grades:
        matched_classes = set()
        for grade in teacher_grades:
            matched_classes.add(grade)
            matched_classes.add(f"Grade {grade}")
            matched_classes.add(f"Class {grade}")
        
        teacher_students = StudentProfile.objects.filter(
            class_level__in=list(matched_classes)
        ).select_related('user')
    else:
        teacher_students = StudentProfile.objects.none()
    
    # Analyze student weaknesses
    student_weaknesses = []
    for student_profile in teacher_students:
        weak_areas = student_profile.weak_areas or []
        if weak_areas:
            # Group weak areas by type
            weakness_summary = {}
            for weak in weak_areas:
                topic = weak.get('topic', 'unknown')
                weakness_summary[topic] = weakness_summary.get(topic, 0) + 1
            
            student_weaknesses.append({
                'student_name': student_profile.user.get_full_name(),
                'weaknesses': weakness_summary,
                'performance_score': student_profile.performance_score,
            })
    
    # Get teacher's created content
    quizzes = Quiz.objects.filter(created_by=request.user).order_by('-created_at')[:10]
    games = Game.objects.filter(created_by=request.user).order_by('-created_at')[:10]
    
    # Get recent student reports
    recent_attempts = QuizAttempt.objects.filter(
        quiz__created_by=request.user,
        completed_at__isnull=False
    ).select_related('student', 'quiz').order_by('-completed_at')[:20]
    
    context = {
        'student_weaknesses': student_weaknesses,
        'quizzes': quizzes,
        'games': games,
        'recent_attempts': recent_attempts,
        'total_students': teacher_students.count(),
        'pending_reports': QuizAttempt.objects.filter(
            quiz__created_by=request.user,
            completed_at__isnull=False,
            student__student_profile__performance_score__lt=70
        ).count(),
        'teacher_profile': teacher_profile,
    }
    
    return render(request, 'dashboard/teacher.html', context)

@login_required
@user_passes_test(is_student)
def student_dashboard(request):
    """Student dashboard with personalized learning recommendations"""
    
    # Get student's performance history
    recent_attempts = QuizAttempt.objects.filter(
        student=request.user
    ).select_related('quiz').order_by('-completed_at')[:10]
    
    # Get personalized game recommendations based on weak areas
    # Handle case where student_profile doesn't exist
    try:
        student_profile = request.user.student_profile
        weak_areas = student_profile.weak_areas or []
        class_level = student_profile.class_level
    except StudentProfile.DoesNotExist:
        weak_areas = []
        class_level = 'N/A'
    
    recommended_games = []
    
    if weak_areas:
        # Map weak areas to game types
        weak_topics = set(w.get('topic') for w in weak_areas if w.get('topic'))
        recommended_games = Game.objects.filter(
            is_active=True,
            game_type__in=weak_topics,
            class_level=class_level
        )[:5]
    
    # Get overall progress
    all_attempts = QuizAttempt.objects.filter(student=request.user)
    if all_attempts.exists():
        avg_score = all_attempts.aggregate(Avg('percentage'))['percentage__avg']
        total_quizzes = all_attempts.count()
        passed_quizzes = all_attempts.filter(is_passed=True).count()
    else:
        avg_score = 0
        total_quizzes = 0
        passed_quizzes = 0
    
    context = {
        'recent_attempts': recent_attempts,
        'recommended_games': recommended_games,
        'weak_areas': weak_areas[:10] if weak_areas else [],  # Show top 10 weak areas
        'avg_score': avg_score,
        'total_quizzes': total_quizzes,
        'passed_quizzes': passed_quizzes,
        'streak': calculate_learning_streak(request.user),
    }
    
    return render(request, 'dashboard/student.html', context)

def calculate_learning_streak(user):
    """Calculate consecutive days of learning activity"""
    recent_attempts = QuizAttempt.objects.filter(
        student=user,
        completed_at__isnull=False
    ).dates('completed_at', 'day', order='DESC')[:30]
    
    if not recent_attempts:
        return 0
    
    streak = 0
    current_date = timezone.now().date()
    
    for date in recent_attempts:
        if date == current_date:
            streak += 1
            current_date -= timedelta(days=1)
        else:
            break
    
    return streak

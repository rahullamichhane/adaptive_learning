from django.shortcuts import render
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Count, Avg, Sum, Q
from django.utils import timezone
from datetime import timedelta
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import io
import base64

from apps.accounts.models import User
from apps.learning.models import Quiz, QuizAttempt, StudentPerformance
from apps.games.models import Game, GameSession
from apps.teacher.models import Report, Exercise, TeacherClass


def is_supervisor(user):
    return user.is_authenticated and user.role == 'supervisor'


@login_required
@user_passes_test(is_supervisor)
def analytics_dashboard(request):
    """Comprehensive analytics dashboard for supervisor"""
    
    # Get date range
    end_date = timezone.now().date()
    start_date = end_date - timedelta(days=30)
    
    # User Statistics
    total_users = User.objects.count()
    total_teachers = User.objects.filter(role='teacher').count()
    total_students = User.objects.filter(role='student').count()
    active_teachers = User.objects.filter(role='teacher', is_active=True).count()
    active_students = User.objects.filter(role='student', is_active=True).count()
    
    # Content Statistics
    total_quizzes = Quiz.objects.count()
    from apps.learning.models import Question
    total_questions = Question.objects.count()
    total_games = Game.objects.count()
    total_exercises = Exercise.objects.count()
    
    # Activity Statistics
    quiz_attempts = QuizAttempt.objects.filter(completed_at__isnull=False).count()
    game_sessions = GameSession.objects.filter(completed_at__isnull=False).count()
    
    # Performance Analytics
    all_attempts = QuizAttempt.objects.filter(completed_at__isnull=False)
    if all_attempts.exists():
        avg_score = all_attempts.aggregate(Avg('percentage'))['percentage__avg']
        passed_attempts = all_attempts.filter(is_passed=True).count()
        pass_rate = (passed_attempts / all_attempts.count()) * 100 if all_attempts.count() > 0 else 0
    else:
        avg_score = 0
        pass_rate = 0
    
    # Student Performance by Class
    student_perf = StudentPerformance.objects.values('student__student_profile__class_level').annotate(
        avg_score=Avg('average_quiz_score')
    ).filter(avg_score__isnull=False)[:10]
    
    # Teacher Workload
    teacher_content = []
    teachers = User.objects.filter(role='teacher')
    for teacher in teachers:
        quizzes = Quiz.objects.filter(created_by=teacher).count()
        games = Game.objects.filter(created_by=teacher).count()
        exercises = Exercise.objects.filter(created_by=teacher).count()
        teacher_content.append({
            'name': teacher.username,
            'quizzes': quizzes,
            'games': games,
            'exercises': exercises,
            'total': quizzes + games + exercises
        })
    teacher_content.sort(key=lambda x: x['total'], reverse=True)
    
    # Reports Analytics
    total_reports = Report.objects.count()
    reports_by_type = Report.objects.values('report_type').annotate(count=Count('id'))
    
    # Create charts
    # 1. User Distribution Pie Chart
    plt.figure(figsize=(8, 6))
    plt.pie([total_teachers, total_students], labels=['Teachers', 'Students'], 
            autopct='%1.1f%%', colors=['#667eea', '#38ef7d'])
    plt.title('User Distribution')
    buffer = io.BytesIO()
    plt.savefig(buffer, format='png', bbox_inches='tight')
    buffer.seek(0)
    user_dist_chart = base64.b64encode(buffer.getvalue()).decode()
    plt.close()
    
    # 2. Content Distribution Chart
    plt.figure(figsize=(8, 6))
    content_labels = ['Quizzes', 'Games', 'Exercises']
    content_values = [total_quizzes, total_games, total_exercises]
    plt.bar(content_labels, content_values, color=['#667eea', '#38ef7d', '#f093fb'])
    plt.title('Content Distribution')
    buffer = io.BytesIO()
    plt.savefig(buffer, format='png', bbox_inches='tight')
    buffer.seek(0)
    content_chart = base64.b64encode(buffer.getvalue()).decode()
    plt.close()
    
    # 3. Teacher Activity Chart
    if teacher_content:
        plt.figure(figsize=(10, 6))
        names = [t['name'][:10] for t in teacher_content[:5]]
        totals = [t['total'] for t in teacher_content[:5]]
        plt.barh(names, totals, color='#667eea')
        plt.title('Top 5 Teachers by Content Created')
        plt.xlabel('Total Content')
        buffer = io.BytesIO()
        plt.savefig(buffer, format='png', bbox_inches='tight')
        buffer.seek(0)
        teacher_chart = base64.b64encode(buffer.getvalue()).decode()
        plt.close()
    else:
        teacher_chart = None
    
    context = {
        # User Stats
        'total_users': total_users,
        'total_teachers': total_teachers,
        'total_students': total_students,
        'active_teachers': active_teachers,
        'active_students': active_students,
        
        # Content Stats
        'total_quizzes': total_quizzes,
        'total_questions': total_questions,
        'total_games': total_games,
        'total_exercises': total_exercises,
        
        # Activity Stats
        'quiz_attempts': quiz_attempts,
        'game_sessions': game_sessions,
        
        # Performance
        'avg_score': avg_score,
        'pass_rate': pass_rate,
        
        # Charts
        'user_dist_chart': user_dist_chart,
        'content_chart': content_chart,
        'teacher_chart': teacher_chart,
        
        # Additional data
        'teacher_content': teacher_content[:10],
        'reports_by_type': reports_by_type,
        'total_reports': total_reports,
    }
    
    return render(request, 'analytics/dashboard.html', context)
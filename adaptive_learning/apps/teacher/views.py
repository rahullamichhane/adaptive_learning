from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.utils import timezone
from django.db.models import Count, Avg, Q
from django.urls import reverse
from datetime import datetime, timedelta
import json

from apps.accounts.models import User, StudentProfile
from apps.learning.models import Quiz, Question, QuizAttempt, StudentPerformance
from apps.games.models import Game, GameSession
from .models import Exercise, ActivityLog, Report, QuestionBank, TeacherClass, Attendance


def teacher_required(view_func):
    """Decorator to ensure user is a teacher"""
    def wrapper(request, *args, **kwargs):
        if request.user.role != 'teacher':
            from django.http import HttpResponseForbidden
            return HttpResponseForbidden('Access denied. Teachers only.')
        return view_func(request, *args, **kwargs)
    return wrapper


@login_required
@teacher_required
def teacher_dashboard(request):
    teacher = request.user
    
    # Get teacher's grades from grades (ManyToMany with Grade model)
    from apps.accounts.models import TeacherProfile
    class_levels = []
    teacher_classes = TeacherClass.objects.none()  # Initialize as empty queryset
    
    try:
        teacher_profile = teacher.teacher_profile
        if teacher_profile.grades.exists():
            class_levels = list(teacher_profile.grades.values_list('name', flat=True))
    except TeacherProfile.DoesNotExist:
        pass
    
    # Fallback to TeacherClass model if no grades from profile
    if not class_levels:
        teacher_classes = TeacherClass.objects.filter(teacher=teacher)
        class_levels = list(teacher_classes.values_list('class_level', flat=True).distinct())
    
    # Count students based on class levels the teacher teaches
    if class_levels:
        # Build matched classes
        matched_classes = set()
        for level in class_levels:
            matched_classes.add(level)
            matched_classes.add(f"Grade {level}")
            matched_classes.add(f"Class {level}")
        
        student_count = User.objects.filter(
            role='student',
            student_profile__class_level__in=list(matched_classes)
        ).count()
    else:
        student_count = 0
    
    recent_activities = ActivityLog.objects.filter(
        student__enrolled_classes__teacher=teacher
    ).distinct()[:10]
    quizzes_created = Quiz.objects.filter(created_by=teacher).count()
    games_created = Game.objects.filter(created_by=teacher).count()
    exercises_created = Exercise.objects.filter(created_by=teacher).count()
    reports_sent = Report.objects.filter(sender=teacher, is_sent=True).count()
    reports_pending = Report.objects.filter(sender=teacher, is_sent=False).count()
    
    # Get students performance data
    from apps.learning.models import StudentPerformance, QuizAttempt
    
    # Get all students (or students in teacher's classes if available)
    if class_levels:
        teacher_students = User.objects.filter(
            role='student',
            student_profile__class_level__in=list(matched_classes)
        ).distinct()
    else:
        teacher_students = User.objects.none()
    
    # Get performance data for each student
    student_performance = []
    for student in teacher_students:
        try:
            # First try to get from StudentPerformance
            perf = StudentPerformance.objects.filter(student=student).first()
            if perf and perf.average_score:
                student_performance.append({
                    'id': student.id,
                    'username': student.username,
                    'name': student.get_full_name() or student.username,
                    'avg_score': perf.average_score or 0,
                    'total_attempts': perf.total_attempts or 0,
                })
            else:
                # Calculate from quiz attempts
                attempts = QuizAttempt.objects.filter(student=student, completed=True)
                if attempts.exists():
                    avg_score = attempts.aggregate(Avg('score'))['score__avg'] or 0
                    student_performance.append({
                        'id': student.id,
                        'username': student.username,
                        'name': student.get_full_name() or student.username,
                        'avg_score': avg_score,
                        'total_attempts': attempts.count(),
                    })
        except Exception as e:
            pass
    
    # Sort by average score
    student_performance.sort(key=lambda x: x['avg_score'])
    
    # Weak performers (score < 50)
    weak_performers = [s for s in student_performance if s['avg_score'] < 50][:10]
    
    # Strong performers (score >= 70)
    strong_performers = sorted(student_performance, key=lambda x: x['avg_score'], reverse=True)[:10]
    strong_performers = [s for s in strong_performers if s['avg_score'] >= 70]
    
    context = {
        'teacher': teacher,
        'teacher_classes': teacher_classes,
        'student_count': student_count,
        'recent_activities': recent_activities,
        'quizzes_created': quizzes_created,
        'games_created': games_created,
        'exercises_created': exercises_created,
        'reports_sent': reports_sent,
        'reports_pending': reports_pending,
        'weak_performers': weak_performers,
        'strong_performers': strong_performers,
        'quizzes': Quiz.objects.filter(created_by=teacher).order_by('-created_at')[:10],
        'games': Game.objects.filter(created_by=teacher).order_by('-created_at')[:10],
        'all_quizzes': Quiz.objects.filter(created_by=teacher).order_by('-created_at'),
        'all_games': Game.objects.filter(created_by=teacher).order_by('-created_at'),
    }
    return render(request, 'teacher/dashboard.html', context)


@login_required
@teacher_required
def students_by_class(request, class_level=None):
    from apps.accounts.models import StudentProfile
    import re
    
    teacher = request.user
    teacher_profile = teacher.teacher_profile
    
    # Get all assigned class levels from teacher_profile
    teacher_grades = []
    
    # 1. Get grades from grades (ManyToMany field)
    if teacher_profile and teacher_profile.grades.exists():
        teacher_grades = list(teacher_profile.grades.values_list('name', flat=True))
    
    # 2. Also get from TeacherClass model as fallback
    teacher_classes = TeacherClass.objects.filter(teacher=teacher)
    for tc in teacher_classes:
        if tc.class_level not in teacher_grades:
            teacher_grades.append(tc.class_level)
    
    # Normalize class levels for matching (extract number)
    def normalize_class(c):
        match = re.search(r'(\d+)', str(c))
        return match.group(1) if match else str(c)
    
    unique_classes = sorted(set(normalize_class(c) for c in teacher_grades if c), key=lambda x: int(x) if x.isdigit() else 0)
    
    # Get search query
    search_query = request.GET.get('search', '').strip()
    
    # Get students assigned to this teacher
    # Match based on StudentProfile.class_level
    if unique_classes:
        # Build matched class patterns
        matched_class_patterns = set()
        for grade in unique_classes:
            matched_class_patterns.add(f"Grade {grade}")
            matched_class_patterns.add(f"Class {grade}")
            matched_class_patterns.add(grade)
        
        # Query StudentProfile matching class levels
        student_profiles = StudentProfile.objects.filter(
            user__role='student',
            class_level__in=list(matched_class_patterns)
        ).select_related('user')
        
        # Filter by class_level if selected
        if class_level:
            student_profiles = student_profiles.filter(class_level__icontains=class_level)
        
        # Apply search filter
        if search_query:
            student_profiles = student_profiles.filter(
                Q(user__username__icontains=search_query) |
                Q(user__first_name__icontains=search_query) |
                Q(user__last_name__icontains=search_query) |
                Q(user__email__icontains=search_query)
            )
        
        # Get User objects from StudentProfile
        student_users = User.objects.filter(
            role='student',
            student_profile__in=student_profiles
        ).distinct()
    else:
        student_users = User.objects.none()
    
    # Group students by class for display
    student_data = []
    for sp in student_profiles.select_related('user'):
        student_data.append({
            'user': sp.user,
            'student_profile': sp,
            'class_level': sp.class_level,
        })
    
    # Group by class level for category display
    students_by_class = {}
    for sd in student_data:
        cl = sd.get('class_level', 'Unknown')
        # Extract class number
        class_num = normalize_class(cl)
        if class_num not in students_by_class:
            students_by_class[class_num] = []
        students_by_class[class_num].append(sd)
    
    # Sort classes
    sorted_class_levels = sorted(students_by_class.keys(), key=lambda x: int(x) if x.isdigit() else 0)
    
    context = {
        'students': student_users,
        'student_data': student_data,
        'students_by_class': students_by_class,
        'class_levels': unique_classes,
        'sorted_class_levels': sorted_class_levels,
        'selected_class': class_level,
        'search_query': search_query,
    }
    return render(request, 'teacher/students.html', context)


@login_required
@teacher_required
def create_content(request):
    from curriculum.models import Grade, Subject
    import json
    
    content_type = request.GET.get('type', 'quiz')
    
    # Disable games and exercises - show coming soon popup
    show_coming_soon = None
    if content_type in ['game', 'exercise']:
        show_coming_soon = content_type
    
    # Get teacher's assigned subjects and grades
    teacher_profile = request.user.teacher_profile
    
    # Get teacher's assigned subjects (from subjects M2M field) - uses curriculum.Subject
    if teacher_profile.subjects.exists():
        subjects = teacher_profile.subjects.all().order_by('name')
    else:
        subjects = Subject.objects.all().order_by('name')
    
    # Get teacher's assigned grades (from grades M2M field)
    if teacher_profile.grades.exists():
        grades = teacher_profile.grades.all().order_by('level')
    else:
        grades = Grade.objects.all().order_by('level')
    
    # Empty JSON for JavaScript (no cascading needed)
    chapters_json = []
    topics_json = []
    
    if request.method == 'POST':
        content_type = request.POST.get('content_type')
        
        # Get subject, chapter, topic from form
        subject_id = request.POST.get('subject')
        chapter_name = request.POST.get('chapter_name')
        topic_name = request.POST.get('topic_name')
        grade = request.POST.get('grade')
        
        # Get subject name from curriculum Subject (form uses Subject IDs)
        subject_name = ''
        subject_obj = None
        subject_obj_learning = None
        if subject_id:
            from curriculum.models import Subject
            try:
                subj = Subject.objects.get(id=subject_id)
                subject_name = subj.name
                subject_obj = subj
                # Also get learning subject if exists
                from apps.learning.models import Subject as LearningSubject
                subject_obj_learning = LearningSubject.objects.filter(name=subj.name).first()
            except Subject.DoesNotExist:
                subject_name = request.POST.get('subject', '')
        
        # Free-handed chapter and topic (stored as text)
        chapter_text = chapter_name.strip() if chapter_name else ''
        topic_text = topic_name.strip() if topic_name else ''
        
        if content_type == 'quiz':
            title = request.POST.get('title')
            description = request.POST.get('description')
            class_level = grade if grade else request.POST.get('class_level')
            difficulty = request.POST.get('difficulty_level', 1)
            time_limit = request.POST.get('time_limit', 30)
            passing_score = request.POST.get('passing_score', 60)
            
            quiz = Quiz.objects.create(
                title=title,
                description=description,
                subject=subject_name,
                subject_obj=None,
                chapter_name=chapter_text,
                topic_name=topic_text,
                class_level=class_level,
                difficulty_level=difficulty,
                time_limit=time_limit,
                passing_score=passing_score,
                created_by=request.user
            )
            messages.success(request, f'Quiz "{title}" created successfully!')
            return redirect('teacher:add_questions', quiz_id=quiz.id)
        
        elif content_type == 'game':
            title = request.POST.get('title')
            description = request.POST.get('description')
            game_type = request.POST.get('game_type')
            class_level = grade if grade else request.POST.get('class_level')
            difficulty = request.POST.get('difficulty_level', 1)
            
            game = Game.objects.create(
                title=title,
                description=description,
                game_type=game_type,
                subject_obj=subject_obj_learning,
                chapter_name=chapter_text,
                topic_name=topic_text,
                class_level=class_level,
                difficulty_level=difficulty,
                created_by=request.user
            )
            messages.success(request, f'Game "{title}" created successfully!')
            return redirect('teacher:teacher_dashboard')
        
        elif content_type == 'exercise':
            title = request.POST.get('title')
            description = request.POST.get('description')
            exercise_type = request.POST.get('exercise_type')
            subject_name = subject_obj.name if subject_obj else request.POST.get('subject')
            class_level = grade if grade else request.POST.get('class_level')
            difficulty = request.POST.get('difficulty_level', 1)
            
            exercise = Exercise.objects.create(
                title=title,
                description=description,
                exercise_type=exercise_type,
                subject=subject_name,
                subject_obj=subject_obj_learning,
                chapter_name=chapter_text,
                topic_name=topic_text,
                class_level=class_level,
                difficulty_level=difficulty,
                created_by=request.user
            )
            messages.success(request, f'Exercise "{title}" created successfully!')
            return redirect('teacher:teacher_dashboard')
    
    context = {
        'content_type': content_type,
        'subjects': subjects,
        'grades': grades,
        'chapters_json': json.dumps(chapters_json),
        'topics_json': json.dumps(topics_json),
        'show_coming_soon': show_coming_soon,
    }
    return render(request, 'teacher/create_content.html', context)


@login_required
@teacher_required
def add_questions(request, quiz_id):
    """Add questions to a quiz"""
    from curriculum.models import Chapter, Topic
    
    quiz = get_object_or_404(Quiz, id=quiz_id, created_by=request.user)
    
    if request.method == 'POST':
        question_text = request.POST.get('text') or request.POST.get('question_text')
        question_type = request.POST.get('question_type', 'multiple_choice')
        chapter_id = request.POST.get('chapter')
        topic_id = request.POST.get('topic')
        
        # Build options list from form fields
        options = []
        for opt in ['option_a', 'option_b', 'option_c', 'option_d']:
            val = request.POST.get(opt)
            if val:
                options.append(val)
        
        correct_answer = request.POST.get('correct_answer')
        explanation = request.POST.get('explanation', '')
        points = request.POST.get('points', 1)
        
        chapter = Chapter.objects.get(id=chapter_id) if chapter_id else None
        topic = Topic.objects.get(id=topic_id) if topic_id else None
        
        # Get next order number
        last_question = quiz.questions.last()
        next_order = (last_question.order + 1) if last_question else 1
        
        if not question_text:
            messages.error(request, 'Question text is required')
        elif not options:
            messages.error(request, 'At least one option is required')
        elif not correct_answer:
            messages.error(request, 'Correct answer is required')
        else:
            Question.objects.create(
                quiz=quiz,
                chapter=chapter,
                topic=topic,
                text=question_text,
                question_type=question_type,
                options=options,
                correct_answer=correct_answer,
                explanation=explanation,
                points=points,
                order=next_order
            )
            messages.success(request, 'Question added!')
        
        # Check if add another
        if 'add_another' in request.POST:
            return redirect('teacher:add_questions', quiz_id=quiz.id)
        elif 'finish' in request.POST:
            return redirect('teacher:teacher_dashboard')
    
    questions = quiz.questions.all().order_by('order')
    chapters = Chapter.objects.filter(subject=quiz.subject_obj).order_by('grade', 'order') if quiz.subject_obj else Chapter.objects.none()
    
    context = {
        'quiz': quiz,
        'existing_questions': questions,
        'questions': questions,
        'chapters': chapters,
    }
    return render(request, 'learning/add_questions.html', context)


@login_required
@teacher_required
def edit_question(request, question_id):
    """Edit a question"""
    from apps.learning.models import Question
    
    question = get_object_or_404(Question, id=question_id, quiz__created_by=request.user)
    
    if request.method == 'POST':
        question.text = request.POST.get('question_text')
        # Get question_type or keep existing
        qt = request.POST.get('question_type')
        if qt:
            question.question_type = qt
        elif not question.question_type:
            question.question_type = 'multiple_choice'
        
        # Build options list from form fields
        options = []
        for opt_key in ['option_a', 'option_b', 'option_c', 'option_d']:
            opt_val = request.POST.get(opt_key)
            if opt_val:
                options.append(opt_val)
        question.options = options
        question.correct_answer = request.POST.get('correct_answer')
        question.explanation = request.POST.get('explanation')
        question.points = request.POST.get('points', 1)
        question.save()
        
        messages.success(request, 'Question updated!')
        return redirect('teacher:add_questions', quiz_id=question.quiz.id)
    
    chapters = Chapter.objects.all().order_by('grade', 'order')
    context = {
        'question': question,
        'chapters': chapters,
    }
    return render(request, 'teacher/edit_question.html', context)


@login_required
@teacher_required
def delete_question(request, question_id):
    """Delete a question"""
    from apps.learning.models import Question
    
    question = get_object_or_404(Question, id=question_id, quiz__created_by=request.user)
    quiz_id = question.quiz.id
    question.delete()
    messages.success(request, 'Question deleted!')
    return redirect('teacher:add_questions', quiz_id=quiz_id)


@login_required
@teacher_required
def student_reports(request, student_id=None):
    teacher = request.user
    
    if student_id:
        student = get_object_or_404(User, id=student_id, role='student')
        activity_logs = ActivityLog.objects.filter(student=student)[:50]
        performances = StudentPerformance.objects.filter(student=student).order_by('-date')[:10]
        quiz_attempts = QuizAttempt.objects.filter(student=student).order_by('-started_at')[:10]
        game_sessions = GameSession.objects.filter(student=student).order_by('-created_at')[:10]
        
        context = {
            'student': student,
            'activity_logs': activity_logs,
            'performances': performances,
            'quiz_attempts': quiz_attempts,
            'game_sessions': game_sessions,
        }
        return render(request, 'teacher/student_detail.html', context)
    
    students = User.objects.filter(
        role='student',
        enrolled_classes__teacher=teacher
    ).distinct()
    
    context = {'students': students}
    return render(request, 'teacher/reports.html', context)


@login_required
@teacher_required
def weak_area_analysis(request, student_id=None):
    teacher = request.user
    
    if student_id:
        student = get_object_or_404(User, id=student_id, role='student')
        performances = StudentPerformance.objects.filter(student=student).order_by('-date')[:30]
        
        weak_areas = []
        if performances.exists():
            quiz_performance = QuizAttempt.objects.filter(
                student=student,
                quiz__subject__isnull=False
            ).values('quiz__subject').annotate(
                avg_score=Avg('percentage'),
                count=Count('id')
            )
            
            game_performance = GameSession.objects.filter(
                student=student,
                game__game_type__isnull=False
            ).values('game__game_type').annotate(
                avg_score=Avg('percentage'),
                count=Count('id')
            )
            
            for qp in quiz_performance:
                if qp['avg_score'] < 60:
                    weak_areas.append({
                        'type': 'quiz',
                        'subject': qp['quiz__subject'],
                        'score': qp['avg_score'],
                        'attempts': qp['count']
                    })
            
            for gp in game_performance:
                if gp['avg_score'] < 60:
                    weak_areas.append({
                        'type': 'game',
                        'subject': gp['game__game_type'],
                        'score': gp['avg_score'],
                        'attempts': gp['count']
                    })
        
        context = {
            'student': student,
            'performances': performances,
            'weak_areas': weak_areas,
        }
        return render(request, 'teacher/weak_areas.html', context)
    
    students = User.objects.filter(
        role='student',
        enrolled_classes__teacher=teacher
    ).distinct()
    
    student_weak_areas = []
    for student in students:
        performances = StudentPerformance.objects.filter(student=student)
        if performances.exists():
            latest = performances.first()
            if latest and latest.average_quiz_score < 60:
                student_weak_areas.append({
                    'student': student,
                    'weak_areas': latest.weak_area_predictions,
                    'score': latest.average_quiz_score
                })
    
    context = {
        'students': students,
        'student_weak_areas': student_weak_areas,
    }
    return render(request, 'teacher/weak_areas_list.html', context)


@login_required
@teacher_required
def send_report(request):
    if request.method == 'POST':
        title = request.POST.get('title')
        report_type = request.POST.get('report_type')
        recipient_id = request.POST.get('recipient')
        student_id = request.POST.get('student')
        
        recipient = get_object_or_404(User, id=recipient_id)
        student = User.objects.get(id=student_id) if student_id else None
        
        report = Report.objects.create(
            title=title,
            report_type=report_type,
            content={},
            recipient=recipient,
            sender=request.user,
            student=student,
            is_sent=True,
            sent_at=timezone.now()
        )
        
        ActivityLog.objects.create(
            student=student or recipient,
            activity_type='report_received',
            description=f'Report "{title}" received from {request.user.username}',
            metadata={'report_id': report.id}
        )
        
        messages.success(request, f'Report sent to {recipient.username}!')
        return redirect('teacher:teacher_dashboard')
    
    teacher = request.user
    students = User.objects.filter(
        role='student',
        enrolled_classes__teacher=teacher
    ).distinct()
    supervisors = User.objects.filter(role='supervisor')
    
    context = {'students': students, 'supervisors': supervisors}
    return render(request, 'teacher/send_report.html', context)


@login_required
@teacher_required
def question_bank(request):
    subject = request.GET.get('subject')
    class_level = request.GET.get('class_level')
    
    questions = QuestionBank.objects.filter(created_by=request.user)
    
    if subject:
        questions = questions.filter(subject=subject)
    if class_level:
        questions = questions.filter(class_level=class_level)
    
    subjects = questions.values_list('subject', flat=True).distinct()
    class_levels = questions.values_list('class_level', flat=True).distinct()
    
    context = {
        'questions': questions,
        'subjects': subjects,
        'class_levels': class_levels,
        'selected_subject': subject,
        'selected_class': class_level,
    }
    return render(request, 'teacher/question_bank.html', context)


@login_required
@teacher_required
def create_question(request):
    if request.method == 'POST':
        question_text = request.POST.get('question_text')
        question_type = request.POST.get('question_type')
        subject = request.POST.get('subject')
        class_level = request.POST.get('class_level')
        difficulty = request.POST.get('difficulty_level', 1)
        options = request.POST.getlist('options')
        correct_answer = request.POST.get('correct_answer')
        explanation = request.POST.get('explanation')
        
        question = QuestionBank.objects.create(
            question_text=question_text,
            question_type=question_type,
            subject=subject,
            class_level=class_level,
            difficulty_level=difficulty,
            options=options,
            correct_answer=correct_answer,
            explanation=explanation,
            created_by=request.user
        )
        
        messages.success(request, 'Question created successfully!')
        return redirect('teacher:question_bank')
    
    return render(request, 'teacher/create_question.html')


@login_required
@teacher_required
def adaptive_content(request, student_id=None):
    teacher = request.user
    
    if student_id:
        student = get_object_or_404(User, id=student_id, role='student')
        performances = StudentPerformance.objects.filter(student=student).order_by('-date')[:5]
        
        weak_subjects = []
        if performances.exists():
            latest = performances.first()
            weak_subjects = latest.weak_area_predictions or []
        
        recommended_quizzes = []
        recommended_games = []
        recommended_exercises = []
        
        for subject in weak_subjects:
            quizzes = Quiz.objects.filter(
                subject__icontains=subject,
                class_level=student.student_profile.class_level,
                is_active=True
            )[:3]
            recommended_quizzes.extend(quizzes)
            
            games = Game.objects.filter(
                game_type__icontains=subject,
                class_level=student.student_profile.class_level,
                is_active=True
            )[:3]
            recommended_games.extend(games)
            
            exercises = Exercise.objects.filter(
                subject__icontains=subject,
                class_level=student.student_profile.class_level,
                is_active=True
            )[:3]
            recommended_exercises.extend(exercises)
        
        context = {
            'student': student,
            'weak_subjects': weak_subjects,
            'recommended_quizzes': recommended_quizzes,
            'recommended_games': recommended_games,
            'recommended_exercises': recommended_exercises,
        }
        return render(request, 'teacher/adaptive_content.html', context)
    
    students = User.objects.filter(
        role='student',
        enrolled_classes__teacher=teacher
    ).distinct()
    
    context = {'students': students}
    return render(request, 'teacher/adaptive_content_list.html', context)


@login_required
@teacher_required
def get_student_performance_api(request, student_id):
    student = get_object_or_404(User, id=student_id, role='student')
    performances = StudentPerformance.objects.filter(student=student).order_by('-date')[:30]
    
    data = {
        'student': student.username,
        'performances': [
            {
                'date': p.date.strftime('%Y-%m-%d'),
                'score': p.average_quiz_score,
                'engagement': p.engagement_score,
            }
            for p in performances
        ]
    }
    
    return JsonResponse(data)


@login_required
@teacher_required
def get_class_statistics_api(request, class_level):
    teacher = request.user
    
    students = User.objects.filter(
        role='student',
        enrolled_classes__teacher=teacher,
        enrolled_classes__class_level=class_level
    ).distinct()
    
    stats = {
        'total_students': students.count(),
        'average_score': 0,
        'weak_areas_count': 0,
    }
    
    scores = []
    for student in students:
        perf = StudentPerformance.objects.filter(student=student).first()
        if perf:
            scores.append(perf.average_quiz_score)
    
    if scores:
        stats['average_score'] = sum(scores) / len(scores)
        stats['weak_areas_count'] = len([s for s in scores if s < 60])
    
    return JsonResponse(stats)


@login_required
@teacher_required
def edit_student(request, student_id):
    teacher = request.user
    student = get_object_or_404(User, id=student_id, role='student')
    
    # Check if student is in teacher's class
    if not student.enrolled_classes.filter(teacher=teacher).exists():
        messages.error(request, 'You can only edit students in your classes.')
        return redirect('teacher:students')
    
    if request.method == 'POST':
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        email = request.POST.get('email')
        class_level = request.POST.get('class_level')
        
        student.first_name = first_name
        student.last_name = last_name
        student.email = email
        student.save()
        
        # Update class level if student profile exists
        if hasattr(student, 'student_profile'):
            student.student_profile.class_level = class_level
            student.student_profile.save()
        
        messages.success(request, f'Student "{student.username}" updated successfully!')
        return redirect('teacher:student_detail', student_id=student.id)
    
    context = {
        'student': student,
    }
    return render(request, 'teacher/edit_student.html', context)


# ==================== Quiz Management ====================

@login_required
@teacher_required
def manage_quizzes(request):
    """View and manage all quizzes created by the teacher"""
    quizzes = Quiz.objects.filter(created_by=request.user).order_by('-created_at')
    
    # Get filter parameters
    subject_filter = request.GET.get('subject')
    class_filter = request.GET.get('class_level')
    status_filter = request.GET.get('status')
    
    if subject_filter:
        quizzes = quizzes.filter(subject__icontains=subject_filter)
    if class_filter:
        quizzes = quizzes.filter(class_level=class_filter)
    if status_filter == 'published':
        quizzes = quizzes.filter(is_active=True)
    elif status_filter == 'draft':
        quizzes = quizzes.filter(is_active=False)
    
    # Get unique subjects and class levels for filters
    subjects = Quiz.objects.filter(created_by=request.user).values_list('subject', flat=True).distinct()
    class_levels = Quiz.objects.filter(created_by=request.user).values_list('class_level', flat=True).distinct()
    
    context = {
        'quizzes': quizzes,
        'subjects': subjects,
        'class_levels': class_levels,
        'subject_filter': subject_filter,
        'class_filter': class_filter,
        'status_filter': status_filter,
    }
    return render(request, 'teacher/manage_quizzes.html', context)


@login_required
@teacher_required
def edit_quiz(request, quiz_id):
    """Edit quiz details"""
    quiz = get_object_or_404(Quiz, id=quiz_id)
    
    if request.method == 'POST':
        quiz.title = request.POST.get('title')
        quiz.description = request.POST.get('description')
        quiz.subject = request.POST.get('subject')
        quiz.class_level = request.POST.get('class_level')
        quiz.difficulty_level = request.POST.get('difficulty_level', 1)
        quiz.time_limit = request.POST.get('time_limit', 30)
        quiz.passing_score = request.POST.get('passing_score', 60)
        
        is_active = request.POST.get('is_active')
        quiz.is_active = bool(is_active)
        
        quiz.save()
        messages.success(request, f'Quiz "{quiz.title}" updated successfully!')
        return redirect('teacher:manage_quizzes')
    
    context = {'quiz': quiz}
    return render(request, 'teacher/edit_quiz.html', context)


@login_required
@teacher_required
def delete_quiz(request, quiz_id):
    """Delete a quiz"""
    quiz = get_object_or_404(Quiz, id=quiz_id)
    quiz_title = quiz.title
    quiz.delete()
    messages.success(request, f'Quiz "{quiz_title}" deleted!')
    return redirect('teacher:manage_quizzes')


@login_required
@teacher_required
def toggle_quiz_status(request, quiz_id):
    """Toggle quiz active/draft status"""
    quiz = get_object_or_404(Quiz, id=quiz_id)
    quiz.is_active = not quiz.is_active
    quiz.save()
    status = "published" if quiz.is_active else "draft"
    messages.success(request, f'Quiz is now {status}!')
    return redirect('teacher:manage_quizzes')


# ==================== Chapter & Topic Management ====================

@login_required
@teacher_required
def manage_subjects(request):
    """Show subjects taught by the current teacher, organized by grade"""
    from apps.accounts.models import TeacherProfile, StudentProfile
    from curriculum.models import Grade, Subject as CurriculumSubject
    
    teacher = request.user
    
    # Try to get from TeacherProfile
    try:
        teacher_profile = teacher.teacher_profile
    except TeacherProfile.DoesNotExist:
        teacher_profile = None
    
    # Get teacher's assigned grades from TeacherProfile.grades (ManyToMany with Grade model)
    teacher_grades = []
    if teacher_profile and teacher_profile.grades.exists():
        teacher_grades = list(teacher_profile.grades.values_list('name', flat=True))
    
    # Fallback to TeacherClass model if no grades from profile
    if not teacher_grades:
        from .models import TeacherClass
        teacher_classes = TeacherClass.objects.filter(teacher=teacher)
        teacher_grades = list(teacher_classes.values_list('class_level', flat=True).distinct())
    
    # Get subjects from TeacherProfile.subjects (ManyToMany with curriculum.Subject)
    subjects_list = []
    if teacher_profile and teacher_profile.subjects.exists():
        subjects_list = list(teacher_profile.subjects.all())
    
    # If still no subjects, get all from database
    if not subjects_list:
        subjects_list = list(CurriculumSubject.objects.all().order_by('name'))
    
    # Get grades from curriculum.Grade model that match teacher's assigned grades
    if teacher_grades:
        all_grades = Grade.objects.filter(is_active=True, name__in=teacher_grades).order_by('level')
    else:
        all_grades = Grade.objects.none()
    
    # Use grade name (e.g., "Grade 1") for display
    grades_list = [g.name for g in all_grades]
    
    # Group subjects by grade with chapter counts
    subjects_by_grade = {}
    for grade in grades_list:
        from curriculum.models import Chapter, Grade as CurriculumGrade
        try:
            grade_obj = CurriculumGrade.objects.get(name=grade)
            grade_subjects = {}
            for subj in subjects_list:
                chapters = Chapter.objects.filter(subject=subj, grade=grade_obj).order_by('order')
                if chapters.exists():
                    grade_subjects[subj.name] = {
                        'subject': subj,
                        'chapter_count': chapters.count(),
                        'chapters': list(chapters.values('id', 'name', 'order'))
                    }
            if grade_subjects:
                subjects_by_grade[grade] = grade_subjects
        except CurriculumGrade.DoesNotExist:
            pass
    context = {'subjects_by_grade': subjects_by_grade, 'teacher_grades': grades_list}
    return render(request, 'teacher/manage_subjects.html', context)


@login_required
@teacher_required
def manage_chapters(request):
    """Manage chapters - grouped by grade and subject, with search"""
    from curriculum.models import Chapter, Grade, Subject as CurriculumSubject
    from apps.accounts.models import TeacherProfile, StudentProfile
    
    subject_id = request.GET.get('subject')
    grade = request.GET.get('grade')
    search = request.GET.get('search', '').strip()
    
    teacher = request.user
    
    # Get teacher's profile
    try:
        teacher_profile = teacher.teacher_profile
    except TeacherProfile.DoesNotExist:
        teacher_profile = None
    
    # Get teacher's assigned grades
    teacher_grades = []
    if teacher_profile and teacher_profile.grades.exists():
        teacher_grades = list(teacher_profile.grades.values_list('name', flat=True))
    
    # Fallback
    if not teacher_grades:
        from .models import TeacherClass
        teacher_classes = TeacherClass.objects.filter(teacher=teacher)
        teacher_grades = list(teacher_classes.values_list('class_level', flat=True).distinct())
    
    # Get teacher's subjects from profile (uses curriculum.Subject)
    teacher_subjects = []
    if teacher_profile and teacher_profile.subjects.exists():
        teacher_subjects = list(teacher_profile.subjects.all())
    else:
        teacher_subjects = list(CurriculumSubject.objects.all().order_by('name'))
    
    # Get subjects for dropdown
    subjects = teacher_subjects
    
    # Get subject IDs for filtering chapters
    subject_ids = [s.id for s in subjects]
    
    # Get teacher's grades from curriculum.Grade
    if teacher_grades:
        grade_objects = Grade.objects.filter(is_active=True, name__in=teacher_grades).order_by('level')
    else:
        grade_objects = Grade.objects.none()
    
    teacher_grade_names = [g.name for g in grade_objects]
    
    # Get chapters filtered by teacher subjects and grades
    if subject_ids:
        chapter_queryset = Chapter.objects.filter(
            subject_id__in=subject_ids
        ).select_related('subject').prefetch_related('topics')
    else:
        chapter_queryset = Chapter.objects.none()
    
    # Search filter
    if search:
        chapter_queryset = chapter_queryset.filter(name__icontains=search)
    
    if subject_id:
        chapter_queryset = chapter_queryset.filter(subject_id=subject_id)
    if grade:
        from curriculum.models import Grade as CurriculumGrade
        try:
            grade_obj = CurriculumGrade.objects.get(name=grade)
            chapter_queryset = chapter_queryset.filter(grade=grade_obj)
        except CurriculumGrade.DoesNotExist:
            pass
    
    # Order by subject, order (most recent first)
    chapter_queryset = chapter_queryset.order_by('-created_at')
    chapter_list = list(chapter_queryset[:10])  # Show only last 10 recently added
    
    # Group by subject -> chapters
    by_subject = {}
    for ch in chapter_list:
        sub = ch.subject.name
        if sub not in by_subject:
            by_subject[sub] = []
        by_subject[sub].append({
            'id': ch.id,
            'order': ch.order,
            'name': ch.name,
            'grade': ch.grade.name if ch.grade else None,
            'topics': list(ch.topics.all().values('id', 'name', 'order'))
        })
    
    if request.method == 'POST':
        from curriculum.models import ChapterTopic as Topic, Grade
        
        subject_id = request.POST.get('subject')
        grade_name = request.POST.get('grade')
        name = request.POST.get('name')
        topics_text = request.POST.get('topics', '')
        chapter_number = request.POST.get('chapter_number', 0)
        
        # Validate subject exists (uses curriculum.Subject)
        if not CurriculumSubject.objects.filter(id=subject_id).exists():
            messages.error(request, 'Invalid subject selected')
            return redirect('teacher:manage_chapters')
        
        # Get Grade object from name
        try:
            grade = Grade.objects.get(name=grade_name)
        except Grade.DoesNotExist:
            messages.error(request, 'Invalid grade selected')
            return redirect('teacher:manage_chapters')
        
        subject = CurriculumSubject.objects.get(id=subject_id)
        chapter = Chapter.objects.create(
            subject=subject,
            grade=grade,
            name=name,
            description='',
            order=chapter_number,
            created_by=request.user
        )
        
        # Create topics from input
        if topics_text.strip():
            for line in topics_text.strip().split('\n'):
                line = line.strip()
                if line:
                    # Extract order number if present (e.g., "1.Noun" -> order=1, name="Noun")
                    parts = line.split('.', 1)
                    if len(parts) == 2 and parts[0].isdigit():
                        order = int(parts[0])
                        topic_name = parts[1].strip()
                    else:
                        order = 0
                        topic_name = line
                    Topic.objects.create(chapter=chapter, name=topic_name, order=order)
        
        messages.success(request, f'Chapter "{name}" created!')
        return redirect('teacher:manage_chapters')
    
    context = {
        'subjects': subjects,
        'by_subject': by_subject,
        'teacher_grades': teacher_grade_names,
        'search': search,
        'selected_subject': subject_id,
        'selected_grade': grade
    }
    return render(request, 'teacher/manage_chapters.html', context)


@login_required
@teacher_required
def manage_topics(request, chapter_id):
    """Manage topics within a chapter"""
    from curriculum.models import Chapter, Topic
    
    chapter = get_object_or_404(Chapter, id=chapter_id)
    
    if request.method == 'POST':
        name = request.POST.get('name')
        content = request.POST.get('content')
        order = request.POST.get('order', 0)
        
        Topic.objects.create(
            chapter=chapter,
            name=name,
            content=content,
            order=order
        )
        messages.success(request, f'Topic "{name}" created!')
        return redirect('teacher:manage_topics', chapter_id=chapter.id)
    
    topics = chapter.topics.all().order_by('order')
    context = {
        'chapter': chapter,
        'topics': topics
    }
    return render(request, 'teacher/manage_topics.html', context)


@login_required
@teacher_required
def delete_subject(request, subject_id):
    """Delete a subject"""
    from apps.learning.models import Subject
    
    subject = get_object_or_404(Subject, id=subject_id)
    subject.delete()
    messages.success(request, 'Subject deleted!')
    return redirect('teacher:manage_subjects')


@login_required
@teacher_required
def delete_chapter(request, chapter_id):
    """Delete a chapter"""
    from curriculum.models import Chapter
    
    chapter = get_object_or_404(Chapter, id=chapter_id)
    chapter.delete()
    messages.success(request, 'Chapter deleted!')
    return redirect('teacher:manage_chapters')


@login_required
@teacher_required
def delete_topic(request, topic_id):
    """Delete a topic"""
    from curriculum.models import ChapterTopic as Topic
    
    topic = get_object_or_404(Topic, id=topic_id)
    chapter_id = topic.chapter.id
    topic.delete()
    messages.success(request, 'Topic deleted!')
    return redirect('teacher:manage_topics', chapter_id=chapter_id)


# ==================== AI Content Generation ====================

@login_required
@login_required
@teacher_required
def generate_content(request):
    """AI Generate Content page - filtered by teacher subjects"""
    from curriculum.models import Subject, Grade
    from curriculum.models import Chapter
    from apps.accounts.models import TeacherProfile
    import json
    
    content_type = request.GET.get('type', 'quiz')
    
    # Get teacher's profile
    teacher = request.user
    teacher_profile = None
    try:
        teacher_profile = TeacherProfile.objects.filter(user=teacher).first()
    except Exception:
        pass

    # Get subjects from teacher's M2M subjects relationship
    subjects = []
    if teacher_profile and hasattr(teacher_profile, 'subjects') and teacher_profile.subjects.exists():
        subjects = list(teacher_profile.subjects.filter(is_active=True).order_by('name'))
    else:
        # Fallback to subject_specialization
        if teacher_profile and teacher_profile.subject_specialization_id:
            subjects = list(Subject.objects.filter(id=teacher_profile.subject_specialization_id, is_active=True))
    
    # If still no subjects, show all
    if not subjects:
        subjects = list(Subject.objects.filter(is_active=True).order_by('name'))
    
    # Get subjects for JavaScript dropdown
    subject_ids = [s.id for s in subjects]
    
    # Get chapters for teacher's subjects only
    chapters = []
    if subject_ids:
        chapters = list(Chapter.objects.filter(subject_id__in=subject_ids).select_related('subject').order_by('subject__name', 'order'))
    
    # Build chapters list
    chapters_list = []
    for ch in chapters:
        chapters_list.append({
            'id': ch.id,
            'name': ch.name,
            'subject_id': ch.subject_id,
            'subject_name': ch.subject.name,
            'grade': ch.grade.name if ch.grade else None
        })
    
    # Get teacher subject IDs for fallback
    teacher_subject_ids = subject_ids
    
    # Get grades from teacher's profile (only the grades they teach)
    try:
        if teacher_profile and hasattr(teacher_profile, 'grades') and teacher_profile.grades.exists():
            teacher_grades = teacher_profile.grades.filter(is_active=True).order_by('level')
            grades = [g.name for g in teacher_grades]
        else:
            # Fallback to all grades if teacher has no grades assigned
            all_grades = Grade.objects.filter(is_active=True).order_by('level')
            grades = [g.name for g in all_grades]
    except Exception:
        grades = [g.name for g in Grade.objects.filter(is_active=True).order_by("level")[:10]]
    
    context = {
        'content_type': content_type,
        'subjects': subjects,
        'teacher_subject_ids': teacher_subject_ids,
        'grades': grades,
        'grades_json': json.dumps(grades),
        'chapters_json': json.dumps(chapters_list),
    }
    return render(request, 'teacher/generate_content.html', context)


@login_required
@teacher_required
@login_required
@teacher_required
@csrf_exempt
def generate_questions_api(request):
    """
    Step 1-3: Teacher input -> Validate -> ML model generates questions
    """
    import json
    from ml_models.question_generator import QuestionGenerator
    
    try:
        if request.method != 'POST':
            return JsonResponse({"success": False, "error": "POST only"})
        
        body = request.body.decode('utf-8')
        data = json.loads(body)
        
        # Step 2: Validate input
        title = data.get('title', 'Untitled Quiz')
        subject_id = data.get('subject_id')
        subject_name = data.get('subject_name', 'General')
        grade = data.get('grade', 'Grade 1')
        chapter_id = data.get('chapter_id')
        chapter_name = data.get('chapter_name', '')
        chapter_description = data.get('chapter_description', data.get('topic_description', ''))
        difficulty = int(data.get('difficulty', 2))
        question_count = int(data.get('question_count', 5))
        question_type = data.get('question_type', 'multiple_choice')
        include_hints = data.get('include_hints', True)
        include_explanations = data.get('include_explanations', True)
        input_mode = data.get('input_mode', 'quick')
        lesson_content = data.get('lesson_content', '')
        
        # Validate required fields
        if not grade:
            return JsonResponse({"success": False, "error": "Grade is required"})
        if not chapter_description and input_mode == 'quick':
            return JsonResponse({"success": False, "error": "Chapter description is required"})
        
        # Step 3: ML model generates questions
        generator = QuestionGenerator()
        
        if input_mode == 'quick':
            questions = generator.generate_quiz_questions(
                subject=subject_name,
                chapter=chapter_name,
                topic=chapter_description[:100] if chapter_description else 'General',
                grade=grade,
                difficulty=difficulty,
                question_count=question_count,
                question_type=question_type,
                include_hints=include_hints,
                include_explanations=include_explanations
            )
        elif input_mode == 'content':
            questions = generator.generate_from_content(
                content=lesson_content,
                subject=subject_name,
                grade=grade,
                difficulty=difficulty,
                question_count=question_count,
                question_type=question_type,
                include_hints=include_hints,
                include_explanations=include_explanations
            )
        else:
            return JsonResponse({"success": False, "error": "Invalid input mode"})
        
        # Step 4: Return questions for teacher review/edit
        return JsonResponse({
            "success": True, 
            "questions": questions,
            "metadata": {
                "title": title,
                "subject_name": subject_name,
                "grade": grade,
                "chapter_name": chapter_name,
                "difficulty": difficulty,
                "question_type": question_type,
                "total_generated": len(questions)
            }
        })
        
    except json.JSONDecodeError as e:
        return JsonResponse({"success": False, "error": "Invalid JSON: " + str(e)})
    except Exception as e:
        import traceback
        return JsonResponse({"success": False, "error": str(e), "type": type(e).__name__})


@login_required
@teacher_required
@csrf_exempt
def save_generated_content(request):
    """
    Step 3: Store questions in database
    Step 4: Display to teacher for review/edit
    Step 5: Teacher can publish
    """
    import json
    from django.utils import timezone
    
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'POST only'})
    
    try:
        data = json.loads(request.body)
        questions = data.get('questions', [])
        title = data.get('title', 'Generated Quiz')
        subject_name = data.get('subject_name', '')
        grade = data.get('grade', '')
        chapter_name = data.get('chapter_name', '')
        difficulty = data.get('difficulty', 2)
        is_published = data.get('publish', False)
        
        from apps.curriculum.models import Quiz, Question, Subject, Grade, Chapter
        
        # Get or create subject
        subject = Subject.objects.filter(name__icontains=subject_name).first() if subject_name else None
        
        # Get or create grade
        grade_obj = Grade.objects.filter(name=grade).first() if grade else None
        
        # Get chapter if exists
        chapter = None
        if chapter_name and subject:
            chapter = Chapter.objects.filter(name__icontains=chapter_name, subject=subject).first()
        
        # Step 3: Store in database
        quiz = Quiz.objects.create(
            title=title,
            description=f"Generated quiz - {subject_name or 'General'} - {grade or ''}",
            subject=subject,
            class_level=grade_obj,
            chapter=chapter,
            difficulty_level=int(difficulty),
            created_by=request.user,
            is_published=is_published
        )
        
        # Save questions with editable fields
        for q in questions:
            Question.objects.create(
                quiz=quiz,
                question_text=q.get('question_text', ''),
                question_type=q.get('question_type', 'multiple_choice'),
                options=json.dumps(q.get('options', [])),
                correct_answer=q.get('correct_answer', ''),
                explanation=q.get('explanation', ''),
                hint=q.get('hint', ''),
                points=q.get('points', 1)
            )
        
        # Step 5: If published, notify students in this class
        if is_published and grade_obj:
            from apps.accounts.models import StudentProfile
            students = StudentProfile.objects.filter(class_level=grade_obj)
            
        return JsonResponse({
            'success': True, 
            'quiz_id': quiz.id,
            'message': 'Quiz saved successfully!',
            'published': is_published
        })
        
    except Exception as e:
        import traceback
        return JsonResponse({'success': False, 'error': str(e), 'trace': str(traceback.format_exc())})


@login_required
@teacher_required
def ml_training(request):
    return render(request, 'teacher/ml_training.html')



@login_required
@teacher_required
def train_models_api(request):
    """API endpoint to train ML models from existing content"""
    import sys
    import os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    from ml_models.content_trainer import train_from_database
    
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Only POST method allowed'})
    
    try:
        results = train_from_database(teacher_id=request.user.id)
        return JsonResponse(results)
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@teacher_required
def get_training_stats_api(request):
    """API endpoint to get training statistics"""
    import sys
    import os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    from ml_models.content_trainer import ContentTrainer
    
    try:
        trainer = ContentTrainer()
        stats = trainer.get_training_stats()
        return JsonResponse({'success': True, 'stats': stats})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


# ==================== Attendance Management ====================

@login_required
@teacher_required
def manage_attendance(request):
    """Main attendance management page"""
    from apps.accounts.models import StudentProfile
    import re

    teacher = request.user
    teacher_profile = teacher.teacher_profile

    # Get teacher's assigned class levels
    teacher_grades = []

    # Get grades from profile
    if teacher_profile and teacher_profile.grades.exists():
        teacher_grades = list(teacher_profile.grades.values_list('name', flat=True))

    # Get from TeacherClass model
    teacher_classes = TeacherClass.objects.filter(teacher=teacher)
    for tc in teacher_classes:
        if tc.class_level not in teacher_grades:
            teacher_grades.append(tc.class_level)

    # Extract class levels
    def normalize_class(c):
        match = re.search(r'(\d+)', str(c))
        return match.group(1) if match else str(c)

    unique_classes = sorted(set(normalize_class(c) for c in teacher_grades if c), key=lambda x: int(x) if x.isdigit() else 0)

    # Get filter params
    selected_class = request.GET.get('class')
    selected_date = request.GET.get('date', timezone.now().strftime('%Y-%m-%d'))

    # Get students for selected class
    students = []
    if selected_class:
        matched_patterns = {f"Grade {selected_class}", f"Class {selected_class}", selected_class}
        student_profiles = StudentProfile.objects.filter(
            user__role='student',
            class_level__in=list(matched_patterns)
        ).select_related('user')

        for sp in student_profiles:
            students.append({
                'user': sp.user,
                'profile': sp,
            })

    # Get existing attendance for selected date and class
    existing_attendance = {}
    if selected_class and selected_date:
        attendance_records = Attendance.objects.filter(
            class_level=selected_class,
            date=selected_date
        )
        for att in attendance_records:
            existing_attendance[att.student.id] = att.status

    context = {
        'classes': unique_classes,
        'selected_class': selected_class,
        'selected_date': selected_date,
        'students': students,
        'existing_attendance': existing_attendance,
    }
    return render(request, 'teacher/attendance.html', context)


@login_required
@teacher_required
def take_attendance(request):
    """Take attendance for a class"""
    if request.method == 'POST':
        class_level = request.POST.get('class_level')
        date_str = request.POST.get('date')

        from datetime import datetime
        date_obj = timezone.now().date()
        if date_str:
            date_obj = datetime.strptime(date_str, '%Y-%m-%d').date()

        # Get all student ids and their status
        student_ids = request.POST.getlist('student_ids')
        
        for student_id in student_ids:
            status = request.POST.get(f'status_{student_id}', 'present')
            notes = request.POST.get(f'notes_{student_id}', '')
            
            try:
                student = User.objects.get(id=student_id)
                Attendance.objects.update_or_create(
                    student=student,
                    class_level=class_level,
                    date=date_obj,
                    defaults={
                        'teacher': request.user,
                        'status': status,
                        'notes': notes,
                    }
                )
            except User.DoesNotExist:
                pass

        messages.success(request, f'Attendance saved for {class_level} on {date_obj}!')
        return redirect('teacher:manage_attendance')

    return redirect('teacher:manage_attendance')


@login_required
@teacher_required
def view_attendance(request):
    """View attendance history"""
    from datetime import datetime
    import re

    teacher = request.user
    teacher_profile = teacher.teacher_profile

    # Get teacher's classes
    teacher_grades = []
    if teacher_profile and teacher_profile.grades.exists():
        teacher_grades = list(teacher_profile.grades.values_list('name', flat=True))

    teacher_classes = TeacherClass.objects.filter(teacher=teacher)
    for tc in teacher_classes:
        if tc.class_level not in teacher_grades:
            teacher_grades.append(tc.class_level)

    def normalize_class(c):
        match = re.search(r'(\d+)', str(c))
        return match.group(1) if match else str(c)

    unique_classes = sorted(set(normalize_class(c) for c in teacher_grades if c), key=lambda x: int(x) if x.isdigit() else 0)

    # Filters
    selected_class = request.GET.get('class')
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')

    base_query = Attendance.objects.filter(teacher=teacher)

    if selected_class:
        base_query = base_query.filter(class_level=selected_class)

    if date_from:
        date_from_obj = datetime.strptime(date_from, '%Y-%m-%d').date()
        base_query = base_query.filter(date__gte=date_from_obj)

    if date_to:
        date_to_obj = datetime.strptime(date_to, '%Y-%m-%d').date()
        base_query = base_query.filter(date__lte=date_to_obj)

    # Calculate stats
    total_present = base_query.filter(status='present').count()
    total_absent = base_query.filter(status='absent').count()
    total_late = base_query.filter(status='late').count()
    total_excused = base_query.filter(status='excused').count()

    attendance_records = base_query.order_by('-date')[:100]

    context = {
        'classes': unique_classes,
        'selected_class': selected_class,
        'date_from': date_from,
        'date_to': date_to,
        'attendance_records': attendance_records,
        'total_present': total_present,
        'total_absent': total_absent,
        'total_late': total_late,
        'total_excused': total_excused,
    }
    return render(request, 'teacher/view_attendance.html', context)


# ==================== Game Management ====================

@login_required
@teacher_required
def manage_games(request):
    """View and manage all games created by the teacher"""
    from apps.games.models import Game
    
    games = Game.objects.filter(created_by=request.user).order_by('-created_at')
    
    # Get filter parameters
    subject_filter = request.GET.get('subject')
    class_filter = request.GET.get('class_level')
    status_filter = request.GET.get('status')
    
    if subject_filter:
        games = games.filter(game_type__icontains=subject_filter)
    if class_filter:
        games = games.filter(class_level=class_filter)
    if status_filter == 'published':
        games = games.filter(is_active=True)
    elif status_filter == 'draft':
        games = games.filter(is_active=False)
    
    # Get unique game types and class levels for filters
    game_types = Game.objects.filter(created_by=request.user).values_list('game_type', flat=True).distinct()
    class_levels = Game.objects.filter(created_by=request.user).values_list('class_level', flat=True).distinct()
    
    context = {
        'games': games,
        'game_types': game_types,
        'class_levels': class_levels,
        'subject_filter': subject_filter,
        'class_filter': class_filter,
        'status_filter': status_filter,
    }
    return render(request, 'teacher/manage_games.html', context)

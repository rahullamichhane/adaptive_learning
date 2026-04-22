from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.http import JsonResponse
from django.utils import timezone
from django.db.models import Q
from .models import Quiz, Question, QuizAttempt
from .forms import QuizForm, QuestionForm
from apps.accounts.models import User, TeacherProfile, StudentProfile


def is_teacher(user):
    return user.is_authenticated and user.role == 'teacher'


@login_required
@user_passes_test(is_teacher)
def quiz_list(request):
    """List all quizzes created by the teacher"""
    quizzes = Quiz.objects.filter(created_by=request.user).order_by('-created_at')
    
    # Filter by class and subject
    class_filter = request.GET.get('class_level')
    subject_filter = request.GET.get('subject')
    
    if class_filter:
        quizzes = quizzes.filter(class_level=class_filter)
    if subject_filter:
        quizzes = quizzes.filter(subject__icontains=subject_filter)
    
    # Get unique subjects and classes for filter options
    subjects = Quiz.objects.filter(created_by=request.user).values_list('subject', flat=True).distinct()
    classes = Quiz.objects.filter(created_by=request.user).values_list('class_level', flat=True).distinct()
    
    context = {
        'quizzes': quizzes,
        'subjects': subjects,
        'classes': classes,
        'selected_class': class_filter,
        'selected_subject': subject_filter,
    }
    return render(request, 'learning/quiz_list.html', context)


@login_required
@user_passes_test(is_teacher)
def create_quiz(request):
    """Redirect to teacher create content"""
    return redirect('teacher:create_content')


@login_required
@user_passes_test(is_teacher)
def add_questions(request, quiz_id):
    """Add questions to an existing quiz"""
    quiz = get_object_or_404(Quiz, id=quiz_id, created_by=request.user)
    
    if request.method == 'POST':
        # Get the question data from form
        text = request.POST.get('text')
        option_a = request.POST.get('option_a')
        option_b = request.POST.get('option_b')
        option_c = request.POST.get('option_c')
        option_d = request.POST.get('option_d')
        correct_answer = request.POST.get('correct_answer')
        explanation = request.POST.get('explanation', '')
        points = int(request.POST.get('points', 1))
        
        # Build options list
        options = [opt for opt in [option_a, option_b, option_c, option_d] if opt]
        
        # Create question
        question = Question.objects.create(
            quiz=quiz,
            text=text,
            question_type='multiple_choice',
            options=options,
            correct_answer=correct_answer,
            explanation=explanation,
            points=points,
            order=quiz.questions.count() + 1
        )
        
        messages.success(request, 'Question added successfully!')
        
        # Check if user wants to add more or finish
        if 'add_another' in request.POST:
            return redirect('learning:add_questions', quiz_id=quiz.id)
        elif 'finish' in request.POST:
            return redirect('learning:quiz_list')
    
    existing_questions = quiz.questions.all()
    return render(request, 'learning/add_questions.html', {
        'quiz': quiz,
        'existing_questions': existing_questions
    })


@login_required
@user_passes_test(is_teacher)
def edit_quiz(request, quiz_id):
    """Edit an existing quiz"""
    quiz = get_object_or_404(Quiz, id=quiz_id, created_by=request.user)
    
    if request.method == 'POST':
        form = QuizForm(request.POST, instance=quiz)
        if form.is_valid():
            form.save()
            messages.success(request, 'Quiz updated successfully!')
            return redirect('learning:quiz_list')
    else:
        form = QuizForm(instance=quiz)
    
    return render(request, 'learning/edit_quiz.html', {'form': form, 'quiz': quiz})


@login_required
@user_passes_test(is_teacher)
def delete_quiz(request, quiz_id):
    """Delete a quiz"""
    quiz = get_object_or_404(Quiz, id=quiz_id)
    quiz_title = quiz.title
    quiz.delete()
    messages.success(request, f'Quiz "{quiz_title}" deleted!')
    return redirect('teacher:manage_quizzes')


@login_required
@user_passes_test(is_teacher)
def quiz_detail(request, quiz_id):
    """View quiz details with all questions"""
    quiz = get_object_or_404(Quiz, id=quiz_id)
    questions = quiz.questions.all()
    
    return render(request, 'learning/quiz_detail.html', {'quiz': quiz, 'questions': questions})


@login_required
@user_passes_test(is_teacher)
def delete_question(request, question_id):
    """Delete a question from a quiz"""
    question = get_object_or_404(Question, id=question_id, quiz__created_by=request.user)
    quiz_id = question.quiz.id
    
    if request.method == 'POST':
        question.delete()
        messages.success(request, 'Question deleted!')
        return redirect('learning:quiz_detail', quiz_id=quiz_id)
    
    return render(request, 'learning/delete_question.html', {'question': question})


@login_required
@user_passes_test(is_teacher)
def view_quiz_attempts(request, quiz_id):
    """View all attempts for a specific quiz"""
    quiz = get_object_or_404(Quiz, id=quiz_id, created_by=request.user)
    attempts = QuizAttempt.objects.filter(quiz=quiz).select_related('student').order_by('-completed_at')
    
    return render(request, 'learning/quiz_attempts.html', {'quiz': quiz, 'attempts': attempts})


@login_required
@user_passes_test(is_teacher)
def my_students(request):
    """View students assigned to teacher's classes"""
    from apps.teacher.models import TeacherClass
    
    teacher = request.user
    
    # Get teacher's profile
    try:
        teacher_profile = teacher.teacher_profile
    except TeacherProfile.DoesNotExist:
        teacher_profile = None
    
    # Get teacher's assigned grades from grades M2M
    teacher_grades = list(teacher_profile.grades.values_list('name', flat=True)) if teacher_profile and teacher_profile.grades.exists() else []
    
    
    classes_assigned = [] if teacher_profile else []
    
    
    class_levels = set()
    for grade_name in teacher_grades:
        class_levels.add(grade_name)
    
    # Parse classes_assigned (can be ["1 ", "2 ", "3 "] or [1, 2, 3])
        
    # If still no classes, fallback to TeacherClass model
    if not class_levels:
        teacher_classes = TeacherClass.objects.filter(teacher=teacher)
        class_levels = set(teacher_classes.values_list('class_level', flat=True).distinct())
    
    # If STILL no classes, get all unique student classes (BUT show warning)
    if not class_levels:
        all_student_classes = list(StudentProfile.objects.values_list('class_level', flat=True).distinct())
        class_levels = set(all_student_classes)
    
    # Sort class levels (extract number for sorting)
    def sort_key(x):
        import re
        match = re.search(r'(\d+)', str(x))
        return int(match.group(1)) if match else 0
    
    class_levels = sorted(class_levels, key=sort_key)
    
    # Normalize class names for matching
    def normalize_class(class_str):
        import re
        match = re.search(r'(\d+)', str(class_str))
        return match.group(1) if match else class_str
    
    # Get search query and class filter
    search_query = request.GET.get('search', '').strip()
    selected_class = request.GET.get('class', '')
    
    # Get all students for this teacher
    all_students = StudentProfile.objects.filter(
        user__role='student'
    ).select_related('user')
    
    # Filter to only show students in teacher's assigned classes
    if class_levels:
        normalized_assigned = {normalize_class(c) for c in class_levels}
        filtered_students = []
        for sp in all_students:
            if sp.class_level:
                normalized_student = normalize_class(sp.class_level)
                if normalized_student in normalized_assigned:
                    filtered_students.append(sp)
        all_students = filtered_students
    
    # Apply search filter
    if search_query:
        all_students = [
            sp for sp in all_students
            if search_query.lower() in sp.user.username.lower() or
               search_query.lower() in sp.user.first_name.lower() or
               search_query.lower() in sp.user.last_name.lower()
        ]
    
    # Group students by class
    students_by_class = {}
    for sp in all_students:
        class_name = sp.class_level or 'Unknown'
        if class_name not in students_by_class:
            students_by_class[class_name] = []
        students_by_class[class_name].append(sp)
    
    # Sort classes in each group
    for class_name in students_by_class:
        students_by_class[class_name] = sorted(
            students_by_class[class_name],
            key=lambda sp: sp.user.username
        )
    
    # Get students for selected class (or all if no selection)
    if selected_class:
        students = students_by_class.get(selected_class, [])
    else:
        students = all_students
    
    # Normalize class levels to just numbers
    def normalize_class(class_str):
        import re
        match = re.search(r'(\d+)', str(class_str))
        return match.group(1) if match else class_str
    
    normalized_class_levels = sorted(set(normalize_class(c) for c in class_levels), key=int)
    
    return render(request, 'learning/my_students.html', {
        'students': students,
        'students_by_class': students_by_class,
        'classes': class_levels,
        'search_query': search_query,
        'selected_class': selected_class,
        'teacher_assigned_classes': normalized_class_levels
    })


@login_required
@user_passes_test(is_teacher)
def student_detail(request, student_id):
    """View detailed report of a specific student"""
    student = get_object_or_404(User, id=student_id, role='student')
    student_profile = get_object_or_404(StudentProfile, user=student)
    
    # Get student's quiz attempts
    attempts = QuizAttempt.objects.filter(student=student).select_related('quiz').order_by('-completed_at')[:20]
    
    # Calculate statistics
    total_attempts = attempts.count()
    if total_attempts > 0:
        avg_score = sum(a.percentage for a in attempts) / total_attempts
        passed = attempts.filter(is_passed=True).count()
    else:
        avg_score = 0
        passed = 0
    
    context = {
        'student': student,
        'student_profile': student_profile,
        'attempts': attempts,
        'total_attempts': total_attempts,
        'avg_score': avg_score,
        'passed': passed,
    }
    return render(request, 'learning/student_detail.html', context)


# Student quiz taking views
def is_student(user):
    return user.is_authenticated and user.role == 'student'


@login_required
@user_passes_test(is_student)
def available_quizzes(request):
    """List all available quizzes for students"""
    # Get quizzes that are active and match student's class level
    try:
        student_profile = request.user.student_profile
        class_level = student_profile.class_level
    except StudentProfile.DoesNotExist:
        class_level = None
    
    quizzes = Quiz.objects.filter(is_active=True)
    
    if class_level:
        quizzes = quizzes.filter(class_level=class_level)
    
    quizzes = quizzes.order_by('-created_at')
    
    context = {
        'quizzes': quizzes,
    }
    return render(request, 'learning/available_quizzes.html', context)


@login_required
@user_passes_test(is_student)
def take_quiz(request, quiz_id):
    """Take a quiz - shows questions one at a time"""
    quiz = get_object_or_404(Quiz, id=quiz_id, is_active=True)
    questions = quiz.questions.all()
    
    if not questions:
        messages.error(request, 'This quiz has no questions yet.')
        return redirect('learning:available_quizzes')
    
    # Check if user has already attempted this quiz
    existing_attempt = QuizAttempt.objects.filter(student=request.user, quiz=quiz, completed_at__isnull=False).first()
    
    if request.method == 'POST':
        # Process answers
        answers = {}
        score = 0
        total_points = 0
        
        for question in questions:
            answer = request.POST.get(f'question_{question.id}')
            answers[str(question.id)] = answer
            
            if answer and answer.lower() == question.correct_answer.lower():
                score += question.points
            total_points += question.points
        
        # Calculate percentage
        percentage = (score / total_points * 100) if total_points > 0 else 0
        is_passed = percentage >= quiz.passing_score
        
        # Create or update attempt
        if existing_attempt:
            existing_attempt.answers = answers
            existing_attempt.score = score
            existing_attempt.percentage = percentage
            existing_attempt.is_passed = is_passed
            existing_attempt.completed_at = timezone.now()
            existing_attempt.save()
            attempt = existing_attempt
        else:
            attempt = QuizAttempt.objects.create(
                student=request.user,
                quiz=quiz,
                answers=answers,
                score=score,
                percentage=percentage,
                is_passed=is_passed,
                completed_at=timezone.now()
            )
        
        # Update student performance
        try:
            student_profile = request.user.student_profile
            student_profile.performance_score = (student_profile.performance_score + percentage) / 2 if student_profile.performance_score > 0 else percentage
            student_profile.save()
        except StudentProfile.DoesNotExist:
            pass
        
        # Redirect to results
        return redirect('learning:quiz_result', attempt_id=attempt.id)
    
    context = {
        'quiz': quiz,
        'questions': questions,
        'existing_attempt': existing_attempt,
    }
    return render(request, 'learning/take_quiz.html', context)


@login_required
@user_passes_test(is_student)
def quiz_result(request, attempt_id):
    """View quiz result"""
    attempt = get_object_or_404(QuizAttempt, id=attempt_id, student=request.user)
    quiz = attempt.quiz
    questions = quiz.questions.all()
    
    # Build results with user answers
    results = []
    for question in questions:
        user_answer = attempt.answers.get(str(question.id), '')
        results.append({
            'question': question,
            'user_answer': user_answer,
            'correct_answer': question.correct_answer,
            'is_correct': user_answer.lower() == question.correct_answer.lower() if user_answer else False,
        })
    
    context = {
        'attempt': attempt,
        'quiz': quiz,
        'results': results,
    }
    return render(request, 'learning/quiz_result.html', context)


@login_required
@user_passes_test(is_student)
def my_quiz_history(request):
    """View student's quiz history"""
    attempts = QuizAttempt.objects.filter(
        student=request.user,
        completed_at__isnull=False
    ).select_related('quiz').order_by('-completed_at')
    
    context = {
        'attempts': attempts,
    }
    return render(request, 'learning/my_quiz_history.html', context)
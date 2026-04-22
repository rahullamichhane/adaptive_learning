from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.core.mail import send_mail
from django.conf import settings
from django.contrib.auth.views import LoginView
from django.db.models import Q
import json

from .models import User, TeacherProfile, StudentProfile
from .forms import UserCreationForm, UserUpdateForm, TeacherProfileForm, StudentProfileForm, StudentRegistrationForm, StudentProfileUpdateForm
from django.contrib.auth.hashers import make_password


def custom_login(request):
    """Main login page - redirects to role-specific login"""
    if request.user.is_authenticated:
        return redirect('dashboard:redirect')
    return render(request, 'accounts/login.html')


def custom_logout(request):
    """Custom logout page with role-based redirect options"""
    logout(request)
    return render(request, 'accounts/logout.html')


def student_login(request):
    """Dedicated student login page"""
    if request.user.is_authenticated:
        return redirect('dashboard:redirect')
    
    error = None
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            if user.role == 'student':
                if not user.is_verified:
                    error = 'Your account is pending verification by a supervisor. Please contact your supervisor.'
                else:
                    login(request, user)
                    return redirect('dashboard:redirect')
            else:
                error = 'This login is for students only.'
        else:
            error = 'Invalid username or password.'
    
    return render(request, 'accounts/student_login.html', {'error': error})


def teacher_login(request):
    """Dedicated teacher login page"""
    if request.user.is_authenticated:
        return redirect('dashboard:redirect')
    
    error = None
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            if user.role == 'teacher':
                if not user.is_verified:
                    error = 'Your account is pending verification by a supervisor. Please contact your supervisor.'
                else:
                    login(request, user)
                    return redirect('dashboard:redirect')
            else:
                error = 'This login is for teachers only.'
        else:
            error = 'Invalid username or password.'
    
    return render(request, 'accounts/teacher_login.html', {'error': error})


def supervisor_login(request):
    """Dedicated supervisor login page"""
    if request.user.is_authenticated:
        return redirect('dashboard:redirect')
    
    error = None
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            if user.role == 'supervisor':
                login(request, user)
                return redirect('dashboard:redirect')
            else:
                error = 'This login is for supervisors only.'
        else:
            error = 'Invalid username or password.'
    
    return render(request, 'accounts/supervisor_login.html', {'error': error})

def register(request):
    """General registration page"""
    if request.user.is_authenticated:
        return redirect('dashboard:redirect')

    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            if not user.role:
                user.role = 'student'
            user.is_verified = False  # Requires supervisor verification
            user.save()
            
            # Create student profile automatically
            StudentProfile.objects.create(
                user=user,
                class_level=request.POST.get('class_level', 'Grade 1'),
                guardian_name=request.POST.get('guardian_name', ''),
                guardian_contact=request.POST.get('guardian_contact', '')
            )
            
            messages.success(request, 'Registration successful! Your account is pending verification by a supervisor.')
            return render(request, 'accounts/verification_pending.html')
    else:
        form = UserCreationForm()

    return render(request, 'accounts/register.html', {'form': form})


def student_register(request):
    """Dedicated student registration page with full details"""
    if request.user.is_authenticated:
        return redirect('dashboard:redirect')

    if request.method == 'POST':
        form = StudentRegistrationForm(request.POST)
        if form.is_valid():
            # Create user - is_verified=False by default (requires supervisor approval)
            user = User.objects.create(
                username=form.cleaned_data['username'],
                first_name=form.cleaned_data['first_name'],
                last_name=form.cleaned_data['last_name'],
                date_of_birth=form.cleaned_data['date_of_birth'],
                role='student',
                is_verified=False,  # Requires supervisor verification
                password=make_password(form.cleaned_data['password1'])
            )
            
            # Create student profile
            StudentProfile.objects.create(
                user=user,
                class_level=form.cleaned_data['class_level'],
                guardian_name=form.cleaned_data['guardian_name'],
                guardian_contact=form.cleaned_data['guardian_contact']
            )
            
            messages.success(request, 'Registration successful! Your account is pending verification by a supervisor.')
            return render(request, 'accounts/verification_pending.html')
    else:
        form = StudentRegistrationForm()

    return render(request, 'accounts/student_register.html', {'form': form})


def teacher_register(request):
    """Dedicated teacher registration page"""
    if request.user.is_authenticated:
        return redirect('dashboard:redirect')

    if request.method == 'POST':
        user_form = UserCreationForm(request.POST)
        teacher_form = TeacherProfileForm(request.POST)
        
        if user_form.is_valid() and teacher_form.is_valid():
            user = user_form.save(commit=False)
            user.role = 'teacher'
            user.is_verified = False  # Requires supervisor verification
            user.save()
            
            # Create teacher profile (save first to get PK for M2M)
            teacher_profile = teacher_form.save(commit=False)
            teacher_profile.user = user
            teacher_profile.save()
            
            # Save subjects (ManyToMany) - must be after save()
            teacher_form.save_m2m()
            
            messages.success(request, 'Registration successful! Your account is pending verification by a supervisor.')
            return render(request, 'accounts/verification_pending.html')
    else:
        user_form = UserCreationForm()
        teacher_form = TeacherProfileForm()

    return render(request, 'accounts/teacher_register.html', {
        'user_form': user_form,
        'teacher_form': teacher_form
    })


def supervisor_register(request):
    """Dedicated supervisor registration page"""
    if request.user.is_authenticated:
        return redirect('dashboard:redirect')

    if request.method == 'POST':
        user_form = UserCreationForm(request.POST)
        
        if user_form.is_valid():
            user = user_form.save(commit=False)
            user.role = 'supervisor'
            user.is_staff = True
            user.save()
            
            login(request, user)
            messages.success(request, 'Supervisor account created successfully!')
            return redirect('dashboard:redirect')
    else:
        user_form = UserCreationForm()

    return render(request, 'accounts/supervisor_register.html', {
        'user_form': user_form
    })


@login_required
def profile(request):
    """View current user's profile - read only for students"""
    from apps.learning.models import Quiz
    from apps.games.models import Game
    
    if request.user.role == 'student':
        return render(request, 'accounts/profile.html')
    
    # Get stats for teacher
    teacher_profile = request.user.teacher_profile if hasattr(request.user, 'teacher_profile') else None
    
    if teacher_profile:
        total_quizzes = Quiz.objects.filter(created_by=request.user).count()
        total_games = Game.objects.filter(created_by=request.user).count()
        total_exercises = 0  # No Exercise model yet
        
        # Get total students from teacher's assigned grades
        total_students = StudentProfile.objects.filter(
            class_level__in=teacher_profile.grades.values_list('name', flat=True)
        ).count()
        
        workload_percent = min(100, int((teacher_profile.workload_hours / teacher_profile.max_workload_hours) * 100)) if teacher_profile and teacher_profile.max_workload_hours > 0 else 0
    else:
        total_quizzes = 0
        total_games = 0
        total_exercises = 0
        total_students = 0
        workload_percent = 0
    
    if request.user.role == 'teacher':
        from apps.accounts.forms import TeacherProfileForm
        
        if request.method == 'POST':
            user_form = UserUpdateForm(request.POST, instance=request.user)
            teacher_form = TeacherProfileForm(request.POST, instance=teacher_profile)
            if user_form.is_valid() and teacher_form.is_valid():
                user_form.save()
                teacher_form.save()
                messages.success(request, 'Profile updated successfully.')
                return redirect('accounts:profile')
        else:
            user_form = UserUpdateForm(instance=request.user)
            teacher_form = TeacherProfileForm(instance=teacher_profile)

        return render(request, 'accounts/profile.html', {
            'form': user_form,
            'teacher_form': teacher_form,
            'total_quizzes': total_quizzes,
            'total_games': total_games,
            'total_exercises': total_exercises,
            'total_students': total_students,
            'workload_percent': workload_percent
        })
    else:
        # Supervisors can edit their profile
        form_class = UserUpdateForm
        if request.method == 'POST':
            form = form_class(request.POST, instance=request.user)
            if form.is_valid():
                form.save()
                messages.success(request, 'Profile updated successfully.')
                return redirect('accounts:profile')
        else:
            form = form_class(instance=request.user)

    return render(request, 'accounts/profile.html', {
        'form': form,
        'total_quizzes': total_quizzes,
        'total_games': total_games,
        'total_exercises': total_exercises,
        'total_students': total_students,
        'workload_percent': workload_percent
    })


def home(request):
    """Home page with information about learning difficulties"""
    
    learning_disorders = {
        'dyslexia': {
            'name': 'Dyslexia',
            'causes': [
                'Genetic factors',
                'Differences in brain structure and function',
                'Family history of reading difficulties'
            ],
            'symptoms': [
                'Difficulty reading at expected level',
                'Problems processing and understanding what they hear',
                'Difficulty finding the right word or forming answers to questions',
                'Problems remembering sequences'
            ],
            'difficulties': [
                'Reading comprehension',
                'Spelling and writing',
                'Learning new vocabulary',
                'Time management'
            ],
            'overcome': [
                'Multisensory learning approaches',
                'Assistive technology tools',
                'Breaking tasks into smaller steps',
                'Extra time for assignments'
            ],
            'educational_support': [
                'Provide audio books and text-to-speech tools',
                'Use structured literacy programs',
                'Allow oral responses for assessments',
                'Provide clear, concise instructions'
            ],
            'daily_life_support': [
                'Use visual schedules and organizers',
                'Break tasks into manageable chunks',
                'Provide positive reinforcement',
                'Establish consistent routines'
            ]
        },
        'adhd': {
            'name': 'ADHD (Attention Deficit Hyperactivity Disorder)',
            'causes': [
                'Brain chemistry imbalances',
                'Genetic predisposition',
                'Environmental factors during development'
            ],
            'symptoms': [
                'Difficulty sustaining attention',
                'Excessive fidgeting or squirming',
                'Impulsive behavior',
                'Difficulty organizing tasks'
            ],
            'difficulties': [
                'Maintaining focus on tasks',
                'Following instructions',
                'Managing time effectively',
                'Controlling impulses'
            ],
            'overcome': [
                'Behavioral therapy',
                'Structured routines',
                'Medication management',
                'Organization strategies'
            ],
            'educational_support': [
                'Provide frequent breaks',
                'Use visual cues and reminders',
                'Implement movement breaks',
                'Create quiet work spaces'
            ],
            'daily_life_support': [
                'Establish consistent routines',
                'Use timers and schedules',
                'Provide clear expectations',
                'Offer choices to maintain engagement'
            ]
        },
        'dyscalculia': {
            'name': 'Dyscalculia',
            'causes': [
                'Neurological differences',
                'Genetic factors',
                'Difficulties in processing numerical information'
            ],
            'symptoms': [
                'Difficulty understanding number concepts',
                'Trouble with mental math',
                'Problems telling time',
                'Difficulty with money management'
            ],
            'difficulties': [
                'Basic arithmetic operations',
                'Understanding mathematical concepts',
                'Memorizing math facts',
                'Spatial reasoning'
            ],
            'overcome': [
                'Use of visual aids and manipulatives',
                'Real-world math applications',
                'Assistive technology',
                'Concrete examples before abstract concepts'
            ],
            'educational_support': [
                'Use hands-on learning materials',
                'Provide visual representations',
                'Allow calculator use',
                'Focus on understanding over memorization'
            ],
            'daily_life_support': [
                'Use visual schedules',
                'Practice real-world math skills',
                'Provide written instructions',
                'Use technology for calculations'
            ]
        }
    }
    
    return render(request, 'home.html', {'learning_disorders': learning_disorders})

@login_required
@user_passes_test(lambda u: u.role == 'supervisor')
def manage_users(request):
    """User management interface for supervisors"""
    
    if request.method == 'POST':
        action = request.POST.get('action')
        user_id = request.POST.get('user_id')
        user = get_object_or_404(User, id=user_id)
        
        if action == 'delete':
            user.delete()
            messages.success(request, f'User {user.username} deleted successfully')
        
        elif action == 'toggle_active':
            user.is_active = not user.is_active
            user.save()
            status = 'activated' if user.is_active else 'deactivated'
            messages.success(request, f'User {user.username} {status}')
        
        elif action == 'verify':
            user.is_verified = True
            user.save()
            messages.success(request, f'User {user.username} verified')
            
            # Send verification email
            # if settings.EMAIL_HOST_USER: # Only attempt to send if email is configured
            #     send_mail(
            #         'Account Verified',
            #         f'Your account has been verified. You can now log in.',
            #         settings.DEFAULT_FROM_EMAIL,
            #         [user.email],
            #         fail_silently=True,
            #     )
        
        elif action == 'create_teacher':
            user_form = UserCreationForm(request.POST)
            teacher_profile_form = TeacherProfileForm(request.POST)
            
            if user_form.is_valid() and teacher_profile_form.is_valid():
                user = user_form.save(commit=False)
                user.role = 'teacher' # Ensure role is set
                user.save()
                
                teacher_profile = teacher_profile_form.save(commit=False)
                teacher_profile.user = user
                teacher_profile.save()
                
                messages.success(request, f'Teacher {user.username} created successfully.')
            else:
                # Handle form errors (e.g., display them in the template)
                messages.error(request, 'Error creating teacher. Please check the form.')
                # For debugging, you might print form.errors
                print(user_form.errors)
                print(teacher_profile_form.errors)
        
        elif action == 'create_student':
            user_form = UserCreationForm(request.POST)
            student_profile_form = StudentProfileForm(request.POST)
            
            if user_form.is_valid() and student_profile_form.is_valid():
                user = user_form.save(commit=False)
                user.role = 'student' # Ensure role is set
                user.date_of_birth = request.POST.get('date_of_birth') # This field is still on User
                user.save()
                
                student_profile = student_profile_form.save(commit=False)
                student_profile.user = user
                student_profile.save()
                
                messages.success(request, f'Student {user.username} created successfully.')
            else:
                messages.error(request, 'Error creating student. Please check the form.')
                print(user_form.errors)
                print(student_profile_form.errors)
        
        return redirect('accounts:manage_users')
    
    # GET request - display users
    users = User.objects.all().select_related('teacher_profile', 'student_profile')
    
    # Get filter values
    role_filter = request.GET.get('role', '')
    class_filter = request.GET.get('class_level', '')
    subject_filter = request.GET.get('subject', '')
    search_query = request.GET.get('search', '')
    
    # Apply filters
    if role_filter:
        users = users.filter(role=role_filter)
    
    if class_filter:
        users = users.filter(student_profile__class_level=class_filter)
    
    if subject_filter:
        users = users.filter(teacher_profile__subject_specialization=subject_filter)
    
    if search_query:
        users = users.filter(
            Q(username__icontains=search_query) |
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(email__icontains=search_query)
        )
    
    # Get unique classes and subjects for dropdowns
    student_classes = User.objects.filter(
        role='student',
        student_profile__isnull=False
    ).values_list('student_profile__class_level', flat=True).distinct()
    
    teacher_subjects = User.objects.filter(
        role='teacher',
        teacher_profile__isnull=False
    ).values_list('teacher_profile__subject_specialization', flat=True).distinct()
    
    # Define class choices
    class_choices = ['Class 1', 'Class 2', 'Class 3', 'Class 4', 'Class 5', 'Class 6', 
                     'Class 7', 'Class 8', 'Class 9', 'Class 10', 'Class 11', 'Class 12',
                     'Grade 1', 'Grade 2', 'Grade 3', 'Grade 4', 'Grade 5', 'Grade 6',
                     'Grade 7', 'Grade 8', 'Grade 9', 'Grade 10', 'Grade 11', 'Grade 12']
    
    context = {
        'users': users,
        'total_users': User.objects.count(),
        'teachers': User.objects.filter(role='teacher').count(),
        'students': User.objects.filter(role='student').count(),
        'supervisors': User.objects.filter(role='supervisor').count(),
        'user_creation_form': UserCreationForm(),
        'teacher_profile_form': TeacherProfileForm(),
        'student_profile_form': StudentProfileForm(),
        'role_filter': role_filter,
        'class_filter': class_filter,
        'subject_filter': subject_filter,
        'search_query': search_query,
        'student_classes': sorted([c for c in student_classes if c]),
        'teacher_subjects': sorted([s for s in teacher_subjects if s]),
        'class_choices': class_choices,
    }
    
    return render(request, 'accounts/manage_users.html', context)

# Assuming UserUpdateForm also needs to be updated to handle profile fields if editing profiles
@login_required
def edit_user(request, user_id):
    """Edit user profile"""
    user = get_object_or_404(User, id=user_id)
    
    # Define class choices
    class_choices = ['Class 1', 'Class 2', 'Class 3', 'Class 4', 'Class 5', 'Class 6', 
                     'Class 7', 'Class 8', 'Class 9', 'Class 10', 'Class 11', 'Class 12',
                     'Grade 1', 'Grade 2', 'Grade 3', 'Grade 4', 'Grade 5', 'Grade 6',
                     'Grade 7', 'Grade 8', 'Grade 9', 'Grade 10', 'Grade 11', 'Grade 12']
    
    if request.method == 'POST':
        # Get the POST data and add username/email/role since they are disabled in the form
        post_data = request.POST.copy()
        post_data['username'] = user.username
        post_data['email'] = user.email
        post_data['role'] = user.role
        
        form = UserUpdateForm(post_data, instance=user)
        
        if form.is_valid():
            # Handle profile updates first
            if user.role == 'student' and hasattr(user, 'student_profile'):
                student_profile = user.student_profile
                student_profile.class_level = request.POST.get('class_level', student_profile.class_level)
                student_profile.guardian_name = request.POST.get('guardian_name', student_profile.guardian_name)
                student_profile.guardian_contact = request.POST.get('guardian_contact', student_profile.guardian_contact)
                student_profile.save()
                
            elif user.role == 'teacher' and hasattr(user, 'teacher_profile'):
                teacher_profile = user.teacher_profile
                teacher_profile.subject_specialization = request.POST.get('subject_specialization', teacher_profile.subject_specialization)
                teacher_profile.qualification = request.POST.get('qualification', teacher_profile.qualification)
                # Subjects and grades are now handled via the form's M2M fields
                teacher_profile.save()
            
            # Save user form
            form.save()
            messages.success(request, 'User and profile updated successfully')
            return redirect('accounts:manage_users')
        else:
            # Print form errors for debugging
            print("Form errors:", form.errors)
            messages.error(request, 'Error updating user. Please check the form.')
    else:
        form = UserUpdateForm(instance=user)
    
    context = {
        'form': form,
        'user': user,
        'student_profile': user.student_profile if hasattr(user, 'student_profile') else None,
        'teacher_profile': user.teacher_profile if hasattr(user, 'teacher_profile') else None,
        'class_choices': class_choices,
    }
    return render(request, 'accounts/edit_user.html', context)

@login_required
@user_passes_test(lambda u: u.role == 'supervisor')
def verify_user(request, user_id):
    """Verify a user account (teacher or student)"""
    user = get_object_or_404(User, id=user_id)
    
    # Only verify teachers and students
    if user.role not in ['teacher', 'student']:
        messages.error(request, 'Only teacher and student accounts can be verified.')
        return redirect('dashboard:supervisor')
    
    user.is_verified = True
    user.save()
    messages.success(request, f'{user.username} has been verified successfully!')
    
    return redirect('dashboard:supervisor')

@login_required
@user_passes_test(lambda u: u.role == 'supervisor')
def cancel_verify_user(request, user_id):
    """Cancel verification of a user account (teacher or student) - sets is_verified to False"""
    user = get_object_or_404(User, id=user_id)
    
    # Only cancel verification for teachers and students
    if user.role not in ['teacher', 'student']:
        messages.error(request, 'Only teacher and student accounts can have verification canceled.')
        return redirect('dashboard:supervisor')
    
    user.is_verified = False
    user.save()
    messages.success(request, f'{user.username} verification has been canceled. User can no longer log in.')
    
    return redirect('dashboard:supervisor')

@login_required
@user_passes_test(lambda u: u.role == 'supervisor')
def delete_user(request, user_id):
    """Delete a user account (teacher or student) - completely removes the user"""
    user = get_object_or_404(User, id=user_id)
    
    # Only delete teachers and students
    if user.role not in ['teacher', 'student']:
        messages.error(request, 'Only teacher and student accounts can be deleted.')
        return redirect('dashboard:supervisor')
    
    username = user.username
    user.delete()
    messages.success(request, f'{username} has been deleted successfully!')
    
    return redirect('dashboard:supervisor')
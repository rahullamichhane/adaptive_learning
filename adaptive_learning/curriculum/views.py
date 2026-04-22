from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required, user_passes_test
from .models import Grade, Subject, Chapter, ChapterTopic


def is_teacher(user):
    """Check if user is staff/teacher"""
    return user.is_authenticated and (user.is_staff or user.role == 'teacher')


# ============ GRADE VIEWS ============

def manage_grades(request):
    """Manage grade levels"""
    grades = Grade.objects.all().order_by('level')
    return render(request, 'curriculum/manage_grades.html', {'grades': grades})


@require_POST
def add_grade(request):
    """Add a new grade"""
    name = request.POST.get('name')
    level = request.POST.get('level')
    description = request.POST.get('description', '')
    
    if not name or not level:
        messages.error(request, 'Name and Level are required')
        return redirect('curriculum:manage_grades')
    
    try:
        level = int(level)
        Grade.objects.create(name=name, level=level, description=description)
        messages.success(request, f'Grade "{name}" added successfully!')
    except ValueError:
        messages.error(request, 'Level must be a number')
    except Exception as e:
        messages.error(request, f'Error: {str(e)}')
    
    return redirect('curriculum:manage_grades')


@require_POST
def delete_grade(request, grade_id):
    """Delete a grade"""
    grade = get_object_or_404(Grade, id=grade_id)
    grade.delete()
    messages.success(request, 'Grade deleted successfully!')
    return redirect('curriculum:manage_grades')


def manage_subjects(request):
    """Manage subjects"""
    subjects = Subject.objects.all().order_by('name')
    return render(request, 'curriculum/manage_subjects.html', {'subjects': subjects})


@require_POST
def add_subject(request):
    """Add a new subject"""
    name = request.POST.get('name')
    description = request.POST.get('description', '')
    icon = request.POST.get('icon', '📚')
    color = request.POST.get('color', '#007bff')
    
    if not name:
        messages.error(request, 'Name is required')
        return redirect('curriculum:manage_subjects')
    
    try:
        Subject.objects.create(name=name, description=description, icon=icon, color=color)
        messages.success(request, f'Subject "{name}" added successfully!')
    except Exception as e:
        messages.error(request, f'Error: {str(e)}')
    
    return redirect('curriculum:manage_subjects')


@require_POST
def delete_subject(request, subject_id):
    """Delete a subject"""
    subject = get_object_or_404(Subject, id=subject_id)
    subject.delete()
    messages.success(request, 'Subject deleted successfully!')
    return redirect('curriculum:manage_subjects')


# API Views for AJAX
def get_grades(request):
    """Get all grades as JSON"""
    grades = Grade.objects.filter(is_active=True).order_by('level')
    data = [{'id': g.id, 'name': g.name, 'level': g.level} for g in grades]
    return JsonResponse(data, safe=False)


def get_subjects(request):
    """Get all subjects as JSON"""
    subjects = Subject.objects.filter(is_active=True).order_by('name')
    data = [{'id': s.id, 'name': s.name, 'icon': s.icon, 'color': s.color} for s in subjects]
    return JsonResponse(data, safe=False)


# ============ CHAPTER VIEWS ============

@user_passes_test(is_teacher)
def manage_chapters(request):
    """Manage chapters - view all chapters grouped by subject"""
    subjects = Subject.objects.filter(is_active=True).prefetch_related('chapters').order_by('name')
    grades = Grade.objects.filter(is_active=True).order_by('level')
    return render(request, 'curriculum/manage_chapters.html', {
        'subjects': subjects,
        'grades': grades
    })


@user_passes_test(is_teacher)
def add_chapter(request):
    """Add a new chapter"""
    if request.method == 'POST':
        subject_id = request.POST.get('subject')
        grade_id = request.POST.get('grade')
        name = request.POST.get('name')
        description = request.POST.get('description', '')
        order = request.POST.get('order', 0)
        topics_text = request.POST.get('topics', '')

        # Validation
        if not all([subject_id, grade_id, name]):
            messages.error(request, 'Subject, Grade, and Name are required')
            return redirect('curriculum:manage_chapters')

        try:
            order = int(order)
            if order < 0:
                raise ValueError("Order must be positive")
        except (ValueError, TypeError):
            order = 0

        try:
            subject = Subject.objects.get(id=subject_id)
            grade = Grade.objects.get(id=grade_id)
            chapter = Chapter.objects.create(
                subject=subject,
                grade=grade,
                name=name,
                description=description,
                order=order,
                created_by=request.user
            )

            # Parse and create topics
            if topics_text:
                for i, topic_name in enumerate(topics_text.strip().split('\n')):
                    topic_name = topic_name.strip()
                    if topic_name:
                        ChapterTopic.objects.create(
                            chapter=chapter,
                            name=topic_name,
                            order=i + 1
                        )

            messages.success(request, f'Chapter "{name}" added successfully!')
        except Subject.DoesNotExist:
            messages.error(request, 'Subject not found')
        except Grade.DoesNotExist:
            messages.error(request, 'Grade not found')
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')

    return redirect('curriculum:manage_chapters')


@user_passes_test(is_teacher)
@require_POST
def update_chapter(request, chapter_id):
    """Update a chapter"""
    chapter = get_object_or_404(Chapter, id=chapter_id)
    
    if request.method == 'POST':
        chapter.name = request.POST.get('name', chapter.name)
        grade_id = request.POST.get('grade')
        if grade_id:
            chapter.grade = get_object_or_404(Grade, id=grade_id)
        chapter.description = request.POST.get('description', chapter.description)
        
        order = request.POST.get('order')
        if order:
            try:
                chapter.order = int(order)
            except ValueError:
                pass
        
        chapter.save()
        messages.success(request, f'Chapter "{chapter.name}" updated!')
    
    return redirect('curriculum:manage_chapters')


@user_passes_test(is_teacher)
@require_POST
def delete_chapter(request, chapter_id):
    """Delete a chapter"""
    chapter = get_object_or_404(Chapter, id=chapter_id)
    chapter.delete()
    messages.success(request, 'Chapter deleted successfully!')
    return redirect('curriculum:manage_chapters')


# ============ TOPIC VIEWS ============

@user_passes_test(is_teacher)
def manage_topics(request, chapter_id):
    """Manage topics for a specific chapter"""
    chapter = get_object_or_404(Chapter, id=chapter_id)
    topics = chapter.topics.all().order_by('order')
    return render(request, 'curriculum/manage_topics.html', {
        'chapter': chapter,
        'topics': topics
    })


@user_passes_test(is_teacher)
@require_POST
def add_topic(request, chapter_id):
    """Add a topic to a chapter"""
    chapter = get_object_or_404(Chapter, id=chapter_id)
    
    name = request.POST.get('name')
    content = request.POST.get('content', '')
    order = request.POST.get('order', 0)
    
    if not name:
        messages.error(request, 'Topic name is required')
        return redirect('curriculum:manage_topics', chapter_id=chapter_id)
    
    try:
        order = int(order)
    except ValueError:
        order = chapter.topics.count() + 1
    
    try:
        ChapterTopic.objects.create(
            chapter=chapter,
            name=name,
            content=content,
            order=order
        )
        messages.success(request, f'Topic "{name}" added!')
    except Exception as e:
        messages.error(request, f'Error: {str(e)}')
    
    return redirect('curriculum:manage_topics', chapter_id=chapter_id)


@user_passes_test(is_teacher)
@require_POST
def delete_topic(request, topic_id):
    """Delete a topic"""
    topic = get_object_or_404(ChapterTopic, id=topic_id)
    chapter_id = topic.chapter.id
    topic.delete()
    messages.success(request, 'Topic deleted!')
    return redirect('curriculum:manage_topics', chapter_id=chapter_id)


# ============ API VIEWS ============

def get_chapters_by_subject(request, subject_id):
    """Get chapters for a specific subject as JSON"""
    subject = get_object_or_404(Subject, id=subject_id)
    chapters = Chapter.objects.filter(subject=subject, is_active=True).order_by('order')
    data = [{
        'id': c.id,
        'name': c.name,
        'grade': c.grade.name,
        'grade_id': c.grade.id,
        'order': c.order,
        'topics_count': c.topics.count()
    } for c in chapters]
    return JsonResponse(data, safe=False)
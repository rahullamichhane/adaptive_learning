from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
from django.contrib.auth import get_user_model
import json
import random
import operator

from .models import Game, GameSession
from apps.learning.models import Question

User = get_user_model()

@login_required
def game_list(request):
    """List all available games"""
    from .models import Game
    
    games = Game.objects.filter(is_active=True).order_by('-created_at')
    
    return render(request, 'learning/games.html', {'games': games})

@login_required
def math_games(request):
    """Math operations games for learning"""
    
    # Generate math problems based on difficulty
    difficulty = request.GET.get('difficulty', 1)
    operation = request.GET.get('operation', 'addition')
    
    problems = generate_math_problems(int(difficulty), operation)
    
    context = {
        'problems': problems,
        'operation': operation,
        'difficulty': difficulty,
    }
    
    return render(request, 'games/math_game.html', context)

def generate_math_problems(difficulty, operation):
    """Generate math problems with adaptive difficulty"""
    problems = []
    num_problems = 10
    
    # Set ranges based on difficulty
    ranges = {
        1: (1, 10),   # Beginner
        2: (10, 50),  # Intermediate
        3: (50, 100), # Advanced
        4: (100, 500), # Expert
        5: (500, 1000) # Master
    }
    
    min_val, max_val = ranges.get(difficulty, (1, 10))
    
    operations = {
        'addition': operator.add,
        'subtraction': operator.sub,
        'multiplication': operator.mul,
        'division': operator.truediv,
        'simplify': None,  # Special case
        'algebra': None     # Special case
    }
    
    for _ in range(num_problems):
        if operation == 'simplify':
            # Generate expression simplification problems
            a = random.randint(min_val, max_val)
            b = random.randint(min_val, max_val)
            problem = f"Simplify: {a} + {b} × 2"
            answer = a + (b * 2)
        
        elif operation == 'algebra':
            # Simple algebra problems
            a = random.randint(1, 10)
            b = random.randint(1, 20)
            problem = f"Solve: {a}x = {b}"
            answer = b / a if a != 0 else 0
        
        else:
            # Basic operations
            a = random.randint(min_val, max_val)
            b = random.randint(min_val, max_val)
            
            if operation == 'division' and b == 0:
                b = 1
            
            op_func = operations.get(operation)
            answer = op_func(a, b)
            
            # Format problem
            op_symbol = {
                'addition': '+',
                'subtraction': '-',
                'multiplication': '×',
                'division': '÷'
            }.get(operation, '+')
            
            problem = f"{a} {op_symbol} {b}"
            
            # For division, round to 2 decimals
            if operation == 'division':
                answer = round(answer, 2)
        
        problems.append({
            'id': _,
            'problem': problem,
            'answer': float(answer) if isinstance(answer, (int, float)) else answer,
            'user_answer': None
        })
    
    return problems

@login_required
def submit_game_score(request):
    """Submit game score and track progress"""
    if request.method == 'POST':
        data = json.loads(request.body)
        
        game_type = data.get('game_type', 'math')
        score = data.get('score', 0)
        total = data.get('total', 10)
        percentage = data.get('percentage', 0)
        operation = data.get('operation', '')
        difficulty = data.get('difficulty', 1)
        
        # Get or create game
        game, created = Game.objects.get_or_create(
            game_type=game_type,
            difficulty_level=difficulty,
            defaults={
                'title': f'{game_type.title()} - {operation or "General"}',
                'created_by': request.user
            }
        )
        
        # Create game session
        session = GameSession.objects.create(
            student=request.user,
            game=game,
            score=score,
            total_questions=total,
            percentage=percentage,
            completed_at=timezone.now()
        )
        
        # Update student performance metrics
        try:
            profile = request.user.student_profile
            profile.performance_score = (profile.performance_score + percentage) / 2 if profile.performance_score > 0 else percentage
            
            # Track weak areas based on performance
            if percentage < 50:  # Poor performance
                weak_area = {
                    'game_type': game_type,
                    'difficulty': difficulty,
                    'operation': operation,
                    'timestamp': timezone.now().isoformat()
                }
                if hasattr(profile, 'weak_areas') and profile.weak_areas:
                    profile.weak_areas.append(weak_area)
                    profile.weak_areas = profile.weak_areas[-20:]
                else:
                    profile.weak_areas = [weak_area]
            
            profile.save()
        except Exception as e:
            print(f"Error updating profile: {e}")
        
        return JsonResponse({
            'status': 'success',
            'message': 'Score recorded',
            'session_id': session.id,
            'score': score,
            'total': total,
            'percentage': percentage
        })
    
    return JsonResponse({'error': 'Invalid request'}, status=400)

@login_required
def grammar_games(request):
    """Grammar learning games"""
    grammar_questions = [
        {
            'question': 'Select the correct verb: She ___ to school every day.',
            'options': ['go', 'goes', 'going', 'went'],
            'correct': 'goes',
            'explanation': 'Third person singular requires -s ending'
        },
        {
            'question': 'Choose the correct article: ___ apple a day keeps the doctor away.',
            'options': ['A', 'An', 'The', 'None'],
            'correct': 'An',
            'explanation': 'Use "an" before words starting with vowel sounds'
        },
        {
            'question': 'Which word is a noun?',
            'options': ['beautiful', 'quickly', 'happiness', 'run'],
            'correct': 'happiness',
            'explanation': 'Happiness is a thing/idea, making it a noun'
        },
        # Add more questions
    ]
    
    context = {
        'questions': grammar_questions,
        'total_questions': len(grammar_questions)
    }
    
    return render(request, 'games/grammar_game.html', context)
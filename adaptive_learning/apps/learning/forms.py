from django import forms
from .models import Quiz, Question


class QuizForm(forms.ModelForm):
    """Form for creating a new quiz"""
    
    class Meta:
        model = Quiz
        fields = ['title', 'description', 'subject', 'class_level', 'difficulty_level', 'time_limit', 'passing_score']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter quiz title'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Enter quiz description'}),
            'subject': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., Mathematics, English, Science'}),
            'class_level': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., Grade 5, Grade 6'}),
            'difficulty_level': forms.Select(attrs={'class': 'form-select'}, choices=[(1, 'Easy'), (2, 'Medium'), (3, 'Hard')]),
            'time_limit': forms.NumberInput(attrs={'class': 'form-control', 'min': 5, 'max': 120}),
            'passing_score': forms.NumberInput(attrs={'class': 'form-control', 'min': 0, 'max': 100}),
        }


class QuestionForm(forms.ModelForm):
    """Form for creating a new question"""
    
    class Meta:
        model = Question
        fields = ['text', 'question_type', 'options', 'correct_answer', 'explanation', 'points']
        widgets = {
            'text': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Enter your question'}),
            'question_type': forms.Select(attrs={'class': 'form-select'}, choices=Question.QUESTION_TYPE_CHOICES),
            'options': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Enter options separated by comma (e.g., Option A, Option B, Option C, Option D)'}),
            'correct_answer': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter the correct answer'}),
            'explanation': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Enter explanation (optional)'}),
            'points': forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'max': 10}),
        }


class QuestionInlineForm(forms.Form):
    """Inline form for adding questions to a quiz"""
    text = forms.CharField(widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Enter question'}), required=True)
    option_a = forms.CharField(widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Option A'}), required=True)
    option_b = forms.CharField(widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Option B'}), required=True)
    option_c = forms.CharField(widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Option C'}), required=False)
    option_d = forms.CharField(widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Option D'}), required=False)
    correct_answer = forms.CharField(widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter correct answer'}), required=True)
    explanation = forms.CharField(widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 1, 'placeholder': 'Explanation (optional)'}), required=False)
    points = forms.IntegerField(widget=forms.NumberInput(attrs={'class': 'form-control', 'value': 1}), initial=1, required=True)
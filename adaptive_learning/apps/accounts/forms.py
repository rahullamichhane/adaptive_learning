from django import forms
from django.contrib.auth.forms import UserCreationForm as BaseUserCreationForm
from .models import User, TeacherProfile, StudentProfile


class UserCreationForm(BaseUserCreationForm):
    first_name = forms.CharField(max_length=30, required=True, label='First Name')
    last_name = forms.CharField(max_length=30, required=True, label='Last Name')
    email = forms.EmailField(required=True, label='Email Address')
    
    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email']


class StudentRegistrationForm(forms.ModelForm):
    """Form for student registration with all required fields"""
    username = forms.CharField(max_length=150, label='Username')
    password1 = forms.CharField(widget=forms.PasswordInput, label='Password')
    password2 = forms.CharField(widget=forms.PasswordInput, label='Confirm Password')
    first_name = forms.CharField(max_length=30, required=True, label='First Name')
    last_name = forms.CharField(max_length=30, required=True, label='Last Name')
    date_of_birth = forms.DateField(
        required=True,
        label='Date of Birth',
        widget=forms.DateInput(attrs={'type': 'date'})
    )
    class_level = forms.ChoiceField(
        required=True,
        label='Class',
        choices=[
            ('Grade 1', 'Grade 1'),
            ('Grade 2', 'Grade 2'),
            ('Grade 3', 'Grade 3'),
            ('Grade 4', 'Grade 4'),
            ('Grade 5', 'Grade 5'),
            ('Grade 6', 'Grade 6'),
            ('Grade 7', 'Grade 7'),
            ('Grade 8', 'Grade 8'),
            ('Grade 9', 'Grade 9'),
            ('Grade 10', 'Grade 10'),
            ('Grade 11', 'Grade 11'),
            ('Grade 12', 'Grade 12'),
        ]
    )
    guardian_name = forms.CharField(max_length=200, required=True, label='Guardian Name')
    guardian_contact = forms.CharField(max_length=20, required=True, label='Guardian Contact')
    
    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'date_of_birth']
    
    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get('password1')
        password2 = cleaned_data.get('password2')
        
        if password1 and password2 and password1 != password2:
            raise forms.ValidationError("Passwords do not match")
        
        return cleaned_data


class UserUpdateForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email', 'role']


class StudentProfileUpdateForm(forms.ModelForm):
    """Form for students to update their profile - includes student details"""
    first_name = forms.CharField(max_length=30, required=True, label='First Name')
    last_name = forms.CharField(max_length=30, required=True, label='Last Name')
    date_of_birth = forms.DateField(
        required=False,
        label='Date of Birth',
        widget=forms.DateInput(attrs={'type': 'date'})
    )
    class_level = forms.ChoiceField(
        required=True,
        label='Class',
        choices=[
            ('', 'Select Class'),
            ('Grade 1', 'Grade 1'),
            ('Grade 2', 'Grade 2'),
            ('Grade 3', 'Grade 3'),
            ('Grade 4', 'Grade 4'),
            ('Grade 5', 'Grade 5'),
            ('Grade 6', 'Grade 6'),
            ('Grade 7', 'Grade 7'),
            ('Grade 8', 'Grade 8'),
            ('Grade 9', 'Grade 9'),
            ('Grade 10', 'Grade 10'),
            ('Grade 11', 'Grade 11'),
            ('Grade 12', 'Grade 12'),
        ]
    )
    guardian_name = forms.CharField(max_length=200, required=True, label='Parent/Guardian Name')
    guardian_contact = forms.CharField(max_length=20, required=True, label='Phone Number')
    
    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email']


class TeacherProfileForm(forms.ModelForm):
    # Get subjects and grades from curriculum app
    subjects = forms.ModelMultipleChoiceField(
        queryset=None,  # Will be set in __init__
        required=False,
        widget=forms.CheckboxSelectMultiple,
        help_text='Select all subjects you teach'
    )
    grades = forms.ModelMultipleChoiceField(
        queryset=None,  # Will be set in __init__
        required=False,
        widget=forms.CheckboxSelectMultiple,
        help_text='Select all grades you teach'
    )
    max_workload_hours = forms.IntegerField(
        required=False,
        initial=40,
        min_value=1,
        max_value=80
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Import here to avoid circular imports
        from curriculum.models import Subject, Grade
        self.fields['subject_specialization'].queryset = Subject.objects.filter(is_active=True).order_by('name')
        self.fields['subjects'].queryset = Subject.objects.filter(is_active=True).order_by('name')
        self.fields['grades'].queryset = Grade.objects.filter(is_active=True).order_by('level')
    
    class Meta:
        model = TeacherProfile
        fields = ['subject_specialization', 'qualification', 'subjects', 'grades', 'max_workload_hours']


class StudentProfileForm(forms.ModelForm):
    class Meta:
        model = StudentProfile
        fields = ['class_level', 'guardian_name', 'guardian_contact', 'enrollment_date']

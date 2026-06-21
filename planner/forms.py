from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.models import User
from django.core.validators import RegexValidator
from .models import Subject, Task, StudySession, Goal, Note, UserProfile


alphabet_validator = RegexValidator(
    regex=r'^[A-Za-z]+$',
    message='Only alphabets are allowed. Do not use numbers, spaces, or special symbols.'
)


class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)
    first_name = forms.CharField(max_length=50, validators=[alphabet_validator])
    last_name = forms.CharField(max_length=50, validators=[alphabet_validator])

    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email', 'password1', 'password2']


class SubjectForm(forms.ModelForm):
    class Meta:
        model = Subject
        fields = ['name', 'color', 'icon', 'description']
        widgets = {
            'color': forms.TextInput(attrs={'type': 'color'}),
        }


class TaskForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = ['title', 'description', 'subject', 'priority', 'status', 'due_date', 'due_time', 'estimated_hours']
        widgets = {
            'due_date': forms.DateInput(attrs={'type': 'date'}),
            'due_time': forms.TimeInput(attrs={'type': 'time'}),
        }

    def __init__(self, user=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if user:
            self.fields['subject'].queryset = Subject.objects.filter(user=user)


class StudySessionForm(forms.ModelForm):
    class Meta:
        model = StudySession
        fields = ['title', 'subject', 'task', 'date', 'start_time', 'end_time', 'notes']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
            'start_time': forms.TimeInput(attrs={'type': 'time'}),
            'end_time': forms.TimeInput(attrs={'type': 'time'}),
        }

    def __init__(self, user=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if user:
            self.fields['subject'].queryset = Subject.objects.filter(user=user)
            self.fields['task'].queryset = Task.objects.filter(user=user)


class GoalForm(forms.ModelForm):
    class Meta:
        model = Goal
        fields = ['title', 'description', 'target_hours', 'period', 'subject', 'deadline']
        widgets = {
            'deadline': forms.DateInput(attrs={'type': 'date'}),
        }

    def __init__(self, user=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if user:
            self.fields['subject'].queryset = Subject.objects.filter(user=user)


class NoteForm(forms.ModelForm):
    class Meta:
        model = Note
        fields = ['title', 'content', 'subject', 'tags', 'pinned']

    def __init__(self, user=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if user:
            self.fields['subject'].queryset = Subject.objects.filter(user=user)


class UserProfileForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ['daily_goal_hours', 'bio', 'avatar_color']
        widgets = {
            'avatar_color': forms.TextInput(attrs={'type': 'color'}),
        }


class UserAccountForm(forms.ModelForm):
    first_name = forms.CharField(max_length=50, required=True, validators=[alphabet_validator])
    last_name = forms.CharField(max_length=50, required=True, validators=[alphabet_validator])
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'username', 'email']

    def clean_username(self):
        username = self.cleaned_data['username']
        if User.objects.exclude(pk=self.instance.pk).filter(username=username).exists():
            raise forms.ValidationError('This username is already taken.')
        return username

    def clean_email(self):
        email = self.cleaned_data['email']
        if User.objects.exclude(pk=self.instance.pk).filter(email=email).exists():
            raise forms.ValidationError('This email is already used by another account.')
        return email

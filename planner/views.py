from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.contrib import messages
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from django.db.models import Q, Sum, Count
from datetime import datetime, timedelta, date
from .models import Subject, Task, StudySession, Goal, Note, UserProfile
from .forms import RegisterForm, SubjectForm, TaskForm, StudySessionForm, GoalForm, NoteForm, UserProfileForm, UserAccountForm


def get_or_create_profile(user):
    profile, created = UserProfile.objects.get_or_create(user=user)
    return profile


def send_task_completion_email(task):
    if not task.user.email:
        return

    user_name = task.user.get_full_name() or task.user.username
    subject = f'Task completed: {task.title}'
    message = (
        f'Hi {user_name},\n\n'
        f'Great job! Your task "{task.title}" has been marked as completed.\n\n'
        'Keep going,\n'
        'StudyFlow'
    )
    send_mail(
        subject,
        message,
        settings.DEFAULT_FROM_EMAIL,
        [task.user.email],
        fail_silently=True,
    )


def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            UserProfile.objects.create(user=user)
            login(request, user)
            messages.success(request, f'Welcome {user.first_name}! Your account has been created.')
            return redirect('dashboard')
    else:
        form = RegisterForm()
    return render(request, 'planner/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect('dashboard')
        else:
            messages.error(request, 'Invalid username or password.')
    else:
        form = AuthenticationForm()
    return render(request, 'planner/login.html', {'form': form})


def logout_view(request):
    logout(request)
    return redirect('login')


@login_required
def dashboard(request):
    user = request.user
    profile = get_or_create_profile(user)
    today = date.today()
    week_start = today - timedelta(days=today.weekday())

    tasks_today = Task.objects.filter(user=user, due_date=today).exclude(status='completed')
    tasks_overdue = Task.objects.filter(user=user, due_date__lt=today).exclude(status='completed')
    tasks_pending = Task.objects.filter(user=user, status='pending').count()
    tasks_completed = Task.objects.filter(user=user, status='completed').count()
    tasks_in_progress = Task.objects.filter(user=user, status='in_progress').count()

    sessions_today = StudySession.objects.filter(user=user, date=today)
    sessions_week = StudySession.objects.filter(user=user, date__gte=week_start, completed=True)
    total_hours_week = sum(s.duration_hours() for s in sessions_week)

    subjects = Subject.objects.filter(user=user)[:6]
    recent_tasks = Task.objects.filter(user=user).order_by('-created_at')[:5]
    upcoming_sessions = StudySession.objects.filter(user=user, date__gte=today, completed=False).order_by('date', 'start_time')[:5]
    active_goals = Goal.objects.filter(user=user, achieved=False)[:3]
    pinned_notes = Note.objects.filter(user=user, pinned=True)[:3]

    context = {
        'profile': profile,
        'tasks_today': tasks_today,
        'tasks_overdue': tasks_overdue,
        'tasks_pending': tasks_pending,
        'tasks_completed': tasks_completed,
        'tasks_in_progress': tasks_in_progress,
        'sessions_today': sessions_today,
        'total_hours_week': round(total_hours_week, 1),
        'subjects': subjects,
        'recent_tasks': recent_tasks,
        'upcoming_sessions': upcoming_sessions,
        'active_goals': active_goals,
        'pinned_notes': pinned_notes,
        'today': today,
    }
    return render(request, 'planner/dashboard.html', context)


@login_required
def subjects_list(request):
    subjects = Subject.objects.filter(user=request.user)
    return render(request, 'planner/subjects.html', {'subjects': subjects})


@login_required
def subject_create(request):
    if request.method == 'POST':
        form = SubjectForm(request.POST)
        if form.is_valid():
            subject = form.save(commit=False)
            subject.user = request.user
            subject.save()
            messages.success(request, 'Subject created successfully!')
            return redirect('subjects_list')
    else:
        form = SubjectForm()
    return render(request, 'planner/subject_form.html', {'form': form, 'action': 'Create'})


@login_required
def subject_edit(request, pk):
    subject = get_object_or_404(Subject, pk=pk, user=request.user)
    if request.method == 'POST':
        form = SubjectForm(request.POST, instance=subject)
        if form.is_valid():
            form.save()
            messages.success(request, 'Subject updated!')
            return redirect('subjects_list')
    else:
        form = SubjectForm(instance=subject)
    return render(request, 'planner/subject_form.html', {'form': form, 'action': 'Edit'})


@login_required
def subject_delete(request, pk):
    subject = get_object_or_404(Subject, pk=pk, user=request.user)
    if request.method == 'POST':
        subject.delete()
        messages.success(request, 'Subject deleted.')
        return redirect('subjects_list')
    return render(request, 'planner/confirm_delete.html', {'object': subject, 'type': 'Subject'})


@login_required
def tasks_list(request):
    tasks = Task.objects.filter(user=request.user)
    status_filter = request.GET.get('status', '')
    priority_filter = request.GET.get('priority', '')
    subject_filter = request.GET.get('subject', '')
    search = request.GET.get('search', '')

    if status_filter:
        tasks = tasks.filter(status=status_filter)
    if priority_filter:
        tasks = tasks.filter(priority=priority_filter)
    if subject_filter:
        tasks = tasks.filter(subject_id=subject_filter)
    if search:
        tasks = tasks.filter(Q(title__icontains=search) | Q(description__icontains=search))

    tasks = tasks.order_by('-created_at')
    subjects = Subject.objects.filter(user=request.user)
    return render(request, 'planner/tasks.html', {
        'tasks': tasks, 'subjects': subjects,
        'status_filter': status_filter, 'priority_filter': priority_filter,
        'subject_filter': subject_filter, 'search': search
    })


@login_required
def task_create(request):
    if request.method == 'POST':
        form = TaskForm(user=request.user, data=request.POST)
        if form.is_valid():
            task = form.save(commit=False)
            task.user = request.user
            task.save()
            messages.success(request, 'Task created!')
            return redirect('tasks_list')
    else:
        form = TaskForm(user=request.user)
    return render(request, 'planner/task_form.html', {'form': form, 'action': 'Create'})


@login_required
def task_edit(request, pk):
    task = get_object_or_404(Task, pk=pk, user=request.user)
    was_completed = task.status == 'completed'
    if request.method == 'POST':
        form = TaskForm(user=request.user, data=request.POST, instance=task)
        if form.is_valid():
            task = form.save()
            if not was_completed and task.status == 'completed':
                send_task_completion_email(task)
            messages.success(request, 'Task updated!')
            return redirect('tasks_list')
    else:
        form = TaskForm(user=request.user, instance=task)
    return render(request, 'planner/task_form.html', {'form': form, 'action': 'Edit'})


@login_required
def task_delete(request, pk):
    task = get_object_or_404(Task, pk=pk, user=request.user)
    if request.method == 'POST':
        task.delete()
        messages.success(request, 'Task deleted.')
        return redirect('tasks_list')
    return render(request, 'planner/confirm_delete.html', {'object': task, 'type': 'Task'})


@login_required
def task_toggle(request, pk):
    task = get_object_or_404(Task, pk=pk, user=request.user)
    if task.status == 'completed':
        task.status = 'pending'
        task.completed_at = None
    else:
        task.status = 'completed'
    task.save()
    if task.status == 'completed':
        send_task_completion_email(task)
    return redirect(request.META.get('HTTP_REFERER', 'tasks_list'))


@login_required
def sessions_list(request):
    sessions = StudySession.objects.filter(user=request.user).order_by('-date', '-start_time')
    return render(request, 'planner/sessions.html', {'sessions': sessions})


@login_required
def session_create(request):
    if request.method == 'POST':
        form = StudySessionForm(user=request.user, data=request.POST)
        if form.is_valid():
            session = form.save(commit=False)
            session.user = request.user
            session.save()
            messages.success(request, 'Study session scheduled!')
            return redirect('sessions_list')
    else:
        form = StudySessionForm(user=request.user)
    return render(request, 'planner/session_form.html', {'form': form, 'action': 'Create'})


@login_required
def session_complete(request, pk):
    session = get_object_or_404(StudySession, pk=pk, user=request.user)
    session.completed = not session.completed
    session.save()
    return redirect(request.META.get('HTTP_REFERER', 'sessions_list'))


@login_required
def session_delete(request, pk):
    session = get_object_or_404(StudySession, pk=pk, user=request.user)
    if request.method == 'POST':
        session.delete()
        messages.success(request, 'Session deleted.')
        return redirect('sessions_list')
    return render(request, 'planner/confirm_delete.html', {'object': session, 'type': 'Study Session'})


@login_required
def goals_list(request):
    goals = Goal.objects.filter(user=request.user).order_by('achieved', '-created_at')
    return render(request, 'planner/goals.html', {'goals': goals})


@login_required
def goal_create(request):
    if request.method == 'POST':
        form = GoalForm(user=request.user, data=request.POST)
        if form.is_valid():
            goal = form.save(commit=False)
            goal.user = request.user
            goal.save()
            messages.success(request, 'Goal created!')
            return redirect('goals_list')
    else:
        form = GoalForm(user=request.user)
    return render(request, 'planner/goal_form.html', {'form': form, 'action': 'Create'})


@login_required
def goal_toggle(request, pk):
    goal = get_object_or_404(Goal, pk=pk, user=request.user)
    goal.achieved = not goal.achieved
    goal.save()
    return redirect('goals_list')


@login_required
def goal_delete(request, pk):
    goal = get_object_or_404(Goal, pk=pk, user=request.user)
    if request.method == 'POST':
        goal.delete()
        messages.success(request, 'Goal deleted.')
        return redirect('goals_list')
    return render(request, 'planner/confirm_delete.html', {'object': goal, 'type': 'Goal'})


@login_required
def notes_list(request):
    notes = Note.objects.filter(user=request.user).order_by('-pinned', '-updated_at')
    search = request.GET.get('search', '')
    if search:
        notes = notes.filter(Q(title__icontains=search) | Q(content__icontains=search) | Q(tags__icontains=search))
    return render(request, 'planner/notes.html', {'notes': notes, 'search': search})


@login_required
def note_create(request):
    if request.method == 'POST':
        form = NoteForm(user=request.user, data=request.POST)
        if form.is_valid():
            note = form.save(commit=False)
            note.user = request.user
            note.save()
            messages.success(request, 'Note saved!')
            return redirect('notes_list')
    else:
        form = NoteForm(user=request.user)
    return render(request, 'planner/note_form.html', {'form': form, 'action': 'Create'})


@login_required
def note_edit(request, pk):
    note = get_object_or_404(Note, pk=pk, user=request.user)
    if request.method == 'POST':
        form = NoteForm(user=request.user, data=request.POST, instance=note)
        if form.is_valid():
            form.save()
            messages.success(request, 'Note updated!')
            return redirect('notes_list')
    else:
        form = NoteForm(user=request.user, instance=note)
    return render(request, 'planner/note_form.html', {'form': form, 'action': 'Edit'})


@login_required
def note_delete(request, pk):
    note = get_object_or_404(Note, pk=pk, user=request.user)
    if request.method == 'POST':
        note.delete()
        messages.success(request, 'Note deleted.')
        return redirect('notes_list')
    return render(request, 'planner/confirm_delete.html', {'object': note, 'type': 'Note'})


@login_required
def profile_view(request):
    profile = get_or_create_profile(request.user)
    if request.method == 'POST':
        form = UserProfileForm(request.POST, instance=profile)
        account_form = UserAccountForm(request.POST, instance=request.user)
        if form.is_valid() and account_form.is_valid():
            account_form.save()
            form.save()
            messages.success(request, 'Profile updated!')
            return redirect('profile')
    else:
        form = UserProfileForm(instance=profile)
        account_form = UserAccountForm(instance=request.user)

    total_tasks = Task.objects.filter(user=request.user).count()
    completed_tasks = Task.objects.filter(user=request.user, status='completed').count()
    total_sessions = StudySession.objects.filter(user=request.user, completed=True).count()

    return render(request, 'planner/profile.html', {
        'profile': profile, 'form': form, 'account_form': account_form,
        'total_tasks': total_tasks, 'completed_tasks': completed_tasks, 'total_sessions': total_sessions
    })

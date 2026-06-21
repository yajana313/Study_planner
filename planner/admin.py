from django.contrib import admin
from .models import Subject, Task, StudySession, Goal, Note, UserProfile

@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ['name', 'user', 'color', 'total_tasks', 'progress_percent', 'created_at']
    list_filter = ['user', 'created_at']
    search_fields = ['name', 'user__username']

@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ['title', 'user', 'subject', 'priority', 'status', 'due_date', 'is_overdue']
    list_filter = ['priority', 'status', 'user', 'subject']
    search_fields = ['title', 'user__username']
    date_hierarchy = 'due_date'

@admin.register(StudySession)
class StudySessionAdmin(admin.ModelAdmin):
    list_display = ['title', 'user', 'subject', 'date', 'start_time', 'end_time', 'completed']
    list_filter = ['completed', 'user', 'subject']
    date_hierarchy = 'date'

@admin.register(Goal)
class GoalAdmin(admin.ModelAdmin):
    list_display = ['title', 'user', 'period', 'target_hours', 'achieved', 'deadline']
    list_filter = ['period', 'achieved', 'user']

@admin.register(Note)
class NoteAdmin(admin.ModelAdmin):
    list_display = ['title', 'user', 'subject', 'pinned', 'created_at']
    list_filter = ['pinned', 'user', 'subject']
    search_fields = ['title', 'content']

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'daily_goal_hours', 'study_streak', 'total_study_hours']

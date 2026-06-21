from django.test import TestCase
from django.contrib.auth.models import User
from django.core import mail
from django.urls import reverse

from .forms import RegisterForm, UserAccountForm
from .models import Task


class NameValidationTests(TestCase):
    def test_register_rejects_numbers_and_symbols_in_names(self):
        form = RegisterForm(data={
            'first_name': 'Seema1',
            'last_name': 'R@val',
            'username': 'seema123',
            'email': 'seema@example.com',
            'password1': 'StrongPass123!',
            'password2': 'StrongPass123!',
        })

        self.assertFalse(form.is_valid())
        self.assertIn('first_name', form.errors)
        self.assertIn('last_name', form.errors)

    def test_register_allows_alphabetic_names(self):
        form = RegisterForm(data={
            'first_name': 'Seema',
            'last_name': 'Raval',
            'username': 'seema123',
            'email': 'seema@example.com',
            'password1': 'StrongPass123!',
            'password2': 'StrongPass123!',
        })

        self.assertTrue(form.is_valid())

    def test_profile_edit_uses_same_name_validation(self):
        user = User.objects.create_user(username='seema123', password='StrongPass123!')
        form = UserAccountForm(data={
            'first_name': 'Seema#',
            'last_name': 'Raval2',
            'username': 'seema123',
            'email': 'seema@example.com',
        }, instance=user)

        self.assertFalse(form.is_valid())
        self.assertIn('first_name', form.errors)
        self.assertIn('last_name', form.errors)


class TaskEmailNotificationTests(TestCase):
    def test_completing_task_sends_email_to_user(self):
        user = User.objects.create_user(
            username='seema123',
            email='seema@example.com',
            password='StrongPass123!',
            first_name='Seema',
            last_name='Raval',
        )
        task = Task.objects.create(user=user, title='Finish assignment')
        self.client.force_login(user)

        response = self.client.get(reverse('task_toggle', args=[task.pk]))

        self.assertEqual(response.status_code, 302)
        task.refresh_from_db()
        self.assertEqual(task.status, 'completed')
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('Finish assignment', mail.outbox[0].subject)
        self.assertEqual(mail.outbox[0].to, ['seema@example.com'])

    def test_uncompleting_task_does_not_send_email(self):
        user = User.objects.create_user(
            username='seema123',
            email='seema@example.com',
            password='StrongPass123!',
        )
        task = Task.objects.create(user=user, title='Review notes', status='completed')
        self.client.force_login(user)

        self.client.get(reverse('task_toggle', args=[task.pk]))

        task.refresh_from_db()
        self.assertEqual(task.status, 'pending')
        self.assertEqual(len(mail.outbox), 0)

    def test_editing_task_to_completed_sends_email(self):
        user = User.objects.create_user(
            username='seema123',
            email='seema@example.com',
            password='StrongPass123!',
        )
        task = Task.objects.create(user=user, title='Submit project', estimated_hours=2)
        self.client.force_login(user)

        response = self.client.post(reverse('task_edit', args=[task.pk]), {
            'title': 'Submit project',
            'description': '',
            'subject': '',
            'priority': 'medium',
            'status': 'completed',
            'due_date': '',
            'due_time': '',
            'estimated_hours': '2',
        })

        self.assertEqual(response.status_code, 302)
        task.refresh_from_db()
        self.assertEqual(task.status, 'completed')
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('Submit project', mail.outbox[0].subject)

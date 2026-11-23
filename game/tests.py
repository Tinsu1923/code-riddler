from datetime import timedelta
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from accounts.models import Profile
from .models import Challenge, Riddle, Attempt, RiddleProgress, WeeklyChallenge
from .services import apply_action, start_attempt, normalize_answer


class GameTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.author = User.objects.create_user('author', password='safe-password')
        self.player = User.objects.create_user('player', password='safe-password')
        self.other = User.objects.create_user('other', password='safe-password')
        self.challenge = Challenge.objects.create(owner=self.author, title='Test loops', topic='loops', difficulty='easy')
        self.riddle = Riddle.objects.create(challenge=self.challenge, position=1, code='print(x)',
            question='What is x?', accepted_answers=['MAGICSECRET', 'hello world'], hint='HINTSECRET', explanation='EXPLANATIONSECRET')
        self.client.force_login(self.player)

    def make_attempt(self):
        return start_attempt(self.player, self.challenge)

    def slot(self):
        today = timezone.now().date()
        return WeeklyChallenge.objects.create(challenge=self.challenge, week_start=today - timedelta(days=today.weekday()))

    def test_anonymous_pages_protected(self):
        self.client.logout()
        for url in ['/profile/', '/challenges/', '/challenges/new/', '/weekly/']:
            self.assertEqual(self.client.get(url).status_code, 302)

    def test_profile_created_once_and_edit_cannot_change_identity(self):
        self.client.get('/profile/')
        self.client.get('/profile/')
        self.assertEqual(Profile.objects.filter(user=self.player).count(), 1)
        self.client.post('/profile/edit/', {'display_name': 'Ada', 'bio': '<script>alert(1)</script>',
            'favorite_language': 'Python', 'user': self.author.pk, 'firebase_uid': 'forged'})
        p = Profile.objects.get(user=self.player)
        self.assertEqual(p.display_name, 'Ada')
        self.assertIsNone(p.firebase_uid)
        response = self.client.get('/profile/')
        self.assertContains(response, '&lt;script&gt;')
        self.assertNotContains(response, '<script>alert(1)</script>')

    def test_normalize_answer(self):
        self.assertEqual(normalize_answer('  HeLLo   WORLD\n'), 'hello world')

    def test_start_idempotent(self):
        first = self.make_attempt()
        self.assertEqual(self.make_attempt().pk, first.pk)
        self.assertEqual(first.progress.count(), 1)

    def test_owner_cannot_play(self):
        with self.assertRaises(PermissionDenied):
            start_attempt(self.author, self.challenge)

    def test_no_answer_hint_or_explanation_leak_before_actions(self):
        attempt = self.make_attempt()
        for url in [f'/challenges/{self.challenge.pk}/', f'/attempts/{attempt.pk}/']:
            response = self.client.get(url)
            for secret in ['MAGICSECRET', 'HINTSECRET', 'EXPLANATIONSECRET']:
                self.assertNotContains(response, secret)

    def test_hint_wrong_answer_and_normalized_success(self):
        attempt = self.make_attempt()
        apply_action(self.player, attempt.pk, self.riddle.pk, 'hint')
        apply_action(self.player, attempt.pk, self.riddle.pk, 'hint')
        apply_action(self.player, attempt.pk, self.riddle.pk, 'answer', 'wrong')
        apply_action(self.player, attempt.pk, self.riddle.pk, 'answer', ' HeLLo    WORLD ')
        attempt.refresh_from_db()
        self.assertEqual(attempt.points, 65)
        self.assertIsNotNone(attempt.completed_at)
        self.assertContains(self.client.get(f'/attempts/{attempt.pk}/'), 'EXPLANATIONSECRET')

    def test_score_never_negative(self):
        attempt = self.make_attempt()
        for _ in range(12):
            apply_action(self.player, attempt.pk, self.riddle.pk, 'answer', 'wrong')
        apply_action(self.player, attempt.pk, self.riddle.pk, 'answer', 'MAGICSECRET')
        self.assertEqual(attempt.points, 0)

    def test_reveal_no_points_and_cannot_solve_afterwards(self):
        attempt = self.make_attempt()
        apply_action(self.player, attempt.pk, self.riddle.pk, 'reveal')
        apply_action(self.player, attempt.pk, self.riddle.pk, 'answer', 'MAGICSECRET')
        self.assertEqual(attempt.points, 0)
        self.assertEqual(attempt.progress.get().status, 'revealed')

    def test_repeat_correct_does_not_award_again(self):
        attempt = self.make_attempt()
        for _ in range(3):
            apply_action(self.player, attempt.pk, self.riddle.pk, 'answer', 'MAGICSECRET')
        self.assertEqual(attempt.points, 100)

    def test_sequential_and_stale_submission(self):
        second = Riddle.objects.create(challenge=self.challenge, position=2, code='print(2)', question='Output?', accepted_answers=['2'])
        attempt = self.make_attempt()
        with self.assertRaises(ValidationError):
            apply_action(self.player, attempt.pk, second.pk, 'answer', '2')
        apply_action(self.player, attempt.pk, self.riddle.pk, 'answer', 'MAGICSECRET')
        with self.assertRaises(ValidationError):
            apply_action(self.player, attempt.pk, self.riddle.pk, 'answer', 'MAGICSECRET')
        attempt.refresh_from_db()
        self.assertIsNone(attempt.completed_at)
        apply_action(self.player, attempt.pk, second.pk, 'answer', '2')
        attempt.refresh_from_db()
        self.assertIsNotNone(attempt.completed_at)
        self.assertEqual(attempt.points, 200)

    def test_empty_answer_and_unknown_action_dont_change_progress(self):
        attempt = self.make_attempt()
        for action, answer in [('answer', ' '), ('hack', '')]:
            with self.assertRaises(ValidationError):
                apply_action(self.player, attempt.pk, self.riddle.pk, action, answer)
        self.assertEqual(attempt.progress.get().wrong_answers, 0)

    def test_missing_hint_not_charged(self):
        self.riddle.hint = ''
        self.riddle.save()
        attempt = self.make_attempt()
        with self.assertRaises(ValidationError):
            apply_action(self.player, attempt.pk, self.riddle.pk, 'hint')
        self.assertFalse(attempt.progress.get().hint_used)

    def test_other_users_cannot_read_or_change_attempt(self):
        attempt = self.make_attempt()
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(f'/attempts/{attempt.pk}/').status_code, 404)
        self.assertEqual(self.client.post(f'/attempts/{attempt.pk}/action/', {'riddle_id': self.riddle.pk, 'action': 'reveal'}).status_code, 404)
        self.assertEqual(attempt.progress.get().status, 'pending')

    def test_delete_owner_only_and_post_only(self):
        url = f'/challenges/{self.challenge.pk}/delete/'
        self.assertEqual(self.client.post(url).status_code, 404)
        self.client.force_login(self.author)
        self.assertEqual(self.client.get(url).status_code, 405)
        self.client.post(url)
        self.challenge.refresh_from_db()
        self.assertTrue(self.challenge.archived)

    def test_archival_preserves_history_blocks_play(self):
        attempt = self.make_attempt()
        self.client.force_login(self.author)
        self.client.post(f'/challenges/{self.challenge.pk}/delete/')
        self.assertTrue(Attempt.objects.filter(pk=attempt.pk).exists())
        with self.assertRaises(ValidationError):
            apply_action(self.player, attempt.pk, self.riddle.pk, 'answer', 'MAGICSECRET')

    def test_browse_filters(self):
        self.assertContains(self.client.get('/challenges/?topic=loops&difficulty=easy'), 'Test loops')
        self.assertNotContains(self.client.get('/challenges/?topic=variables'), 'Test loops')

    def challenge_payload(self):
        return {'title': 'New challenge', 'description': '', 'topic': 'loops', 'difficulty': 'easy',
            'owner': self.author.pk, 'riddles-TOTAL_FORMS': '1', 'riddles-INITIAL_FORMS': '0',
            'riddles-MIN_NUM_FORMS': '1', 'riddles-MAX_NUM_FORMS': '10',
            'riddles-0-code': 'print(3)', 'riddles-0-question': 'What prints?',
            'riddles-0-answers': '3\nthree', 'riddles-0-hint': '', 'riddles-0-explanation': 'Three.'}

    def test_create_challenge_uses_logged_in_owner(self):
        response = self.client.post('/challenges/new/', self.challenge_payload())
        self.assertEqual(response.status_code, 302)
        challenge = Challenge.objects.get(title='New challenge')
        self.assertEqual(challenge.owner, self.player)
        self.assertEqual(challenge.riddles.get().accepted_answers, ['3', 'three'])

    def test_invalid_creation_is_atomic(self):
        data = self.challenge_payload()
        data['riddles-0-answers'] = ' '
        response = self.client.post('/challenges/new/', data)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Challenge.objects.filter(title='New challenge').exists())

    def test_too_many_riddles_rejected(self):
        data = self.challenge_payload()
        data['riddles-TOTAL_FORMS'] = '9999'
        self.assertEqual(self.client.post('/challenges/new/', data).status_code, 200)
        self.assertFalse(Challenge.objects.filter(title='New challenge').exists())

    def test_weekly_blocks_practice(self):
        slot = self.slot()
        with self.assertRaises(ValidationError):
            self.make_attempt()
        attempt = start_attempt(self.player, self.challenge, slot)
        self.assertEqual(attempt.pk, start_attempt(self.player, self.challenge, slot).pk)

    def test_weekly_rejects_prior_practice(self):
        self.make_attempt()
        with self.assertRaises(ValidationError):
            start_attempt(self.player, self.challenge, self.slot())

    def test_weekly_closed_and_future_entries_blocked(self):
        slot = self.slot()
        for offset in [-7, 7]:
            slot.week_start += timedelta(days=offset)
            with self.assertRaises(ValidationError):
                start_attempt(self.player, self.challenge, slot)
            slot.week_start -= timedelta(days=offset)

    def test_weekly_deadline_blocks_submissions(self):
        slot = self.slot()
        attempt = start_attempt(self.player, self.challenge, slot)
        slot.week_start -= timedelta(days=7)
        slot.save()
        with self.assertRaises(ValidationError):
            apply_action(self.player, attempt.pk, self.riddle.pk, 'answer', 'MAGICSECRET')

    def test_weekly_bonus_uses_server_clock(self):
        slot = self.slot()
        attempt = start_attempt(self.player, self.challenge, slot)
        finish = attempt.started_at + timedelta(seconds=25)
        with patch('game.services.timezone.now', return_value=finish):
            apply_action(self.player, attempt.pk, self.riddle.pk, 'answer', 'MAGICSECRET')
        attempt.refresh_from_db()
        self.assertEqual(attempt.speed_bonus, 48)
        self.assertEqual(attempt.points, 148)

    def test_no_bonus_for_reveal(self):
        slot = self.slot()
        attempt = start_attempt(self.player, self.challenge, slot)
        apply_action(self.player, attempt.pk, self.riddle.pk, 'reveal')
        attempt.refresh_from_db()
        self.assertEqual(attempt.speed_bonus, 0)

    def test_owner_can_archive_weekly_scheduled_challenge(self):
        self.slot()
        self.client.force_login(self.author)
        self.client.post(f'/challenges/{self.challenge.pk}/delete/')
        self.challenge.refresh_from_db()
        self.assertTrue(self.challenge.archived)

    def test_csrf_protects_mutations(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.player)
        self.assertEqual(client.post('/profile/edit/', {'display_name': 'forged'}).status_code, 403)
        self.assertEqual(client.post('/challenges/new/', self.challenge_payload()).status_code, 403)

    def test_profile_counts_unique_solved_not_revealed(self):
        attempt = self.make_attempt()
        apply_action(self.player, attempt.pk, self.riddle.pk, 'reveal')
        response = self.client.get('/profile/')
        self.assertEqual(response.context['solved'], 0)
        self.assertEqual(response.context['completed'], 1)
        self.assertEqual(response.context['points'], 0)

    def test_all_pages_render(self):
        attempt = self.make_attempt()
        for url in ['/profile/', '/profile/edit/', '/challenges/', '/challenges/new/', '/weekly/', f'/attempts/{attempt.pk}/', f'/challenges/{self.challenge.pk}/']:
            self.assertEqual(self.client.get(url).status_code, 200, url)
        self.client.force_login(self.author)
        self.assertContains(self.client.get(f'/challenges/{self.challenge.pk}/'), 'MAGICSECRET')

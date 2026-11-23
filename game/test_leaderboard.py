from datetime import date
from django.contrib.auth import get_user_model
from django.test import TestCase
from accounts.models import Profile
from .leaderboard import build_leaderboard
from .models import Attempt, Challenge, Riddle, RiddleProgress, WeeklyChallenge


class LeaderboardTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_user('author')
        self.a = User.objects.create_user('a', email='private@example.com')
        self.b = User.objects.create_user('b')
        Profile.objects.create(user=self.a, display_name='Ada')
        Profile.objects.create(user=self.b, display_name='Ben')
        self.challenge = Challenge.objects.create(owner=self.owner, title='Test', topic='loops', difficulty='easy')
        self.r1 = Riddle.objects.create(challenge=self.challenge, position=1, code='x', question='x?', accepted_answers=['x'])
        self.r2 = Riddle.objects.create(challenge=self.challenge, position=2, code='y', question='y?', accepted_answers=['y'])

    def attempt(self, user, points, weekly=None, bonus=0):
        a = Attempt.objects.create(user=user, challenge=self.challenge, weekly=weekly, speed_bonus=bonus)
        for riddle, score in zip([self.r1, self.r2], points):
            RiddleProgress.objects.create(attempt=a, riddle=riddle, points=score,
                status='solved' if score else 'revealed')
        return a

    def test_bonus_counted_once_equal_scores_not_deduplicated(self):
        self.attempt(self.a, [100, 100], bonus=40)
        with self.assertNumQueries(3):
            rows = build_leaderboard()
        self.assertEqual(rows[0]['points'], 240)
        self.assertEqual(rows[0]['solved'], 2)

    def test_rank_ties_and_zero_points(self):
        self.attempt(self.a, [100])
        self.attempt(self.b, [100])
        self.attempt(self.owner, [0])
        rows = build_leaderboard()
        self.assertEqual([r['rank'] for r in rows], [1, 1, 3])
        self.assertEqual([r['points'] for r in rows], [100, 100, 0])

    def test_weekly_and_practice_scores_count_but_solved_unique(self):
        self.attempt(self.a, [100, 100])
        slot = WeeklyChallenge.objects.create(challenge=self.challenge, week_start=date(2026, 11, 16))
        self.attempt(self.a, [65, 100], weekly=slot, bonus=40)
        row = build_leaderboard()[0]
        self.assertEqual(row['points'], 405)
        self.assertEqual(row['solved'], 2)

    def test_excludes_inactive_and_users_without_attempts(self):
        self.attempt(self.a, [100])
        self.attempt(self.b, [100])
        self.b.is_active = False
        self.b.save()
        self.assertEqual([r['user_id'] for r in build_leaderboard()], [self.a.pk])

    def test_archived_challenge_points_preserved(self):
        self.attempt(self.a, [100])
        self.challenge.archived = True
        self.challenge.save()
        self.assertEqual(build_leaderboard()[0]['points'], 100)

    def test_page_private_safe_and_matches_profile(self):
        self.attempt(self.a, [100, 65], bonus=20)
        self.assertEqual(self.client.get('/leaderboard/').status_code, 302)
        self.client.force_login(self.a)
        response = self.client.get('/leaderboard/')
        self.assertContains(response, 'Ada')
        self.assertContains(response, 'You')
        self.assertNotContains(response, 'private@example.com')
        self.assertEqual(response.context['rows'][0]['points'], self.client.get('/profile/').context['points'])
        self.assertEqual(self.client.post('/leaderboard/').status_code, 405)

    def test_empty_state(self):
        self.client.force_login(self.a)
        self.assertContains(self.client.get('/leaderboard/'), 'No attempts yet.')

    def test_name_is_escaped(self):
        Profile.objects.filter(user=self.a).update(display_name='<script>bad()</script>')
        self.attempt(self.a, [100])
        self.client.force_login(self.a)
        response = self.client.get('/leaderboard/')
        self.assertContains(response, '&lt;script&gt;')
        self.assertNotContains(response, '<script>bad()</script>')

    def test_missing_profile_has_safe_fallback(self):
        self.attempt(self.owner, [0])
        self.assertEqual(build_leaderboard()[0]['name'], f'Player #{self.owner.pk}')

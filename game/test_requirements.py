"""Tests that close gaps in the traceability matrix.

Written by the test engineer to check existing behavior against the PRD.
No application code was changed. Each test names the requirement it covers.
"""
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

from django.conf import settings
from django.contrib.admin.sites import AdminSite
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from .admin import ChallengeReportAdmin
from .models import Challenge, ChallengeReport, Riddle, RiddleProgress, WeeklyChallenge
from .services import apply_action, start_attempt


def riddle_payload(**overrides):
    riddle = {"code": "for i in range(3):\n    print(i)", "question": "Last value printed?",
              "accepted_answers": ["2"]}
    riddle.update(overrides)
    return riddle


@override_settings(CONTENT_SCREENING_ENABLED=False)
class RequirementGapTests(TestCase):
    def setUp(self):
        users = get_user_model().objects
        self.creator = users.create_user("creator")
        self.player = users.create_user("player")
        self.api = APIClient()
        self.api.force_authenticate(self.creator)

    def make_challenge(self, owner=None, topic="loops", riddles=1, title="Loops 101"):
        challenge = Challenge.objects.create(owner=owner or self.creator, title=title,
                                             topic=topic, difficulty="easy")
        for position in range(1, riddles + 1):
            Riddle.objects.create(challenge=challenge, position=position, code="print(1)",
                                  question="Output?", accepted_answers=["1"])
        return challenge

    def solve_all(self, user, challenge):
        attempt = start_attempt(user, challenge)
        for progress in attempt.progress.all():
            apply_action(user, attempt.pk, progress.riddle_id, "answer", "1")
        return attempt

    def post_challenge(self, riddles):
        payload = {"title": "Gap test", "topic": "loops", "difficulty": "easy", "riddles": riddles}
        return self.api.post("/api/challenges/", payload, format="json")

    # FR7: a challenge must contain at least one riddle.
    def test_fr7_challenge_with_zero_riddles_rejected(self):
        response = self.post_challenge([])
        self.assertEqual(response.status_code, 400)
        self.assertIn("riddles", response.data)
        self.assertFalse(Challenge.objects.exists())

    def test_fr7_web_form_requires_one_riddle(self):
        self.client.force_login(self.creator)
        response = self.client.post("/challenges/new/", {
            "title": "Empty", "description": "", "topic": "loops", "difficulty": "easy",
            "form-TOTAL_FORMS": "0", "form-INITIAL_FORMS": "0",
            "form-MIN_NUM_FORMS": "1", "form-MAX_NUM_FORMS": "10",
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Please submit at least 1 form")
        self.assertFalse(Challenge.objects.exists())

    # FR8: each riddle needs a code snippet, a question and accepted answers.
    def test_fr8_riddle_missing_code_or_question_rejected(self):
        for bad in (riddle_payload(code=""), riddle_payload(code="   \n  "),
                    riddle_payload(question=""), riddle_payload(accepted_answers=[])):
            with self.subTest(riddle=bad):
                self.assertEqual(self.post_challenge([bad]).status_code, 400)
        missing = riddle_payload()
        del missing["question"]
        self.assertEqual(self.post_challenge([missing]).status_code, 400)
        self.assertFalse(Challenge.objects.exists())

    # FR12: creators can list all the challenges they made (and FR14: Browse hides your own).
    def test_fr12_mine_filter_lists_only_own_challenges(self):
        own = self.make_challenge(title="Mine")
        other = self.make_challenge(owner=self.player, title="Theirs")
        mine = self.api.get("/api/challenges/?mine=1").data["results"]
        self.assertEqual([c["id"] for c in mine], [own.pk])
        browse = self.api.get("/api/challenges/").data["results"]
        self.assertEqual([c["id"] for c in browse], [other.pk])
        self.client.force_login(self.creator)
        page = self.client.get("/challenges/?mine=1")
        self.assertContains(page, "Mine")
        self.assertNotContains(page, "Theirs")

    # FR5: profile shows challenges created and badges, as well as points, solved and streak.
    def test_fr5_profile_shows_challenges_created_and_badges(self):
        self.make_challenge()
        self.make_challenge(title="Second")
        data = self.api.get("/api/profile/").data
        self.assertEqual(data["challenges_created"], 2)
        for key in ("points", "riddles_solved", "badges", "streak"):
            self.assertIn(key, data)

    # FR29: badges for achievements, such as solving ten loop riddles.
    def test_fr29_loop_solver_badge_after_ten_loop_riddles(self):
        loops = self.make_challenge(riddles=10)
        attempt = start_attempt(self.player, loops)
        progress = list(attempt.progress.all())
        for item in progress[:9]:
            apply_action(self.player, attempt.pk, item.riddle_id, "answer", "1")
        self.api.force_authenticate(self.player)
        self.assertEqual(self.api.get("/api/profile/").data["badges"], [])
        apply_action(self.player, attempt.pk, progress[9].riddle_id, "answer", "1")
        self.assertEqual(self.api.get("/api/profile/").data["badges"], ["Loop Solver"])

    def test_fr29_other_topics_do_not_count_toward_loop_badge(self):
        self.solve_all(self.player, self.make_challenge(topic="conditionals", riddles=10))
        self.api.force_authenticate(self.player)
        self.assertEqual(self.api.get("/api/profile/").data["badges"], [])

    # FR30: streak counts consecutive days and ends after a day with no solves.
    def test_fr30_streak_counts_consecutive_days_and_resets(self):
        attempt = self.solve_all(self.player, self.make_challenge(riddles=3))
        now = timezone.now()
        rows = list(attempt.progress.order_by("riddle__position"))
        self.api.force_authenticate(self.player)
        for days_ago, row in zip((0, 1, 2), rows):
            RiddleProgress.objects.filter(pk=row.pk).update(solved_at=now - timedelta(days=days_ago))
        self.assertEqual(self.api.get("/api/profile/").data["streak"], 3)
        # Leave a gap: solves 3, 4 and 5 days ago only.
        for days_ago, row in zip((3, 4, 5), rows):
            RiddleProgress.objects.filter(pk=row.pk).update(solved_at=now - timedelta(days=days_ago))
        self.assertEqual(self.api.get("/api/profile/").data["streak"], 0)

    # FR31: creator stats show attempts, solve rate and most-missed riddles.
    def test_fr31_creator_stats_numbers(self):
        challenge = self.make_challenge(riddles=2)
        riddle1, riddle2 = challenge.riddles.order_by("position")
        solver = self.player
        revealer = get_user_model().objects.create_user("revealer")
        attempt = start_attempt(solver, challenge)
        apply_action(solver, attempt.pk, riddle1.pk, "answer", "1")
        apply_action(solver, attempt.pk, riddle2.pk, "answer", "wrong")
        apply_action(solver, attempt.pk, riddle2.pk, "answer", "wrong")
        apply_action(solver, attempt.pk, riddle2.pk, "answer", "1")
        other = start_attempt(revealer, challenge)
        apply_action(revealer, other.pk, riddle1.pk, "reveal")
        apply_action(revealer, other.pk, riddle2.pk, "reveal")
        data = self.api.get(f"/api/challenges/{challenge.pk}/").data
        self.assertEqual(data["creator_stats"], {"attempts": 2, "solve_rate": 50.0})
        missed = {r["position"]: r["wrong_submissions"] for r in data["riddles"]}
        self.assertEqual(missed, {1: 0, 2: 2})
        self.client.force_login(self.creator)
        self.assertContains(self.client.get(f"/challenges/{challenge.pk}/"), "2 attempts · 50.0% solve rate")

    # FR35: an admin can review reports and remove challenges.
    def test_fr35_admin_remove_archives_challenge_and_resolves_report(self):
        challenge = self.make_challenge()
        report = ChallengeReport.objects.create(challenge=challenge, reporter=self.player, reason="offensive")
        admin = ChallengeReportAdmin(ChallengeReport, AdminSite())
        admin.remove_reported_challenges(None, ChallengeReport.objects.filter(pk=report.pk))
        challenge.refresh_from_db()
        report.refresh_from_db()
        self.assertTrue(challenge.archived)
        self.assertIsNotNone(report.resolved_at)
        self.api.force_authenticate(self.player)
        self.assertEqual(self.api.get(f"/api/challenges/{challenge.pk}/").status_code, 404)

    def test_fr35_admin_dismiss_keeps_challenge(self):
        challenge = self.make_challenge()
        report = ChallengeReport.objects.create(challenge=challenge, reporter=self.player, reason="incorrect")
        ChallengeReportAdmin(ChallengeReport, AdminSite()).dismiss_reports(
            None, ChallengeReport.objects.filter(pk=report.pk))
        challenge.refresh_from_db()
        report.refresh_from_db()
        self.assertFalse(challenge.archived)
        self.assertIsNotNone(report.resolved_at)

    def test_fr35_only_staff_reach_admin_review(self):
        self.client.force_login(self.player)
        response = self.client.get("/admin/game/challengereport/")
        self.assertEqual(response.status_code, 302)
        staff = get_user_model().objects.create_superuser("admin", password="safe-password")
        self.client.force_login(staff)
        self.assertEqual(self.client.get("/admin/game/challengereport/").status_code, 200)

    # FR23: the current week's featured challenge is the one shown.
    def test_fr23_weekly_shows_this_weeks_challenge_only(self):
        today = timezone.now().date()
        monday = today - timedelta(days=today.weekday())
        last_week = self.make_challenge(title="Last week")
        this_week = self.make_challenge(title="This week")
        WeeklyChallenge.objects.create(challenge=last_week, week_start=monday - timedelta(days=7))
        self.api.force_authenticate(self.player)
        self.assertIsNone(self.api.get("/api/weekly/").data["weekly"])
        WeeklyChallenge.objects.create(challenge=this_week, week_start=monday)
        weekly = self.api.get("/api/weekly/").data["weekly"]
        self.assertEqual(weekly["challenge"]["id"], this_week.pk)
        self.assertEqual(weekly["closes_on"], monday + timedelta(days=7))

    # FR3: sign out is available from every signed-in page.
    def test_fr3_sign_out_in_nav_on_every_page(self):
        challenge = self.make_challenge(owner=self.player)
        self.client.force_login(self.creator)
        attempt = start_attempt(self.creator, challenge)
        for url in ("/profile/", "/challenges/", "/challenges/new/", "/weekly/", "/leaderboard/",
                    f"/challenges/{challenge.pk}/", f"/attempts/{attempt.pk}/"):
            with self.subTest(url=url):
                self.assertContains(self.client.get(url), 'action="/logout/" method="post"')

    # FR10: code keeps its spacing and is styled with a monospace font.
    def test_fr10_code_rendered_in_pre_with_monospace_style(self):
        challenge = Challenge.objects.create(owner=self.creator, title="Spacing", topic="loops", difficulty="easy")
        Riddle.objects.create(challenge=challenge, position=1, code="if x:\n    print(x)",
                              question="Output?", accepted_answers=["1"])
        self.client.force_login(self.player)
        attempt = start_attempt(self.player, challenge)
        self.assertContains(self.client.get(f"/attempts/{attempt.pk}/"),
                            '<pre class="puzzle-code">if x:\n    print(x)</pre>', html=False)
        css = (Path(settings.BASE_DIR) / "static" / "app.css").read_text()
        self.assertIn("pre,.code-input{font-family:Consolas,monospace", css)

    # FR32: display names are screened before they are saved (Google API mocked).
    @override_settings(CONTENT_SCREENING_ENABLED=True)
    def test_fr32_display_name_screened(self):
        with patch("game.moderation.detect_categories", return_value=["Insult"]):
            response = self.api.patch("/api/profile/", {"display_name": "rude name"}, format="json")
        self.assertEqual(response.status_code, 422)
        self.assertNotEqual(self.api.get("/api/profile/").data["display_name"], "rude name")

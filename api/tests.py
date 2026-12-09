from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from game.models import Attempt, Challenge, ChallengeReport, ContentFlag, WeeklyChallenge
from game.services import start_attempt


@override_settings(CONTENT_SCREENING_ENABLED=False)
class APITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        users = get_user_model().objects
        self.creator = users.create_user("creator")
        self.player = users.create_user("player")
        self.client.force_authenticate(self.creator)
        self.payload = {
            "title": "Loop practice", "topic": "loops", "difficulty": "easy",
            "riddles": [
                {"code": "    print(2)\n", "question": "Output?", "accepted_answers": ["two"],
                 "hint": "Count up to it.", "explanation": "It prints two."},
                {"code": "print(3)", "question": "Output?", "accepted_answers": ["three"]},
            ],
        }

    def create_challenge(self):
        result = self.client.post("/api/challenges/", self.payload, format="json")
        self.assertEqual(result.status_code, 201, result.data)
        return result.data["id"]

    @override_settings(FIREBASE_CHECK_REVOKED=True)
    def test_firebase_bearer_reuses_profile(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get("/api/profile/").status_code, 401)
        with patch("api.authentication.get_firebase_app"), patch(
            "api.authentication.auth.verify_id_token",
            return_value={"uid": "fixture-user", "name": "Fixture"},
        ) as verify:
            headers = {"HTTP_AUTHORIZATION": "Bearer fixture-token"}
            first = self.client.get("/api/profile/", **headers)
            self.assertEqual(first.status_code, 200)
            self.assertEqual(first.data["display_name"], "Fixture")
            self.assertEqual(self.client.get("/api/profile/", **headers).data["id"], first.data["id"])
            self.assertTrue(verify.call_args.kwargs["check_revoked"])

    def test_preview_edit_and_solve_keep_attempt_snapshot(self):
        preview = self.client.post("/api/challenges/preview/", self.payload, format="json")
        self.assertEqual(preview.status_code, 200)
        self.assertEqual(Challenge.objects.count(), 0)
        pk = self.create_challenge()
        self.client.force_authenticate(self.player)
        self.assertNotIn("riddles", self.client.get(f"/api/challenges/{pk}/").data)
        attempt = self.client.post(f"/api/challenges/{pk}/start/").data
        riddle = attempt["current_riddle"]
        self.assertEqual(riddle["code"], "    print(2)\n")
        self.assertNotIn("accepted_answers", riddle)
        self.assertIsNone(riddle["hint"])
        self.assertEqual(self.client.put(f"/api/challenges/{pk}/", self.payload, format="json").status_code, 404)
        self.assertEqual(self.client.delete(f"/api/challenges/{pk}/").status_code, 404)
        self.client.force_authenticate(self.creator)
        self.assertEqual(self.client.get(f'/api/attempts/{attempt["id"]}/').status_code, 404)
        self.payload["riddles"][0]["accepted_answers"] = ["new answer"]
        self.assertEqual(self.client.put(f"/api/challenges/{pk}/", self.payload, format="json").status_code, 200)
        self.client.force_authenticate(self.player)
        path = f'/api/attempts/{attempt["id"]}/action/'
        hint = self.client.post(path, {"action": "hint", "riddle_id": riddle["id"]}, format="json")
        self.assertEqual(hint.data["outcome"]["hint"], "Count up to it.")
        solve = self.client.post(path, {"action": "answer", "riddle_id": riddle["id"], "answer": " TWO "}, format="json")
        self.assertEqual(solve.data["outcome"]["status"], "solved")
        self.assertEqual(solve.data["attempt"]["points"], 75)
        next_riddle = solve.data["attempt"]["current_riddle"]["id"]
        reveal = self.client.post(path, {"action": "reveal", "riddle_id": next_riddle}, format="json")
        self.assertTrue(reveal.data["attempt"]["completed"])
        self.assertEqual(reveal.data["outcome"]["accepted_answers"], ["three"])
        self.assertEqual(self.client.get("/api/profile/").data["streak"], 1)
        self.assertEqual(self.client.get("/api/leaderboard/").data["results"][0]["points"], 75)

    @override_settings(CONTENT_SCREENING_ENABLED=True)
    def test_flag_blocks_publish_until_approved_and_owner_requests_review(self):
        with patch("game.moderation.detect_categories", return_value=["Profanity"]):
            response = self.client.post("/api/challenges/", self.payload, format="json")
            self.assertEqual(response.status_code, 422)
            self.assertFalse(Challenge.objects.exists())
            flag = ContentFlag.objects.get()
            self.client.force_authenticate(self.player)
            self.assertEqual(self.client.post(f"/api/flags/{flag.pk}/review/").status_code, 404)
            self.client.force_authenticate(self.creator)
            self.assertEqual(self.client.post(f"/api/flags/{flag.pk}/review/").data["status"], "requested")
            flag.status = "approved"
            flag.save(update_fields=["status"])
            self.create_challenge()
            self.payload["title"] = "Edited text"
            self.assertEqual(self.client.post("/api/challenges/", self.payload, format="json").status_code, 422)

    def test_report_is_idempotent(self):
        pk = self.create_challenge()
        self.client.force_authenticate(self.player)
        path = f"/api/challenges/{pk}/report/"
        self.assertEqual(self.client.post(path, {"reason": "incorrect"}, format="json").status_code, 201)
        self.assertEqual(self.client.post(path, {"reason": "incorrect"}, format="json").status_code, 200)
        self.assertEqual(ChallengeReport.objects.count(), 1)

    def test_weekly_snapshot_and_leaderboard_scope(self):
        pk = self.create_challenge()
        challenge = Challenge.objects.get(pk=pk)
        now = timezone.now()
        slot = WeeklyChallenge.objects.create(
            challenge=challenge, week_start=now.date() - timezone.timedelta(days=now.weekday())
        )
        first = start_attempt(self.player, challenge, slot)
        self.payload["riddles"][0]["accepted_answers"] = ["edited"]
        self.assertEqual(self.client.put(f"/api/challenges/{pk}/", self.payload, format="json").status_code, 200)
        other = get_user_model().objects.create_user("other")
        second = start_attempt(other, challenge, slot)
        self.assertEqual(first.progress.first().riddle_id, second.progress.first().riddle_id)
        Attempt.objects.filter(pk=first.pk).update(completed_at=now, speed_bonus=23)
        self.assertEqual(self.client.get("/api/leaderboard/").data["results"], [])
        rows = self.client.get(f"/api/weekly/{slot.pk}/leaderboard/").data["results"]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["points"], 23)


@override_settings(CONTENT_SCREENING_ENABLED=False, FIREBASE_CHECK_REVOKED=False)
class LocalTokenCheckTests(TestCase):
    """FIREBASE_CHECK_REVOKED=false skips the Admin revocation lookup for a keyless local demo."""

    @patch("api.authentication.get_firebase_app")
    @patch("api.authentication.auth.verify_id_token")
    def test_revocation_lookup_can_be_disabled(self, verify, app):
        verify.return_value = {"uid": "local-demo-uid", "email": "demo@example.com"}
        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION="Bearer token")
        self.assertEqual(client.get("/api/profile/").status_code, 200)
        self.assertFalse(verify.call_args.kwargs["check_revoked"])

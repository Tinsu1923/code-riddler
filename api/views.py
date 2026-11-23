from datetime import timedelta

from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Sum
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.parsers import JSONParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.renderers import JSONRenderer
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import profile_for
from game.authoring import save_challenge
from game.engagement import creator_stats, engagement_for
from game.leaderboard import build_leaderboard
from game.models import Attempt, Challenge, ChallengeReport, ContentFlag, RiddleProgress, WeeklyChallenge
from game.moderation import ScreeningUnavailable, SubmissionFlagged, request_review, screen_text
from game.services import apply_action, start_attempt, week_is_open

from .authentication import FirebaseAuthentication
from .serializers import ActionInput, ChallengeInput, ProfileInput, ReportInput


class GameAPI(APIView):
    authentication_classes = (FirebaseAuthentication,)
    permission_classes = (IsAuthenticated,)
    parser_classes = (JSONParser,)
    renderer_classes = (JSONRenderer,)

    def finalize_response(self, request, response, *args, **kwargs):
        response = super().finalize_response(request, response, *args, **kwargs)
        response["Cache-Control"] = "private, no-store"
        return response

    def handle_exception(self, exc):
        if isinstance(exc, SubmissionFlagged):
            return Response({
                "detail": str(exc), "flag_id": exc.flag.pk,
                "categories": exc.flag.categories, "status": exc.flag.status,
            }, status=422)
        if isinstance(exc, ScreeningUnavailable):
            return Response({"detail": str(exc)}, status=503)
        if isinstance(exc, ValidationError):
            return Response({"detail": "; ".join(exc.messages)}, status=400)
        return super().handle_exception(exc)


def challenge_data(challenge, user):
    return {
        "id": challenge.pk, "title": challenge.title, "description": challenge.description,
        "topic": challenge.topic, "difficulty": challenge.difficulty,
        "is_owner": challenge.owner_id == user.pk,
    }


def riddle_data(riddle):
    return {"id": riddle.pk, "position": riddle.position, "code": riddle.code, "question": riddle.question}


def owned_riddle_data(riddle):
    return {**riddle_data(riddle), "accepted_answers": riddle.accepted_answers,
            "hint": riddle.hint, "explanation": riddle.explanation}


def attempt_data(attempt):
    closed = attempt.challenge.archived or bool(attempt.weekly and not week_is_open(attempt.weekly))
    pending = None if closed or attempt.completed_at else attempt.progress.select_related("riddle").filter(status="pending").first()
    current = None
    if pending:
        current = {**riddle_data(pending.riddle), "has_hint": bool(pending.riddle.hint),
                   "hint": pending.riddle.hint if pending.hint_used else None,
                   "wrong_answers": pending.wrong_answers}
    return {"id": attempt.pk, "challenge_id": attempt.challenge_id, "weekly_id": attempt.weekly_id,
            "points": attempt.points, "completed": bool(attempt.completed_at), "closed": closed,
            "current_riddle": current}


class ProfileView(GameAPI):
    def get(self, request):
        profile = profile_for(request.user)
        attempts = Attempt.objects.filter(user=request.user)
        progress = RiddleProgress.objects.filter(attempt__user=request.user)
        total = progress.aggregate(total=Sum("points", default=0))["total"]
        bonus = attempts.aggregate(total=Sum("speed_bonus", default=0))["total"]
        return Response({
            "id": request.user.pk, **ProfileInput(profile).data,
            "points": total + bonus, "riddles_solved": progress.filter(status="solved").values("riddle_id").distinct().count(),
            "challenges_created": Challenge.objects.filter(owner=request.user, archived=False).count(),
            **engagement_for(request.user),
        })

    def patch(self, request):
        profile = profile_for(request.user)
        serializer = ProfileInput(profile, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        fields = {key: serializer.validated_data.get(key, getattr(profile, key)) for key in ProfileInput.Meta.fields}
        screen_text(request.user, "profile", fields)
        serializer.save()
        return self.get(request)


class ChallengesView(GameAPI):
    def get(self, request):
        challenges = Challenge.objects.filter(archived=False).order_by("-created_at", "-pk")
        if request.query_params.get("mine") == "1":
            challenges = challenges.filter(owner=request.user)
        else:
            challenges = challenges.exclude(owner=request.user)
        for field in ("topic", "difficulty"):
            if value := request.query_params.get(field):
                challenges = challenges.filter(**{field: value})
        page = Paginator(challenges, 24).get_page(request.query_params.get("page"))
        return Response({"results": [challenge_data(c, request.user) for c in page],
                         "count": page.paginator.count, "page": page.number, "pages": page.paginator.num_pages})

    def post(self, request):
        serializer = ChallengeInput(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        riddles = data.pop("riddles")
        challenge = save_challenge(request.user, data, riddles)
        return Response(challenge_data(challenge, request.user), status=201)


class PreviewView(GameAPI):
    def post(self, request):
        serializer = ChallengeInput(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(serializer.validated_data)


class ChallengeView(GameAPI):
    def get(self, request, pk):
        challenge = get_object_or_404(Challenge, pk=pk, archived=False)
        data = challenge_data(challenge, request.user)
        data["riddle_count"] = challenge.riddles.filter(active=True).count()
        if data["is_owner"]:
            stats = creator_stats(challenge)
            data["riddles"] = [
                {**owned_riddle_data(r), "wrong_submissions": r.wrong_count, "solves": r.solved_count}
                for r in stats["riddles"]
            ]
            data["riddles"].sort(key=lambda r: r["position"])
            data["creator_stats"] = {"attempts": stats["attempts"], "solve_rate": stats["solve_rate"]}
        return Response(data)

    def put(self, request, pk):
        get_object_or_404(Challenge, pk=pk, owner=request.user, archived=False)
        serializer = ChallengeInput(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        riddles = data.pop("riddles")
        save_challenge(request.user, data, riddles, pk)
        return self.get(request, pk)

    @transaction.atomic
    def delete(self, request, pk):
        challenge = get_object_or_404(Challenge.objects.select_for_update(), pk=pk, owner=request.user, archived=False)
        challenge.archived = True
        challenge.save(update_fields=["archived"])
        return Response(status=204)


class StartView(GameAPI):
    def post(self, request, pk):
        challenge = get_object_or_404(Challenge, pk=pk, archived=False)
        return Response(attempt_data(start_attempt(request.user, challenge)))


class AttemptView(GameAPI):
    def get(self, request, pk):
        attempt = get_object_or_404(Attempt.objects.select_related("challenge", "weekly"), pk=pk, user=request.user)
        return Response(attempt_data(attempt))


class ActionView(GameAPI):
    @transaction.atomic
    def post(self, request, pk):
        attempt = get_object_or_404(Attempt.objects.select_for_update(), pk=pk, user=request.user)
        serializer = ActionInput(data=request.data)
        serializer.is_valid(raise_exception=True)
        action = serializer.validated_data
        if attempt.completed_at:
            return Response({"detail": "This attempt is already complete."}, status=409)
        feedback = apply_action(request.user, pk, **action)
        attempt.refresh_from_db()
        record = attempt.progress.select_related("riddle").get(riddle_id=action["riddle_id"])
        outcome = {"feedback": feedback, "status": record.status}
        if record.status == "pending" and action["action"] == "hint":
            outcome["hint"] = record.riddle.hint
        elif record.status in ("solved", "revealed"):
            outcome["explanation"] = record.riddle.explanation
            if record.status == "revealed":
                outcome["accepted_answers"] = record.riddle.accepted_answers
        return Response({"outcome": outcome, "attempt": attempt_data(attempt)})


class ReportView(GameAPI):
    def post(self, request, pk):
        challenge = get_object_or_404(Challenge, pk=pk, archived=False)
        serializer = ReportInput(data=request.data)
        serializer.is_valid(raise_exception=True)
        report, created = ChallengeReport.objects.get_or_create(
            challenge=challenge, reporter=request.user, defaults=serializer.validated_data,
        )
        return Response({"id": report.pk}, status=201 if created else 200)


class FlagsView(GameAPI):
    def get(self, request):
        return Response({"results": list(ContentFlag.objects.filter(user=request.user).order_by("-pk")
                                         .values("id", "status", "categories", "created_at"))})


class ReviewView(GameAPI):
    def post(self, request, pk):
        flag = get_object_or_404(ContentFlag, pk=pk, user=request.user)
        request_review(request.user, pk)
        flag.refresh_from_db()
        return Response({"id": pk, "status": flag.status})


class WeeklyView(GameAPI):
    def get(self, request):
        now = timezone.now().date()
        slot = WeeklyChallenge.objects.select_related("challenge").filter(
            week_start=now - timedelta(days=now.weekday()), challenge__archived=False,
        ).first()
        return Response({"weekly": None if slot is None else {
            "id": slot.pk, "challenge": challenge_data(slot.challenge, request.user),
            "starts_on": slot.week_start, "closes_on": slot.week_start + timedelta(days=7),
        }})


class WeeklyStartView(GameAPI):
    def post(self, request, pk):
        slot = get_object_or_404(WeeklyChallenge.objects.select_related("challenge"), pk=pk, challenge__archived=False)
        return Response(attempt_data(start_attempt(request.user, slot.challenge, slot)))


class LeaderboardView(GameAPI):
    def get(self, request, pk=None):
        if pk is not None:
            get_object_or_404(WeeklyChallenge, pk=pk)
        rows = build_leaderboard("practice" if pk is None else pk)
        return Response({"results": [
            {key: row[key] for key in ("rank", "name", "points", "solved")} |
            {"is_you": row["user_id"] == request.user.pk}
            for row in rows
        ]})

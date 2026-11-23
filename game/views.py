from datetime import timedelta
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from .forms import ChallengeForm, RiddleFormSet
from .models import Attempt, Challenge, Riddle, WeeklyChallenge, TOPICS, DIFFICULTIES
from .authoring import save_challenge
from .engagement import creator_stats
from .moderation import ScreeningUnavailable, SubmissionFlagged, request_review
from .models import ChallengeReport
from .services import apply_action, start_attempt, week_is_open


def home(request):
    return redirect("profile" if request.user.is_authenticated else "login")


@login_required
def browse(request):
    challenges = Challenge.objects.filter(archived=False).select_related("owner__profile").annotate(riddle_count=Count("riddles", filter=Q(riddles__active=True))).order_by("-created_at", "-pk")
    if request.GET.get("mine") == "1":
        challenges = challenges.filter(owner=request.user)
    else:
        challenges = challenges.exclude(owner=request.user)
    topic, difficulty = request.GET.get("topic", ""), request.GET.get("difficulty", "")
    if topic:
        challenges = challenges.filter(topic=topic)
    if difficulty:
        challenges = challenges.filter(difficulty=difficulty)
    return render(request, "game/browse.html", {"page": Paginator(challenges, 12).get_page(request.GET.get("page")),
        "topics": TOPICS, "difficulties": DIFFICULTIES, "topic": topic, "difficulty": difficulty})


@login_required
def create_challenge(request, pk=None):
    challenge = get_object_or_404(Challenge, pk=pk, owner=request.user, archived=False) if pk else None
    initial = [{
        "code": r.code, "question": r.question, "answers": "\n".join(r.accepted_answers),
        "hint": r.hint, "explanation": r.explanation,
    } for r in challenge.riddles.filter(active=True)] if challenge else []
    data = request.POST if request.method == "POST" else None
    form = ChallengeForm(data, instance=challenge)
    riddles = RiddleFormSet(data, initial=initial, prefix="riddles")
    if form.is_valid() and riddles.is_valid():
        entries = [{
            "code": item["code"], "question": item["question"], "accepted_answers": item["answers"],
            "hint": item["hint"], "explanation": item["explanation"],
        } for item in riddles.cleaned_data if item and not item.get("DELETE")]
        if request.POST.get("intent") == "preview":
            return render(request, "game/create.html", {
                "form": form, "riddles": riddles, "preview": entries, "editing": bool(pk),
            })
        try:
            saved = save_challenge(request.user, form.cleaned_data, entries, pk)
        except SubmissionFlagged as exc:
            return render(request, "game/flagged.html", {"flag": exc.flag}, status=422)
        except ScreeningUnavailable as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(request, "Your challenge is published.")
            return redirect("challenge_detail", pk=saved.pk)
    return render(request, "game/create.html", {"form": form, "riddles": riddles, "editing": bool(pk)})


@login_required
@require_POST
def review_flag(request, pk):
    if not request_review(request.user, pk):
        messages.error(request, "This flag is already reviewed or unavailable.")
    else:
        messages.success(request, "Review requested. Resubmit the same text once approved.")
    return redirect("profile")


@login_required
@require_POST
def report_challenge(request, pk):
    challenge = get_object_or_404(Challenge, pk=pk, archived=False)
    reason = request.POST.get("reason")
    details = request.POST.get("details", "").strip()
    if reason not in {"offensive", "incorrect"} or len(details) > 1000:
        messages.error(request, "Choose a valid reason and use at most 1,000 characters.")
    else:
        _, created = ChallengeReport.objects.get_or_create(
            challenge=challenge, reporter=request.user, defaults={"reason": reason, "details": details},
        )
        messages.success(request, "Report sent." if created else "You already reported this challenge.")
    return redirect("challenge_detail", pk=pk)


@login_required
def challenge_detail(request, pk):
    challenge = get_object_or_404(Challenge.objects.select_related("owner__profile"), pk=pk, archived=False)
    owner = challenge.owner_id == request.user.pk
    stats = creator_stats(challenge) if owner else None
    today = timezone.now().date()
    active_weekly = challenge.weekly_slots.filter(week_start__lte=today, week_start__gt=today - timedelta(days=7)).first()
    return render(request, "game/detail.html", {"challenge": challenge, "owner": owner, "stats": stats,
        "active_weekly": active_weekly, "riddle_count": challenge.riddles.filter(active=True).count()})


@login_required
@require_POST
def start(request, pk):
    challenge = get_object_or_404(Challenge, pk=pk, archived=False)
    try:
        attempt = start_attempt(request.user, challenge)
    except ValidationError as exc:
        messages.error(request, exc.messages[0])
        return redirect("challenge_detail", pk=pk)
    return redirect("solve", pk=attempt.pk)


@login_required
@require_POST
@transaction.atomic
def delete_challenge(request, pk):
    challenge = get_object_or_404(Challenge.objects.select_for_update(), pk=pk, owner=request.user, archived=False)
    challenge.archived = True
    challenge.save(update_fields=["archived"])
    messages.success(request, "Challenge removed. Existing history is preserved.")
    return redirect("profile")


@login_required
def solve(request, pk):
    attempt = get_object_or_404(Attempt.objects.select_related("challenge", "weekly"), pk=pk, user=request.user)
    current = attempt.progress.select_related("riddle").filter(status="pending").first()
    closed = attempt.challenge.archived or bool(attempt.weekly and not week_is_open(attempt.weekly))
    return render(request, "game/solve.html", {"attempt": attempt, "current": current,
        "results": attempt.progress.select_related("riddle") if attempt.completed_at else [],
        "closed": closed, "count": attempt.progress.count()})


@login_required
@require_POST
def action(request, pk):
    # Resolve ownership before the service, so another player's ID returns 404.
    get_object_or_404(Attempt, pk=pk, user=request.user)
    try:
        riddle_id = int(request.POST.get("riddle_id", ""))
        feedback = apply_action(request.user, pk, riddle_id, request.POST.get("action"), request.POST.get("answer", ""))
        messages.info(request, feedback)
    except (ValueError, ValidationError) as exc:
        messages.error(request, exc.messages[0] if isinstance(exc, ValidationError) else "Invalid riddle.")
    return redirect("solve", pk=pk)


@login_required
def weekly(request):
    today = timezone.now().date()
    slot = WeeklyChallenge.objects.select_related("challenge").filter(
        week_start=today - timedelta(days=today.weekday()), challenge__archived=False).first()
    attempt = Attempt.objects.filter(user=request.user, weekly=slot).first() if slot else None
    return render(request, "game/weekly.html", {"slot": slot, "attempt": attempt,
        "ends": slot.week_start + timedelta(days=7) if slot else None})


@login_required
@require_POST
def start_weekly(request, pk):
    slot = get_object_or_404(WeeklyChallenge.objects.select_related("challenge"), pk=pk)
    try:
        attempt = start_attempt(request.user, slot.challenge, slot)
    except ValidationError as exc:
        messages.error(request, exc.messages[0])
        return redirect("weekly")
    return redirect("solve", pk=attempt.pk)

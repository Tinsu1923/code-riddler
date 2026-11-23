from datetime import timedelta
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone
from .models import Attempt, Challenge, RiddleProgress


def normalize_answer(value):
    """Ignore case, leading/trailing whitespace and repeated internal whitespace."""
    return " ".join(value.split()).casefold()


def week_is_open(weekly):
    today = timezone.now().date()
    return weekly.week_start <= today < weekly.week_start + timedelta(days=7)


@transaction.atomic
def start_attempt(user, challenge, weekly=None):
    # Lock before checking archive status so a simultaneous deletion cannot sneak through.
    challenge = Challenge.objects.select_for_update().get(pk=challenge.pk)
    if challenge.archived:
        raise ValidationError("This challenge has been removed.")
    if challenge.owner_id == user.pk:
        raise PermissionDenied("You can preview your own challenge, but cannot earn points from it.")
    if weekly is None:
        today = timezone.now().date()
        if challenge.weekly_slots.filter(week_start__lte=today, week_start__gt=today - timedelta(days=7)).exists():
            raise ValidationError("Enter this week's event instead of starting a practice attempt.")
    if weekly and (weekly.challenge_id != challenge.pk or not week_is_open(weekly)):
        raise ValidationError("This weekly challenge is closed.")
    riddles = list(challenge.riddles.filter(active=True))
    if weekly:
        frozen = list(weekly.riddles.all())
        if frozen:
            riddles = frozen
        else:
            # Existing tournament attempts predate the weekly snapshot field.
            first = Attempt.objects.filter(weekly=weekly).order_by("pk").first()
            if first:
                riddles = [item.riddle for item in first.progress.select_related("riddle")]
            weekly.riddles.set(riddles)
    if not riddles:
        raise ValidationError("This challenge has no riddles.")
    # Prior practice exposes answers; do not permit a later scored weekly entry.
    if weekly and Attempt.objects.filter(user=user, challenge=challenge).exclude(weekly=weekly).exists():
        raise ValidationError("You have already practiced this challenge, so you cannot enter its weekly event.")
    attempt, created = Attempt.objects.get_or_create(user=user, challenge=challenge, weekly=weekly)
    if created:
        RiddleProgress.objects.bulk_create([RiddleProgress(attempt=attempt, riddle=r) for r in riddles])
    return attempt


@transaction.atomic
def apply_action(user, attempt_id, riddle_id, action, answer=""):
    attempt = Attempt.objects.select_for_update().get(pk=attempt_id, user=user)
    if attempt.challenge.archived:
        raise ValidationError("This challenge has been removed.")
    if attempt.weekly and not week_is_open(attempt.weekly):
        raise ValidationError("The weekly entry window has ended.")
    if attempt.completed_at:
        return "This attempt is already complete."
    progress = attempt.progress.select_related("riddle").filter(status="pending").first()
    if not progress or progress.riddle_id != riddle_id:
        raise ValidationError("That riddle is no longer current. Please use the current page.")
    riddle = progress.riddle
    if action == "hint":
        if not riddle.hint:
            raise ValidationError("This riddle has no hint.")
        progress.hint_used = True
        feedback = "Hint: " + riddle.hint
    elif action == "reveal":
        progress.status = "revealed"
        feedback = "Revealed: " + " / ".join(riddle.accepted_answers) + ". " + riddle.explanation
    elif action == "answer":
        if not isinstance(answer, str) or not answer.strip() or len(answer) > 5000:
            raise ValidationError("Enter an answer of 1–5000 characters.")
        correct = normalize_answer(answer) in {normalize_answer(a) for a in riddle.accepted_answers}
        if correct:
            progress.status = "solved"
            progress.solved_at = timezone.now()
            progress.points = max(0, 100 - 10 * progress.wrong_answers - 25 * progress.hint_used)
            feedback = "Correct! " + riddle.explanation
        else:
            progress.wrong_answers += 1
            feedback = "Not quite. Try again (−10 potential points)."
    else:
        raise ValidationError("Unknown action.")
    progress.save()
    if not attempt.progress.filter(status="pending").exists():
        attempt.completed_at = timezone.now()
        if attempt.weekly and not attempt.progress.filter(status="revealed").exists():
            attempt.speed_bonus = max(0, 50 - attempt.elapsed_seconds // 10)
        attempt.save(update_fields=["completed_at", "speed_bonus"])
    return feedback

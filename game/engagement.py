from datetime import timedelta

from django.db.models import Count, Q, Sum
from django.utils import timezone

from .models import RiddleProgress


def engagement_for(user):
    solved = RiddleProgress.objects.filter(attempt__user=user, status="solved")
    loop_count = solved.filter(riddle__challenge__topic="loops").values("riddle_id").distinct().count()
    days = {timestamp.date() for timestamp in solved.exclude(solved_at=None).values_list("solved_at", flat=True)}
    day = timezone.now().date()
    if day not in days:
        day -= timedelta(days=1)
    streak = 0
    while day in days:
        streak += 1
        day -= timedelta(days=1)
    return {"badges": ["Loop Solver"] if loop_count >= 10 else [], "streak": streak}


def creator_stats(challenge):
    attempts = challenge.attempts.all()
    total = attempts.count()
    solved = attempts.filter(completed_at__isnull=False).exclude(progress__status="revealed").count()
    riddles = challenge.riddles.filter(active=True).annotate(
        players=Count("riddleprogress"),
        solved_count=Count("riddleprogress", filter=Q(riddleprogress__status="solved")),
        wrong_count=Sum("riddleprogress__wrong_answers", default=0),
    ).order_by("-wrong_count", "position")
    return {"attempts": total, "solve_rate": round(100 * solved / total, 1) if total else 0, "riddles": riddles}

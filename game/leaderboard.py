from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q, Sum
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_GET

from .models import Attempt, RiddleProgress, WeeklyChallenge


def build_leaderboard(scope=None):
    attempts = Attempt.objects.all()
    if scope == "practice":
        attempts = attempts.filter(weekly__isnull=True)
    elif scope is not None:
        attempts = attempts.filter(weekly_id=scope, completed_at__isnull=False)
    progress = RiddleProgress.objects.filter(attempt__in=attempts)
    # Group riddle scores by player. Count each solved riddle only once.
    scores = {
        item['attempt__user_id']: item
        for item in progress.order_by()
        .values('attempt__user_id')
        .annotate(
            points=Sum('points'),
            solved=Count('riddle_id', filter=Q(status='solved'), distinct=True),
        )
    }

    # Sum bonuses separately: joining them to riddles would repeat each bonus.
    bonuses = dict(
        attempts.order_by().values('user_id')
        .annotate(total=Sum('speed_bonus'))
        .values_list('user_id', 'total')
    )

    players = (
        get_user_model().objects
        .filter(is_active=True, pk__in=attempts.values("user_id"))
        .order_by('id')
        .values('id', 'profile__display_name')
        .distinct()
    )

    rows = []
    for player in players:
        user_id = player['id']
        score = scores.get(user_id, {})
        rows.append({
            'user_id': user_id,
            'name': player['profile__display_name'] or f'Player #{user_id}',
            'points': (score.get('points') or 0) + (bonuses.get(user_id) or 0),
            'solved': score.get('solved', 0),
        })

    rows.sort(key=lambda row: (-row['points'], row['user_id']))

    # Competition ranking: equal points share a rank, e.g. 1, 1, 3.
    previous_points = None
    rank = 0
    for position, row in enumerate(rows, start=1):
        if row['points'] != previous_points:
            rank = position
        row['rank'] = rank
        previous_points = row['points']

    return rows


@login_required
@require_GET
def leaderboard(request):
    rows = build_leaderboard("practice")
    return render(request, "game/leaderboard.html", {"rows": rows})


@login_required
@require_GET
def weekly_leaderboard(request, pk):
    slot = get_object_or_404(WeeklyChallenge, pk=pk)
    return render(request, "game/leaderboard.html", {"rows": build_leaderboard(pk), "slot": slot})

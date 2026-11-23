import json
import time
from django.conf import settings
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ImproperlyConfigured
from django.db.models import Count, Q, Sum
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST
from firebase_admin import auth, exceptions
from google.auth.exceptions import GoogleAuthError
from .firebase import get_firebase_app
from .forms import ProfileForm
from .models import profile_for
from .identity import firebase_user
from game.engagement import engagement_for
from game.moderation import ScreeningUnavailable, SubmissionFlagged, screen_text
from game.models import Attempt, Challenge, ContentFlag, RiddleProgress


def sign_in(request):
    if request.user.is_authenticated:
        return redirect("profile")
    config = settings.FIREBASE_WEB_CONFIG
    configured = all(config.values()) and not any(str(v).startswith("your-") for v in config.values())
    return render(request, "accounts/login.html", {"firebase_config": config,
        "configured": configured, "local_login": settings.DEBUG})


@require_POST
def firebase_login(request):
    # CSRF middleware protects the token exchange, including login CSRF.
    try:
        payload = json.loads(request.body)
        token = payload.get("idToken") if isinstance(payload, dict) else None
        if not isinstance(token, str) or not token or len(token) > 16000:
            raise ValueError
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({"error": "Supply an idToken."}, status=400)
    try:
        app = get_firebase_app()
    except (ImproperlyConfigured, GoogleAuthError, OSError, ValueError):
        return JsonResponse({"error": "Firebase server configuration is missing."}, status=503)
    try:
        claims = auth.verify_id_token(token, app=app, check_revoked=True)
    except (auth.InvalidIdTokenError, auth.RevokedIdTokenError, auth.UserDisabledError,
            auth.UserNotFoundError, ValueError):
        return JsonResponse({"error": "Sign in again with Google."}, status=401)
    except (exceptions.FirebaseError, GoogleAuthError, OSError):
        return JsonResponse({"error": "Authentication is temporarily unavailable."}, status=503)
    if not 0 <= time.time() - claims.get("auth_time", 0) <= 300:
        return JsonResponse({"error": "Sign in again; a recent login is required."}, status=401)
    user = firebase_user(claims)
    if not user.is_active:
        return JsonResponse({"error": "This account is disabled."}, status=403)
    login(request, user, backend="django.contrib.auth.backends.ModelBackend")
    request.session.set_expiry(3600)
    return JsonResponse({"redirect": "/profile/"})


@login_required
def profile(request):
    person = profile_for(request.user)
    attempts = Attempt.objects.filter(user=request.user).select_related("challenge", "weekly")
    created = Challenge.objects.filter(owner=request.user, archived=False).annotate(
        players=Count("attempts__user", distinct=True),
        finished=Count("attempts", filter=Q(attempts__completed_at__isnull=False), distinct=True),
        starts=Count("attempts", distinct=True))
    solved = RiddleProgress.objects.filter(attempt__user=request.user, status="solved").values("riddle_id").distinct().count()
    score = RiddleProgress.objects.filter(attempt__user=request.user).aggregate(value=Sum("points"))["value"] or 0
    bonus = attempts.aggregate(value=Sum("speed_bonus"))["value"] or 0
    return render(request, "accounts/profile.html", {"person": person, "created": created,
        "recent": attempts.order_by("-started_at")[:8], "solved": solved,
        "completed": attempts.filter(completed_at__isnull=False).count(), "points": score + bonus,
        "archived_creations": Challenge.objects.filter(owner=request.user, archived=True),
        "flags": ContentFlag.objects.filter(user=request.user).order_by("-pk")[:10],
        **engagement_for(request.user)})


@login_required
def edit_profile(request):
    form = ProfileForm(request.POST or None, instance=profile_for(request.user))
    if request.method == "POST" and form.is_valid():
        try:
            screen_text(request.user, "profile", form.cleaned_data)
        except SubmissionFlagged as exc:
            return render(request, "game/flagged.html", {"flag": exc.flag}, status=422)
        except ScreeningUnavailable as exc:
            form.add_error(None, str(exc))
        else:
            form.save()
            return redirect("profile")
    return render(request, "accounts/edit.html", {"form": form})

import hashlib

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction

from .models import Profile


@transaction.atomic
def firebase_user(claims):
    uid = claims["uid"]
    profile = Profile.objects.select_related("user").filter(firebase_uid=uid).first()
    if profile:
        return profile.user
    username = "firebase_" + hashlib.sha256(uid.encode()).hexdigest()
    user, _ = get_user_model().objects.get_or_create(
        username=username, defaults={"email": (claims.get("email") or "")[:254], "password": "!"}
    )
    Profile.objects.get_or_create(user=user, defaults={
        "firebase_uid": uid,
        "display_name": "New coder" if settings.CONTENT_SCREENING_ENABLED else (claims.get("name") or "New coder")[:60],
    })
    return user

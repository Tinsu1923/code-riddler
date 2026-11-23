from django.conf import settings
from django.db import models


class Profile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    firebase_uid = models.CharField(max_length=128, unique=True, null=True, blank=True, editable=False)
    display_name = models.CharField(max_length=60, default="New coder")
    bio = models.CharField(max_length=300, blank=True)
    favorite_language = models.CharField(max_length=30, blank=True)

    def __str__(self):
        return self.display_name


def profile_for(user):
    profile, _ = Profile.objects.get_or_create(user=user, defaults={
        "display_name": (user.first_name or user.username)[:60]})
    return profile

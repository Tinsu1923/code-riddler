from django.conf import settings
from django.db import models
from django.db.models import Q, Sum
from django.utils import timezone

TOPICS = [(x, x.title()) for x in ("loops", "conditionals", "variables", "functions", "lists")]
DIFFICULTIES = [(x, x.title()) for x in ("easy", "medium", "hard")]


class Challenge(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="challenges")
    title = models.CharField(max_length=100)
    description = models.CharField(max_length=500, blank=True)
    topic = models.CharField(max_length=20, choices=TOPICS)
    difficulty = models.CharField(max_length=10, choices=DIFFICULTIES)
    created_at = models.DateTimeField(auto_now_add=True)
    archived = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class Riddle(models.Model):
    challenge = models.ForeignKey(Challenge, on_delete=models.CASCADE, related_name="riddles")
    position = models.PositiveSmallIntegerField()
    active = models.BooleanField(default=True)
    code = models.TextField(max_length=5000)
    question = models.CharField(max_length=500)
    accepted_answers = models.JSONField()
    hint = models.CharField(max_length=500, blank=True)
    explanation = models.CharField(max_length=1000, blank=True)

    class Meta:
        ordering = ["position"]
        constraints = [models.UniqueConstraint(fields=["challenge", "position"], condition=Q(active=True), name="unique_active_riddle_position")]


class WeeklyChallenge(models.Model):
    # A staff user assigns one existing challenge to a Monday (UTC).
    week_start = models.DateField(unique=True)
    challenge = models.ForeignKey(Challenge, on_delete=models.PROTECT, related_name="weekly_slots")

    riddles = models.ManyToManyField(Riddle, blank=True, editable=False)

    def clean(self):
        from django.core.exceptions import ValidationError
        if self.week_start and self.week_start.weekday() != 0:
            raise ValidationError({"week_start": "Choose a Monday (UTC)."})
        if self.challenge_id and self.challenge.archived:
            raise ValidationError("Choose an active challenge.")

    def __str__(self):
        return str(self.week_start) + " · " + str(self.challenge)


class Attempt(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="attempts")
    challenge = models.ForeignKey(Challenge, on_delete=models.PROTECT, related_name="attempts")
    weekly = models.ForeignKey(WeeklyChallenge, null=True, blank=True, on_delete=models.PROTECT)
    started_at = models.DateTimeField(default=timezone.now)
    completed_at = models.DateTimeField(null=True, blank=True)
    speed_bonus = models.PositiveSmallIntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "challenge"], condition=Q(weekly__isnull=True), name="one_normal_attempt"),
            models.UniqueConstraint(fields=["user", "weekly"], condition=Q(weekly__isnull=False), name="one_weekly_attempt")]

    @property
    def points(self):
        return (self.progress.aggregate(value=Sum("points"))["value"] or 0) + self.speed_bonus

    @property
    def elapsed_seconds(self):
        return max(0, int(((self.completed_at or timezone.now()) - self.started_at).total_seconds()))


class RiddleProgress(models.Model):
    attempt = models.ForeignKey(Attempt, on_delete=models.CASCADE, related_name="progress")
    riddle = models.ForeignKey(Riddle, on_delete=models.PROTECT)
    status = models.CharField(max_length=10, default="pending", choices=[("pending", "Pending"), ("solved", "Solved"), ("revealed", "Revealed")])
    wrong_answers = models.PositiveIntegerField(default=0)
    solved_at = models.DateTimeField(null=True, blank=True)
    hint_used = models.BooleanField(default=False)
    points = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["riddle__position"]
        constraints = [models.UniqueConstraint(fields=["attempt", "riddle"], name="one_riddle_progress")]


class ContentFlag(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    fingerprint = models.CharField(max_length=64)
    text_fields = models.JSONField()
    categories = models.JSONField()
    status = models.CharField(max_length=12, default="flagged", choices=[
        ("flagged", "Flagged"), ("requested", "Review requested"),
        ("approved", "Approved"), ("rejected", "Rejected"),
    ])
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "fingerprint"], name="one_flag_per_submission")]


class ChallengeReport(models.Model):
    challenge = models.ForeignKey(Challenge, on_delete=models.PROTECT)
    reporter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    reason = models.CharField(max_length=12, choices=[("offensive", "Offensive"), ("incorrect", "Incorrect")])
    details = models.CharField(max_length=1000, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["challenge", "reporter"], name="one_challenge_report_per_player")]

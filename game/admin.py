from django.contrib import admin
from django.db import transaction
from django.utils import timezone

from .models import Challenge, ChallengeReport, ContentFlag, WeeklyChallenge

# Challenges are authored through the normal UI; do not change answers mid-attempt.
@admin.register(WeeklyChallenge)
class WeeklyChallengeAdmin(admin.ModelAdmin):
    list_display = ["week_start", "challenge"]

    def get_readonly_fields(self, request, obj=None):
        return ["week_start", "challenge"] if obj else []

    def has_delete_permission(self, request, obj=None):
        return super().has_delete_permission(request, obj) and (obj is None or not obj.attempt_set.exists())


@admin.register(ContentFlag)
class ContentFlagAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "status", "created_at")
    list_filter = ("status",)
    readonly_fields = ("user", "fingerprint", "text_fields", "categories", "created_at")

    def has_add_permission(self, request):
        return False


@admin.register(ChallengeReport)
class ChallengeReportAdmin(admin.ModelAdmin):
    list_display = ("challenge", "reason", "created_at", "resolved_at")
    list_filter = ("reason", "resolved_at")
    readonly_fields = ("challenge", "reporter", "reason", "details", "created_at", "resolved_at")
    actions = ("dismiss_reports", "remove_reported_challenges")

    def has_add_permission(self, request):
        return False

    @admin.action(description="Dismiss selected reports")
    def dismiss_reports(self, request, queryset):
        queryset.filter(resolved_at=None).update(resolved_at=timezone.now())

    @admin.action(description="Remove reported challenges and resolve their reports")
    @transaction.atomic
    def remove_reported_challenges(self, request, queryset):
        ids = list(queryset.filter(resolved_at=None).values_list("challenge_id", flat=True))
        Challenge.objects.filter(pk__in=ids).update(archived=True)
        ChallengeReport.objects.filter(challenge_id__in=ids, resolved_at=None).update(resolved_at=timezone.now())

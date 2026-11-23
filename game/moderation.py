import hashlib
import json
from functools import lru_cache

from django.conf import settings

from .models import ContentFlag


class ScreeningUnavailable(Exception):
    pass


class SubmissionFlagged(Exception):
    def __init__(self, flag):
        self.flag = flag
        super().__init__("Content was held: " + ", ".join(flag.categories) + ".")


@lru_cache(maxsize=1)
def language_client():
    from google.cloud import language_v2
    return language_v2.LanguageServiceClient()


def detect_categories(fields):
    from google.cloud import language_v2

    categories = set()
    watched = {"Toxic", "Derogatory", "Profanity", "Insult", "Sexual"}
    for value in fields:
        if value.strip():
            document = language_v2.Document(content=value, type_=language_v2.Document.Type.PLAIN_TEXT, language_code="en")
            result = language_client().moderate_text(document=document, timeout=5)
            categories.update(
                item.name for item in result.moderation_categories
                if item.name in watched and item.confidence >= settings.MODERATION_THRESHOLD
            )
    return sorted(categories)


def screen_text(user, purpose, fields):
    if not settings.CONTENT_SCREENING_ENABLED:
        return
    payload = json.dumps([purpose, fields], ensure_ascii=False, sort_keys=True)
    fingerprint = hashlib.sha256(payload.encode()).hexdigest()
    flag = ContentFlag.objects.filter(user=user, fingerprint=fingerprint).first()
    if flag:
        if flag.status == "approved":
            return
        raise SubmissionFlagged(flag)
    try:
        categories = detect_categories(fields.values())
    except Exception as exc:
        raise ScreeningUnavailable("Screening is unavailable. Please retry before publishing.") from exc
    if categories:
        flag, _ = ContentFlag.objects.get_or_create(user=user, fingerprint=fingerprint, defaults={
            "text_fields": fields, "categories": categories,
        })
        if flag.status != "approved":
            raise SubmissionFlagged(flag)


def request_review(user, pk):
    return ContentFlag.objects.filter(pk=pk, user=user, status="flagged").update(status="requested")

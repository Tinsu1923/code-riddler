from django.db import transaction
from django.shortcuts import get_object_or_404

from .models import Challenge, Riddle
from .moderation import screen_text


def save_challenge(user, metadata, riddles, pk=None):
    fields = {key: metadata[key] for key in ("title", "description")}
    for position, riddle in enumerate(riddles, 1):
        for key in ("question", "hint", "explanation", "code"):
            fields[f"riddle_{position}_{key}"] = riddle[key]
        fields[f"riddle_{position}_answers"] = "\n".join(riddle["accepted_answers"])
    screen_text(user, "challenge", fields)
    with transaction.atomic():
        if pk is None:
            challenge = Challenge.objects.create(owner=user, **metadata)
        else:
            challenge = get_object_or_404(Challenge.objects.select_for_update(), pk=pk, owner=user, archived=False)
            for key, value in metadata.items():
                setattr(challenge, key, value)
            challenge.save(update_fields=list(metadata))
            # Keep the exact puzzle and answer key for in-flight and historic attempts.
            challenge.riddles.filter(active=True).update(active=False)
        Riddle.objects.bulk_create([
            Riddle(challenge=challenge, position=position, **data)
            for position, data in enumerate(riddles, 1)
        ])
    return challenge

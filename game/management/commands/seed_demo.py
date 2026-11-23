from datetime import timedelta
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from accounts.models import Profile
from game.models import Challenge, Riddle, WeeklyChallenge

class Command(BaseCommand):
    help = "Create example challenges with a non-login author. Safe to rerun."

    @transaction.atomic
    def handle(self, *args, **options):
        User = get_user_model()
        author, created = User.objects.get_or_create(username="sample_author")
        if created:
            author.set_unusable_password()
            author.save()
        Profile.objects.get_or_create(user=author, defaults={"display_name": "Code Riddler", "bio": "A few puzzles to get you started."})
        samples = [
            ("Loop warm-up", "loops", "easy", [
                ("total = 0\nfor i in range(4):\n    total += i\nprint(total)", "What does this code print?", ["6"], "range(4) gives 0, 1, 2, 3.", "0 + 1 + 2 + 3 = 6."),
                ("for i in range(2, 8, 2):\n    print(i)", "How many times does print run?", ["3", "three"], "Count the values: 2, 4, 6.", "The upper bound 8 is excluded, so there are three iterations.")]),
            ("Choose your branch", "conditionals", "easy", [
                ("x = 7\nif x > 10:\n    print('large')\nelse:\n    print('small')", "What word is printed?", ["small"], "Is 7 greater than 10?", "The condition is false, so the else branch runs.")]),
            ("Variable swap", "variables", "medium", [
                ("a, b = 2, 5\na, b = b, a\nprint(a + b)", "What value is printed?", ["7"], "Swapping preserves the sum.", "After swapping, a is 5 and b is 2.")]),
        ]
        for title, topic, difficulty, riddles in samples:
            challenge, created = Challenge.objects.get_or_create(owner=author, title=title,
                defaults={"topic": topic, "difficulty": difficulty, "description": "Read the Python snippet and reason through the result."})
            if created:
                for position, (code, question, answers, hint, explanation) in enumerate(riddles, 1):
                    Riddle.objects.create(challenge=challenge, position=position, code=code, question=question,
                        accepted_answers=answers, hint=hint, explanation=explanation)
        today = timezone.now().date()
        WeeklyChallenge.objects.get_or_create(week_start=today - timedelta(days=today.weekday()),
            defaults={"challenge": challenge})
        self.stdout.write(self.style.SUCCESS("Sample challenges ready. Create your own login with createsuperuser."))

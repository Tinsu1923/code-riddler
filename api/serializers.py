from rest_framework import serializers

from accounts.models import Profile
from game.models import Challenge, ChallengeReport


class ProfileInput(serializers.ModelSerializer):
    class Meta:
        model = Profile
        fields = ("display_name", "bio", "favorite_language")


class RiddleInput(serializers.Serializer):
    code = serializers.CharField(max_length=5000, trim_whitespace=False)
    question = serializers.CharField(max_length=500)
    accepted_answers = serializers.ListField(
        child=serializers.CharField(max_length=5000), min_length=1, max_length=20,
    )
    hint = serializers.CharField(max_length=500, allow_blank=True, default="")
    explanation = serializers.CharField(max_length=1000, allow_blank=True, default="")

    def validate_code(self, value):
        if not value.strip():
            raise serializers.ValidationError("Enter a code snippet.")
        return value

    def validate_accepted_answers(self, answers):
        if any(len(answer.splitlines()) != 1 for answer in answers):
            raise serializers.ValidationError("Each accepted answer must be a single line.")
        if len("\n".join(answers)) > 5000:
            raise serializers.ValidationError("Accepted answers must total at most 5,000 characters.")
        return answers


class ChallengeInput(serializers.ModelSerializer):
    riddles = RiddleInput(many=True, allow_empty=False, max_length=10)
    description = serializers.CharField(max_length=500, allow_blank=True, default="")

    class Meta:
        model = Challenge
        fields = ("title", "description", "topic", "difficulty", "riddles")


class ActionInput(serializers.Serializer):
    riddle_id = serializers.IntegerField(min_value=1)
    action = serializers.ChoiceField(choices=("answer", "hint", "reveal"))
    answer = serializers.CharField(max_length=5000, allow_blank=True, default="")


class ReportInput(serializers.ModelSerializer):
    class Meta:
        model = ChallengeReport
        fields = ("reason", "details")

from django import forms
from django.forms import formset_factory
from .models import Challenge


class ChallengeForm(forms.ModelForm):
    class Meta:
        model = Challenge
        fields = ["title", "description", "topic", "difficulty"]
        widgets = {"description": forms.Textarea(attrs={"rows": 2})}


class RiddleForm(forms.Form):
    code = forms.CharField(strip=False, max_length=5000, widget=forms.Textarea(attrs={"rows": 4, "class": "code-input"}))
    question = forms.CharField(max_length=500)
    answers = forms.CharField(max_length=5000, label="Accepted answers", help_text="One answer per line. Case and repeated spaces are ignored.", widget=forms.Textarea(attrs={"rows": 2}))
    hint = forms.CharField(max_length=500, required=False)
    explanation = forms.CharField(max_length=1000, required=False, widget=forms.Textarea(attrs={"rows": 2}))

    def clean_code(self):
        code = self.cleaned_data["code"]
        if not code.strip():
            raise forms.ValidationError("Enter a code snippet.")
        return code

    def clean_answers(self):
        answers = [line.strip() for line in self.cleaned_data["answers"].splitlines() if line.strip()]
        if not answers or len(answers) > 20:
            raise forms.ValidationError("Provide between 1 and 20 accepted answers.")
        return answers

RiddleFormSet = formset_factory(RiddleForm, extra=0, can_delete=True, min_num=1, validate_min=True,
    max_num=10, validate_max=True, absolute_max=10)

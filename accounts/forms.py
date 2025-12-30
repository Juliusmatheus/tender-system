from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm


User = get_user_model()


class SignupForm(UserCreationForm):
    role = forms.ChoiceField(
        choices=[
            (User.Role.APPLICANT, 'Applicant'),
            (User.Role.PUBLISHER, 'Publisher'),
        ],
        help_text='Choose "Publisher" if you want to post tenders; otherwise choose "Applicant" to apply.',
    )

    organization_name = forms.CharField(
        required=False,
        help_text="Company/organization name (optional).",
    )
    services_profile = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"rows": 4}),
        help_text="Describe your business/services (keywords). Example: construction, plumbing, IT support, catering.",
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'email', 'role', 'organization_name', 'services_profile', 'password1', 'password2')

    def clean(self):
        cleaned = super().clean()
        role = cleaned.get("role")
        services_profile = (cleaned.get("services_profile") or "").strip()
        if role == User.Role.APPLICANT and not services_profile:
            self.add_error("services_profile", "Please describe your business/services so we can recommend relevant tenders.")
        return cleaned

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = self.cleaned_data['role']
        user.organization_name = self.cleaned_data.get('organization_name', '').strip()
        user.services_profile = self.cleaned_data.get('services_profile', '').strip()
        if commit:
            user.save()
        return user



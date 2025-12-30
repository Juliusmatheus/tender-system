from django import forms
from django.utils import timezone

from .models import Application, Tender, TenderDocument


class TenderForm(forms.ModelForm):
    class Meta:
        model = Tender
        fields = ('title', 'reference_no', 'description', 'deadline_at', 'status')
        widgets = {
            'deadline_at': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
        }

    def clean_deadline_at(self):
        deadline_at = self.cleaned_data['deadline_at']
        if deadline_at <= timezone.now():
            raise forms.ValidationError('Deadline must be in the future.')
        return deadline_at


class TenderDocumentForm(forms.ModelForm):
    class Meta:
        model = TenderDocument
        fields = ('file',)


class ApplicationForm(forms.ModelForm):
    class Meta:
        model = Application
        fields = ('cover_letter', 'document')



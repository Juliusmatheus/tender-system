from django.conf import settings
from django.db import models
from django.utils import timezone


class Tender(models.Model):
    class Status(models.TextChoices):
        DRAFT = 'DRAFT', 'Draft'
        OPEN = 'OPEN', 'Open'
        CLOSED = 'CLOSED', 'Closed'
        AWARDED = 'AWARDED', 'Awarded'

    publisher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='tenders',
    )
    title = models.CharField(max_length=255)
    reference_no = models.CharField(max_length=64, blank=True)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT, db_index=True)
    deadline_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def is_open(self) -> bool:
        if self.status != self.Status.OPEN:
            return False
        return self.deadline_at > timezone.now()

    def close_if_expired(self) -> bool:
        """
        MVP auto-close behavior: if an OPEN tender is past deadline, mark it CLOSED.
        Returns True if the tender was changed.
        """
        if self.status == self.Status.OPEN and self.deadline_at <= timezone.now():
            self.status = self.Status.CLOSED
            self.save(update_fields=['status', 'updated_at'])
            return True
        return False

    def __str__(self) -> str:
        return f"{self.title} ({self.status})"


def tender_doc_path(instance: 'TenderDocument', filename: str) -> str:
    return f"tenders/{instance.tender_id}/docs/{filename}"


class TenderDocument(models.Model):
    tender = models.ForeignKey(Tender, on_delete=models.CASCADE, related_name='documents')
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    file = models.FileField(upload_to=tender_doc_path)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"Doc for Tender #{self.tender_id}"


def application_doc_path(instance: 'Application', filename: str) -> str:
    return f"tenders/{instance.tender_id}/applications/{instance.applicant_id}/{filename}"


class Application(models.Model):
    class Status(models.TextChoices):
        SUBMITTED = 'SUBMITTED', 'Submitted'
        SHORTLISTED = 'SHORTLISTED', 'Shortlisted'
        AWARDED = 'AWARDED', 'Awarded'
        REJECTED = 'REJECTED', 'Rejected'

    tender = models.ForeignKey(Tender, on_delete=models.CASCADE, related_name='applications')
    applicant = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='applications')
    cover_letter = models.TextField(blank=True)
    document = models.FileField(upload_to=application_doc_path)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.SUBMITTED, db_index=True)
    submitted_at = models.DateTimeField(auto_now_add=True, db_index=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='reviewed_applications',
    )
    decision_note = models.TextField(blank=True)
    ai_score = models.FloatField(null=True, blank=True, db_index=True)
    ai_explanation = models.JSONField(default=dict, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['tender', 'applicant'], name='uniq_application_per_tender_applicant'),
        ]

    def __str__(self) -> str:
        return f"Application #{self.pk} for Tender #{self.tender_id}"

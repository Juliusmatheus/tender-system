from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        APPLICANT = 'APPLICANT', 'Applicant'
        PUBLISHER = 'PUBLISHER', 'Publisher'
        ADMIN = 'ADMIN', 'Administrator'
        AUDITOR = 'AUDITOR', 'Auditor'

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.APPLICANT,
        db_index=True,
    )

    organization_name = models.CharField(max_length=255, blank=True)
    services_profile = models.TextField(
        blank=True,
        help_text="Describe your business/services (keywords). Used for tender recommendations.",
    )

    def is_applicant(self) -> bool:
        return self.role == self.Role.APPLICANT

    def is_publisher(self) -> bool:
        return self.role == self.Role.PUBLISHER

    def is_auditor(self) -> bool:
        return self.role == self.Role.AUDITOR

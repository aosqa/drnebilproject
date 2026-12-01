import uuid

from django.db import models
from django.db.models import Q


class AppointmentRequest(models.Model):
    class Period(models.TextChoices):
        MORNING = "morning", "Morning"
        AFTERNOON = "afternoon", "Afternoon"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        CONFIRMED = "confirmed", "Confirmed"
        DECLINED = "declined", "Declined"
        CANCELLED = "cancelled", "Cancelled"
        COMPLETED = "completed", "Completed"

    reference = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    full_name = models.CharField(max_length=100)
    phone = models.CharField(max_length=16)
    preferred_date = models.DateField()
    period = models.CharField(max_length=9, choices=Period.choices)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    confirmed_for = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "preferred_date"], name="appt_status_date_idx"),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["phone", "preferred_date", "period"],
                condition=Q(status__in=["pending", "confirmed"]),
                name="appt_one_active_request",
            ),
            models.UniqueConstraint(
                fields=["confirmed_for"],
                condition=Q(status="confirmed"),
                name="appt_distinct_confirmed_time",
            ),
            models.CheckConstraint(
                condition=~Q(status="confirmed") | Q(confirmed_for__isnull=False),
                name="appt_confirmed_requires_time",
            ),
        ]

    def __str__(self):
        return str(self.reference)

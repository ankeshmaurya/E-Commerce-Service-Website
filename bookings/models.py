from django.db import models
from django.conf import settings


class Availability(models.Model):
    """Weekly availability for a service provider."""
    DAY_CHOICES = (
        (0, 'Monday'), (1, 'Tuesday'), (2, 'Wednesday'),
        (3, 'Thursday'), (4, 'Friday'), (5, 'Saturday'), (6, 'Sunday'),
    )

    provider = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='availabilities',
        limit_choices_to={'role': 'provider'},
    )
    day_of_week = models.IntegerField(choices=DAY_CHOICES)
    start_time = models.TimeField()
    end_time = models.TimeField()
    is_available = models.BooleanField(default=True)

    class Meta:
        verbose_name_plural = 'Availabilities'
        ordering = ['day_of_week', 'start_time']
        unique_together = ('provider', 'day_of_week')

    def __str__(self):
        return f"{self.provider.full_name} - {self.get_day_of_week_display()} ({self.start_time}-{self.end_time})"


class BlockedDate(models.Model):
    """Specific dates when provider is unavailable (holidays, leave)."""
    provider = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='blocked_dates',
    )
    date = models.DateField()
    reason = models.CharField(max_length=200, blank=True)

    class Meta:
        unique_together = ('provider', 'date')
        ordering = ['date']

    def __str__(self):
        return f"{self.provider.full_name} - {self.date}"


class TimeSlot(models.Model):
    """Individual bookable time slot."""
    service = models.ForeignKey('services.Service', on_delete=models.CASCADE, related_name='time_slots')
    provider = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='time_slots',
    )
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    is_booked = models.BooleanField(default=False)

    class Meta:
        ordering = ['date', 'start_time']
        unique_together = ('provider', 'date', 'start_time')

    def __str__(self):
        status = "Booked" if self.is_booked else "Available"
        return f"{self.date} {self.start_time}-{self.end_time} [{status}]"


class Booking(models.Model):
    """Booking made by a customer."""
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
        ('rejected', 'Rejected'),
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='bookings',
        limit_choices_to={'role': 'user'},
    )
    service = models.ForeignKey('services.Service', on_delete=models.CASCADE, related_name='bookings')
    provider = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='provider_bookings',
        limit_choices_to={'role': 'provider'},
    )
    slot = models.OneToOneField(TimeSlot, on_delete=models.SET_NULL, null=True, blank=True, related_name='booking')
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    notes = models.TextField(blank=True)
    cancel_reason = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Booking #{self.pk} - {self.service.title} on {self.date}"

    @property
    def is_cancellable(self):
        """Allow cancellation only if pending/confirmed and >24h before slot."""
        from django.utils import timezone
        import datetime
        if self.status not in ('pending', 'confirmed'):
            return False
        slot_datetime = timezone.make_aware(
            datetime.datetime.combine(self.date, self.start_time)
        )
        return (slot_datetime - timezone.now()).total_seconds() > 86400

"""Utility functions for slot generation and conflict detection."""
import datetime
from .models import Availability, BlockedDate, TimeSlot


def generate_slots_for_date(provider, service, date):
    """Generate available time slots for a given date based on provider availability."""
    day_of_week = date.weekday()

    # Check if date is blocked
    if BlockedDate.objects.filter(provider=provider, date=date).exists():
        return []

    # Get availability for this day
    try:
        availability = Availability.objects.get(
            provider=provider,
            day_of_week=day_of_week,
            is_available=True,
        )
    except Availability.DoesNotExist:
        return []

    # Generate slots based on service duration
    slots = []
    current_time = availability.start_time
    duration = datetime.timedelta(minutes=service.duration_minutes)

    while True:
        start_dt = datetime.datetime.combine(date, current_time)
        end_dt = start_dt + duration

        if end_dt.time() > availability.end_time:
            break

        # Check if slot already exists or is booked
        existing_slot = TimeSlot.objects.filter(
            provider=provider,
            date=date,
            start_time=current_time,
        ).first()

        if existing_slot:
            if not existing_slot.is_booked:
                slots.append(existing_slot)
        else:
            # Create new slot
            slot = TimeSlot.objects.create(
                service=service,
                provider=provider,
                date=date,
                start_time=current_time,
                end_time=end_dt.time(),
            )
            slots.append(slot)

        current_time = end_dt.time()

    return slots


def is_slot_available(slot):
    """Check if a specific time slot is still available."""
    return not slot.is_booked

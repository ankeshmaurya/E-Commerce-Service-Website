from django.contrib import admin
from .models import Availability, BlockedDate, TimeSlot, Booking


@admin.register(Availability)
class AvailabilityAdmin(admin.ModelAdmin):
    list_display = ('provider', 'day_of_week', 'start_time', 'end_time', 'is_available')
    list_filter = ('day_of_week', 'is_available')


@admin.register(BlockedDate)
class BlockedDateAdmin(admin.ModelAdmin):
    list_display = ('provider', 'date', 'reason')


@admin.register(TimeSlot)
class TimeSlotAdmin(admin.ModelAdmin):
    list_display = ('provider', 'service', 'date', 'start_time', 'end_time', 'is_booked')
    list_filter = ('is_booked', 'date')


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'service', 'provider', 'date', 'start_time', 'status', 'created_at')
    list_filter = ('status', 'date')
    search_fields = ('user__full_name', 'service__title')
    list_editable = ('status',)

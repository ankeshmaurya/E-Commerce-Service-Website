import datetime
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.utils import timezone
from django.core.paginator import Paginator
from services.models import Service
from .models import Booking, TimeSlot
from .utils import generate_slots_for_date
from accounts.decorators import customer_required
from notifications.models import Notification
from payments.models import Payment
from core.utils import log_action


@login_required
@customer_required
def book_service(request, slug):
    """Booking flow: select date and time slot."""
    service = get_object_or_404(Service, slug=slug, is_active=True)
    provider = service.provider
    slots = []
    selected_date = None

    if request.GET.get('date'):
        try:
            selected_date = datetime.date.fromisoformat(request.GET['date'])
            if selected_date < datetime.date.today():
                messages.warning(request, 'Cannot book for past dates.')
                selected_date = None
            else:
                slots = generate_slots_for_date(provider, service, selected_date)
        except ValueError:
            messages.error(request, 'Invalid date format.')

    return render(request, 'bookings/book_service.html', {
        'service': service,
        'slots': slots,
        'selected_date': selected_date,
        'today': datetime.date.today().isoformat(),
    })


@login_required
@customer_required
def confirm_booking(request, slot_id):
    """Confirm and create a booking for the selected slot."""
    slot = get_object_or_404(TimeSlot, pk=slot_id, is_booked=False)
    service = slot.service

    if request.method == 'POST':
        notes = request.POST.get('notes', '')

        # Double-check slot is still available (concurrency protection)
        updated = TimeSlot.objects.filter(pk=slot.pk, is_booked=False).update(is_booked=True)
        if not updated:
            messages.error(request, 'Sorry, this slot was just booked by someone else.')
            return redirect('bookings:book_service', slug=service.slug)

        slot.refresh_from_db()

        # Create booking
        booking = Booking.objects.create(
            user=request.user,
            service=service,
            provider=service.provider,
            slot=slot,
            date=slot.date,
            start_time=slot.start_time,
            end_time=slot.end_time,
            notes=notes,
            status='pending',
        )

        # Create payment record
        Payment.objects.create(
            booking=booking,
            amount=service.price,
            method='cash',
            status='pending',
        )

        # Notify provider
        Notification.objects.create(
            user=service.provider,
            title='New Booking Request',
            message=f'{request.user.full_name} has booked {service.title} on {slot.date} at {slot.start_time}.',
            link=f'/dashboard/provider/bookings/{booking.pk}/',
        )

        messages.success(request, 'Booking confirmed! The service provider will review your request.')
        log_action(request.user, 'Booking Created', 'Booking', booking.pk,
                   f'Booked {service.title} on {slot.date} at {slot.start_time}', request)
        return redirect('bookings:booking_detail', pk=booking.pk)

    return render(request, 'bookings/confirm_booking.html', {
        'slot': slot,
        'service': service,
    })


@login_required
def my_bookings(request):
    """Customer's booking list with tabs."""
    user = request.user
    tab = request.GET.get('tab', 'upcoming')

    if user.is_customer:
        bookings = Booking.objects.filter(user=user)
    elif user.is_provider:
        bookings = Booking.objects.filter(provider=user)
    else:
        bookings = Booking.objects.none()

    bookings = bookings.select_related('service', 'provider', 'user')

    if tab == 'upcoming':
        bookings = bookings.filter(
            status__in=['pending', 'confirmed'],
            date__gte=datetime.date.today(),
        )
    elif tab == 'past':
        bookings = bookings.filter(status='completed')
    elif tab == 'cancelled':
        bookings = bookings.filter(status__in=['cancelled', 'rejected'])
    else:
        bookings = bookings.all()

    paginator = Paginator(bookings, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'bookings/my_bookings.html', {
        'bookings': page_obj,
        'page_obj': page_obj,
        'tab': tab,
    })


@login_required
def booking_detail(request, pk):
    """View booking details."""
    user = request.user
    booking_qs = Booking.objects.select_related('service', 'provider', 'user')
    if user.is_customer:
        booking = get_object_or_404(booking_qs, pk=pk, user=user)
    elif user.is_provider:
        booking = get_object_or_404(booking_qs, pk=pk, provider=user)
    elif user.is_admin_user:
        booking = get_object_or_404(booking_qs, pk=pk)
    else:
        booking = get_object_or_404(booking_qs, pk=pk)

    # Pre-fetch review if exists
    has_review = hasattr(booking, 'review')
    try:
        review = booking.review
    except Exception:
        review = None

    return render(request, 'bookings/booking_detail.html', {
        'booking': booking,
        'review': review,
    })


@login_required
def booking_invoice(request, pk):
    """View booking invoice."""
    user = request.user
    booking_qs = Booking.objects.select_related('service', 'provider', 'user', 'payment')
    
    if user.is_customer:
        booking = get_object_or_404(booking_qs, pk=pk, user=user)
    elif user.is_provider:
        booking = get_object_or_404(booking_qs, pk=pk, provider=user)
    elif user.is_admin_user:
        booking = get_object_or_404(booking_qs, pk=pk)
    else:
        booking = get_object_or_404(booking_qs, pk=pk)

    return render(request, 'bookings/booking_invoice.html', {'booking': booking})


@login_required
@customer_required
def cancel_booking(request, pk):
    """Cancel a booking (customer)."""
    booking = get_object_or_404(Booking, pk=pk, user=request.user)

    if not booking.is_cancellable:
        messages.error(request, 'This booking cannot be cancelled.')
        return redirect('bookings:booking_detail', pk=pk)

    if request.method == 'POST':
        booking.status = 'cancelled'
        booking.cancel_reason = request.POST.get('reason', 'Cancelled by customer')
        booking.save()

        # Free up the slot
        if booking.slot:
            booking.slot.is_booked = False
            booking.slot.save()

        # Notify provider
        Notification.objects.create(
            user=booking.provider,
            title='Booking Cancelled',
            message=f'{request.user.full_name} cancelled booking for {booking.service.title} on {booking.date}.',
            link=f'/dashboard/provider/bookings/{booking.pk}/',
        )

        messages.success(request, 'Booking cancelled successfully.')
        log_action(request.user, 'Booking Cancelled', 'Booking', booking.pk,
                   f'Cancelled booking for {booking.service.title} on {booking.date}', request)
        return redirect('bookings:my_bookings')

    return render(request, 'bookings/cancel_booking.html', {'booking': booking})


@login_required
@customer_required
def reschedule_booking(request, pk):
    """Reschedule a booking to a new date/time."""
    booking = get_object_or_404(Booking, pk=pk, user=request.user)
    
    # Only allow reschedule for pending/confirmed bookings
    if booking.status not in ['pending', 'confirmed']:
        messages.error(request, 'This booking cannot be rescheduled.')
        return redirect('bookings:booking_detail', pk=pk)
    
    # Check if it's more than 24 hours before
    if not booking.is_cancellable:
        messages.error(request, 'Bookings can only be rescheduled more than 24 hours before the appointment time.')
        return redirect('bookings:booking_detail', pk=pk)

    service = booking.service
    provider = booking.provider
    slots = []
    selected_date = None

    if request.GET.get('date'):
        try:
            selected_date = datetime.date.fromisoformat(request.GET['date'])
            if selected_date < datetime.date.today():
                messages.warning(request, 'Cannot reschedule to past dates.')
                selected_date = None
            else:
                slots = generate_slots_for_date(provider, service, selected_date)
        except ValueError:
            messages.error(request, 'Invalid date format.')

    if request.method == 'POST':
        slot_id = request.POST.get('slot_id')
        if not slot_id:
            messages.error(request, 'Please select a time slot.')
            return redirect('bookings:reschedule_booking', pk=pk)

        new_slot = get_object_or_404(TimeSlot, pk=slot_id, is_booked=False)
        
        # Double-check slot is still available
        updated = TimeSlot.objects.filter(pk=new_slot.pk, is_booked=False).update(is_booked=True)
        if not updated:
            messages.error(request, 'Sorry, this slot was just booked by someone else.')
            return redirect('bookings:reschedule_booking', pk=pk)

        # Free up the old slot
        if booking.slot:
            booking.slot.is_booked = False
            booking.slot.save()

        # Update booking with new slot
        booking.slot = new_slot
        booking.date = new_slot.date
        booking.start_time = new_slot.start_time
        booking.end_time = new_slot.end_time
        booking.save()

        # Notify provider
        Notification.objects.create(
            user=booking.provider,
            title='Booking Rescheduled',
            message=f'{request.user.full_name} rescheduled {booking.service.title} to {new_slot.date} at {new_slot.start_time}.',
            link=f'/dashboard/provider/bookings/{booking.pk}/',
        )

        messages.success(request, f'Booking rescheduled to {new_slot.date} at {new_slot.start_time}.')
        log_action(request.user, 'Booking Rescheduled', 'Booking', booking.pk,
                   f'Rescheduled {booking.service.title} to {new_slot.date} at {new_slot.start_time}', request)
        return redirect('bookings:booking_detail', pk=pk)

    return render(request, 'bookings/reschedule_booking.html', {
        'booking': booking,
        'service': service,
        'slots': slots,
        'selected_date': selected_date,
        'today': datetime.date.today().isoformat(),
    })


@login_required
def get_available_slots(request):
    """API: Get available slots for a service on a date (JSON)."""
    service_id = request.GET.get('service_id')
    date_str = request.GET.get('date')

    if not service_id or not date_str:
        return JsonResponse({'error': 'Missing parameters'}, status=400)

    try:
        service = Service.objects.get(pk=service_id, is_active=True)
        date = datetime.date.fromisoformat(date_str)
    except (Service.DoesNotExist, ValueError):
        return JsonResponse({'error': 'Invalid service or date'}, status=400)

    if date < datetime.date.today():
        return JsonResponse({'slots': []})

    slots = generate_slots_for_date(service.provider, service, date)
    slot_data = [
        {
            'id': s.pk,
            'start_time': s.start_time.strftime('%I:%M %p'),
            'end_time': s.end_time.strftime('%I:%M %p'),
            'is_booked': s.is_booked,
        }
        for s in slots
    ]

    return JsonResponse({'slots': slot_data})

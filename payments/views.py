from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.http import HttpResponse
from accounts.decorators import customer_required, provider_required, admin_required
from .models import Payment
import csv
import datetime


@login_required
@customer_required
def payment_history(request):
    """Customer payment history."""
    payments = Payment.objects.filter(
        booking__user=request.user
    ).select_related('booking', 'booking__service').order_by('-created_at')

    return render(request, 'payments/payment_history.html', {'payments': payments})


@login_required
@provider_required
def provider_earnings(request):
    """Provider earnings overview."""
    payments = Payment.objects.filter(
        booking__provider=request.user,
        status='paid',
    ).select_related('booking', 'booking__service', 'booking__user').order_by('-paid_at')

    total_earned = sum(p.amount for p in payments)
    pending_payments = Payment.objects.filter(
        booking__provider=request.user,
        status='pending',
        booking__status__in=['confirmed', 'completed'],
    ).select_related('booking', 'booking__service')
    total_pending = sum(p.amount for p in pending_payments)

    return render(request, 'payments/provider_earnings.html', {
        'payments': payments,
        'pending_payments': pending_payments,
        'total_earned': total_earned,
        'total_pending': total_pending,
    })


@login_required
@provider_required
def mark_payment_paid(request, pk):
    """Provider marks a payment as paid (cash collection)."""
    payment = get_object_or_404(Payment, pk=pk, booking__provider=request.user)
    if request.method == 'POST' and payment.status == 'pending':
        payment.status = 'paid'
        payment.paid_at = timezone.now()
        payment.save()
        messages.success(request, f'Payment #{payment.pk} marked as paid.')
    return redirect('payments:provider_earnings')


@login_required
@admin_required
def admin_payments(request):
    """Admin payment overview."""
    payments = Payment.objects.select_related(
        'booking', 'booking__service', 'booking__user', 'booking__provider'
    ).order_by('-created_at')

    status_filter = request.GET.get('status', '')
    if status_filter:
        payments = payments.filter(status=status_filter)

    total_revenue = sum(p.amount for p in payments.filter(status='paid'))

    return render(request, 'payments/admin_payments.html', {
        'payments': payments,
        'status_filter': status_filter,
        'total_revenue': total_revenue,
    })


@login_required
@provider_required
def download_earnings_csv(request):
    """Download earnings report as CSV."""
    provider = request.user
    
    # Get date range from query params (default to last 12 months)
    months = int(request.GET.get('months', 12))
    end_date = datetime.date.today()
    start_date = end_date - datetime.timedelta(days=30*months)
    
    payments = Payment.objects.filter(
        booking__provider=provider,
        status='paid',
        paid_at__date__gte=start_date,
        paid_at__date__lte=end_date
    ).select_related('booking', 'booking__service', 'booking__user').order_by('-paid_at')
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="earnings_report_{datetime.date.today()}.csv"'
    
    writer = csv.writer(response)
    writer.writerow([
        'Payment ID', 'Booking ID', 'Customer Name', 'Service', 
        'Amount', 'Payment Method', 'Paid Date', 'Booking Date'
    ])
    
    for payment in payments:
        writer.writerow([
            payment.pk,
            payment.booking.pk,
            payment.booking.user.full_name,
            payment.booking.service.title,
            payment.amount,
            payment.get_method_display(),
            payment.paid_at.strftime('%Y-%m-%d %H:%M') if payment.paid_at else '',
            payment.booking.date.strftime('%Y-%m-%d')
        ])
    
    # Add summary at the end
    writer.writerow([])
    writer.writerow(['SUMMARY'])
    writer.writerow(['Total Earnings', sum(p.amount for p in payments)])
    writer.writerow(['Total Bookings', len(payments)])
    writer.writerow(['Average per Booking', sum(p.amount for p in payments) / len(payments) if payments else 0])
    writer.writerow(['Report Period', f'{start_date} to {end_date}'])
    
    return response

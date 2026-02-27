import datetime
import csv
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Count, Sum, Avg, Q
from django.db.models.functions import TruncDate
from django.http import HttpResponse
from django.utils import timezone
from django.core.paginator import Paginator
from accounts.decorators import provider_required, admin_required
from accounts.models import CustomUser, ProviderProfile
from services.models import Service, Category
from bookings.models import Booking, Availability, BlockedDate
from reviews.models import Review
from notifications.models import Notification
from payments.models import Payment
from core.models import ContactMessage, AuditLog
from core.utils import log_action


# ──────────────────────────────────────────────
#  PROVIDER DASHBOARD
# ──────────────────────────────────────────────

@login_required
@provider_required
def provider_dashboard(request):
    """Provider dashboard home with stats and today's schedule."""
    provider = request.user
    today = datetime.date.today()
    month_start = today.replace(day=1)

    # Basic stats
    stats = {
        'today_bookings': Booking.objects.filter(provider=provider, date=today).count(),
        'total_bookings': Booking.objects.filter(provider=provider).count(),
        'pending_requests': Booking.objects.filter(provider=provider, status='pending').count(),
        'avg_rating': Review.objects.filter(service__provider=provider).aggregate(
            avg=Avg('rating'))['avg'] or 0,
    }

    # Monthly earnings
    monthly_payments = Payment.objects.filter(
        booking__provider=provider,
        status='paid',
        paid_at__date__gte=month_start
    )
    monthly_earnings = sum(p.amount for p in monthly_payments)
    monthly_bookings = monthly_payments.count()

    # Today's bookings
    today_bookings = Booking.objects.filter(
        provider=provider, date=today, status__in=['confirmed', 'pending']
    ).select_related('service', 'user').order_by('start_time')

    # Recent requests
    recent_requests = Booking.objects.filter(
        provider=provider, status='pending'
    ).select_related('service', 'user').order_by('-created_at')[:5]

    # Monthly earnings chart data (last 6 months)
    chart_data = []
    for i in range(6):
        month_date = today.replace(day=1) - datetime.timedelta(days=30*i)
        month_end = (month_date.replace(day=28) + datetime.timedelta(days=4)).replace(day=1) - datetime.timedelta(days=1)
        
        month_payments = Payment.objects.filter(
            booking__provider=provider,
            status='paid',
            paid_at__date__gte=month_date,
            paid_at__date__lte=month_end
        )
        month_earnings = sum(p.amount for p in month_payments)
        month_bookings = month_payments.count()
        
        chart_data.append({
            'month': month_date.strftime('%b %Y'),
            'earnings': float(month_earnings),
            'bookings': month_bookings
        })
    
    chart_data.reverse()  # Show oldest to newest

    return render(request, 'dashboard/provider/dashboard.html', {
        'stats': stats,
        'monthly_earnings': monthly_earnings,
        'monthly_bookings': monthly_bookings,
        'today_bookings': today_bookings,
        'recent_requests': recent_requests,
        'chart_data': chart_data,
    })


@login_required
@provider_required
def provider_services(request):
    """Provider's service management."""
    services = Service.objects.filter(provider=request.user).select_related('category')
    return render(request, 'dashboard/provider/services.html', {'services': services})


@login_required
@provider_required
def provider_add_service(request):
    """Add a new service."""
    categories = Category.objects.filter(is_active=True)

    if request.method == 'POST':
        title = request.POST.get('title')
        category_id = request.POST.get('category')
        description = request.POST.get('description')
        price = request.POST.get('price')
        duration = request.POST.get('duration_minutes')
        image = request.FILES.get('image')

        if title and category_id and description and price and duration:
            service = Service.objects.create(
                provider=request.user,
                category_id=category_id,
                title=title,
                description=description,
                price=price,
                duration_minutes=duration,
                image=image,
            )
            messages.success(request, f'Service "{service.title}" created successfully!')
            return redirect('dashboard:provider_services')
        else:
            messages.error(request, 'Please fill all required fields.')

    return render(request, 'dashboard/provider/add_service.html', {'categories': categories})


@login_required
@provider_required
def provider_edit_service(request, pk):
    """Edit an existing service."""
    service = get_object_or_404(Service, pk=pk, provider=request.user)
    categories = Category.objects.filter(is_active=True)

    if request.method == 'POST':
        service.title = request.POST.get('title', service.title)
        service.category_id = request.POST.get('category', service.category_id)
        service.description = request.POST.get('description', service.description)
        service.price = request.POST.get('price', service.price)
        service.duration_minutes = request.POST.get('duration_minutes', service.duration_minutes)
        service.is_active = request.POST.get('is_active') == 'on'

        if request.FILES.get('image'):
            service.image = request.FILES['image']

        service.save()
        messages.success(request, f'Service "{service.title}" updated.')
        return redirect('dashboard:provider_services')

    return render(request, 'dashboard/provider/edit_service.html', {
        'service': service,
        'categories': categories,
    })


@login_required
@provider_required
def provider_delete_service(request, pk):
    """Delete a service."""
    service = get_object_or_404(Service, pk=pk, provider=request.user)
    if request.method == 'POST':
        title = service.title
        service.delete()
        messages.success(request, f'Service "{title}" deleted.')
    return redirect('dashboard:provider_services')


@login_required
@provider_required
def provider_bookings(request):
    """Provider's booking management."""
    bookings = Booking.objects.filter(
        provider=request.user
    ).select_related('service', 'user').order_by('-created_at')

    status_filter = request.GET.get('status', '')
    if status_filter:
        bookings = bookings.filter(status=status_filter)

    paginator = Paginator(bookings, 15)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'dashboard/provider/bookings.html', {
        'bookings': page_obj,
        'page_obj': page_obj,
        'status_filter': status_filter,
    })


@login_required
@provider_required
def provider_booking_detail(request, pk):
    """Provider's view of a specific booking."""
    booking = get_object_or_404(
        Booking.objects.select_related('service', 'user', 'slot'),
        pk=pk, provider=request.user
    )
    return render(request, 'dashboard/provider/booking_detail.html', {'booking': booking})


@login_required
@provider_required
def provider_earnings_redirect(request):
    """Redirect to payments app earnings page."""
    return redirect('payments:provider_earnings')


@login_required
@provider_required
def provider_booking_action(request, pk, action):
    """Accept, reject, or complete a booking."""
    booking = get_object_or_404(Booking, pk=pk, provider=request.user)

    if action == 'accept' and booking.status == 'pending':
        booking.status = 'confirmed'
        booking.save()
        Notification.objects.create(
            user=booking.user,
            title='Booking Confirmed',
            message=f'Your booking for {booking.service.title} on {booking.date} has been confirmed!',
            link=f'/bookings/{booking.pk}/',
        )
        messages.success(request, 'Booking confirmed.')
        log_action(request.user, 'Booking Accepted', 'Booking', booking.pk,
                   f'Accepted booking for {booking.service.title}', request)

    elif action == 'reject' and booking.status == 'pending':
        booking.status = 'rejected'
        booking.cancel_reason = request.POST.get('reason', 'Rejected by provider')
        booking.save()
        if booking.slot:
            booking.slot.is_booked = False
            booking.slot.save()
        Notification.objects.create(
            user=booking.user,
            title='Booking Rejected',
            message=f'Your booking for {booking.service.title} on {booking.date} has been rejected.',
            link=f'/bookings/{booking.pk}/',
        )
        messages.info(request, 'Booking rejected.')
        log_action(request.user, 'Booking Rejected', 'Booking', booking.pk,
                   f'Rejected booking for {booking.service.title}', request)

    elif action == 'complete' and booking.status == 'confirmed':
        booking.status = 'completed'
        booking.save()
        Notification.objects.create(
            user=booking.user,
            title='Service Completed',
            message=f'Your service {booking.service.title} has been marked as completed. Please leave a review!',
            link=f'/bookings/{booking.pk}/',
        )
        messages.success(request, 'Booking marked as completed.')
        log_action(request.user, 'Booking Completed', 'Booking', booking.pk,
                   f'Completed booking for {booking.service.title}', request)

    return redirect('dashboard:provider_bookings')


@login_required
@provider_required
def provider_availability(request):
    """Manage weekly availability."""
    provider = request.user
    availabilities = Availability.objects.filter(provider=provider)
    blocked = BlockedDate.objects.filter(provider=provider, date__gte=datetime.date.today())

    if request.method == 'POST':
        # Save availability for each day
        for day in range(7):
            start = request.POST.get(f'start_{day}')
            end = request.POST.get(f'end_{day}')
            is_available = request.POST.get(f'available_{day}') == 'on'

            if start and end:
                Availability.objects.update_or_create(
                    provider=provider,
                    day_of_week=day,
                    defaults={
                        'start_time': start,
                        'end_time': end,
                        'is_available': is_available,
                    }
                )

        messages.success(request, 'Availability updated successfully!')
        return redirect('dashboard:provider_availability')

    # Build availability dict
    avail_dict = {}
    for a in availabilities:
        avail_dict[a.day_of_week] = a

    days = [
        (0, 'Monday'), (1, 'Tuesday'), (2, 'Wednesday'),
        (3, 'Thursday'), (4, 'Friday'), (5, 'Saturday'), (6, 'Sunday'),
    ]

    return render(request, 'dashboard/provider/availability.html', {
        'days': days,
        'avail_dict': avail_dict,
        'blocked_dates': blocked,
    })


@login_required
@provider_required
def provider_block_date(request):
    """Block a specific date."""
    if request.method == 'POST':
        date_str = request.POST.get('date')
        reason = request.POST.get('reason', '')
        if date_str:
            date = datetime.date.fromisoformat(date_str)
            BlockedDate.objects.get_or_create(
                provider=request.user,
                date=date,
                defaults={'reason': reason},
            )
            messages.success(request, f'Date {date} has been blocked.')
    return redirect('dashboard:provider_availability')


@login_required
@provider_required
def provider_unblock_date(request, pk):
    """Unblock a date."""
    blocked = get_object_or_404(BlockedDate, pk=pk, provider=request.user)
    blocked.delete()
    messages.success(request, 'Date unblocked.')
    return redirect('dashboard:provider_availability')


@login_required
@provider_required
def provider_reviews(request):
    """View all reviews for provider's services."""
    reviews = Review.objects.filter(
        service__provider=request.user
    ).select_related('user', 'service', 'booking')

    return render(request, 'dashboard/provider/reviews.html', {'reviews': reviews})


@login_required
@provider_required
def provider_reply_review(request, pk):
    """Reply to a review."""
    review = get_object_or_404(Review, pk=pk, service__provider=request.user)
    if request.method == 'POST':
        review.reply = request.POST.get('reply', '')
        review.save()
        messages.success(request, 'Reply saved.')
    return redirect('dashboard:provider_reviews')


# ──────────────────────────────────────────────
#  ADMIN DASHBOARD
# ──────────────────────────────────────────────

@login_required
@admin_required
def admin_dashboard(request):
    """Admin dashboard with KPIs and charts."""
    import json
    from django.http import JsonResponse
    from django.db.models import Count
    
    today = datetime.date.today()
    month_start = today.replace(day=1)

    # Enhanced stats with all roles and metrics
    stats = {
        # User statistics by role
        'total_users': CustomUser.objects.filter(role='user').count(),
        'total_providers': CustomUser.objects.filter(role='provider').count(),
        'total_admins': CustomUser.objects.filter(role='admin').count(),
        'all_users': CustomUser.objects.count(),
        
        # Provider statistics
        'active_providers': ProviderProfile.objects.filter(is_approved=True, user__is_active=True).count(),
        'pending_providers': ProviderProfile.objects.filter(is_approved=False).count(),
        
        # Booking statistics
        'total_bookings': Booking.objects.count(),
        'completed_bookings': Booking.objects.filter(status='completed').count(),
        'pending_bookings': Booking.objects.filter(status='pending').count(),
        'confirmed_bookings': Booking.objects.filter(status='confirmed').count(),
        'cancelled_bookings': Booking.objects.filter(status='cancelled').count(),
        
        # Monthly statistics
        'monthly_revenue': Payment.objects.filter(
            status='paid', paid_at__date__gte=month_start
        ).aggregate(total=Sum('amount'))['total'] or 0,
        'monthly_bookings': Booking.objects.filter(
            created_at__date__gte=month_start
        ).count(),
        'monthly_completed': Booking.objects.filter(
            status='completed', created_at__date__gte=month_start
        ).count(),
        
        # Review statistics
        'total_reviews': Review.objects.count(),
        'avg_rating': Review.objects.aggregate(
            avg=Avg('rating'))['avg'] or 0,
        'monthly_reviews': Review.objects.filter(
            created_at__date__gte=month_start
        ).count(),
        
        # Pending approvals
        'pending_approvals': ProviderProfile.objects.filter(is_approved=False).count(),
    }

    recent_bookings = Booking.objects.select_related(
        'service', 'user', 'provider'
    ).order_by('-created_at')[:10]

    # Recent reviews
    recent_reviews = Review.objects.select_related(
        'service', 'user', 'service__provider'
    ).order_by('-created_at')[:5]

    # Chart data: bookings per day (last 30 days)
    thirty_days_ago = today - datetime.timedelta(days=30)
    bookings_by_day = (
        Booking.objects.filter(created_at__date__gte=thirty_days_ago)
        .annotate(day=TruncDate('created_at'))
        .values('day')
        .annotate(count=Count('id'))
        .order_by('day')
    )

    # Convert date objects to strings for JSON
    bookings_by_day_list = [
        {'day': entry['day'].strftime('%Y-%m-%d'), 'count': entry['count']}
        for entry in bookings_by_day
    ]

    # Bookings by status
    bookings_by_status = (
        Booking.objects.values('status')
        .annotate(count=Count('id'))
        .order_by('-count')
    )

    # Bookings by category
    bookings_by_category = (
        Booking.objects.values('service__category__name')
        .annotate(count=Count('id'))
        .order_by('-count')[:5]
    )

    # Current providers list
    current_providers = ProviderProfile.objects.select_related('user').filter(
        is_approved=True
    ).annotate(
        service_count=Count('user__services')
    ).order_by('-user__date_joined')[:10]

    return render(request, 'dashboard/admin/dashboard.html', {
        'stats': stats,
        'recent_bookings': recent_bookings,
        'recent_reviews': recent_reviews,
        'current_providers': current_providers,
        'bookings_by_day': json.dumps(bookings_by_day_list),
        'bookings_by_status': json.dumps(list(bookings_by_status)),
        'bookings_by_category': json.dumps(list(bookings_by_category)),
    })


@login_required
@admin_required
def admin_users(request):
    """Manage all users."""
    role = request.GET.get('role', '')
    users = CustomUser.objects.all()
    if role:
        users = users.filter(role=role)

    query = request.GET.get('q', '')
    if query:
        users = users.filter(
            Q(email__icontains=query) | Q(full_name__icontains=query)
        )

    paginator = Paginator(users, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'dashboard/admin/users.html', {
        'users': page_obj,
        'page_obj': page_obj,
        'role_filter': role,
        'query': query,
    })


@login_required
@admin_required
def admin_toggle_user(request, pk):
    """Activate/deactivate a user."""
    user = get_object_or_404(CustomUser, pk=pk)
    user.is_active = not user.is_active
    user.save()
    status = 'activated' if user.is_active else 'deactivated'
    messages.success(request, f'User {user.full_name} has been {status}.')
    log_action(request.user, f'User {status}', 'CustomUser', user.pk,
               f'{status} user {user.email}', request)
    return redirect('dashboard:admin_users')


@login_required
@admin_required
def admin_providers(request):
    """Manage all providers."""
    profiles = ProviderProfile.objects.select_related('user').all()
    status_filter = request.GET.get('status', '')
    if status_filter == 'approved':
        profiles = profiles.filter(is_approved=True)
    elif status_filter == 'pending':
        profiles = profiles.filter(is_approved=False)

    # Add performance metrics for each provider
    for profile in profiles:
        # Calculate performance metrics
        bookings_count = Booking.objects.filter(provider=profile.user).count()
        completed_bookings = Booking.objects.filter(provider=profile.user, status='completed').count()
        total_revenue = Payment.objects.filter(
            booking__provider=profile.user, 
            status='paid'
        ).aggregate(total=Sum('amount'))['total'] or 0
        avg_rating = Review.objects.filter(service__provider=profile.user).aggregate(
            avg=Avg('rating'))['avg'] or 0
        
        # Completion rate
        completion_rate = (completed_bookings / bookings_count * 100) if bookings_count > 0 else 0
        
        # Store metrics as attributes
        profile.bookings_count = bookings_count
        profile.completed_bookings = completed_bookings
        profile.total_revenue = total_revenue
        profile.avg_rating = avg_rating
        profile.completion_rate = round(completion_rate, 1)

    return render(request, 'dashboard/admin/providers.html', {
        'profiles': profiles,
        'status_filter': status_filter,
    })


@login_required
@admin_required
def admin_approve_provider(request, pk):
    """Approve/reject a provider."""
    profile = get_object_or_404(ProviderProfile, pk=pk)
    action = request.POST.get('action', 'approve')

    if action == 'approve':
        profile.is_approved = True
        profile.save()
        Notification.objects.create(
            user=profile.user,
            title='Account Approved!',
            message='Your provider account has been approved. You can now add services!',
            link='/dashboard/provider/',
        )
        messages.success(request, f'Provider {profile.business_name} approved.')
        log_action(request.user, 'Provider Approved', 'ProviderProfile', profile.pk,
                   f'Approved provider {profile.business_name}', request)
    elif action == 'reject':
        profile.is_approved = False
        profile.save()
        messages.info(request, f'Provider {profile.business_name} rejected.')
        log_action(request.user, 'Provider Rejected', 'ProviderProfile', profile.pk,
                   f'Rejected provider {profile.business_name}', request)

    return redirect('dashboard:admin_providers')


@login_required
@admin_required
def admin_suspend_provider(request, pk):
    """Suspend/unsuspend a provider."""
    profile = get_object_or_404(ProviderProfile, pk=pk)
    
    if request.method == 'POST':
        action = request.POST.get('action', 'suspend')
        reason = request.POST.get('reason', '')
        
        if action == 'suspend':
            profile.user.is_active = False
            profile.user.save()
            profile.is_approved = False
            profile.save()
            
            Notification.objects.create(
                user=profile.user,
                title='Account Suspended',
                message=f'Your provider account has been suspended. Reason: {reason}',
                link='/accounts/login/',
            )
            messages.success(request, f'Provider {profile.business_name} has been suspended.')
            log_action(request.user, 'Provider Suspended', 'ProviderProfile', profile.pk,
                       f'Suspended provider {profile.business_name}. Reason: {reason}', request)
            
        elif action == 'unsuspend':
            profile.user.is_active = True
            profile.user.save()
            profile.is_approved = True
            profile.save()
            
            Notification.objects.create(
                user=profile.user,
                title='Account Reinstated',
                message='Your provider account has been reinstated. You can now accept bookings.',
                link='/dashboard/provider/',
            )
            messages.success(request, f'Provider {profile.business_name} has been reinstated.')
            log_action(request.user, 'Provider Reinstated', 'ProviderProfile', profile.pk,
                       f'Reinstated provider {profile.business_name}', request)

    return redirect('dashboard:admin_providers')


@login_required
@admin_required
def admin_categories(request):
    """Manage categories."""
    categories = Category.objects.all()

    if request.method == 'POST':
        name = request.POST.get('name')
        description = request.POST.get('description', '')
        icon = request.POST.get('icon', '')
        image = request.FILES.get('image')

        if name:
            Category.objects.create(
                name=name,
                description=description,
                icon=icon,
                image=image,
            )
            messages.success(request, f'Category "{name}" created.')
            return redirect('dashboard:admin_categories')

    return render(request, 'dashboard/admin/categories.html', {'categories': categories})


@login_required
@admin_required
def admin_edit_category(request, pk):
    """Edit a category."""
    category = get_object_or_404(Category, pk=pk)

    if request.method == 'POST':
        category.name = request.POST.get('name', category.name)
        category.description = request.POST.get('description', category.description)
        category.icon = request.POST.get('icon', category.icon)
        category.is_active = request.POST.get('is_active') == 'on'
        if request.FILES.get('image'):
            category.image = request.FILES['image']
        category.save()
        messages.success(request, f'Category "{category.name}" updated.')
        return redirect('dashboard:admin_categories')

    return render(request, 'dashboard/admin/edit_category.html', {'category': category})


@login_required
@admin_required
def admin_delete_category(request, pk):
    """Delete a category."""
    category = get_object_or_404(Category, pk=pk)
    if request.method == 'POST':
        name = category.name
        category.delete()
        messages.success(request, f'Category "{name}" deleted.')
    return redirect('dashboard:admin_categories')


@login_required
@admin_required
def admin_bookings(request):
    """View all bookings platform-wide."""
    bookings = Booking.objects.select_related(
        'service', 'user', 'provider'
    ).order_by('-created_at')

    status = request.GET.get('status', '')
    if status:
        bookings = bookings.filter(status=status)

    paginator = Paginator(bookings, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'dashboard/admin/bookings.html', {
        'bookings': page_obj,
        'page_obj': page_obj,
        'status_filter': status,
    })


@login_required
@admin_required
def admin_reviews(request):
    """Moderate reviews."""
    reviews = Review.objects.select_related('user', 'service').order_by('-created_at')

    paginator = Paginator(reviews, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'dashboard/admin/reviews.html', {
        'reviews': page_obj,
        'page_obj': page_obj,
    })


@login_required
@admin_required
def admin_delete_review(request, pk):
    """Delete an inappropriate review."""
    review = get_object_or_404(Review, pk=pk)
    if request.method == 'POST':
        review.delete()
        messages.success(request, 'Review deleted.')
    return redirect('dashboard:admin_reviews')


@login_required
@admin_required
def admin_contacts(request):
    """View contact messages."""
    contact_messages = ContactMessage.objects.order_by('-created_at')
    return render(request, 'dashboard/admin/contacts.html', {'contact_messages': contact_messages})


@login_required
@admin_required
def admin_resolve_contact(request, pk):
    """Mark contact message as resolved."""
    msg = get_object_or_404(ContactMessage, pk=pk)
    msg.is_resolved = True
    msg.save()
    messages.success(request, 'Message marked as resolved.')
    return redirect('dashboard:admin_contacts')


@login_required
@admin_required
def admin_booking_detail(request, pk):
    """Admin view of a specific booking."""
    booking = get_object_or_404(
        Booking.objects.select_related('service', 'user', 'provider', 'slot'),
        pk=pk
    )
    try:
        payment = booking.payment
    except Payment.DoesNotExist:
        payment = None
    return render(request, 'dashboard/admin/booking_detail.html', {
        'booking': booking,
        'payment': payment,
    })


@login_required
@admin_required
def admin_payments_redirect(request):
    """Redirect to payments app admin page."""
    return redirect('payments:admin_payments')


@login_required
@admin_required
def admin_audit_logs(request):
    """View audit logs."""
    logs = AuditLog.objects.select_related('user').order_by('-timestamp')[:200]
    return render(request, 'dashboard/admin/audit_logs.html', {'logs': logs})


@login_required
@admin_required
def admin_export_csv(request, data_type):
    """Export data as CSV."""
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="{data_type}_{datetime.date.today()}.csv"'
    writer = csv.writer(response)

    if data_type == 'bookings':
        writer.writerow(['ID', 'Customer', 'Provider', 'Service', 'Date', 'Time', 'Status', 'Created'])
        bookings = Booking.objects.select_related('service', 'user', 'provider').order_by('-created_at')
        for b in bookings:
            writer.writerow([
                b.pk, b.user.full_name, b.provider.full_name, b.service.title,
                b.date, f'{b.start_time} - {b.end_time}', b.status, b.created_at.strftime('%Y-%m-%d %H:%M'),
            ])

    elif data_type == 'users':
        writer.writerow(['ID', 'Name', 'Email', 'Role', 'Active', 'Joined'])
        users = CustomUser.objects.all().order_by('-date_joined')
        for u in users:
            writer.writerow([
                u.pk, u.full_name, u.email, u.get_role_display(),
                'Yes' if u.is_active else 'No', u.date_joined.strftime('%Y-%m-%d %H:%M'),
            ])

    elif data_type == 'payments':
        writer.writerow(['ID', 'Booking', 'Customer', 'Provider', 'Amount', 'Method', 'Status', 'Created'])
        payments = Payment.objects.select_related(
            'booking', 'booking__user', 'booking__provider', 'booking__service'
        ).order_by('-created_at')
        for p in payments:
            writer.writerow([
                p.pk, f'Booking #{p.booking.pk}', p.booking.user.full_name,
                p.booking.provider.full_name, p.amount, p.get_method_display(),
                p.get_status_display(), p.created_at.strftime('%Y-%m-%d %H:%M'),
            ])

    elif data_type == 'reviews':
        writer.writerow(['ID', 'Customer', 'Service', 'Rating', 'Comment', 'Date'])
        reviews = Review.objects.select_related('user', 'service').order_by('-created_at')
        for r in reviews:
            writer.writerow([
                r.pk, r.user.full_name, r.service.title, r.rating,
                r.comment, r.created_at.strftime('%Y-%m-%d %H:%M'),
            ])

    return response

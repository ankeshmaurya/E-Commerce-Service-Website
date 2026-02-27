from django.shortcuts import redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from bookings.models import Booking
from .models import Review
from accounts.decorators import customer_required
from notifications.models import Notification


@login_required
@customer_required
def add_review(request, booking_id):
    """Submit a review for a completed booking."""
    booking = get_object_or_404(Booking, pk=booking_id, user=request.user, status='completed')

    if hasattr(booking, 'review'):
        messages.info(request, 'You have already reviewed this booking.')
        return redirect('bookings:booking_detail', pk=booking.pk)

    if request.method == 'POST':
        rating = request.POST.get('rating')
        comment = request.POST.get('comment', '')

        if rating and 1 <= int(rating) <= 5:
            Review.objects.create(
                user=request.user,
                service=booking.service,
                booking=booking,
                rating=int(rating),
                comment=comment,
            )

            # Update provider rating
            from django.db.models import Avg
            provider_profile = booking.provider.provider_profile
            avg = Review.objects.filter(
                service__provider=booking.provider
            ).aggregate(avg=Avg('rating'))['avg']
            provider_profile.rating_avg = avg or 0
            provider_profile.total_reviews = Review.objects.filter(
                service__provider=booking.provider
            ).count()
            provider_profile.save()

            # Notify provider
            Notification.objects.create(
                user=booking.provider,
                title='New Review',
                message=f'{request.user.full_name} left a {rating}-star review for {booking.service.title}.',
                link=f'/dashboard/provider/reviews/',
            )

            messages.success(request, 'Thank you for your review!')
        else:
            messages.error(request, 'Please select a valid rating (1-5).')

    return redirect('bookings:booking_detail', pk=booking.pk)


@login_required
@customer_required
def delete_review(request, pk):
    """Delete own review."""
    review = get_object_or_404(Review, pk=pk, user=request.user)
    booking_pk = review.booking.pk
    if request.method == 'POST':
        review.delete()
        messages.success(request, 'Review deleted.')
    return redirect('bookings:booking_detail', pk=booking_pk)

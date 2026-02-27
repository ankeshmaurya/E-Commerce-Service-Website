from django.shortcuts import render, redirect
from django.contrib import messages
from services.models import Category, Service
from .models import ContactMessage


def home(request):
    """Homepage with featured categories and top services."""
    categories = Category.objects.filter(is_active=True)[:8]
    featured_services = Service.objects.filter(
        is_active=True,
        provider__provider_profile__is_approved=True,
    ).select_related('provider', 'category')[:8]

    return render(request, 'core/home.html', {
        'categories': categories,
        'featured_services': featured_services,
    })


def about(request):
    """About page."""
    return render(request, 'core/about.html')


def contact(request):
    """Contact form page."""
    if request.method == 'POST':
        name = request.POST.get('name', '')
        email = request.POST.get('email', '')
        subject = request.POST.get('subject', '')
        message_text = request.POST.get('message', '')

        if name and email and subject and message_text:
            ContactMessage.objects.create(
                name=name, email=email, subject=subject, message=message_text
            )
            messages.success(request, 'Your message has been sent! We will get back to you soon.')
            return redirect('core:contact')
        else:
            messages.error(request, 'Please fill in all fields.')

    return render(request, 'core/contact.html')


def faq(request):
    """FAQ page."""
    return render(request, 'core/faq.html')

from django.shortcuts import render, get_object_or_404
from django.db.models import Q, Avg
from django.core.paginator import Paginator
from .models import Category, Service


def service_list(request):
    """Browse all services with search, filter, sort."""
    services = Service.objects.filter(
        is_active=True,
        provider__provider_profile__is_approved=True,
    ).select_related('provider', 'category', 'provider__provider_profile')

    categories = Category.objects.filter(is_active=True)

    # Search
    query = request.GET.get('q', '')
    if query:
        services = services.filter(
            Q(title__icontains=query) |
            Q(description__icontains=query) |
            Q(provider__full_name__icontains=query) |
            Q(category__name__icontains=query)
        )

    # Category filter
    category_slug = request.GET.get('category', '')
    if category_slug:
        services = services.filter(category__slug=category_slug)

    # City filter
    city = request.GET.get('city', '')
    if city:
        services = services.filter(provider__provider_profile__city__icontains=city)

    # Price range
    min_price = request.GET.get('min_price')
    max_price = request.GET.get('max_price')
    if min_price:
        services = services.filter(price__gte=min_price)
    if max_price:
        services = services.filter(price__lte=max_price)

    # Sort
    sort = request.GET.get('sort', 'newest')
    if sort == 'price_low':
        services = services.order_by('price')
    elif sort == 'price_high':
        services = services.order_by('-price')
    elif sort == 'rating':
        services = services.annotate(avg_rating=Avg('reviews__rating')).order_by('-avg_rating')
    else:
        services = services.order_by('-created_at')

    # Pagination
    paginator = Paginator(services, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'services/service_list.html', {
        'services': page_obj,
        'page_obj': page_obj,
        'categories': categories,
        'query': query,
        'selected_category': category_slug,
        'selected_city': city,
        'selected_sort': sort,
        'min_price': min_price or '',
        'max_price': max_price or '',
    })


def service_detail(request, slug):
    """Service detail page with reviews and booking sidebar."""
    service = get_object_or_404(
        Service.objects.select_related('provider', 'category', 'provider__provider_profile'),
        slug=slug,
        is_active=True,
        provider__provider_profile__is_approved=True,
    )
    reviews = service.reviews.select_related('user').all()

    return render(request, 'services/service_detail.html', {
        'service': service,
        'reviews': reviews,
    })


def category_services(request, slug):
    """List services in a specific category."""
    category = get_object_or_404(Category, slug=slug, is_active=True)
    services = Service.objects.filter(
        category=category,
        is_active=True,
        provider__provider_profile__is_approved=True,
    ).select_related('provider', 'provider__provider_profile')

    # Pagination
    paginator = Paginator(services, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'services/category_services.html', {
        'category': category,
        'services': page_obj,
        'page_obj': page_obj,
    })

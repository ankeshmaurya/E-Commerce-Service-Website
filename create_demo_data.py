import datetime
import random
from django.utils import timezone
from accounts.models import CustomUser, ProviderProfile
from services.models import Service, Category
from bookings.models import Booking
from reviews.models import Review
from payments.models import Payment

def create_demo_data():
    print("Creating demo data for admin dashboard...")
    
    # Create categories
    categories_data = [
        {'name': 'Beauty & Wellness', 'slug': 'beauty-wellness', 'description': 'Salon, spa, and wellness services'},
        {'name': 'Home Services', 'slug': 'home-services', 'description': 'Cleaning, repair, and maintenance'},
        {'name': 'Education', 'slug': 'education', 'description': 'Tutoring and training services'},
        {'name': 'Healthcare', 'slug': 'healthcare', 'description': 'Medical and health services'},
        {'name': 'Technology', 'slug': 'technology', 'description': 'IT and tech support'},
    ]
    
    for cat_data in categories_data:
        category, created = Category.objects.get_or_create(
            slug=cat_data['slug'],
            defaults=cat_data
        )
        if created:
            print(f"Created category: {category.name}")
    
    # Create more services
    providers = CustomUser.objects.filter(role='provider')
    categories = Category.objects.all()
    
    if providers.exists() and categories.exists():
        services_data = [
            {'title': 'Haircut & Styling', 'price': 500, 'duration_minutes': 60, 'category': categories.first()},
            {'title': 'Home Cleaning', 'price': 1500, 'duration_minutes': 120, 'category': categories.all()[1]},
            {'title': 'Math Tutoring', 'price': 800, 'duration_minutes': 90, 'category': categories.all()[2]},
            {'title': 'General Consultation', 'price': 1000, 'duration_minutes': 45, 'category': categories.all()[3]},
            {'title': 'Computer Repair', 'price': 1200, 'duration_minutes': 90, 'category': categories.all()[4]},
        ]
        
        for service_data in services_data:
            service, created = Service.objects.get_or_create(
                title=service_data['title'],
                provider=providers.first(),
                defaults={
                    **service_data,
                    'description': f'Professional {service_data["title"]} service',
                    'is_active': True,
                }
            )
            if created:
                print(f"Created service: {service.title}")
    
    # Create demo bookings
    customers = CustomUser.objects.filter(role='user')
    services = Service.objects.all()
    
    if customers.exists() and services.exists():
        statuses = ['pending', 'confirmed', 'completed', 'cancelled']
        
        for i in range(20):  # Create 20 demo bookings
            customer = random.choice(customers)
            service = random.choice(services)
            status = random.choice(statuses)
            
            # Create booking for different dates
            days_ago = random.randint(0, 30)
            booking_date = timezone.now().date() - datetime.timedelta(days=days_ago)
            
            booking, created = Booking.objects.get_or_create(
                user=customer,
                service=service,
                date=booking_date,
                defaults={
                    'provider': service.provider,
                    'status': status,
                    'start_time': datetime.time(10, 0),
                    'end_time': datetime.time(11, 0),
                    'created_at': timezone.now() - datetime.timedelta(days=days_ago),
                }
            )
            
            if created:
                print(f"Created booking: {booking.service.title} for {booking.user.full_name}")
                
                # Create payment for completed bookings
                if status == 'completed' and random.random() > 0.3:  # 70% have payments
                    Payment.objects.get_or_create(
                        booking=booking,
                        defaults={
                            'amount': service.price,
                            'method': random.choice(['cash', 'online']),
                            'status': 'paid',
                            'paid_at': booking_date,
                        }
                    )
                
                # Create reviews for completed bookings
                if status == 'completed' and random.random() > 0.4:  # 60% have reviews
                    Review.objects.get_or_create(
                        service=service,
                        user=customer,
                        defaults={
                            'rating': random.randint(3, 5),
                            'comment': f'Great service! {random.choice(["Highly recommended.", "Very professional.", "Excellent work."])}',
                            'created_at': booking_date + datetime.timedelta(days=1),
                        }
                    )
    
    print("Demo data creation completed!")
    print(f"Total Users: {CustomUser.objects.count()}")
    print(f"Total Services: {Service.objects.count()}")
    print(f"Total Bookings: {Booking.objects.count()}")
    print(f"Total Payments: {Payment.objects.count()}")
    print(f"Total Reviews: {Review.objects.count()}")

if __name__ == "__main__":
    import os
    import django
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'service_booking.settings')
    django.setup()
    create_demo_data()

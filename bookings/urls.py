from django.urls import path
from . import views

app_name = 'bookings'

urlpatterns = [
    path('book/<slug:slug>/', views.book_service, name='book_service'),
    path('confirm/<int:slot_id>/', views.confirm_booking, name='confirm_booking'),
    path('my-bookings/', views.my_bookings, name='my_bookings'),
    path('<int:pk>/', views.booking_detail, name='booking_detail'),
    path('<int:pk>/invoice/', views.booking_invoice, name='booking_invoice'),
    path('<int:pk>/cancel/', views.cancel_booking, name='cancel_booking'),
    path('<int:pk>/reschedule/', views.reschedule_booking, name='reschedule_booking'),
    # API
    path('api/slots/', views.get_available_slots, name='api_slots'),
]

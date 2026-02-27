from django.urls import path
from . import views

app_name = 'payments'

urlpatterns = [
    path('history/', views.payment_history, name='payment_history'),
    path('earnings/', views.provider_earnings, name='provider_earnings'),
    path('earnings/download/', views.download_earnings_csv, name='download_earnings_csv'),
    path('<int:pk>/mark-paid/', views.mark_payment_paid, name='mark_payment_paid'),
    path('admin/', views.admin_payments, name='admin_payments'),
]

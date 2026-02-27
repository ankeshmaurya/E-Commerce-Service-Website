from django.urls import path
from . import views

app_name = 'reviews'

urlpatterns = [
    path('add/<int:booking_id>/', views.add_review, name='add_review'),
    path('<int:pk>/delete/', views.delete_review, name='delete_review'),
]

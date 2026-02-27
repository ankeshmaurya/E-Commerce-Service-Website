from django.urls import path
from . import views

app_name = 'dashboard'

urlpatterns = [
    # Provider Dashboard
    path('provider/', views.provider_dashboard, name='provider_dashboard'),
    path('provider/services/', views.provider_services, name='provider_services'),
    path('provider/services/add/', views.provider_add_service, name='provider_add_service'),
    path('provider/services/<int:pk>/edit/', views.provider_edit_service, name='provider_edit_service'),
    path('provider/services/<int:pk>/delete/', views.provider_delete_service, name='provider_delete_service'),
    path('provider/bookings/', views.provider_bookings, name='provider_bookings'),
    path('provider/bookings/<int:pk>/', views.provider_booking_detail, name='provider_booking_detail'),
    path('provider/bookings/<int:pk>/<str:action>/', views.provider_booking_action, name='provider_booking_action'),
    path('provider/availability/', views.provider_availability, name='provider_availability'),
    path('provider/availability/block/', views.provider_block_date, name='provider_block_date'),
    path('provider/availability/unblock/<int:pk>/', views.provider_unblock_date, name='provider_unblock_date'),
    path('provider/reviews/', views.provider_reviews, name='provider_reviews'),
    path('provider/reviews/<int:pk>/reply/', views.provider_reply_review, name='provider_reply_review'),
    path('provider/earnings/', views.provider_earnings_redirect, name='provider_earnings'),

    # Admin Dashboard
    path('admin/', views.admin_dashboard, name='admin_dashboard'),
    path('admin/users/', views.admin_users, name='admin_users'),
    path('admin/users/<int:pk>/toggle/', views.admin_toggle_user, name='admin_toggle_user'),
    path('admin/providers/', views.admin_providers, name='admin_providers'),
    path('admin/providers/<int:pk>/approve/', views.admin_approve_provider, name='admin_approve_provider'),
    path('admin/providers/<int:pk>/suspend/', views.admin_suspend_provider, name='admin_suspend_provider'),
    path('admin/categories/', views.admin_categories, name='admin_categories'),
    path('admin/categories/<int:pk>/edit/', views.admin_edit_category, name='admin_edit_category'),
    path('admin/categories/<int:pk>/delete/', views.admin_delete_category, name='admin_delete_category'),
    path('admin/bookings/', views.admin_bookings, name='admin_bookings'),
    path('admin/bookings/<int:pk>/', views.admin_booking_detail, name='admin_booking_detail'),
    path('admin/reviews/', views.admin_reviews, name='admin_reviews'),
    path('admin/reviews/<int:pk>/delete/', views.admin_delete_review, name='admin_delete_review'),
    path('admin/contacts/', views.admin_contacts, name='admin_contacts'),
    path('admin/contacts/<int:pk>/resolve/', views.admin_resolve_contact, name='admin_resolve_contact'),
    path('admin/payments/', views.admin_payments_redirect, name='admin_payments'),
    path('admin/audit-logs/', views.admin_audit_logs, name='admin_audit_logs'),
    path('admin/export/<str:data_type>/', views.admin_export_csv, name='admin_export_csv'),
]

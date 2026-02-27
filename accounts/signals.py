from django.db.models.signals import post_save
from django.dispatch import receiver
from django.conf import settings
from .models import ProviderProfile


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_provider_profile(sender, instance, created, **kwargs):
    """Auto-create a ProviderProfile when a provider user is created (if not already exists)."""
    if created and instance.role == 'provider':
        ProviderProfile.objects.get_or_create(
            user=instance,
            defaults={'business_name': instance.full_name}
        )

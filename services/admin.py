from django.contrib import admin
from .models import Category, Service


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'is_active', 'order', 'service_count')
    list_editable = ('is_active', 'order')
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ('name',)

    def service_count(self, obj):
        return obj.service_count


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ('title', 'provider', 'category', 'price', 'duration_minutes', 'is_active', 'created_at')
    list_filter = ('category', 'is_active')
    search_fields = ('title', 'provider__full_name')
    prepopulated_fields = {'slug': ('title',)}

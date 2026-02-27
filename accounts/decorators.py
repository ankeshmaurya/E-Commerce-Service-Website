from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages


def role_required(allowed_roles):
    """Decorator to restrict views to specific user roles."""
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                messages.warning(request, 'Please log in to access this page.')
                return redirect('accounts:login')
            if request.user.role not in allowed_roles:
                messages.error(request, 'You do not have permission to access this page.')
                return redirect('core:home')
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator


def customer_required(view_func):
    """Allow only customers."""
    return role_required(['user'])(view_func)


def provider_required(view_func):
    """Allow only service providers."""
    return role_required(['provider'])(view_func)


def admin_required(view_func):
    """Allow only admins."""
    return role_required(['admin'])(view_func)

from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib import messages
from .forms import (
    CustomerRegistrationForm,
    ProviderRegistrationForm,
    CustomLoginForm,
    UserProfileForm,
    ProviderProfileForm,
)
from .decorators import provider_required


def register_customer(request):
    """Customer registration view."""
    if request.user.is_authenticated:
        return redirect('core:home')

    if request.method == 'POST':
        form = CustomerRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f'Welcome, {user.full_name}! Your account has been created.')
            return redirect('core:home')
    else:
        form = CustomerRegistrationForm()

    return render(request, 'accounts/register_customer.html', {'form': form})


def register_provider(request):
    """Service provider registration view."""
    if request.user.is_authenticated:
        return redirect('core:home')

    if request.method == 'POST':
        form = ProviderRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(
                request,
                'Your provider account has been created! It is pending admin approval.'
            )
            return redirect('dashboard:provider_dashboard')
    else:
        form = ProviderRegistrationForm()

    return render(request, 'accounts/register_provider.html', {'form': form})


def login_view(request):
    """Custom login view."""
    if request.user.is_authenticated:
        return redirect('core:home')

    if request.method == 'POST':
        form = CustomLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f'Welcome back, {user.full_name}!')

            # Redirect based on role
            next_url = request.GET.get('next')
            if next_url:
                return redirect(next_url)
            if user.role == 'admin':
                return redirect('dashboard:admin_dashboard')
            elif user.role == 'provider':
                return redirect('dashboard:provider_dashboard')
            return redirect('core:home')
    else:
        form = CustomLoginForm()

    return render(request, 'accounts/login.html', {'form': form})


def logout_view(request):
    """Logout view."""
    if request.method == 'POST':
        logout(request)
        messages.info(request, 'You have been logged out.')
        return redirect('core:home')
    # GET request - also allow for convenience
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('core:home')


@login_required
def profile_view(request):
    """User profile view and edit."""
    user = request.user

    if request.method == 'POST':
        form = UserProfileForm(request.POST, request.FILES, instance=user)
        provider_form = None

        if user.is_provider and hasattr(user, 'provider_profile'):
            provider_form = ProviderProfileForm(request.POST, instance=user.provider_profile)
            if form.is_valid() and provider_form.is_valid():
                form.save()
                provider_form.save()
                messages.success(request, 'Profile updated successfully!')
                return redirect('accounts:profile')
        elif form.is_valid():
            form.save()
            messages.success(request, 'Profile updated successfully!')
            return redirect('accounts:profile')
    else:
        form = UserProfileForm(instance=user)
        provider_form = None
        if user.is_provider and hasattr(user, 'provider_profile'):
            provider_form = ProviderProfileForm(instance=user.provider_profile)

    return render(request, 'accounts/profile.html', {
        'form': form,
        'provider_form': provider_form,
    })


@login_required
def change_password(request):
    """Change password view."""
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, 'Password changed successfully!')
            return redirect('accounts:profile')
    else:
        form = PasswordChangeForm(request.user)

    # Style the form fields
    for field in form.fields.values():
        field.widget.attrs.update({
            'class': 'w-full px-4 py-3 border border-slate-300 rounded-xl focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 transition-all duration-200'
        })

    return render(request, 'accounts/change_password.html', {'form': form})

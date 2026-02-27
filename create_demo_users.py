from accounts.models import CustomUser

def create_demo_users():
    demo_users = [
        {
            'email': 'demo_user@example.com',
            'password': 'DemoUser123!',
            'full_name': 'Demo Customer',
            'role': 'user',
        },
        {
            'email': 'demo_provider@example.com',
            'password': 'DemoProvider123!',
            'full_name': 'Demo Provider',
            'role': 'provider',
        },
        {
            'email': 'demo_admin@example.com',
            'password': 'DemoAdmin123!',
            'full_name': 'Demo Admin',
            'role': 'admin',
            'is_staff': True,
            'is_superuser': True,
        },
    ]
    for user_data in demo_users:
        email = user_data['email']
        if not CustomUser.objects.filter(email=email).exists():
            data = user_data.copy()
            password = data.pop('password')
            CustomUser.objects.create_user(password=password, **data)
            print(f"Created: {email}")
        else:
            print(f"Already exists: {email}")

if __name__ == "__main__":
    create_demo_users()

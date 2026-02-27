# ServiceHub - Service Booking Platform

A comprehensive service booking platform built with Django that connects customers with service providers. Features role-based access, real-time booking, payment tracking, and admin analytics.

## 🌟 Features

### For Customers
- Browse services by category
- Book appointments with time slot selection
- Track booking status
- Leave reviews and ratings
- Payment history

### For Service Providers
- Manage services and pricing
- Set availability and time slots
- Review and confirm booking requests
- Track earnings and payments
- Export earnings reports (CSV)
- Respond to customer reviews

### For Administrators
- User and provider management
- Provider approval workflow
- Category management
- Platform-wide analytics dashboard
- Payment and revenue tracking
- Review moderation
- Audit logs for all actions
- Export data (CSV)

## 🏗️ Architecture

### Django Apps
- **accounts** - Custom user model with roles (Customer/Provider/Admin)
- **services** - Service categories and listings
- **bookings** - Booking flow with time slot management
- **payments** - Payment records and earnings tracking
- **reviews** - Customer reviews and provider responses
- **dashboard** - Provider and admin dashboards
- **notifications** - In-app notification system
- **core** - Marketing pages, contact forms, and utilities

### Key Features
- Role-based authentication and authorization
- Atomic slot booking to prevent double bookings
- Real-time notifications
- Audit logging for accountability
- Responsive UI with Tailwind CSS
- Chart.js for analytics visualization
- CSV export functionality

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- pip
- virtualenv

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd Service
   ```

2. **Create and activate virtual environment**
   
   Windows:
   ```bash
   python -m venv venv
   venv\Scripts\activate
   ```
   
   macOS/Linux:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**
   
   Create a `.env` file in the project root:
   ```
   SECRET_KEY=your-secret-key-here
   DEBUG=True
   ALLOWED_HOSTS=localhost,127.0.0.1
   EMAIL_HOST=smtp.gmail.com
   EMAIL_PORT=587
   EMAIL_USE_TLS=True
   EMAIL_HOST_USER=your-email@gmail.com
   EMAIL_HOST_PASSWORD=your-app-password
   ```

5. **Run database migrations**
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   ```

6. **Create superuser account**
   ```bash
   python manage.py createsuperuser
   ```

7. **(Optional) Load demo data**
   ```bash
   python populate_demo.py
   ```

8. **Start the development server**
   ```bash
   python manage.py runserver
   ```

9. **Access the application**
   - Main site: http://127.0.0.1:8000/
   - Admin login: http://127.0.0.1:8000/accounts/login/
   - Django admin: http://127.0.0.1:8000/django-admin/

## 👥 Demo Accounts

If you ran the demo data script, use these accounts:

### Admin
- **Email**: admin@example.com
- **Password**: password123

### Provider
- **Email**: provider@example.com
- **Password**: password123

### Customer
- **Email**: customer@example.com
- **Password**: password123

## 📱 Usage Guide

### Customer Workflow
1. Browse services on the homepage
2. Select a service and choose a date
3. Pick an available time slot
4. Confirm booking (creates pending request)
5. Track booking status in "My Bookings"
6. Complete payment (cash on service)
7. Leave review after service completion

### Provider Workflow
1. Register as a service provider
2. Wait for admin approval
3. Add services with pricing and duration
4. Set availability and time slots
5. Review booking requests
6. Confirm or reject bookings
7. Mark payments as received
8. View earnings and export reports

### Admin Workflow
1. Log in as administrator
2. Review pending provider approvals
3. Manage service categories
4. Monitor platform analytics
5. Handle payment disputes
6. Moderate reviews
7. Export platform data
8. Review audit logs

## 🔧 Configuration

### Database
- **Development**: SQLite (default)
- **Production**: PostgreSQL (recommended)

To use PostgreSQL, update `settings.py`:
```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'service_booking',
        'USER': 'postgres',
        'PASSWORD': 'your-password',
        'HOST': 'localhost',
        'PORT': '5432',
    }
}
```

### Email Settings
Configure email in `.env` for:
- User registration emails
- Password reset functionality
- Booking notifications

### Static Files
For production, set up proper static file serving:
```bash
python manage.py collectstatic
```

## 🧪 Testing

Run the test suite:
```bash
python manage.py test
```

Run tests for specific apps:
```bash
python manage.py test accounts
python manage.py test bookings
```

## 📊 Analytics & Reporting

### Admin Dashboard Features
- Real-time KPIs (users, bookings, revenue)
- Booking trend charts (30 days)
- Category-wise booking distribution
- Provider performance metrics
- Review analytics

### Provider Analytics
- Monthly earnings tracking
- Service popularity metrics
- Customer satisfaction scores
- Booking completion rates

### Export Capabilities
- Earnings reports (CSV)
- Booking data (CSV)
- User lists (CSV)
- Payment records (CSV)

## 🔒 Security Features

- Role-based access control
- CSRF protection
- SQL injection prevention
- XSS protection
- Secure password hashing
- Audit logging for sensitive actions

## 🌐 Deployment

### Production Checklist
- [ ] Set `DEBUG=False`
- [ ] Configure proper `SECRET_KEY`
- [ ] Set up production database
- [ ] Configure email settings
- [ ] Set up static file serving
- [ ] Configure domain in `ALLOWED_HOSTS`
- [ ] Set up SSL certificate
- [ ] Configure backup strategy

### Docker Deployment
```dockerfile
# Dockerfile example
FROM python:3.9
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

For issues and questions:
1. Check the documentation
2. Search existing issues
3. Create a new issue with details
4. Include steps to reproduce bugs

## 🗺️ Roadmap

- [ ] Real-time notifications with WebSockets
- [ ] Online payment integration (Stripe)
- [ ] Mobile app (React Native)
- [ ] Advanced analytics dashboard
- [ ] Multi-language support
- [ ] SMS notifications
- [ ] Calendar integration
- [ ] Automated reminders

## 📈 Performance

- Optimized database queries with `select_related`
- Efficient pagination for large datasets
- Cached frequently accessed data
- Compressed static assets
- Database indexing for common queries

## 📚 Documentation

- [API Documentation](docs/api.md)
- [Database Schema](docs/schema.md)
- [Deployment Guide](docs/deployment.md)
- [Contributing Guide](docs/contributing.md)

---

Built with ❤️ using Django and Tailwind CSS

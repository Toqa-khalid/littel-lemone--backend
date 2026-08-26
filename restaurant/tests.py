from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APITestCase
from rest_framework import status
from rest_framework.authtoken.models import Token

from .models import MenuItem, Booking


class MenuItemModelTest(APITestCase):
    def test_menuitem_str(self):
        item = MenuItem.objects.create(title='Greek Salad', price=12.50, inventory=10)
        self.assertEqual(str(item), 'Greek Salad - 12.50')


class MenuItemsAPITest(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='tester', password='StrongPass123')
        self.token = Token.objects.create(user=self.user)
        MenuItem.objects.create(title='Bruschetta', price=8.00, inventory=20)

    def test_get_menu_items_unauthenticated(self):
        """Menu list should be readable without authentication."""
        response = self.client.get('/api/menu-items/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']) if 'results' in response.data else len(response.data), 1)

    def test_create_menu_item_requires_auth(self):
        """Creating a menu item without a token should be rejected."""
        response = self.client.post('/api/menu-items/', {
            'title': 'Lemon Cake', 'price': 6.00, 'inventory': 5
        })
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_create_menu_item_authenticated(self):
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.token.key)
        response = self.client.post('/api/menu-items/', {
            'title': 'Lemon Cake', 'price': 6.00, 'inventory': 5
        })
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(MenuItem.objects.count(), 2)


class BookingAPITest(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='tester2', password='StrongPass123')
        self.token = Token.objects.create(user=self.user)
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.token.key)

    def test_create_booking(self):
        response = self.client.post('/api/bookings/', {
            'name': 'Mario',
            'no_of_guests': 4,
            'booking_date': timezone.now().isoformat(),
        })
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Booking.objects.count(), 1)

    def test_list_bookings(self):
        Booking.objects.create(name='Adrian', no_of_guests=2, booking_date=timezone.now())
        response = self.client.get('/api/bookings/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)


class RegistrationAPITest(APITestCase):
    def test_user_registration(self):
        """Djoser registration endpoint should create a new user."""
        response = self.client.post('/auth/users/', {
            'username': 'newuser',
            'password': 'StrongPass123',
            're_password': 'StrongPass123',
        })
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(User.objects.filter(username='newuser').exists())

    def test_token_login(self):
        User.objects.create_user(username='loginuser', password='StrongPass123')
        response = self.client.post('/auth/token/login/', {
            'username': 'loginuser',
            'password': 'StrongPass123',
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('auth_token', response.data)

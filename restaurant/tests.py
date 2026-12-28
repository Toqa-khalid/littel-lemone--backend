from datetime import timedelta
from io import StringIO

from django.contrib.auth.models import User
from django.core.management import call_command
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from .models import Booking, MenuItem


def future(days=1):
    return (timezone.now() + timedelta(days=days)).isoformat()


class AuthMixin:
    def authenticate(self, username='tester', staff=False):
        self.user = User.objects.create_user(username=username, password='StrongPass123', is_staff=staff)
        self.token = Token.objects.create(user=self.user)
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.token.key)
        return self.user


class ModelTests(APITestCase):
    def test_menuitem_str(self):
        item = MenuItem.objects.create(title='Greek Salad', price=12.50, inventory=10)
        self.assertEqual(str(item), 'Greek Salad - 12.50')

    def test_booking_str(self):
        booking = Booking.objects.create(name='Adrian', no_of_guests=2, booking_date=timezone.now())
        self.assertIn('Adrian (2 guests)', str(booking))


class HomePageTest(APITestCase):
    def test_home_page_renders(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertContains(response, 'Little Lemon')


class MenuItemsAPITest(AuthMixin, APITestCase):
    def setUp(self):
        MenuItem.objects.create(title='Bruschetta', price=8.00, inventory=20)
        MenuItem.objects.create(title='Greek Salad', price=12.50, inventory=10)
        MenuItem.objects.create(title='Lemon Dessert', price=6.00, inventory=15)

    def test_list_is_public_and_paginated(self):
        response = self.client.get('/api/menu-items/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 3)
        self.assertEqual(len(response.data['results']), 3)

    def test_search_and_ordering(self):
        response = self.client.get('/api/menu-items/?search=lemon')
        self.assertEqual([i['title'] for i in response.data['results']], ['Lemon Dessert'])
        response = self.client.get('/api/menu-items/?ordering=-price')
        self.assertEqual(response.data['results'][0]['title'], 'Greek Salad')

    def test_retrieve_single_item(self):
        item = MenuItem.objects.get(title='Bruschetta')
        response = self.client.get(f'/api/menu-items/{item.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['title'], 'Bruschetta')

    def test_create_requires_auth(self):
        response = self.client.post('/api/menu-items/', {'title': 'Lemon Cake', 'price': 6.00, 'inventory': 5})
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_regular_user_cannot_change_menu(self):
        self.authenticate()
        response = self.client.post('/api/menu-items/', {'title': 'Lemon Cake', 'price': 6.00, 'inventory': 5})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_create_as_staff(self):
        self.authenticate(staff=True)
        response = self.client.post('/api/menu-items/', {'title': 'Lemon Cake', 'price': 6.00, 'inventory': 5})
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(MenuItem.objects.count(), 4)

    def test_rejects_invalid_price_and_inventory(self):
        self.authenticate(staff=True)
        response = self.client.post('/api/menu-items/', {'title': 'Free Food', 'price': 0, 'inventory': -1})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('price', response.data)
        self.assertIn('inventory', response.data)

    def test_update_and_delete(self):
        self.authenticate(staff=True)
        item = MenuItem.objects.get(title='Bruschetta')
        response = self.client.put(
            f'/api/menu-items/{item.id}/', {'title': 'Bruschetta', 'price': 9.00, 'inventory': 18}
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        item.refresh_from_db()
        self.assertEqual(float(item.price), 9.00)

        response = self.client.delete(f'/api/menu-items/{item.id}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(MenuItem.objects.filter(id=item.id).exists())


class BookingAPITest(AuthMixin, APITestCase):
    def test_bookings_are_private(self):
        Booking.objects.create(name='Adrian', no_of_guests=2, booking_date=timezone.now())
        response = self.client.get('/api/bookings/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_create_booking_is_linked_to_user(self):
        user = self.authenticate()
        response = self.client.post('/api/bookings/', {'name': 'Mario', 'no_of_guests': 4, 'booking_date': future()})
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['user'], 'tester')
        self.assertEqual(Booking.objects.get().user, user)

    def test_users_only_see_their_own_bookings(self):
        other = User.objects.create_user(username='other', password='StrongPass123')
        Booking.objects.create(user=other, name='Other', no_of_guests=2, booking_date=timezone.now())
        user = self.authenticate()
        Booking.objects.create(user=user, name='Mine', no_of_guests=2, booking_date=timezone.now())
        response = self.client.get('/api/bookings/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([b['name'] for b in response.data['results']], ['Mine'])

    def test_cannot_open_someone_elses_booking(self):
        other = User.objects.create_user(username='other', password='StrongPass123')
        booking = Booking.objects.create(user=other, name='Other', no_of_guests=2, booking_date=timezone.now())
        self.authenticate()
        self.assertEqual(self.client.get(f'/api/bookings/{booking.id}/').status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(self.client.delete(f'/api/bookings/{booking.id}/').status_code, status.HTTP_404_NOT_FOUND)
        self.assertTrue(Booking.objects.filter(id=booking.id).exists())

    def test_staff_see_all_bookings(self):
        for i in range(3):
            u = User.objects.create_user(username=f'u{i}', password='StrongPass123')
            Booking.objects.create(user=u, name=f'Guest {i}', no_of_guests=2, booking_date=timezone.now())
        self.authenticate(username='manager', staff=True)
        self.assertEqual(self.client.get('/api/bookings/').data['count'], 3)

    def test_rejects_booking_when_slot_is_full(self):
        when = timezone.now() + timedelta(days=3)
        other = User.objects.create_user(username='other', password='StrongPass123')
        Booking.objects.create(user=other, name='Big party', no_of_guests=Booking.SLOT_CAPACITY - 2, booking_date=when)
        self.authenticate()
        ok = self.client.post('/api/bookings/', {'name': 'Mario', 'no_of_guests': 2, 'booking_date': when.isoformat()})
        self.assertEqual(ok.status_code, status.HTTP_201_CREATED)
        full = self.client.post(
            '/api/bookings/', {'name': 'Luigi', 'no_of_guests': 1, 'booking_date': when.isoformat()}
        )
        self.assertEqual(full.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('booking_date', full.data)

    def test_rejects_past_date(self):
        self.authenticate()
        past = (timezone.now() - timedelta(days=1)).isoformat()
        response = self.client.post('/api/bookings/', {'name': 'Mario', 'no_of_guests': 2, 'booking_date': past})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('booking_date', response.data)

    def test_rejects_invalid_guest_count(self):
        self.authenticate()
        for guests in (0, Booking.MAX_GUESTS + 1):
            response = self.client.post(
                '/api/bookings/', {'name': 'Mario', 'no_of_guests': guests, 'booking_date': future()}
            )
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST, guests)

    def test_rejects_blank_name(self):
        self.authenticate()
        response = self.client.post('/api/bookings/', {'name': '   ', 'no_of_guests': 2, 'booking_date': future()})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_update_and_delete_booking(self):
        user = self.authenticate()
        booking = Booking.objects.create(
            user=user, name='Mario', no_of_guests=2, booking_date=timezone.now() + timedelta(days=2)
        )
        response = self.client.patch(f'/api/bookings/{booking.id}/', {'no_of_guests': 6})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        booking.refresh_from_db()
        self.assertEqual(booking.no_of_guests, 6)

        response = self.client.delete(f'/api/bookings/{booking.id}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)


class AuthAPITest(APITestCase):
    def test_user_registration(self):
        response = self.client.post(
            '/auth/users/',
            {
                'username': 'newuser',
                'password': 'StrongPass123',
                're_password': 'StrongPass123',
            },
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(User.objects.filter(username='newuser').exists())

    def test_registration_rejects_mismatched_passwords(self):
        response = self.client.post(
            '/auth/users/',
            {
                'username': 'newuser',
                'password': 'StrongPass123',
                're_password': 'Different123',
            },
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_token_login_and_logout(self):
        User.objects.create_user(username='loginuser', password='StrongPass123')
        response = self.client.post('/auth/token/login/', {'username': 'loginuser', 'password': 'StrongPass123'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        token = response.data['auth_token']

        self.client.credentials(HTTP_AUTHORIZATION='Token ' + token)
        response = self.client.post('/auth/token/logout/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Token.objects.filter(key=token).exists())

    def test_wrong_password_is_rejected(self):
        User.objects.create_user(username='loginuser', password='StrongPass123')
        response = self.client.post('/auth/token/login/', {'username': 'loginuser', 'password': 'wrong'})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class DocsTest(APITestCase):
    def test_openapi_schema_and_swagger(self):
        self.assertEqual(self.client.get(reverse('schema')).status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.get(reverse('swagger-ui')).status_code, status.HTTP_200_OK)


class SeedCommandTest(APITestCase):
    def test_seed_menu_is_idempotent(self):
        call_command('seed_menu', stdout=StringIO())
        count = MenuItem.objects.count()
        self.assertGreater(count, 0)
        call_command('seed_menu', stdout=StringIO())
        self.assertEqual(MenuItem.objects.count(), count)

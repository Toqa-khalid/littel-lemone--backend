from django.db.models import Sum
from django.utils import timezone
from rest_framework import serializers

from .models import Booking, MenuItem


class MenuItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = MenuItem
        fields = ['id', 'title', 'price', 'inventory']

    def validate_title(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError('Title cannot be blank.')
        return value


class BookingSerializer(serializers.ModelSerializer):
    user = serializers.ReadOnlyField(source='user.username')

    class Meta:
        model = Booking
        fields = ['id', 'user', 'name', 'no_of_guests', 'booking_date']

    def validate_name(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError('Name cannot be blank.')
        return value

    def validate_booking_date(self, value):
        if value < timezone.now():
            raise serializers.ValidationError('Booking date cannot be in the past.')
        return value

    def validate(self, attrs):
        """Reject a booking if the time slot would exceed the restaurant's capacity."""
        date = attrs.get('booking_date', getattr(self.instance, 'booking_date', None))
        guests = attrs.get('no_of_guests', getattr(self.instance, 'no_of_guests', 1))
        others = Booking.objects.filter(booking_date=date)
        if self.instance:
            others = others.exclude(pk=self.instance.pk)
        booked = others.aggregate(total=Sum('no_of_guests'))['total'] or 0
        if booked + guests > Booking.SLOT_CAPACITY:
            left = max(Booking.SLOT_CAPACITY - booked, 0)
            raise serializers.ValidationError(
                {'booking_date': f'This time slot is almost full. Only {left} seats are left.'}
            )
        return attrs

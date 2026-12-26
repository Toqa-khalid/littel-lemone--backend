from decimal import Decimal

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class MenuItem(models.Model):
    title = models.CharField(max_length=255, db_index=True)
    price = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        db_index=True,
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    inventory = models.SmallIntegerField(default=0, validators=[MinValueValidator(0)])

    class Meta:
        ordering = ['id']

    def __str__(self):
        return f'{self.title} - {self.price:.2f}'


class Booking(models.Model):
    MAX_GUESTS = 10

    name = models.CharField(max_length=255)
    no_of_guests = models.SmallIntegerField(
        default=1,
        validators=[MinValueValidator(1), MaxValueValidator(MAX_GUESTS)],
    )
    booking_date = models.DateTimeField(db_index=True)

    class Meta:
        ordering = ['booking_date']

    def __str__(self):
        return f'{self.name} ({self.no_of_guests} guests) - {self.booking_date}'

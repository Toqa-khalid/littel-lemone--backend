from django.db import models


class MenuItem(models.Model):
    title = models.CharField(max_length=255, db_index=True)
    price = models.DecimalField(max_digits=6, decimal_places=2, db_index=True)
    inventory = models.SmallIntegerField(default=0)

    def __str__(self):
        return f'{self.title} - {self.price}'


class Booking(models.Model):
    name = models.CharField(max_length=255)
    no_of_guests = models.SmallIntegerField(default=1)
    booking_date = models.DateTimeField()

    def __str__(self):
        return f'{self.name} ({self.no_of_guests} guests) - {self.booking_date}'

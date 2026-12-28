from django.core.management.base import BaseCommand

from restaurant.models import MenuItem

MENU = [
    ('Greek Salad', '12.50', 24),
    ('Bruschetta', '7.99', 30),
    ('Grilled Fish', '22.00', 12),
    ('Pasta Primavera', '15.50', 20),
    ('Lemon Dessert', '6.00', 18),
]


class Command(BaseCommand):
    help = 'Add sample Little Lemon menu items (skips ones that already exist).'

    def handle(self, *args, **options):
        created = 0
        for title, price, inventory in MENU:
            _, was_created = MenuItem.objects.get_or_create(
                title=title, defaults={'price': price, 'inventory': inventory}
            )
            created += was_created
        self.stdout.write(self.style.SUCCESS(f'Added {created} menu items ({len(MENU) - created} already existed).'))

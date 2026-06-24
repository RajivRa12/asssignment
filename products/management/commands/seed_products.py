import random
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from datetime import timedelta
from products.models import Product

class Command(BaseCommand):
    help = 'Seeds the database with 200,000 products efficiently'

    def handle(self, *args, **options):
        self.stdout.write('Clearing existing products...')
        Product.objects.all().delete()

        self.stdout.write('Generating 200,000 products...')
        
        categories = ['Electronics', 'Clothing', 'Home', 'Books', 'Sports', 'Beauty', 'Toys', 'Automotive']
        adjectives = ['Super', 'Premium', 'Eco', 'Deluxe', 'Smart', 'Classic', 'Pro', 'Ultra', 'Mini', 'Wireless']
        nouns = ['Widget', 'Gadget', 'Device', 'Item', 'Tool', 'Hub', 'Pack', 'Kit', 'Link', 'Box']

        batch_size = 10000
        total_products = 200000
        products = []
        
        now = timezone.now()

        # Wrap everything in a single transaction for maximum insertion speed
        with transaction.atomic():
            for i in range(total_products):
                name = f"{random.choice(adjectives)} {random.choice(nouns)} {i + 1}"
                category = random.choice(categories)
                price = round(random.uniform(5.0, 999.99), 2)
                
                # Assign distinct timestamps so they sort deterministically
                # Decrementing by i minutes/seconds ensures a clean chronological order for newest-first testing
                created_at = now - timedelta(seconds=i)
                updated_at = created_at  # initially same

                product = Product(
                    name=name,
                    category=category,
                    price=price,
                    created_at=created_at,
                    updated_at=updated_at
                )
                products.append(product)

                if len(products) >= batch_size:
                    Product.objects.bulk_create(products)
                    self.stdout.write(f"Inserted {i + 1} / {total_products} products...")
                    products = []

            # Insert any remaining products
            if products:
                Product.objects.bulk_create(products)
                self.stdout.write(f"Inserted remaining products.")

        self.stdout.write(self.style.SUCCESS('Successfully seeded 200,000 products!'))

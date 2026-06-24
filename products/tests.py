from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from datetime import timedelta
import time
from rest_framework import status
from products.models import Product

class ProductAPITests(TestCase):
    def setUp(self):
        # Create some base categories and products with specific timestamps
        self.now = timezone.now()
        
        # We set distinct updated_at timestamps to test pagination ordering
        self.p1 = Product.objects.create(
            name="Product 1",
            category="Electronics",
            price=10.00
        )
        self.p1.created_at = self.now - timedelta(seconds=5)
        self.p1.updated_at = self.now - timedelta(seconds=5)
        self.p1.save()

        self.p2 = Product.objects.create(
            name="Product 2",
            category="Electronics",
            price=20.00
        )
        self.p2.created_at = self.now - timedelta(seconds=4)
        self.p2.updated_at = self.now - timedelta(seconds=4)
        self.p2.save()

        self.p3 = Product.objects.create(
            name="Product 3",
            category="Clothing",
            price=30.00
        )
        self.p3.created_at = self.now - timedelta(seconds=3)
        self.p3.updated_at = self.now - timedelta(seconds=3)
        self.p3.save()

        self.p4 = Product.objects.create(
            name="Product 4",
            category="Electronics",
            price=40.00
        )
        self.p4.created_at = self.now - timedelta(seconds=2)
        self.p4.updated_at = self.now - timedelta(seconds=2)
        self.p4.save()

        self.p5 = Product.objects.create(
            name="Product 5",
            category="Clothing",
            price=50.00
        )
        self.p5.created_at = self.now - timedelta(seconds=1)
        self.p5.updated_at = self.now - timedelta(seconds=1)
        self.p5.save()

        self.url = reverse('product-list')

    def test_category_filtering(self):
        # Filter by Electronics
        response = self.client.get(self.url, {'category': 'Electronics'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Verify only Electronics category products are returned
        for prod in response.data['results']:
            self.assertEqual(prod['category'], 'Electronics')
        self.assertEqual(len(response.data['results']), 3) # Product 1, 2, 4

    def test_cursor_pagination_ordering(self):
        # Order should be newest updated_at first
        # Items: p5 (newest), p4, p3, p2, p1 (oldest)
        response = self.client.get(self.url, {'limit': 3})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        results = response.data['results']
        self.assertEqual(len(results), 3)
        self.assertEqual(results[0]['id'], self.p5.id)
        self.assertEqual(results[1]['id'], self.p4.id)
        self.assertEqual(results[2]['id'], self.p3.id)

    def test_snapshot_consistency(self):
        # 1. Fetch first page with limit=2
        # Expected returned: p5, p4
        response_page1 = self.client.get(self.url, {'limit': 2})
        self.assertEqual(response_page1.status_code, status.HTTP_200_OK)
        
        results_p1 = response_page1.data['results']
        self.assertEqual(len(results_p1), 2)
        self.assertEqual(results_p1[0]['id'], self.p5.id)
        self.assertEqual(results_p1[1]['id'], self.p4.id)
        
        # Grab snapshot timestamp
        snapshot_time = response_page1.data['snapshot_timestamp']
        next_url = response_page1.data['next']
        
        # 2. Add a new product that is newer than all existing ones (normally goes to page 1)
        p_new = Product.objects.create(
            name="New Product 6",
            category="Electronics",
            price=60.00
        )
        # Ensure it has a newer timestamp (current time)
        p_new.created_at = timezone.now()
        p_new.updated_at = timezone.now()
        p_new.save()

        # 3. Modify an existing product that is in page 2 (p2 or p1)
        # Normally, updating it makes its updated_at current, bubbling it to the top (page 1)
        # Let's update Product 1
        self.p1.name = "Updated Product 1"
        self.p1.updated_at = timezone.now() # current time (after snapshot)
        self.p1.save()

        # 4. Fetch the second page using the next_url generated from page 1
        # This next_url includes the cursor AND the snapshot_timestamp.
        # Under snapshot consistency:
        # - The new product (p_new) should be ignored.
        # - The updated product (p1) should NOT bubble up to page 1 or cause duplicates on page 2.
        # Wait, since p1 was updated to a time AFTER the snapshot, it is filtered out of the active set.
        # So we should get the remaining products that were in the snapshot: p3, p2.
        # (p1 is filtered out because it was modified after the snapshot).
        response_page2 = self.client.get(next_url)
        self.assertEqual(response_page2.status_code, status.HTTP_200_OK)
        
        results_p2 = response_page2.data['results']
        self.assertEqual(len(results_p2), 2)
        
        # The returned items should be p3 and p2
        # (p5, p4 were page 1; p_new is ignored; p1 is excluded because it's modified after snapshot)
        self.assertEqual(results_p2[0]['id'], self.p3.id)
        self.assertEqual(results_p2[1]['id'], self.p2.id)

        # Verify that the newly created product (p_new) is NOT present anywhere in the paginated response
        for item in results_p2:
            self.assertNotEqual(item['id'], p_new.id)
            self.assertNotEqual(item['id'], self.p1.id)

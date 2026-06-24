from django.db import models

class Product(models.Model):
    name = models.CharField(max_length=255)
    category = models.CharField(max_length=100, db_index=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    # Note: We will manually update updated_at during seeding to create varied timestamps, 
    # but use auto_now=True for normal updates.
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            # Index for category filtering + cursor pagination (newest first: updated_at DESC, id DESC)
            models.Index(fields=['category', '-updated_at', '-id'], name='idx_prod_cat_upd_id'),
            # Index for global cursor pagination (newest first: updated_at DESC, id DESC)
            models.Index(fields=['-updated_at', '-id'], name='idx_prod_upd_id'),
        ]

    def __str__(self):
        return self.name

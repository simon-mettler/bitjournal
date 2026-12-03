"""
A user's places.
No dependency on other apps; events point at a place.
"""
from django.conf import settings
from django.db import models
from uuid import uuid7


class Place(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='places',
    )

    name = models.CharField(max_length=200, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    is_favorite = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name', 'created_at', 'id']
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'latitude', 'longitude'],
                name='place_unique_user_coordinates',
            ),
            models.CheckConstraint(
                condition=models.Q(
                    latitude__gte=-90, latitude__lte=90,
                    longitude__gte=-180, longitude__lte=180,
                ),
                name='place_coordinates_in_range',
            ),
        ]

    def __str__(self):
        return f"{self.name or f'{self.latitude}, {self.longitude}'} ({self.user})"

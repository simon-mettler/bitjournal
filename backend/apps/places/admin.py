from django.contrib import admin
from .models import Place


@admin.register(Place)
class PlaceAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "name", "latitude", "longitude", "is_favorite", "created_at")
    readonly_fields = ("created_at", "updated_at")

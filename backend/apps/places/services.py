from .models import Place


def place_at(user, latitude, longitude, name=''):
    place, created = Place.objects.get_or_create(
        user=user, latitude=latitude, longitude=longitude, defaults={'name': name},
    )
    if not created and name and not place.name:
        place.name = name
        place.save(update_fields=['name', 'updated_at'])
    return place, created

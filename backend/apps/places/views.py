from django.db import IntegrityError, transaction
from django.db.models import Count, Max

from rest_framework import status, viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import Place
from .serializers import PlaceSerializer
from .services import place_at

TAKEN_MESSAGE = 'You already have a place at exactly this point.'


class PlaceViewSet(viewsets.ModelViewSet):
    serializer_class = PlaceSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'post', 'patch', 'delete', 'head', 'options']

    def get_queryset(self):
        return (
            Place.objects.filter(user=self.request.user)
            .annotate(event_count=Count('events'), last_used_at=Max('events__occurred_at'))
            .order_by('name', 'created_at', 'id')
        )

    def _response(self, place, **kwargs):
        return Response(self.get_serializer(self.get_queryset().get(pk=place.pk)).data, **kwargs)

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        place, created = place_at(
            request.user, data['latitude'], data['longitude'], data.get('name', ''))
        if data.get('is_favorite') and not place.is_favorite:
            place.is_favorite = True
            place.save(update_fields=['is_favorite', 'updated_at'])
        return self._response(place, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)

    def partial_update(self, request, *args, **kwargs):
        place = self.get_object()
        serializer = self.get_serializer(place, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        try:
            with transaction.atomic():
                serializer.save()
        except IntegrityError:
            raise ValidationError({'detail': TAKEN_MESSAGE})
        return self._response(place)

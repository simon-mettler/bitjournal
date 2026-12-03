from decimal import Decimal

from rest_framework import serializers
from .models import Place


class CoordinateField(serializers.FloatField):
    def __init__(self, limit, **kwargs):
        super().__init__(min_value=-limit, max_value=limit, **kwargs)

    def to_internal_value(self, data):
        return Decimal(str(round(super().to_internal_value(data), 6)))


class PlaceSummarySerializer(serializers.ModelSerializer):
    latitude = CoordinateField(90)
    longitude = CoordinateField(180)

    class Meta:
        model = Place
        fields = ['id', 'name', 'latitude', 'longitude', 'is_favorite']


class PlaceSerializer(PlaceSummarySerializer):
    name = serializers.CharField(
        required=False, allow_blank=True, max_length=200, trim_whitespace=True)
    event_count = serializers.IntegerField(read_only=True)
    last_used_at = serializers.DateTimeField(read_only=True)

    class Meta(PlaceSummarySerializer.Meta):
        fields = PlaceSummarySerializer.Meta.fields + ['event_count', 'last_used_at', 'created_at']
        read_only_fields = ['id', 'created_at']

    def validate(self, attrs):
        if self.partial and ('latitude' in attrs) != ('longitude' in attrs):
            raise serializers.ValidationError('Move a place with both latitude and longitude.')
        return attrs

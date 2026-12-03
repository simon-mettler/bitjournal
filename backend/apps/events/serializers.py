from rest_framework import serializers
from apps.places.serializers import CoordinateField, PlaceSummarySerializer
from apps.signals.serializers import SignalSerializer
from .models import Event, SignalEntry


class SignalEntrySerializer(serializers.ModelSerializer):
    signal = SignalSerializer(read_only=True)

    class Meta:
        model = SignalEntry
        fields = ['id', 'signal', 'value', 'duration']


class EventSerializer(serializers.ModelSerializer):
    entries = SignalEntrySerializer(many=True, read_only=True)
    place = PlaceSummarySerializer(read_only=True)

    class Meta:
        model = Event
        fields = ['id', 'occurred_at', 'note', 'place', 'entries', 'created_at', 'updated_at']


class EventPlaceInputSerializer(serializers.Serializer):
    id = serializers.UUIDField(required=False)
    latitude = CoordinateField(90, required=False)
    longitude = CoordinateField(180, required=False)
    name = serializers.CharField(required=False, allow_blank=True, default='', max_length=200, trim_whitespace=True)

    def validate(self, attrs):
        if 'id' not in attrs and not ('latitude' in attrs and 'longitude' in attrs):
            raise serializers.ValidationError('Give either an id, or latitude and longitude.')
        return attrs


class SignalEntryInputSerializer(serializers.Serializer):
    id = serializers.UUIDField(required=False, allow_null=True)  # present = update, absent = create
    signal_id = serializers.UUIDField()
    value = serializers.DecimalField(max_digits=12, decimal_places=2, required=False, allow_null=True)
    duration = serializers.DurationField(required=False, allow_null=True)

    def validate(self, attrs):
        value = attrs.get('value')
        duration = attrs.get('duration')
        if value is not None and duration is not None:
            raise serializers.ValidationError('Only one of value or duration may be set.')
        if value is None and duration is None:
            raise serializers.ValidationError('Either value or duration must be set.')
        return attrs


class EventWriteSerializer(serializers.Serializer):
    occurred_at = serializers.DateTimeField()
    note = serializers.CharField(required=False, allow_blank=True, default='', max_length=2000)
    place = EventPlaceInputSerializer(required=False, allow_null=True, default=None)
    entries = SignalEntryInputSerializer(many=True, max_length=50)

    def validate_entries(self, value):
        if not value:
            raise serializers.ValidationError('At least one entry is required.')
        return value

from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework import serializers

from apps.signals.models import Signal
from apps.signals.serializers import SignalSerializer

from .choices import StatsWidget
from .models import AnalyticsBoard, AnalyticsWidget, WidgetCalculation, WidgetTimeframe, WidgetType
from .services import TIMEFRAMES
from .stats_layout import available_widgets, check_layout
from .widget_types import WIDGET_TYPES


def validate_tz_name(value):
    try:
        ZoneInfo(value)
    except ZoneInfoNotFoundError:
        raise serializers.ValidationError('Unknown timezone.')
    return value


MAX_WIDGET_SIGNALS = 5


class SignalStatsQuerySerializer(serializers.Serializer):
    timeframe = serializers.ChoiceField(choices=TIMEFRAMES)
    period_start = serializers.DateField()
    tz = serializers.CharField(validators=[validate_tz_name])
    calculation = serializers.ChoiceField(choices=WidgetCalculation.choices, required=False)


class SignalStatsLayoutSerializer(serializers.Serializer):
    order = serializers.ListField(child=serializers.ChoiceField(choices=StatsWidget.choices))
    hidden = serializers.ListField(child=serializers.ChoiceField(choices=StatsWidget.choices))

    def validate(self, attrs):
        try:
            check_layout(attrs['order'], attrs['hidden'])
        except DjangoValidationError as e:
            raise serializers.ValidationError(e.messages)
        if set(attrs['order']) - set(available_widgets(self.context['signal'])):
            raise serializers.ValidationError(
                {'order': 'These widgets are not all available for the signal.'})
        return attrs


class TimezoneQuerySerializer(serializers.Serializer):
    tz = serializers.CharField(validators=[validate_tz_name])


class AnalyticsWidgetSerializer(serializers.ModelSerializer):
    signals = SignalSerializer(many=True, read_only=True)
    config = serializers.JSONField(source='settings', read_only=True)

    class Meta:
        model = AnalyticsWidget
        fields = [
            'id', 'order', 'type', 'title', 'signals', 'config', 'timeframe', 'period_start', 'days',
        ]


class AnalyticsBoardSerializer(serializers.ModelSerializer):
    widgets = AnalyticsWidgetSerializer(many=True, read_only=True)

    class Meta:
        model = AnalyticsBoard
        fields = ['id', 'name', 'order', 'widgets', 'created_at']


class AnalyticsBoardCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = AnalyticsBoard
        fields = ['name']


class AnalyticsWidgetWriteSerializer(serializers.ModelSerializer):
    signal_ids = serializers.PrimaryKeyRelatedField(
        source='signal_list', many=True, queryset=Signal.objects.none(), allow_empty=False)
    config = serializers.JSONField()

    class Meta:
        model = AnalyticsWidget
        fields = ['type', 'title', 'config', 'timeframe', 'period_start', 'days', 'signal_ids']
        extra_kwargs = {'days': {'min_value': 1, 'max_value': 1095}}

    def get_fields(self):
        fields = super().get_fields()
        user = self.context['request'].user
        fields['signal_ids'].child_relation.queryset = Signal.objects.filter(user=user)
        if 'board_id' in fields:
            fields['board_id'].queryset = AnalyticsBoard.objects.filter(user=user)
        return fields

    def validate_signal_ids(self, signals):
        if len({signal.pk for signal in signals}) != len(signals):
            raise serializers.ValidationError('Duplicate signals.')
        if len(signals) > MAX_WIDGET_SIGNALS:
            raise serializers.ValidationError(f'At most {MAX_WIDGET_SIGNALS} signals.')
        return signals

    def validate(self, attrs):
        timeframe = attrs['timeframe']
        widget_type = attrs.get('type', getattr(self.instance, 'type', WidgetType.VALUE))
        definition = WIDGET_TYPES[widget_type]
        if timeframe in definition.excluded_timeframes:
            raise serializers.ValidationError({'timeframe': definition.excluded_timeframe_message})
        if timeframe in (WidgetTimeframe.QUARTER, WidgetTimeframe.YEAR):
            if attrs.get('period_start') is None:
                raise serializers.ValidationError({'period_start': 'Required for this timeframe.'})
        else:
            attrs['period_start'] = None
        if timeframe == WidgetTimeframe.LAST_DAYS:
            if attrs.get('days') is None:
                raise serializers.ValidationError({'days': 'Required for this timeframe.'})
        else:
            attrs['days'] = None
        try:
            config = definition.clean_config(attrs['config'])
            attrs['config'] = definition.config_for_signals(config, attrs['signal_list'])
        except DjangoValidationError as e:
            raise serializers.ValidationError({'config': e.messages})
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        signals = validated_data.pop('signal_list')
        return AnalyticsWidget.objects.create_with_signals(signals, **validated_data)

    @transaction.atomic
    def update(self, instance, validated_data):
        signals = validated_data.pop('signal_list')
        for name, value in validated_data.items():
            setattr(instance, name, value)
        instance.save()
        instance.set_signals(signals)
        return instance


class AnalyticsWidgetCreateSerializer(AnalyticsWidgetWriteSerializer):
    board_id = serializers.PrimaryKeyRelatedField(source='board', queryset=AnalyticsBoard.objects.none())

    class Meta(AnalyticsWidgetWriteSerializer.Meta):
        fields = [*AnalyticsWidgetWriteSerializer.Meta.fields, 'board_id']


class AnalyticsBoardUpdateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=100)
    widget_ids = serializers.ListField(child=serializers.UUIDField(), allow_empty=True, max_length=100)

    def validate_widget_ids(self, value):
        if len(value) != len(set(value)):
            raise serializers.ValidationError('Duplicate widget ids.')
        return value


class AnalyticsBoardReorderSerializer(serializers.Serializer):
    board_ids = serializers.ListField(child=serializers.UUIDField(), allow_empty=True, max_length=100)

    def validate_board_ids(self, value):
        if len(value) != len(set(value)):
            raise serializers.ValidationError('Duplicate board ids.')
        return value

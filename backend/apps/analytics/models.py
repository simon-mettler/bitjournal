"""
Analytics boards: named, ordered collections of widgets that display
information about signals.
"""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models, transaction
from uuid import uuid7

from .choices import (
    WidgetCalculation,
    WidgetChartType,
    WidgetTimeframe,
    WidgetType,
)
from .stats_layout import check_layout
from .widget_types import WIDGET_TYPES


class AnalyticsBoard(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='analytics_boards',
    )
    name = models.CharField(max_length=100)
    order = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order']
        constraints = [
            models.UniqueConstraint(fields=['user', 'name'], name='unique_analytics_board_name_per_user'),
        ]

    def __str__(self):
        return self.name


class AnalyticsWidgetManager(models.Manager):
    @transaction.atomic
    def create_with_signals(self, signals, **fields):
        widget = self.create(**fields)
        widget.set_signals(signals)
        return widget


class AnalyticsWidget(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    board = models.ForeignKey(AnalyticsBoard, on_delete=models.CASCADE, related_name='widgets')
    order = models.PositiveIntegerField(default=0)
    type = models.CharField(max_length=20, choices=WidgetType.choices, default=WidgetType.VALUE)
    title = models.CharField(max_length=100)

    # Settings of the widget type, see widget_types.py.
    config = models.JSONField(default=dict, blank=True)
    timeframe = models.CharField(max_length=20, choices=WidgetTimeframe.choices)
    period_start = models.DateField(null=True, blank=True)
    days = models.PositiveIntegerField(null=True, blank=True)

    objects = AnalyticsWidgetManager()

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"{self.title} in {self.board.name}"

    @property
    def signals(self) -> list:
        """The widget's signals in order."""
        return [link.signal for link in self.widget_signals.all()]

    @transaction.atomic
    def set_signals(self, signals) -> None:
        existing = {link.signal_id: link for link in AnalyticsWidgetSignal.objects.filter(widget=self)}
        wanted = {signal.pk for signal in signals}
        for order, signal in enumerate(signals):
            link = existing.get(signal.pk)
            if link is None:
                AnalyticsWidgetSignal.objects.create(widget=self, signal=signal, order=order)
            elif link.order != order:
                link.order = order
                link.save(update_fields=['order'])
        AnalyticsWidgetSignal.objects.filter(
            widget=self, signal_id__in=existing.keys() - wanted).delete()
        getattr(self, '_prefetched_objects_cache', {}).pop('widget_signals', None)

    @property
    def definition(self):
        return WIDGET_TYPES[self.type]

    @property
    def settings(self) -> dict:
        return self.definition.with_defaults(self.config)

    def clean(self):
        if self.timeframe in (WidgetTimeframe.QUARTER, WidgetTimeframe.YEAR) and self.period_start is None:
            raise ValidationError('Quarter and year timeframes require period_start.')
        if self.timeframe == WidgetTimeframe.LAST_DAYS and not self.days:
            raise ValidationError('Last X days timeframe requires days to be at least 1.')
        if self.type not in WIDGET_TYPES:
            return  # reported by the choices validation of the field
        if self.timeframe in self.definition.excluded_timeframes:
            raise ValidationError(self.definition.excluded_timeframe_message)
        self.config = self.definition.clean_config(self.config)


class AnalyticsWidgetSignal(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    widget = models.ForeignKey(AnalyticsWidget, on_delete=models.CASCADE, related_name='widget_signals')
    signal = models.ForeignKey(
        'signals.Signal', on_delete=models.CASCADE, related_name='analytics_widget_signals')
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order']
        constraints = [
            models.UniqueConstraint(fields=['widget', 'signal'], name='unique_signal_per_widget'),
        ]

    def __str__(self):
        return f"{self.signal.name} in {self.widget.title}"


class SignalStatsLayout(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    signal = models.OneToOneField(
        'signals.Signal', on_delete=models.CASCADE, related_name='stats_layout')
    order = models.JSONField(default=list, blank=True)
    hidden = models.JSONField(default=list, blank=True)

    def __str__(self):
        return f"Stats layout of {self.signal.name}"

    def clean(self):
        check_layout(self.order, self.hidden)


WIDGET_SIGNALS_PREFETCH = models.Prefetch(
    'widget_signals',
    queryset=AnalyticsWidgetSignal.objects.select_related('signal__range_config', 'signal__value_config'),
)

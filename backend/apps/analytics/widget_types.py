"""
One definition per widget type: the settings stored in AnalyticsWidget.config,
the rules that apply to them and the data the widget shows.

A new type needs a WidgetType choice and a definition in WIDGET_TYPES.
"""

from dataclasses import dataclass

from django.core.exceptions import ValidationError

from apps.signals.models import SignalType

from .calculations import available_calculations
from .choices import WidgetCalculation, WidgetChartType, WidgetTimeframe, WidgetType


@dataclass(frozen=True)
class Setting:
    """One key of a widget's config. Without choices it is a boolean."""

    default: str | bool
    choices: tuple[str, ...] | None = None

    def is_valid(self, value) -> bool:
        if self.choices is None:
            return isinstance(value, bool)
        return isinstance(value, str) and value in self.choices


class WidgetDefinition:
    settings: dict[str, Setting] = {}
    min_signals = 1
    max_signals = 1
    excluded_timeframes: tuple[str, ...] = ()
    excluded_timeframe_message = ''

    def with_defaults(self, config: dict) -> dict:
        return {**{key: setting.default for key, setting in self.settings.items()}, **config}

    def clean_config(self, config) -> dict:
        """
        Checks the shape of a config and fills in defaults. Does not look at the signals:
        signals can be edited later, so stored widgets (and imports) must stay valid.
        """
        if not isinstance(config, dict):
            raise ValidationError('Widget config must be an object.')
        if unknown := sorted(set(config) - set(self.settings)):
            raise ValidationError(f'Unknown widget settings: {", ".join(unknown)}.')
        for key, value in config.items():
            if not self.settings[key].is_valid(value):
                raise ValidationError(f'Invalid value for widget setting "{key}".')
        return self.with_defaults(config)

    def check_signals(self, signals: list) -> None:
        """
        Which signals can share a widget.
        """

    def config_for_signals(self, config: dict, signals: list) -> dict:
        """Applied when a user saves a widget: reject what doesn't fit its signals."""
        if not self.min_signals <= len(signals) <= self.max_signals:
            raise ValidationError(self.signal_count_message())
        if 'calculation' in config and any(
                config['calculation'] not in available_calculations(signal) for signal in signals):
            raise ValidationError('This calculation is not available for the signals.')
        self.check_signals(signals)
        return config

    def signal_count_message(self) -> str:
        if self.min_signals == self.max_signals:
            return f'This widget needs exactly {self.max_signals} signal(s).'
        return f'This widget needs {self.min_signals} to {self.max_signals} signals.'

    def data(self, widget_data) -> dict:
        """The type specific part of a widget's values, see services.WidgetData."""
        raise NotImplementedError


CALCULATION = Setting(WidgetCalculation.TOTAL.value, tuple(WidgetCalculation.values))


class ValueDefinition(WidgetDefinition):
    settings = {'calculation': CALCULATION}

    def data(self, widget_data):
        totals = widget_data.totals
        calculation = widget_data.calculation
        has_value = (
            totals['count']
            or calculation == WidgetCalculation.TOTAL
            or (calculation == WidgetCalculation.DAILY_AVERAGE
                and widget_data.signal.empty_days_as_zero)
        )
        return {'value': totals[calculation] if has_value else None, 'timeseries': None}


class TimeseriesDefinition(WidgetDefinition):
    settings = {
        'calculation': CALCULATION,
        'chart_type': Setting(WidgetChartType.BAR.value, tuple(WidgetChartType.values)),
        'show_average': Setting(True),
    }
    excluded_timeframes = (WidgetTimeframe.TODAY, WidgetTimeframe.YESTERDAY)
    excluded_timeframe_message = 'Over time widgets need a timeframe of more than one day.'

    def data(self, widget_data):
        return {'value': None, 'timeseries': widget_data.timeseries()}


class StackedDefinition(WidgetDefinition):
    """The totals of several signals, ignoring their summary method, added up in each step."""

    settings = {'show_average': Setting(True)}
    min_signals = 2
    max_signals = 5
    excluded_timeframes = (WidgetTimeframe.TODAY, WidgetTimeframe.YESTERDAY)
    excluded_timeframe_message = 'Stacked widgets need a timeframe of more than one day.'

    def check_signals(self, signals):
        if len({signal.type == SignalType.DURATION for signal in signals}) > 1:
            raise ValidationError('Durations can only be stacked with durations.')

    def data(self, widget_data):
        return widget_data.stacked()


WIDGET_TYPES: dict[str, WidgetDefinition] = {
    WidgetType.VALUE: ValueDefinition(),
    WidgetType.TIMESERIES: TimeseriesDefinition(),
    WidgetType.STACKED: StackedDefinition(),
}

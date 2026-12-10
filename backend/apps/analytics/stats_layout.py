"""
Which widgets a signal's statistics show, and in which order.
Only what a user changed is stored, otherwise default is used.
"""

from django.core.exceptions import ValidationError

from apps.signals.models import Signal, SummaryMethod

from .calculations import available_calculations
from .choices import StatsWidget, WidgetCalculation


def available_widgets(signal: Signal) -> list[str]:
    """In default order. A widget showing a calculation needs the signal to offer it."""
    calculations = available_calculations(signal)
    return [
        widget for widget in StatsWidget.values
        if widget not in WidgetCalculation.values or widget in calculations
    ]


def _hidden_by_default(signal: Signal) -> set[str]:
    return {StatsWidget.TOTAL.value} if signal.summary_method == SummaryMethod.AVERAGE else set()


def check_layout(order, hidden) -> None:
    for keys in (order, hidden):
        if not isinstance(keys, list) or any(key not in StatsWidget.values for key in keys):
            raise ValidationError('A stats layout takes lists of known widgets.')
        if len(set(keys)) != len(keys):
            raise ValidationError('Duplicate widgets in the stats layout.')
    if not set(hidden) <= set(order):
        raise ValidationError('Hidden widgets must be part of the order.')


def resolve_layout(signal: Signal, saved) -> dict:
    available = available_widgets(signal)
    saved_order = [key for key in saved.order if key in available] if saved else []
    order = saved_order + [key for key in available if key not in saved_order]
    default_hidden = _hidden_by_default(signal)
    hidden = [
        key for key in order
        if key in (saved.hidden if key in saved_order else default_hidden)
    ]
    return {'order': order, 'hidden': hidden, 'customized': saved is not None}

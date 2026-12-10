"""Choices shared by the models and the widget type definitions."""

from django.db import models


class WidgetType(models.TextChoices):
    VALUE = 'value', 'Display value'
    TIMESERIES = 'timeseries', 'Over time'
    STACKED = 'stacked', 'Stacked'


class WidgetCalculation(models.TextChoices):
    TOTAL = 'total', 'Total'
    DAILY_AVERAGE = 'daily_average', 'Daily average'
    AVERAGE = 'average', 'Average per entry'


class WidgetTimeframe(models.TextChoices):
    TODAY = 'today', 'Today'
    YESTERDAY = 'yesterday', 'Yesterday'
    THIS_WEEK = 'this_week', 'This week'
    LAST_WEEK = 'last_week', 'Last week'
    THIS_MONTH = 'this_month', 'This month'
    LAST_MONTH = 'last_month', 'Last month'
    THIS_QUARTER = 'this_quarter', 'This quarter'
    QUARTER = 'quarter', 'Quarter'
    THIS_YEAR = 'this_year', 'This year'
    YEAR = 'year', 'Year'
    LAST_DAYS = 'last_days', 'Last X days'


class WidgetChartType(models.TextChoices):
    BAR = 'bar', 'Bar'
    LINE = 'line', 'Line'


class StatsWidget(models.TextChoices):
    TOTAL = 'total', 'Total'
    DAILY_AVERAGE = 'daily_average', 'Daily average'
    AVERAGE = 'average', 'Average per entry'
    TIMESERIES = 'timeseries', 'Over time'
    DAY_OF_WEEK = 'day_of_week', 'By day of week'
    HEATMAP = 'heatmap', 'By day & hour'

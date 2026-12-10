from django.contrib import admin

from .models import AnalyticsBoard, AnalyticsWidget, AnalyticsWidgetSignal, SignalStatsLayout


class AnalyticsWidgetSignalInline(admin.TabularInline):
    model = AnalyticsWidgetSignal
    extra = 0


@admin.register(AnalyticsWidget)
class AnalyticsWidgetAdmin(admin.ModelAdmin):
    inlines = [AnalyticsWidgetSignalInline]


admin.site.register(AnalyticsBoard)
admin.site.register(SignalStatsLayout)

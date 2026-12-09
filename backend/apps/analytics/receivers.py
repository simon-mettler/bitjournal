from django.db.models.signals import post_delete
from django.dispatch import receiver

from .models import AnalyticsWidget, AnalyticsWidgetSignal


@receiver(post_delete, sender=AnalyticsWidgetSignal)
def delete_widget_without_signals(sender, instance, **kwargs):
    AnalyticsWidget.objects.filter(pk=instance.widget_id, widget_signals__isnull=True).delete()

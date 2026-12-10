"""Stacked widgets only show totals now, so they have no calculation setting."""

from django.db import migrations


def drop_calculation(apps, schema_editor):
    widgets_of = apps.get_model('analytics', 'AnalyticsWidget').objects.using(
        schema_editor.connection.alias)
    widgets = list(widgets_of.filter(type='stacked'))
    for widget in widgets:
        widget.config.pop('calculation', None)
    widgets_of.bulk_update(widgets, ['config'])


class Migration(migrations.Migration):

    dependencies = [
        ('analytics', '0007_widget_type_stacked'),
    ]

    operations = [
        migrations.RunPython(drop_calculation, migrations.RunPython.noop),
    ]

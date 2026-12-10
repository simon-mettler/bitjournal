"""
A widget's signal moves from a column into AnalyticsWidgetSignal, so that widgets can have
several. The column stays nullable while the links are copied.
"""

import uuid

from django.db import migrations, models
import django.db.models.deletion


def _check_foreign_keys_now(schema_editor):
    """PostgreSQL refuses to alter a table with pending (deferred) foreign key checks."""
    schema_editor.execute('SET CONSTRAINTS ALL IMMEDIATE')


def link_signals(apps, schema_editor):
    AnalyticsWidget = apps.get_model('analytics', 'AnalyticsWidget')
    Link = apps.get_model('analytics', 'AnalyticsWidgetSignal')
    db = schema_editor.connection.alias
    Link.objects.using(db).bulk_create(
        [Link(widget_id=w.pk, signal_id=w.signal_id, order=0)
         for w in AnalyticsWidget.objects.using(db).iterator()],
        batch_size=500,
    )
    _check_foreign_keys_now(schema_editor)


def restore_signal(apps, schema_editor):
    """A widget keeps its first signal. One without any can't exist and is removed."""
    AnalyticsWidget = apps.get_model('analytics', 'AnalyticsWidget')
    Link = apps.get_model('analytics', 'AnalyticsWidgetSignal')
    db = schema_editor.connection.alias
    first = {}
    for link in Link.objects.using(db).order_by('widget_id', 'order'):
        first.setdefault(link.widget_id, link.signal_id)
    widgets = list(AnalyticsWidget.objects.using(db).all())
    AnalyticsWidget.objects.using(db).filter(
        pk__in=[w.pk for w in widgets if w.pk not in first]).delete()
    kept = [w for w in widgets if w.pk in first]
    for widget in kept:
        widget.signal_id = first[widget.pk]
    AnalyticsWidget.objects.using(db).bulk_update(kept, ['signal'], batch_size=500)
    _check_foreign_keys_now(schema_editor)


class Migration(migrations.Migration):

    dependencies = [
        ('analytics', '0005_widget_calculation'),
        ('signals', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='AnalyticsWidgetSignal',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid7, editable=False, primary_key=True, serialize=False)),
                ('order', models.PositiveIntegerField(default=0)),
                ('signal', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='analytics_widget_signals', to='signals.signal')),
                ('widget', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='widget_signals', to='analytics.analyticswidget')),
            ],
            options={
                'ordering': ['order'],
            },
        ),
        migrations.AddConstraint(
            model_name='analyticswidgetsignal',
            constraint=models.UniqueConstraint(fields=('widget', 'signal'), name='unique_signal_per_widget'),
        ),
        migrations.AlterField(
            model_name='analyticswidget',
            name='signal',
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.CASCADE, related_name='analytics_widgets', to='signals.signal'),
        ),
        migrations.RunPython(link_signals, restore_signal),
        migrations.RemoveField(
            model_name='analyticswidget',
            name='signal',
        ),
    ]

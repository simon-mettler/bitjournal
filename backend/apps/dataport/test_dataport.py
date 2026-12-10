import json
import re
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

from apps.analytics.models import AnalyticsBoard, AnalyticsWidget, SignalStatsLayout
from apps.boards.models import BoardSignal, SignalBoard
from apps.events.models import Event, SignalEntry
from apps.places.models import Place
from apps.signals.models import Signal, SignalCategory, SignalRangeConfig, SignalType, SignalValueConfig

from .services import InvalidExport, export_user, import_user


@pytest.fixture
def populated(user):
    category = SignalCategory.objects.create(user=user, name='Health', color='#aabbcc')
    mood = Signal.objects.create(user=user, name='Mood', type=SignalType.RANGE, category=category)
    SignalRangeConfig.objects.create(signal=mood, min_value=1, max_value=5)
    weight = Signal.objects.create(user=user, name='Weight', type=SignalType.VALUE)
    SignalValueConfig.objects.create(signal=weight, unit='kg')
    SignalStatsLayout.objects.create(signal=weight, order=['heatmap', 'total'], hidden=['total'])
    run = Signal.objects.create(
        user=user, name='Run', type=SignalType.DURATION,
        summary_method='average', empty_days_as_zero=True)

    board = SignalBoard.objects.create(user=user, name='Morning', order=1)
    for order, signal in enumerate([run, mood]):
        BoardSignal.objects.create(board=board, signal=signal, order=order)

    dashboard = AnalyticsBoard.objects.create(user=user, name='Overview')
    AnalyticsWidget.objects.create_with_signals(
        [mood], board=dashboard, title='Mood', timeframe='last_days', days=7,
    )

    home = Place.objects.create(
        user=user, name='Home', latitude=Decimal('47.376900'), longitude=Decimal('8.541700'),
        is_favorite=True,
    )
    Place.objects.create(user=user, name='', latitude=Decimal('1'), longitude=Decimal('2'))
    event = Event.objects.create(
        user=user, occurred_at=datetime(2026, 11, 2, 8, tzinfo=timezone.utc), note='hi', place=home,
    )
    SignalEntry.objects.create(event=event, signal=mood, value=Decimal('4'))
    SignalEntry.objects.create(event=event, signal=run, duration=timedelta(0))
    return user


def normalize(data):
    """Export minus the fields that legitimately differ (timestamp)."""
    return {k: v for k, v in data.items() if k != 'exported_at'}


def without_ids(data):
    """Ids are regenerated on import: replace them by the position they appear at."""
    text = json.dumps({k: v for k, v in data.items() if k != 'exported_at'})
    ids = dict.fromkeys(re.findall(r'"([0-9a-f]{8}-[0-9a-f-]{27})"', text))
    for n, uuid in enumerate(ids):
        text = text.replace(uuid, f'id{n}')
    return text


def test_round_trip_into_other_user(populated):
    other = get_user_model().objects.create_user(email='b@example.com', password='x')
    exported = export_user(populated)
    import_user(other, json.loads(json.dumps(exported)))
    assert without_ids(export_user(other)) == without_ids(exported)
    assert not set(other.signals.values_list('id', flat=True)) & set(
        populated.signals.values_list('id', flat=True))
    assert populated.signals.count() == 3  # source untouched


def test_round_trip_keeps_places(populated):
    other = get_user_model().objects.create_user(email='c@example.com', password='x')
    import_user(other, json.loads(json.dumps(export_user(populated))))
    place = other.events.get().place
    assert place.user == other
    assert (place.name, place.latitude, place.longitude, place.is_favorite) == (
        'Home', Decimal('47.376900'), Decimal('8.541700'), True)
    assert other.places.count() == 2  # unused places are kept too


@pytest.mark.parametrize('latitude', ['91', '-90.5', 'abc', 'NaN'])
def test_rejects_invalid_place(populated, latitude):
    exported = export_user(populated)
    exported['places'][0]['latitude'] = latitude
    with pytest.raises(InvalidExport):
        import_user(populated, exported)
    assert populated.places.count() == 2


def test_rejects_unknown_place_reference(populated):
    exported = export_user(populated)
    exported['events'][0]['place'] = 'nope'
    with pytest.raises(InvalidExport):
        import_user(populated, exported)
    assert populated.events.get().place.name == 'Home'


def test_import_purges_existing_data(populated):
    exported = export_user(populated)
    Signal.objects.create(user=populated, name='Extra', type=SignalType.TALLY)
    import_user(populated, exported)
    assert sorted(populated.signals.values_list('name', flat=True)) == ['Mood', 'Run', 'Weight']
    assert populated.events.count() == 1


def test_invalid_import_changes_nothing(populated):
    exported = export_user(populated)
    exported['events'][0]['entries'][0]['value'] = '99'  # outside the range 1-5
    with pytest.raises(InvalidExport):
        import_user(populated, exported)
    assert populated.signals.count() == 3
    assert SignalEntry.objects.filter(event__user=populated).count() == 2


def test_round_trip_keeps_stats_layouts(populated):
    other = get_user_model().objects.create_user(email='d@example.com', password='x')
    import_user(other, json.loads(json.dumps(export_user(populated))))
    layout = SignalStatsLayout.objects.get(signal__user=other)
    assert (layout.signal.name, layout.order, layout.hidden) == (
        'Weight', ['heatmap', 'total'], ['total'])


@pytest.mark.parametrize('layout', [
    {'order': ['pie'], 'hidden': []},
    {'order': 'total', 'hidden': []},
    {'order': [], 'hidden': ['total']},
    {'order': []},
])
def test_rejects_invalid_stats_layout(populated, layout):
    exported = export_user(populated)
    exported['signals'][0]['stats_layout'] = layout
    with pytest.raises(InvalidExport):
        import_user(populated, exported)


@pytest.mark.parametrize('version', [6, 8])
def test_rejects_other_versions(populated, version):
    exported = export_user(populated) | {'version': version}
    with pytest.raises(InvalidExport):
        import_user(populated, exported)
    assert populated.signals.count() == 3


@pytest.mark.parametrize('config', [None, [], {'nope': 1}, {'calculation': 'median'}])
def test_rejects_invalid_widget_config(populated, config):
    exported = export_user(populated)
    exported['analytics_boards'][0]['widgets'][0]['config'] = config
    with pytest.raises(InvalidExport):
        import_user(populated, exported)
    assert AnalyticsWidget.objects.filter(board__user=populated).count() == 1


def test_import_keeps_settings_that_no_longer_fit_the_signal(populated):
    # the import checks a config's shape only: a tally offers no average per entry
    AnalyticsWidget.objects.filter(board__user=populated).update(config={'calculation': 'average'})
    Signal.objects.filter(user=populated, name='Mood').update(type='tally')
    Signal.objects.get(user=populated, name='Mood').range_config.delete()
    import_user(populated, export_user(populated))
    assert AnalyticsWidget.objects.get(board__user=populated).config == {'calculation': 'average'}


def test_export_lists_the_signals_of_a_widget(populated):
    widget = export_user(populated)['analytics_boards'][0]['widgets'][0]
    mood = Signal.objects.get(user=populated, name='Mood')
    assert widget['signals'] == [str(mood.id)] and 'signal' not in widget


@pytest.mark.parametrize('count', [0, 2])
def test_rejects_a_widget_with_the_wrong_number_of_signals(populated, count):
    exported = export_user(populated)
    widget = exported['analytics_boards'][0]['widgets'][0]
    widget['signals'] = (widget['signals'] * 2)[:count] if count else []
    exported['signals'].append(dict(exported['signals'][0], name='Copy'))
    if count == 2:
        widget['signals'][1] = next(s['id'] for s in exported['signals'] if s['name'] == 'Copy')
    with pytest.raises(InvalidExport):
        import_user(populated, exported)
    assert AnalyticsWidget.objects.filter(board__user=populated).count() == 1


def test_rejects_a_widget_with_an_unknown_signal(populated):
    exported = export_user(populated)
    exported['analytics_boards'][0]['widgets'][0]['signals'] = ['nope']
    with pytest.raises(InvalidExport):
        import_user(populated, exported)


def stacked_export(populated, count):
    """The export of a user with a stacked widget of `count` signals (km values)."""
    board = AnalyticsBoard.objects.get(user=populated)
    signals = []
    for n in range(count):
        signal = Signal.objects.create(user=populated, name=f'Km {n}', type=SignalType.VALUE)
        SignalValueConfig.objects.create(signal=signal, unit='km')
        signals.append(signal)
    AnalyticsWidget.objects.create_with_signals(
        signals, board=board, title='Stack', type='stacked', timeframe='this_week', config={})
    return export_user(populated)


def test_stacks_survive_a_round_trip_in_order(populated):
    exported = stacked_export(populated, 3)
    import_user(populated, json.loads(json.dumps(exported)))
    widget = AnalyticsWidget.objects.get(board__user=populated, type='stacked')
    assert [signal.name for signal in widget.signals] == ['Km 0', 'Km 1', 'Km 2']


def test_rejects_a_stack_of_durations_and_numbers(populated):
    exported = stacked_export(populated, 2)
    run = next(s for s in exported['signals'] if s['name'] == 'Run')  # a duration
    widget = next(w for w in exported['analytics_boards'][0]['widgets'] if w['type'] == 'stacked')
    widget['signals'][1] = run['id']
    with pytest.raises(InvalidExport):
        import_user(populated, exported)


def test_import_keeps_a_stack_with_one_signal_left(populated):
    exported = stacked_export(populated, 1)
    import_user(populated, exported)
    assert AnalyticsWidget.objects.filter(board__user=populated, type='stacked').count() == 1


def test_rejects_a_stack_of_six(populated):
    with pytest.raises(InvalidExport):
        import_user(populated, stacked_export(populated, 6))


def upload(data, password='x'):
    return {'file': SimpleUploadedFile('e.json', json.dumps(data).encode()), 'password': password}


def test_export_and_import_endpoints(populated):
    client = APIClient()
    client.force_authenticate(populated)
    response = client.get('/api/users/me/export/')
    assert response.status_code == 200
    assert 'attachment' in response['Content-Disposition']
    exported = json.loads(response.content)

    assert client.post('/api/users/me/import/', upload(exported, 'wrong')).status_code == 400
    assert client.post('/api/users/me/import/', upload(exported), format='multipart').status_code == 204
    bad = client.post('/api/users/me/import/', upload({'x': 1}), format='multipart')
    assert bad.status_code == 400
    assert populated.signals.count() == 3

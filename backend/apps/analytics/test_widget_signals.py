import pytest
from django.contrib.auth import get_user_model
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from rest_framework.test import APIClient

from apps.signals.models import Signal, SignalType

from .models import AnalyticsBoard, AnalyticsWidget, AnalyticsWidgetSignal


@pytest.fixture
def board(user):
    return AnalyticsBoard.objects.create(user=user, name='B')


@pytest.fixture
def signals(user):
    return [
        Signal.objects.create(user=user, name=name, type=SignalType.TALLY)
        for name in ('Coffee', 'Tea', 'Water')
    ]


def make(board, signals, **fields):
    return AnalyticsWidget.objects.create_with_signals(
        signals, board=board, title='W', timeframe='this_week', **fields)


def names(widget):
    return [signal.name for signal in widget.signals]


def test_signals_come_in_the_order_they_were_given(board, signals):
    coffee, tea, water = signals
    assert names(make(board, [water, coffee, tea])) == ['Water', 'Coffee', 'Tea']


def test_set_signals_replaces_reorders_and_keeps_links(board, signals):
    coffee, tea, water = signals
    widget = make(board, [coffee, tea])
    kept = AnalyticsWidgetSignal.objects.get(widget=widget, signal=tea)
    widget.set_signals([water, tea])
    assert names(widget) == ['Water', 'Tea']
    assert AnalyticsWidgetSignal.objects.get(widget=widget, signal=tea).pk == kept.pk
    assert not AnalyticsWidgetSignal.objects.filter(signal=coffee).exists()
    assert AnalyticsWidget.objects.filter(pk=widget.pk).exists()


def test_set_signals_to_entirely_different_signals_keeps_the_widget(board, signals):
    coffee, tea, water = signals
    widget = make(board, [coffee])
    widget.set_signals([tea, water])
    assert names(widget) == ['Tea', 'Water']
    assert AnalyticsWidget.objects.filter(pk=widget.pk).exists()


def test_a_signal_can_only_be_in_a_widget_once(board, signals):
    from django.db import IntegrityError, transaction
    widget = make(board, [signals[0]])
    with pytest.raises(IntegrityError), transaction.atomic():
        AnalyticsWidgetSignal.objects.create(widget=widget, signal=signals[0])


def test_widget_goes_with_its_last_signal(board, signals):
    coffee, tea, water = signals
    alone, pair, other = make(board, [coffee]), make(board, [coffee, tea]), make(board, [water])
    coffee.delete()
    assert not AnalyticsWidget.objects.filter(pk=alone.pk).exists()
    assert names(AnalyticsWidget.objects.get(pk=pair.pk)) == ['Tea']
    assert AnalyticsWidget.objects.filter(pk=other.pk).exists()
    tea.delete()
    assert not AnalyticsWidget.objects.filter(pk=pair.pk).exists()


def test_widget_goes_when_all_its_signals_are_deleted_together(user, board, signals):
    widget = make(board, signals[:2])
    user.signals.all().delete()
    assert not AnalyticsWidget.objects.filter(pk=widget.pk).exists()


def test_deleting_a_widget_board_or_user_works(user, board, signals):
    make(board, signals[:2])
    other = AnalyticsBoard.objects.create(user=user, name='Other')
    make(other, signals[2:])
    AnalyticsWidget.objects.filter(board=other).first().delete()
    board.delete()
    assert not AnalyticsWidgetSignal.objects.exists()
    make(AnalyticsBoard.objects.create(user=user, name='Again'), signals)
    user.delete()
    assert not AnalyticsWidget.objects.exists()


@pytest.fixture
def api(user):
    client = APIClient()
    client.force_authenticate(user)
    return client


@pytest.fixture
def payload(board, signals):
    return {
        'board_id': str(board.id), 'signal_ids': [str(signals[0].id)], 'type': 'value',
        'title': 'W', 'config': {'calculation': 'total'}, 'timeframe': 'this_week',
    }


def test_read_has_the_signals(api, payload, signals):
    created = api.post('/api/analytics-widgets/', payload, format='json')
    assert created.status_code == 201
    assert [s['name'] for s in created.data['signals']] == ['Coffee']
    board = api.get(f'/api/analytics-boards/{payload["board_id"]}/').data
    assert [s['id'] for s in board['widgets'][0]['signals']] == [str(signals[0].id)]
    assert 'signal' not in created.data


def test_update_changes_the_signal(api, payload, signals):
    created = api.post('/api/analytics-widgets/', payload, format='json')
    url = f'/api/analytics-widgets/{created.data["id"]}/'
    changed = api.put(url, {**payload, 'signal_ids': [str(signals[1].id)]}, format='json')
    assert [s['name'] for s in changed.data['signals']] == ['Tea']
    assert [s['name'] for s in api.get(url).data['signals']] == ['Tea']
    assert AnalyticsWidgetSignal.objects.count() == 1


@pytest.mark.parametrize('case', [
    'none', 'not a list', 'unknown',
    'two',   # a value widget shows exactly one signal
    'twice',
    'foreign',
])
def test_signal_ids_are_checked(api, payload, signals, case):
    other = get_user_model().objects.create_user(email='b@example.com', password='x')
    foreign = Signal.objects.create(user=other, name='Theirs', type=SignalType.TALLY)
    ids = {
        'none': [],
        'not a list': 'x',
        'unknown': ['00000000-0000-0000-0000-000000000000'],
        'two': [str(signals[0].id), str(signals[1].id)],
        'twice': [str(signals[0].id)] * 2,
        'foreign': [str(foreign.id)],
    }[case]
    response = api.post('/api/analytics-widgets/', {**payload, 'signal_ids': ids}, format='json')
    assert response.status_code == 400
    assert not AnalyticsWidget.objects.exists()


def test_signal_ids_are_required(api, payload):
    del payload['signal_ids']
    assert api.post('/api/analytics-widgets/', payload, format='json').status_code == 400


def test_a_stale_signal_id_field_is_not_accepted(api, payload):
    payload['signal_id'] = payload.pop('signal_ids')[0]
    assert api.post('/api/analytics-widgets/', payload, format='json').status_code == 400


def test_values_of_a_board_still_work(api, payload):
    api.post('/api/analytics-widgets/', payload, format='json')
    values = api.get(f'/api/analytics-boards/{payload["board_id"]}/values/?tz=UTC')
    assert values.status_code == 200 and len(values.data) == 1


def test_signals_load_without_a_query_each(api, payload, django_assert_max_num_queries, signals):
    for signal in signals:
        api.post('/api/analytics-widgets/', {**payload, 'signal_ids': [str(signal.id)]}, format='json')
    with django_assert_max_num_queries(8):
        assert api.get(f'/api/analytics-boards/{payload["board_id"]}/').status_code == 200


def migrate(target):
    """Migrates to the target and returns the models matching the database."""
    MigrationExecutor(connection).migrate(target)
    loader = MigrationExecutor(connection).loader
    applied = [node for node in loader.applied_migrations if node in loader.graph.nodes]
    return loader.project_state(applied).apps


@pytest.mark.django_db(transaction=True)
def test_migration_links_the_signal_and_goes_back():
    latest = MigrationExecutor(connection).loader.graph.leaf_nodes()
    try:
        apps = migrate([('analytics', '0005_widget_calculation')])
        user = apps.get_model('users', 'BitjournalUser').objects.create(email='m@example.com')
        Signal_ = apps.get_model('signals', 'Signal')
        first = Signal_.objects.create(user=user, name='First', type='tally')
        second = Signal_.objects.create(user=user, name='Second', type='tally')
        board = apps.get_model('analytics', 'AnalyticsBoard').objects.create(user=user, name='B')
        Widget = apps.get_model('analytics', 'AnalyticsWidget')
        for title, signal in (('a', first), ('b', second), ('c', first)):
            Widget.objects.create(board=board, signal=signal, title=title, timeframe='this_week')

        apps = migrate([('analytics', '0006_widget_signals')])
        links = apps.get_model('analytics', 'AnalyticsWidgetSignal').objects
        linked = {(link.widget.title, link.signal.name, link.order) for link in links.all()}
        assert linked == {('a', 'First', 0), ('b', 'Second', 0), ('c', 'First', 0)}

        # a second signal on 'a' is dropped when going back, and a widget without signals goes
        links.create(widget=links.get(widget__title='a').widget, signal_id=second.pk, order=1)
        apps.get_model('analytics', 'AnalyticsWidget').objects.create(
            board_id=board.pk, title='none', timeframe='this_week')
        apps = migrate([('analytics', '0005_widget_calculation')])
        widgets = apps.get_model('analytics', 'AnalyticsWidget').objects
        assert {(w.title, w.signal.name) for w in widgets.all()} == {
            ('a', 'First'), ('b', 'Second'), ('c', 'First')}
    finally:
        migrate(latest)

from datetime import date, datetime, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest
from rest_framework.test import APIClient

from apps.events.models import Event, SignalEntry
from apps.signals.models import (
    Signal, SignalRangeConfig, SignalType, SignalValueConfig, SummaryMethod,
)

from .models import AnalyticsBoard, AnalyticsWidget
from .services import WidgetData, resolve_period, get_widget_values

TZ = ZoneInfo('UTC')
MONDAY = date(2026, 11, 2)
LATER = date(2026, 11, 30)  # every day of the example week is over


def make(user, name, signal_type=SignalType.VALUE, method=SummaryMethod.SUM, unit='km'):
    signal = Signal.objects.create(user=user, name=name, type=signal_type, summary_method=method)
    if signal_type == SignalType.VALUE:
        SignalValueConfig.objects.create(signal=signal, unit=unit)
    if signal_type == SignalType.RANGE:
        SignalRangeConfig.objects.create(signal=signal, min_value=1, max_value=5)
    return Signal.objects.get(pk=signal.pk)


def log(user, signal, day, *values):
    for value in values:
        when = datetime(day.year, day.month, day.day, 12, tzinfo=TZ)
        event = Event.objects.create(user=user, occurred_at=when)
        if signal.type == SignalType.DURATION:
            SignalEntry.objects.create(event=event, signal=signal, duration=timedelta(seconds=value))
        else:
            SignalEntry.objects.create(event=event, signal=signal, value=Decimal(value))


def day(n):
    return MONDAY + timedelta(days=n)


@pytest.fixture
def board(user):
    return AnalyticsBoard.objects.create(user=user, name='B')


@pytest.fixture
def api(user):
    client = APIClient()
    client.force_authenticate(user)
    return client


# ---- saving

def payload(board, signals, **fields):
    return {
        'board_id': str(board.id), 'signal_ids': [str(s.id) for s in signals], 'type': 'stacked',
        'title': 'S', 'config': {}, 'timeframe': 'this_week', **fields,
    }


def create(api, body):
    return api.post('/api/analytics-widgets/', body, format='json')


def test_create_read_and_update_a_stack(api, user, board):
    run, bike, swim = (make(user, name) for name in ('Run', 'Bike', 'Swim'))
    created = create(api, payload(board, [bike, run]))
    assert created.status_code == 201, created.data
    assert [s['name'] for s in created.data['signals']] == ['Bike', 'Run']
    assert created.data['config'] == {'show_average': True}
    update = payload(board, [swim, run, bike])
    del update['board_id']
    updated = api.put(f'/api/analytics-widgets/{created.data["id"]}/', update, format='json')
    assert [s['name'] for s in updated.data['signals']] == ['Swim', 'Run', 'Bike']


def test_numbers_mix_whatever_their_type_unit_and_summary_method(api, user, board):
    signals = [
        make(user, 'km'),
        make(user, 'kg', method=SummaryMethod.AVERAGE, unit='kg'),
        make(user, 'tally', SignalType.TALLY),
        make(user, 'range', SignalType.RANGE, SummaryMethod.AVERAGE),
    ]
    assert create(api, payload(board, signals)).status_code == 201


def test_durations_stack_with_durations(api, user, board):
    durations = [
        make(user, 'a', SignalType.DURATION),
        make(user, 'b', SignalType.DURATION, SummaryMethod.AVERAGE),
    ]
    assert create(api, payload(board, durations)).status_code == 201
    for other in (make(user, 'v'), make(user, 't', SignalType.TALLY), make(user, 'r', SignalType.RANGE)):
        assert create(api, payload(board, [durations[0], other])).status_code == 400, other.name


def test_rejected_stacks(api, user, board):
    km = [make(user, f'k{i}') for i in range(6)]
    cases = {
        'one signal': payload(board, km[:1]),
        'six signals': payload(board, km),
        'twice the same': payload(board, [km[0], km[0]]),
        'a single day': payload(board, km[:2], timeframe='today'),
        'a calculation': payload(board, km[:2], config={'calculation': 'total'}),
    }
    for name, body in cases.items():
        assert create(api, body).status_code == 400, name
    assert not AnalyticsWidget.objects.exists()


# ---- data

def make_widget(board, signals, **config):
    return AnalyticsWidget.objects.create_with_signals(
        signals, board=board, title='S', type='stacked', timeframe='this_week', config=config)


def stacked(widget, user, today=LATER, timeframe='week', start=MONDAY):
    period = resolve_period(timeframe, start, TZ)
    return WidgetData(widget, user, period, today).stacked()['timeseries']


def test_parts_are_totals_whatever_the_summary_method(user, board):
    run, mood = make(user, 'Run'), make(user, 'Mood', SignalType.RANGE, SummaryMethod.AVERAGE)
    log(user, run, day(0), 4, 5)
    log(user, mood, day(0), 2, 4)
    log(user, run, day(2), 3)
    result = stacked(make_widget(board, [run, mood]), user)
    assert [s['signal_id'] for s in result['series']] == [str(run.id), str(mood.id)]
    assert [s['values'][:3] for s in result['series']] == [[9, 0, 3], [6, 0, 0]]
    assert result['points'][0] == {'start': '2026-11-02', 'end': '2026-11-02', 'partial': False}


def test_all_parts_count_from_the_first_entry_of_the_stack(user, board):
    run, bike = make(user, 'Run'), make(user, 'Bike')
    log(user, run, day(1), 4)
    log(user, bike, day(3), 10)
    result = stacked(make_widget(board, [run, bike]), user, today=day(4))
    # Monday is before any entry; Bike's Tuesday is a real 0; Saturday is in the future
    assert [s['values'][:6] for s in result['series']] == [
        [None, 4, 0, 0, 0, None],
        [None, 0, 0, 10, 0, None],
    ]


def test_trend_is_calculated_from_all_entries(user, board):
    run, bike = make(user, 'Run'), make(user, 'Bike')
    log(user, run, day(0), 6)
    log(user, bike, day(3), 6)
    trend = stacked(make_widget(board, [run, bike]), user, today=day(6))['total_trend']
    assert trend[3] == pytest.approx(3)  # 12 over four days, not the sum of two own trends
    assert trend[6] is None  # today is unfinished


def test_trend_can_be_left_out(user, board):
    widget = make_widget(board, [make(user, 'a'), make(user, 'b')], show_average=False)
    assert stacked(widget, user)['total_trend'] is None


def test_unfinished_steps_are_partial(user, board):
    run, bike = make(user, 'Run'), make(user, 'Bike')
    log(user, run, day(0), 1)
    result = stacked(make_widget(board, [run, bike]), user, today=day(2))
    assert [p['partial'] for p in result['points'][:4]] == [False, False, True, False]


def test_weekly_steps(user, board):
    run, bike = make(user, 'Run'), make(user, 'Bike')
    log(user, run, date(2026, 1, 5), 4)
    log(user, bike, date(2026, 3, 2), 8)
    result = stacked(make_widget(board, [run, bike]), user, date(2027, 1, 1), 'year', date(2026, 6, 1))
    assert result['step'] == 'week'
    by_week = dict(zip((p['start'] for p in result['points']), result['series'][1]['values']))
    assert by_week['2026-02-23'] == 0 and by_week['2026-03-02'] == 8
    assert len(result['total_trend']) == len(result['points'])


def test_a_stack_with_one_signal_left_is_still_drawn(user, board):
    run, bike = make(user, 'Run'), make(user, 'Bike')
    widget = make_widget(board, [run, bike])
    log(user, run, day(0), 2)
    bike.delete()
    result = stacked(AnalyticsWidget.objects.get(pk=widget.pk), user)
    assert len(result['series']) == 1 and result['series'][0]['values'][0] == 2


def test_widget_values_count_the_entries_of_all_signals(user, board):
    today = datetime.now(TZ).date()
    run, bike = make(user, 'Run'), make(user, 'Bike')
    log(user, run, today - timedelta(days=1), 1, 2)
    log(user, bike, today - timedelta(days=1), 3)
    widget = AnalyticsWidget.objects.create_with_signals(
        [run, bike], board=board, title='S', type='stacked', timeframe='last_days', days=3, config={})
    values = get_widget_values(widget, user, TZ)
    assert (values['count'], values['value']) == (3, None)
    assert [s['values'][1] for s in values['timeseries']['series']] == [3, 3]


def test_queries_do_not_grow_much_per_signal(user, board, django_assert_max_num_queries):
    widget = make_widget(board, [make(user, f's{i}') for i in range(5)])
    widget = AnalyticsWidget.objects.prefetch_related(
        'widget_signals__signal__value_config').get(pk=widget.pk)
    with django_assert_max_num_queries(2 * 5):
        get_widget_values(widget, user, TZ)

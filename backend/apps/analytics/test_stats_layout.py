import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.signals.models import Signal, SignalType

from .models import SignalStatsLayout
from .stats_layout import resolve_layout

ALL = ['total', 'daily_average', 'average', 'timeseries', 'day_of_week', 'heatmap']


@pytest.fixture
def client(user):
    client = APIClient()
    client.force_authenticate(user)
    return client


def signal_of(user, type_=SignalType.DURATION, **fields):
    return Signal.objects.create(user=user, name=f'{type_} signal', type=type_, **fields)


def url(signal):
    return f'/api/analytics/signals/{signal.pk}/stats/layout/'


def stats(client, signal):
    response = client.get(
        f'/api/analytics/signals/{signal.pk}/stats/',
        {'timeframe': 'week', 'period_start': '2026-11-02', 'tz': 'UTC'})
    assert response.status_code == 200
    return response.data


@pytest.mark.parametrize('type_, fields, order, hidden', [
    (SignalType.DURATION, {}, ALL, []),
    (SignalType.DURATION, {'summary_method': 'average'}, ALL, ['total']),
    (SignalType.TALLY, {}, [key for key in ALL if key != 'average'], []),
])
def test_defaults_follow_the_signal(client, user, type_, fields, order, hidden):
    layout = stats(client, signal_of(user, type_, **fields))['layout']
    assert layout == {'order': order, 'hidden': hidden, 'customized': False}


def test_a_saved_layout_is_returned_and_replaced(client, user):
    signal = signal_of(user)
    order = ['heatmap', *ALL[:-1]]
    for hidden in (['total'], ['average']):
        response = client.put(url(signal), {'order': order, 'hidden': hidden}, format='json')
        assert response.status_code == 200
        expected = {'order': order, 'hidden': hidden, 'customized': True}
        assert response.data == expected
        assert stats(client, signal)['layout'] == expected
    assert SignalStatsLayout.objects.count() == 1


def test_widgets_missing_from_a_saved_layout_follow_the_defaults(user):
    signal = signal_of(user, summary_method='average')
    saved = SignalStatsLayout(signal=signal, order=['heatmap', 'daily_average'], hidden=['heatmap'])
    assert resolve_layout(signal, saved) == {
        'order': ['heatmap', 'daily_average', 'total', 'average', 'timeseries', 'day_of_week'],
        'hidden': ['heatmap', 'total'],
        'customized': True,
    }


def test_a_hidden_by_default_widget_can_be_shown(client, user):
    signal = signal_of(user, summary_method='average')
    response = client.put(url(signal), {'order': ALL, 'hidden': []}, format='json')
    assert response.data['hidden'] == []


def test_reset_returns_the_defaults(client, user):
    signal = signal_of(user)
    client.put(url(signal), {'order': ALL, 'hidden': ALL}, format='json')
    response = client.delete(url(signal))
    assert response.status_code == 200
    assert response.data == {'order': ALL, 'hidden': [], 'customized': False}
    assert not SignalStatsLayout.objects.exists()


@pytest.mark.parametrize('payload', [
    {'order': ['pie'], 'hidden': []},
    {'order': ['total', 'total'], 'hidden': []},
    {'order': ['total'], 'hidden': ['heatmap']},
    {'order': ['average'], 'hidden': []},  # tallies have no average per entry
    {'order': ['total']},
])
def test_rejects_invalid_layouts(client, user, payload):
    signal = signal_of(user, SignalType.TALLY)
    assert client.put(url(signal), payload, format='json').status_code == 400
    assert not SignalStatsLayout.objects.exists()


def test_other_users_signals_are_not_found(client):
    other = get_user_model().objects.create_user(email='b@example.com', password='x')
    signal = signal_of(other)
    SignalStatsLayout.objects.create(signal=signal, order=ALL)
    assert client.put(url(signal), {'order': [], 'hidden': []}, format='json').status_code == 404
    assert client.delete(url(signal)).status_code == 404
    assert SignalStatsLayout.objects.get().order == ALL


def test_requires_a_login(user):
    assert APIClient().delete(url(signal_of(user))).status_code == 401


def test_the_layout_goes_with_its_signal(user):
    signal = signal_of(user)
    SignalStatsLayout.objects.create(signal=signal, order=ALL)
    signal.delete()
    assert not SignalStatsLayout.objects.exists()

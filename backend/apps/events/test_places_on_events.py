from datetime import datetime, timezone
from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from apps.events.models import Event
from apps.places.models import Place
from apps.signals.models import Signal, SignalType


@pytest.fixture
def client(user):
    client = APIClient()
    client.force_authenticate(user)
    return client


@pytest.fixture
def tally(user):
    return Signal.objects.create(user=user, name='Coffee', type=SignalType.TALLY)


@pytest.fixture
def home(user):
    return Place.objects.create(user=user, name='Home', latitude=Decimal('1'), longitude=Decimal('2'))


def payload(tally, **extra):
    return {
        'occurred_at': '2026-11-02T08:00:00Z',
        'entries': [{'signal_id': str(tally.id), 'value': 1}],
        **extra,
    }


def test_new_point_creates_a_place(client, tally):
    point = {'latitude': 47.123456789, 'longitude': 8.5417, 'name': ' Zurich '}
    response = client.post('/api/events/', payload(tally, place=point), format='json')
    assert response.status_code == 201
    place = Place.objects.get()
    assert response.data['place'] == {
        'id': str(place.id), 'name': 'Zurich', 'latitude': 47.123457, 'longitude': 8.5417,
        'is_favorite': False,
    }


def test_event_without_place(client, tally):
    response = client.post('/api/events/', payload(tally), format='json')
    assert response.status_code == 201
    assert response.data['place'] is None


def test_existing_place_is_used_and_never_changed_by_an_event(client, tally, home):
    sent = {'id': str(home.id), 'name': 'Other', 'latitude': 50, 'longitude': 50}
    response = client.post('/api/events/', payload(tally, place=sent), format='json')
    assert response.data['place']['name'] == 'Home'
    home.refresh_from_db()
    assert (home.name, home.latitude) == ('Home', Decimal('1'))
    assert Place.objects.count() == 1


def test_same_coordinates_reuse_the_place_and_keep_its_name(client, tally, home):
    point = {'latitude': 1, 'longitude': 2, 'name': 'Different'}
    response = client.post('/api/events/', payload(tally, place=point), format='json')
    assert response.data['place']['id'] == str(home.id)
    assert response.data['place']['name'] == 'Home'
    assert Place.objects.count() == 1


def test_same_coordinates_fill_in_a_missing_name(client, tally, home):
    Place.objects.filter(pk=home.pk).update(name='')
    point = {'latitude': 1, 'longitude': 2, 'name': 'Named'}
    client.post('/api/events/', payload(tally, place=point), format='json')
    assert Place.objects.get().name == 'Named'


@pytest.mark.parametrize('place', [
    {'latitude': 91, 'longitude': 0},
    {'latitude': 0, 'longitude': -181},
    {'latitude': 10},
    {'name': 'x'},
    {'id': 'nope'},
    {'id': '00000000-0000-0000-0000-000000000000'},
    {'latitude': 10, 'longitude': 10, 'name': 'x' * 201},
])
def test_rejects_invalid_place(client, tally, place):
    response = client.post('/api/events/', payload(tally, place=place), format='json')
    assert response.status_code == 400
    assert Event.objects.count() == 0
    assert Place.objects.count() == 0


def test_cannot_use_another_users_place(client, tally, django_user_model):
    other = django_user_model.objects.create_user(email='o@example.com', password='x')
    secret = Place.objects.create(user=other, name='Secret', latitude=5, longitude=5)
    response = client.post('/api/events/', payload(tally, place={'id': str(secret.id)}), format='json')
    assert response.status_code == 400
    assert Event.objects.count() == 0


def test_rejected_event_creates_no_place(client, tally):
    body = payload(tally, place={'latitude': 1, 'longitude': 1})
    body['entries'][0]['signal_id'] = '00000000-0000-0000-0000-000000000000'
    assert client.post('/api/events/', body, format='json').status_code == 400
    assert Place.objects.count() == 0


def test_put_replaces_and_clears_the_place(client, tally, home):
    event_id = client.post(
        '/api/events/', payload(tally, place={'id': str(home.id)}), format='json').data['id']

    moved = {'latitude': 3, 'longitude': 4, 'name': 'B'}
    response = client.put(f'/api/events/{event_id}/', payload(tally, place=moved), format='json')
    assert response.data['place']['name'] == 'B'

    response = client.put(f'/api/events/{event_id}/', payload(tally), format='json')
    assert response.data['place'] is None
    # both places stay, they are managed on their own
    assert Place.objects.count() == 2


def test_rename_and_delete_apply_to_all_events(client, user, home):
    for day in (1, 2):
        Event.objects.create(user=user, occurred_at=datetime(2026, 1, day, tzinfo=timezone.utc), place=home)

    client.patch(f'/api/places/{home.id}/', {'name': 'Flat'}, format='json')
    results = client.get('/api/events/').data['results']
    assert [e['place']['name'] for e in results] == ['Flat', 'Flat']

    assert client.delete(f'/api/places/{home.id}/').status_code == 204
    results = client.get('/api/events/').data['results']
    assert [e['place'] for e in results] == [None, None]

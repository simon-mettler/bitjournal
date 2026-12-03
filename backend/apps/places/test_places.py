from datetime import datetime, timezone

import pytest
from rest_framework.test import APIClient

from apps.events.models import Event
from apps.places.models import Place


@pytest.fixture
def client(user):
    client = APIClient()
    client.force_authenticate(user)
    return client


def create(client, **data):
    return client.post('/api/places/', {'latitude': 47.3769, 'longitude': 8.5417, **data}, format='json')


def test_create_list_update_delete(client):
    response = create(client, name='Home', is_favorite=True)
    assert response.status_code == 201
    assert (response.data['latitude'], response.data['longitude']) == (47.3769, 8.5417)
    assert (response.data['event_count'], response.data['last_used_at']) == (0, None)
    url = f"/api/places/{response.data['id']}/"

    assert [p['name'] for p in client.get('/api/places/').data] == ['Home']

    response = client.patch(url, {'name': 'Flat', 'is_favorite': False}, format='json')
    assert (response.data['name'], response.data['is_favorite']) == ('Flat', False)

    response = client.patch(url, {'latitude': 1.23456789, 'longitude': 2}, format='json')
    assert (response.data['latitude'], response.data['longitude']) == (1.234568, 2.0)

    assert client.delete(url).status_code == 204
    assert Place.objects.count() == 0


def test_creating_known_coordinates_returns_the_place_unrenamed(client):
    create(client, name='Home')
    response = create(client, name='Other', is_favorite=True)
    assert response.status_code == 200
    assert (response.data['name'], response.data['is_favorite']) == ('Home', True)
    # without the flag a favorite stays one
    assert create(client).data['is_favorite'] is True
    assert Place.objects.count() == 1


def test_event_count_and_last_use(client, user):
    place_id = create(client, name='Home').data['id']
    for day in (1, 2):
        Event.objects.create(
            user=user, occurred_at=datetime(2026, 1, day, tzinfo=timezone.utc), place_id=place_id)
    place = client.get('/api/places/').data[0]
    assert place['event_count'] == 2
    assert place['last_used_at'].startswith('2026-01-02')
    assert client.patch(f'/api/places/{place_id}/', {'name': 'x'}, format='json').data['event_count'] == 2


def test_last_use_is_when_the_event_happened_not_when_it_was_saved(client, user):
    ids = [create(client, latitude=n, longitude=n).data['id'] for n in (1, 2)]
    old, recent = [
        Event.objects.create(
            user=user, occurred_at=datetime(2026, month, 1, tzinfo=timezone.utc), place_id=place_id)
        for month, place_id in zip((1, 6), ids)
    ]
    old.note = 'edited later'
    old.save()

    used = {p['id']: p['last_used_at'] for p in client.get('/api/places/').data}
    assert used[ids[0]] < used[ids[1]]


def test_moving_onto_another_place_is_refused(client):
    create(client, name='A')
    other = create(client, name='B', latitude=1, longitude=1).data['id']
    response = client.patch(
        f'/api/places/{other}/', {'latitude': 47.3769, 'longitude': 8.5417}, format='json')
    assert response.status_code == 400
    assert 'already' in response.data['detail']
    assert float(Place.objects.get(pk=other).latitude) == 1


@pytest.mark.parametrize('data', [
    {'latitude': 91, 'longitude': 2},
    {'latitude': 1},
    {'latitude': 1, 'longitude': 2, 'name': 'x' * 201},
])
def test_rejects_invalid_places(client, data):
    assert client.post('/api/places/', data, format='json').status_code == 400


@pytest.mark.parametrize('data', [{'latitude': 1}, {'longitude': 1}, {'longitude': 200, 'latitude': 0}])
def test_rejects_invalid_moves(client, data):
    place_id = create(client).data['id']
    assert client.patch(f'/api/places/{place_id}/', data, format='json').status_code == 400


def test_other_users_places_are_invisible(client, django_user_model):
    other = django_user_model.objects.create_user(email='o@example.com', password='x')
    place = Place.objects.create(user=other, name='Secret', latitude=1, longitude=1)
    assert client.get('/api/places/').data == []
    assert client.patch(f'/api/places/{place.id}/', {'name': 'x'}, format='json').status_code == 404
    assert client.delete(f'/api/places/{place.id}/').status_code == 404

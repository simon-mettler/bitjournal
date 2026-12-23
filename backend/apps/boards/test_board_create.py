"""Creating boards, of signals and of widgets: their position and taken names."""
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.analytics.models import AnalyticsBoard
from apps.boards.models import SignalBoard

ENDPOINTS = [('/api/boards/', SignalBoard), ('/api/analytics-boards/', AnalyticsBoard)]


@pytest.fixture
def client(user):
    client = APIClient()
    client.force_authenticate(user)
    return client


def create(client, url, name):
    response = client.post(url, {'name': name}, format='json')
    assert response.status_code == 201
    return response


def names(client, url):
    return [board['name'] for board in client.get(url).data]


@pytest.mark.parametrize('url,model', ENDPOINTS)
def test_new_boards_are_added_at_the_end(client, url, model):
    for name in ['b', 'a', 'c']:
        create(client, url, name)

    assert names(client, url) == ['b', 'a', 'c']
    assert [board['order'] for board in client.get(url).data] == [0, 1, 2]


@pytest.mark.parametrize('url,model', ENDPOINTS)
def test_new_board_goes_after_the_highest_position(client, user, url, model):
    model.objects.create(user=user, name='first', order=0)
    model.objects.create(user=user, name='last', order=7)

    create(client, url, 'new')

    assert names(client, url) == ['first', 'last', 'new']


@pytest.mark.parametrize('url,model', ENDPOINTS)
def test_other_users_boards_do_not_count(client, url, model):
    other = get_user_model().objects.create_user(email='b@example.com', password='x')
    model.objects.create(user=other, name='theirs', order=5)

    create(client, url, 'mine')

    assert client.get(url).data[0]['order'] == 0


@pytest.mark.parametrize('url,model', ENDPOINTS)
def test_taken_name_is_rejected(client, url, model):
    create(client, url, 'Morning')

    response = client.post(url, {'name': 'Morning'}, format='json')

    assert response.status_code == 400
    assert response.data == {'name': 'A board with this name already exists.'}
    assert names(client, url) == ['Morning']

import pytest
from django.core.cache import cache
from rest_framework.test import APIClient

from apps.geocoding import providers

PHOTON_SEARCH = {'features': [
    {
        'geometry': {'coordinates': [8.5417, 47.3769]},
        'properties': {
            'name': 'Zürich', 'state': 'Zürich', 'country': 'Switzerland', 'osm_key': 'place',
        },
    },
    {
        'geometry': {'coordinates': [8.54, 47.37]},
        'properties': {
            'name': 'Cafe Sprüngli', 'street': 'Bahnhofstrasse', 'housenumber': '21',
            'city': 'Zürich', 'country': 'Switzerland',
        },
    },
    {'geometry': {}, 'properties': {'name': 'broken'}},
]}


@pytest.fixture(autouse=True)
def fresh_cache():
    cache.clear()


@pytest.fixture
def client(user):
    client = APIClient()
    client.force_authenticate(user)
    return client


@pytest.fixture
def upstream(monkeypatch):
    calls = []

    def fake(path, params):
        calls.append((path, params))
        if path == 'api':
            return PHOTON_SEARCH
        return {'features': PHOTON_SEARCH['features'][1:2]}

    monkeypatch.setattr(providers, '_get_json', fake)
    return calls


def test_requires_login(db):
    assert APIClient().get('/api/geocode/search/', {'q': 'zurich'}).status_code == 401


def test_search_formats_results(client, upstream):
    response = client.get('/api/geocode/search/', {'q': 'zurich', 'lang': 'de-CH', 'lat': 47.4, 'lng': 8.5})
    assert response.status_code == 200
    assert response.data['results'] == [
        {'name': 'Zürich', 'detail': 'Zürich, Switzerland', 'latitude': 47.3769, 'longitude': 8.5417},
        {
            'name': 'Cafe Sprüngli, Zürich', 'detail': 'Bahnhofstrasse 21, Switzerland',
            'latitude': 47.37, 'longitude': 8.54,
        },
    ]
    path, params = upstream[0]
    assert path == 'api'
    assert params['q'] == 'zurich' and params['lang'] == 'de' and params['lat'] == 47.4


def test_search_is_cached(client, upstream):
    for _ in range(3):
        client.get('/api/geocode/search/', {'q': 'Zurich'})
    client.get('/api/geocode/search/', {'q': 'zurich'})  # case does not matter
    assert len(upstream) == 1


def test_unknown_language_is_not_forwarded(client, upstream):
    client.get('/api/geocode/search/', {'q': 'zurich', 'lang': 'xx'})
    assert 'lang' not in upstream[0][1]


@pytest.mark.parametrize('params', [{}, {'q': 'a'}, {'q': 'abc', 'lat': 100, 'lng': 0}])
def test_search_validates(client, upstream, params):
    assert client.get('/api/geocode/search/', params).status_code == 400
    assert upstream == []


def test_reverse_keeps_the_picked_coordinates(client, upstream):
    response = client.get('/api/geocode/reverse/', {'lat': 47.37123, 'lng': 8.54456})
    assert response.status_code == 200
    assert response.data['result']['name'] == 'Cafe Sprüngli, Zürich'
    assert response.data['result']['detail'] == 'Bahnhofstrasse 21, Switzerland'
    assert response.data['result']['latitude'] == 47.37123
    assert response.data['result']['longitude'] == 8.54456


@pytest.mark.parametrize('properties, name', [
    (
        {'street': 'Gerbrunnenstrasse', 'housenumber': '33', 'city': 'Trimbach'},
        'Gerbrunnenstrasse 33, Trimbach',
    ),
    ({'name': 'Trimbach', 'city': 'Trimbach'}, 'Trimbach'),
    ({'city': 'Trimbach'}, 'Trimbach'),
    ({'name': 'Summit', 'county': 'Gösgen'}, 'Summit'),
    ({'name': 'x' * 199, 'city': 'Trimbach'}, 'x' * 199 + ','),
])
def test_names_include_the_city(client, monkeypatch, properties, name):
    feature = {'geometry': {'coordinates': [7.9, 47.4]}, 'properties': properties}
    monkeypatch.setattr(providers, '_get_json', lambda path, params: {'features': [feature]})
    response = client.get('/api/geocode/reverse/', {'lat': 47.4, 'lng': 7.9})
    assert response.data['result']['name'] == name
    response = client.get('/api/geocode/search/', {'q': 'anything'})
    assert response.data['results'][0]['name'] == name


def test_cached_reverse_lookup_answers_with_the_coordinates_asked_for(client, upstream):
    # both round to the same cache entry
    for latitude in (47.1234561, 47.1234599):
        response = client.get('/api/geocode/reverse/', {'lat': latitude, 'lng': 8.1})
        assert response.data['result']['latitude'] == latitude
    assert len(upstream) == 1


@pytest.mark.parametrize('payload', [
    [],
    {'features': 5},
    {'features': ['nonsense']},
    {'features': [{'geometry': {'coordinates': ['a', 'b']}}]},
])
def test_unexpected_upstream_response_is_a_502(client, monkeypatch, payload):
    monkeypatch.setattr(providers, '_get_json', lambda path, params: payload)
    assert client.get('/api/geocode/search/', {'q': 'zurich'}).status_code == 502
    assert client.get('/api/geocode/reverse/', {'lat': 1, 'lng': 1}).status_code == 502


def test_reverse_without_result(client, monkeypatch):
    monkeypatch.setattr(providers, '_get_json', lambda path, params: {'features': []})
    response = client.get('/api/geocode/reverse/', {'lat': 0, 'lng': 0})
    assert response.status_code == 200 and response.data == {'result': None}


def test_upstream_failure_is_a_502(client, monkeypatch):
    def fail(path, params):
        raise providers.GeocoderUnavailable('down')

    monkeypatch.setattr(providers, '_get_json', fail)
    assert client.get('/api/geocode/search/', {'q': 'zurich'}).status_code == 502
    assert client.get('/api/geocode/reverse/', {'lat': 1, 'lng': 1}).status_code == 502


@pytest.mark.parametrize('setting, value', [('GEOCODER_URL', ''), ('LOCATION_ENABLED', False)])
def test_disabled(client, upstream, settings, setting, value):
    setattr(settings, setting, value)
    assert client.get('/api/geocode/search/', {'q': 'zurich'}).status_code == 404
    assert client.get('/api/geocode/reverse/', {'lat': 1, 'lng': 1}).status_code == 404
    assert upstream == []


def test_instance_config_exposes_location_settings(client, settings):
    settings.MAP_STYLE_URL = 'https://tiles.example.com/style.json'
    settings.MAP_STYLE_URL_DARK = 'https://tiles.example.com/dark.json'
    data = APIClient().get('/api/config/').data
    assert data['location_enabled'] is True and data['geocoding_enabled'] is True
    assert data['map_style_url'] == 'https://tiles.example.com/style.json'
    assert data['map_style_url_dark'] == 'https://tiles.example.com/dark.json'

    for unusable in ('', 'photon.example.com:2322'):
        settings.GEOCODER_URL = unusable
        assert APIClient().get('/api/config/').data['geocoding_enabled'] is False
    settings.LOCATION_ENABLED = False
    data = APIClient().get('/api/config/').data
    assert data['location_enabled'] is False and data['map_style_url'] == ''
    assert data['map_style_url_dark'] == ''

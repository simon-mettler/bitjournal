"""
Place search and reverse lookup, through a Photon compatible geocoder (settings.GEOCODER_URL).

The browser never talks to the geocoder: requests go through here so results are cached, one
user cannot flood the upstream, and the provider can be switched by configuration alone.
"""
import hashlib
import json
from http.client import HTTPException
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from django.conf import settings
from django.core.cache import cache

TIMEOUT = 5  # seconds
MAX_RESPONSE = 1_000_000  # bytes
SEARCH_LIMIT = 8
SEARCH_CACHE = 60 * 10
REVERSE_CACHE = 60 * 60 * 24
LANGUAGES = {'en', 'de', 'fr', 'it'}  # what Photon can localise names to
MAX_NAME = 200  # what a place can store


class GeocoderUnavailable(Exception):
    pass


def enabled() -> bool:
    return settings.LOCATION_ENABLED and settings.GEOCODER_URL.startswith(('http://', 'https://'))


def _get_json(path: str, params: dict):
    url = f"{settings.GEOCODER_URL.rstrip('/')}/{path}?{urlencode(params)}"
    request = Request(url, headers={
        'User-Agent': settings.GEOCODER_USER_AGENT,
        'Accept': 'application/json',
    })
    try:
        with urlopen(request, timeout=TIMEOUT) as response:
            return json.loads(response.read(MAX_RESPONSE))
    except (URLError, HTTPException, OSError, ValueError) as exc:
        raise GeocoderUnavailable(str(exc)) from exc


def _cached(key_parts: tuple, ttl: int, fetch):
    key = 'geocode:' + hashlib.sha256(
        json.dumps([settings.GEOCODER_URL, *key_parts]).encode()
    ).hexdigest()
    hit = cache.get(key)
    if hit is not None:
        return hit
    value = fetch()
    cache.set(key, value, ttl)
    return value


def _join(*parts):
    out = []
    for part in parts:
        if part and part not in out:
            out.append(part)
    return ', '.join(out)


def _format(feature):
    props = feature.get('properties') or {}
    coordinates = (feature.get('geometry') or {}).get('coordinates') or []
    if len(coordinates) < 2:
        return None
    longitude, latitude = coordinates[0], coordinates[1]

    street = ' '.join(filter(None, [props.get('street'), props.get('housenumber')]))
    name = props.get('name') or street or props.get('district') or props.get('city') or ''
    place = props.get('city') or props.get('county')
    shown = {name}
    if name and props.get('city') not in (None, '', name):
        name = f"{name}, {props['city']}"
        shown.add(props['city'])
    detail = _join(
        street if street not in shown else '',
        props.get('district') if props.get('district') not in shown else '',
        place if place not in shown else '',
        props.get('state'),
        props.get('country'),
    )
    return {
        'name': (name or detail)[:MAX_NAME],
        'detail': detail if name else '',
        'latitude': round(float(latitude), 6),
        'longitude': round(float(longitude), 6),
    }


def _results(path: str, params: dict) -> list[dict]:
    data = _get_json(path, params)
    try:
        results = [_format(feature) for feature in data.get('features', [])]
    except (AttributeError, KeyError, TypeError, ValueError) as exc:
        raise GeocoderUnavailable(f'unexpected response: {exc}') from exc
    return [result for result in results if result]


def _language(lang: str) -> dict:
    lang = (lang or '').lower()[:2]
    return {'lang': lang} if lang in LANGUAGES else {}


def search(query: str, lang: str = '', near: tuple[float, float] | None = None) -> list[dict]:
    params = {'q': query, 'limit': SEARCH_LIMIT, **_language(lang)}
    if near:
        params |= {'lat': round(near[0], 1), 'lon': round(near[1], 1)}

    key = ('search', *sorted((k, v.casefold() if k == 'q' else v) for k, v in params.items()))
    return _cached(key, SEARCH_CACHE, lambda: _results('api', params))


def reverse(latitude: float, longitude: float, lang: str = '') -> dict | None:
    # 5 decimals is about 1 m.
    params = {'lat': round(latitude, 5), 'lon': round(longitude, 5), 'limit': 1, **_language(lang)}

    def fetch():
        results = _results('reverse', params)
        return {key: results[0][key] for key in ('name', 'detail')} if results else False

    found = _cached(('reverse', *sorted(params.items())), REVERSE_CACHE, fetch)
    return {**found, 'latitude': latitude, 'longitude': longitude} if found else None

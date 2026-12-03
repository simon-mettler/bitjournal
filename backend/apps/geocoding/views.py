from django.http import Http404
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from . import providers


class GeocodeView(APIView):
    """Base: every endpoint is throttled per user and 404 while geocoding is switched off."""
    throttle_scope = 'geocode'

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if not providers.enabled():
            raise Http404

    def unavailable(self):
        return Response({'detail': 'The location search is not available right now.'}, status=502)


class SearchQuery(serializers.Serializer):
    q = serializers.CharField(min_length=2, max_length=200, trim_whitespace=True)
    lang = serializers.CharField(required=False, allow_blank=True, max_length=16, default='')
    lat = serializers.FloatField(required=False, min_value=-90, max_value=90)
    lng = serializers.FloatField(required=False, min_value=-180, max_value=180)


class ReverseQuery(serializers.Serializer):
    lat = serializers.FloatField(min_value=-90, max_value=90)
    lng = serializers.FloatField(min_value=-180, max_value=180)
    lang = serializers.CharField(required=False, allow_blank=True, max_length=16, default='')


class SearchView(GeocodeView):
    def get(self, request):
        query = SearchQuery(data=request.query_params)
        query.is_valid(raise_exception=True)
        data = query.validated_data
        near = (data['lat'], data['lng']) if 'lat' in data and 'lng' in data else None
        try:
            results = providers.search(data['q'], data['lang'], near)
        except providers.GeocoderUnavailable:
            return self.unavailable()
        return Response({'results': results})


class ReverseView(GeocodeView):
    def get(self, request):
        query = ReverseQuery(data=request.query_params)
        query.is_valid(raise_exception=True)
        data = query.validated_data
        try:
            result = providers.reverse(data['lat'], data['lng'], data['lang'])
        except providers.GeocoderUnavailable:
            return self.unavailable()
        return Response({'result': result})

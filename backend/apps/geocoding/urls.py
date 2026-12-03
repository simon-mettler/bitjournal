from django.urls import path
from .views import ReverseView, SearchView

urlpatterns = [
    path('geocode/search/', SearchView.as_view(), name='geocode-search'),
    path('geocode/reverse/', ReverseView.as_view(), name='geocode-reverse'),
]

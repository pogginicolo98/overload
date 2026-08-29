"""The root URL configuration.

Empty on purpose: there is no endpoint yet. D26 creates the API and its schema
with the first one.
"""

from django.urls import URLPattern, URLResolver

urlpatterns: list[URLPattern | URLResolver] = []

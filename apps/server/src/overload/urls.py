"""The root URL configuration.

Only the admin so far: there is no endpoint yet, and D26 brings the API and its
generated schema with the first one.
"""

from django.contrib import admin
from django.urls import URLPattern, URLResolver, path

urlpatterns: list[URLPattern | URLResolver] = [
    path("admin/", admin.site.urls),
]

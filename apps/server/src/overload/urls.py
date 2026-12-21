"""The root URL configuration.

One version prefix, and one include per application that has endpoints. The
version is in the path because a breaking change to an endpoint is a breaking
change to every client, including a mobile app nobody has updated in three
months (§ The API contract).
"""

from django.contrib import admin
from django.urls import URLPattern, URLResolver, include, path

urlpatterns: list[URLPattern | URLResolver] = [
    path("admin/", admin.site.urls),
    path("api/v1/", include("overload.accounts.urls")),
    path("api/v1/", include("overload.exercises.urls")),
]

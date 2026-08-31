"""Where the account endpoints live.

Paths are kebab-case and versioned, per § The API contract. `me` is a reserved
username (D19), so nothing can ever occupy that address by registering.
"""

from django.urls import path

from .views import CurrentUserView, SignInView, SignOutView

urlpatterns = [
    path("auth/sign-in/", SignInView.as_view(), name="sign-in"),
    path("auth/sign-out/", SignOutView.as_view(), name="sign-out"),
    path("me/", CurrentUserView.as_view(), name="current-user"),
]

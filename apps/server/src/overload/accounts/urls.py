"""Where the account endpoints live.

Paths are kebab-case and versioned, per § The API contract. `me` is a reserved
username (D19), so nothing can ever occupy that address by registering.

The split is by who can reach a thing, which is the distinction worth making
visible: everything under `auth/` is reachable without a session, and everything
beside it is not.
"""

from django.urls import path

from .views import (
    CurrentUserView,
    InvitationCheckView,
    InvitationsView,
    InvitationView,
    PendingEmailView,
    RegisterView,
    SignInView,
    SignOutView,
    VerifyEmailView,
)

urlpatterns = [
    path("auth/sign-in/", SignInView.as_view(), name="sign-in"),
    path("auth/sign-out/", SignOutView.as_view(), name="sign-out"),
    path("auth/register/", RegisterView.as_view(), name="register"),
    path(
        "auth/invitation/<str:token>/",
        InvitationCheckView.as_view(),
        name="invitation-check",
    ),
    path("auth/verify-email/", VerifyEmailView.as_view(), name="verify-email"),
    path("me/", CurrentUserView.as_view(), name="current-user"),
    path("me/email/", PendingEmailView.as_view(), name="pending-email"),
    path("invitations/", InvitationsView.as_view(), name="invitations"),
    path("invitations/<uuid:pk>/", InvitationView.as_view(), name="invitation"),
]

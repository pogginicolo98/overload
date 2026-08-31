"""The API's first endpoints: signing in, signing out, and who is signed in.

**These are `POST` and not `PUT`.** § The API contract asks for a write to be a
`PUT` addressed by a natural key, and gives the reason: a client cannot tell a
request that never arrived from one whose answer was lost, so it retries, and
only an idempotent write survives that without duplicating data. Signing in
twice creates nothing to duplicate. A session is not a resource, and forcing it
into the shape of one would buy nothing and cost every reader a moment of doubt.
"""

from typing import cast

from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import User
from .serializers import SignInSerializer, UserSerializer
from .throttling import (
    SignInAddressThrottle,
    SignInHandleHourThrottle,
    SignInHandleMinuteThrottle,
)

# One code and one sentence for every way a sign-in can fail. D20 refuses to say
# whether an account exists, and a second code would say it — a client that got
# `unknown_user` for one handle and `wrong_password` for another would have been
# handed the list of who has an account here.
INVALID_CREDENTIALS = "invalid_credentials"


# DRF makes every APIView csrf_exempt and then has SessionAuthentication enforce
# CSRF for requests that are already authenticated. Signing in is the request
# that is not, so without this the endpoint would accept a cross-site POST and
# an attacker could sign a visitor into an account of their choosing.
@method_decorator(csrf_protect, name="dispatch")
class SignInView(APIView):
    authentication_classes = ()
    permission_classes = (AllowAny,)
    throttle_classes = (
        SignInAddressThrottle,
        SignInHandleMinuteThrottle,
        SignInHandleHourThrottle,
    )

    @extend_schema(
        request=SignInSerializer,
        responses={
            200: UserSerializer,
            400: OpenApiResponse(description="The body was not accepted."),
            401: OpenApiResponse(description="Those credentials do not match."),
            429: OpenApiResponse(description="Too many attempts."),
        },
        summary="Sign in with a username or a verified email address",
    )
    def post(self, request: Request) -> Response:
        """Start a session, and answer with the account it belongs to."""
        credentials = SignInSerializer(data=request.data)
        credentials.is_valid(raise_exception=True)

        user = authenticate(
            request,
            username=credentials.validated_data["username_or_email"],
            password=credentials.validated_data["password"],
        )
        if user is None:
            raise AuthenticationFailed(
                "The credentials do not match an account.",
                code=INVALID_CREDENTIALS,
            )

        # Cycles the session key, so a session fixed by an attacker before the
        # sign-in is not the one the account ends up using.
        login(request, user)
        request.session.set_expiry(settings.OVERLOAD_SESSION_SECONDS)
        return Response(UserSerializer(user).data)


@method_decorator(csrf_protect, name="dispatch")
class SignOutView(APIView):
    permission_classes = (IsAuthenticated,)

    @extend_schema(
        request=None,
        responses={204: OpenApiResponse(description="The session is over.")},
        summary="End the current session",
    )
    def post(self, request: Request) -> Response:
        """Flush the session, so the cookie left in the browser is worthless."""
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


# The client needs a CSRF token before it can post anything, and this is the
# first request it makes. The cookie is set whether or not anybody is signed in,
# so the 401 that greets a cold start is also what makes signing in possible.
@method_decorator(ensure_csrf_cookie, name="dispatch")
class CurrentUserView(APIView):
    permission_classes = (IsAuthenticated,)

    @extend_schema(
        responses={
            200: UserSerializer,
            401: OpenApiResponse(description="Nobody is signed in."),
        },
        summary="The account this session belongs to",
    )
    def get(self, request: Request) -> Response:
        """Who is signed in, and the preferences the client renders with."""
        # IsAuthenticated has already refused an anonymous request, which is
        # what makes this narrowing true rather than hopeful.
        return Response(UserSerializer(cast(User, request.user)).data)
